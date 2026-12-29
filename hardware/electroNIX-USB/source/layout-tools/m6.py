import pcbnew,heapq,collections
b=pcbnew.LoadBoard('out/electroNIX-USB.kicad_pcb')
def graph(net):
    g=collections.defaultdict(list);nodes=[]
    T=[t for t in b.GetTracks() if t.GetNetname().split('/')[-1]==net]
    for i,t in enumerate(T):
        if t.GetClass()=='PCB_VIA':
            q=t.GetPosition();a=(q.x,q.y,0);c=(q.x,q.y,2);w=0
        else:
            s,e=t.GetStart(),t.GetEnd();a=(s.x,s.y,t.GetLayer());c=(e.x,e.y,t.GetLayer());w=t.GetLength()/1e6
        g[a].append((c,w,t.GetClass()=='PCB_VIA'));g[c].append((a,w,t.GetClass()=='PCB_VIA'))
    P=[p for p in b.GetPads() if p.GetNetname().split('/')[-1]==net]
    for p in P:
        pn=('pad',p.GetParentFootprint().GetReference(),p.GetNumber())
        for n in [n for n in g if n[0]!='pad']:
            if p.IsOnLayer(n[2]) and p.HitTest(pcbnew.VECTOR2I(n[0],n[1])):
                g[pn].append((n,0,0));g[n].append((pn,0,0))
    # T junctions: node lying on mid segment
    tr=[t for t in T if t.GetClass()!='PCB_VIA']
    for t in tr:
        s,e=t.GetStart(),t.GetEnd()
        for n in list(g):
            if n[0]=='pad' or n[2]!=t.GetLayer():continue
            if (n[0],n[1]) in((s.x,s.y),(e.x,e.y)):continue
            if t.HitTest(pcbnew.VECTOR2I(n[0],n[1])):
                for q in(s,e):
                    import math
                    w=math.hypot(q.x-n[0],q.y-n[1])/1e6;m=(q.x,q.y,t.GetLayer())
                    g[n].append((m,w,0));g[m].append((n,w,0))
    return g
def path(net,A,B):
    g=graph(net);pq=[(0,0,i,n) for i,n in enumerate(k for k in g if k[0]=='pad' and k[1]==A)];seen=set();c=99999
    heapq.heapify(pq)
    while pq:
        d,v,_,n=heapq.heappop(pq)
        if n in seen:continue
        seen.add(n)
        if n[0]=='pad' and n[1]==B:return f'{net} {A}->{B}: {d:.1f} mm, {v} vias'
        for m,w,x in g[n]:
            c+=1;heapq.heappush(pq,(d+w,v+bool(x),c,m))
    return f'{net} {A}->{B}: no path'
for a in [('+5V','F1','L1'),('+5V','C10','L1'),('HV_SW','L1','Q3'),('HV_SW','Q3','D9'),('+5V','C2','U2'),('USB_DP','J1','U1'),('USB_DN','J1','U1'),('USB_DP','J1','U3'),('USB_DN','J1','U3'),('PWM','U4','R8'),('+170V','D3','R10'),('KOMP_170V','R10','U4'),('JASNOSC','D2','U4')]:print(path(*a))
for z in b.Zones():
    if z.GetIsRuleArea():print('rule area:',z.GetZoneName());continue
    p=z.GetFilledPolysList(z.GetLayer());print(z.GetZoneName(),'pieces',p.OutlineCount(),'largest',round(max(p.Outline(i).Area() for i in range(p.OutlineCount()))/1e12),'mm2')
