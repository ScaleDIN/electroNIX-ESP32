"""Gap-bridging router: only conflicting segments are removed, nets are rejoined piece by piece."""
import heapq,math,collections,time
import numpy as np
from layout import *
from maze import G,NX,NY,GX,GY,cof,danglers
KEEP=[];OUT=[]
def items(b):
    o=[]
    for f in b.GetFootprints():
        for p in f.Pads():
            z=p.GetBoundingBox();h=p.GetDrillSize().x
            rnd=p.GetShape()==pcbnew.PAD_SHAPE_CIRCLE;q=(z.GetLeft()/1e6-100,z.GetTop()/1e6-100,z.GetRight()/1e6-100,z.GetBottom()/1e6-100);c=((q[0]+q[2])/2,(q[1]+q[3])/2)
            o.append(dict(k='pad',n=str(p.GetNetname()),a=c if rnd else q[:2],c=c if rnd else q[2:],w=(q[2]-q[0])/2 if rnd else 0,rect=not rnd,ctr=c,L=[l for l in(F,B) if p.IsOnLayer(l)] or ([F,B] if h else []),h=h/2e6,lock=True,t=None,npth=h and not p.IsOnLayer(F)))
    for t in b.GetTracks():
        v=t.GetClass()=='PCB_VIA';a,c=t.GetStart(),t.GetEnd()
        o.append(dict(k='via' if v else 'trk',n=str(t.GetNetname()),a=(a.x/1e6-100,a.y/1e6-100),c=(c.x/1e6-100,c.y/1e6-100),w=(t.GetWidth(F) if v else t.GetWidth())/2e6,rect=False,L=[F,B] if v else [t.GetLayer()],h=t.GetDrill()/2e6 if v else 0,lock=t.IsLocked() or str(t.GetNetname())=='GND',t=t))
    return o
def dist(i,x,y):
    if i['rect']:return math.hypot(max(i['a'][0]-x,0,x-i['c'][0]),max(i['a'][1]-y,0,y-i['c'][1]))
    return max(0,seg(x,y,i['a'],i['c'])-i['w'])
def comps(I):
    n=len(I);par=list(range(n))
    def fd(x):
        while par[x]!=x:x=par[x]
        return x
    for x in range(n):
        for y in range(n):
            if x==y or not set(I[x]['L'])&set(I[y]['L']) or I[x]['k']=='pad':continue
            if any(dist(I[y],*p)<=.02 for p in(I[x]['a'],I[x]['c'])):par[fd(x)]=fd(y)
    g=collections.defaultdict(list)
    for x in range(n):g[fd(x)].append(I[x])
    return [q for q in g.values() if any(i['k']=='pad' for i in q)]
def join(b,todo,RC=30,limit=130,gnd=None):
    t0=time.time();hist=collections.Counter();todo=list(dict.fromkeys(todo))
    while todo:
        if time.time()-t0>limit:print('  time limit, left',todo);return False
        n=todo.pop(0);cn=cof(n);clr,w=CL[cn][0],CL[cn][1];w=.3 if n=='GND' else w;I=items(b)
        if n=='GND':
            m=lambda i,S:i['k']!='trk' and tuple(round(v,2) for v in i.get('ctr',i['a'])) in S;C=[[i for i in I if i['n']=='GND' and m(i,S)] for S in gnd]
        else:C=comps([i for i in I if i['n']==n])
        if len(C)<2:continue
        hard={k:np.zeros(NX*NY,np.uint8) for k in(F,B,'v')};soft={k:{} for k in hard}
        def mark(k,i,r):
            r+=i['w'];X=sorted((i['a'][0],i['c'][0]));Y=sorted((i['a'][1],i['c'][1]))
            x0,x1=max(0,int((X[0]-r)/G)),min(NX-1,int((X[1]+r)/G)+1);y0,y1=max(0,int((Y[0]-r)/G)),min(NY-1,int((Y[1]+r)/G)+1)
            if x1<x0 or y1<y0:return
            x=GX[x0:x1+1][None,:];y=GY[y0:y1+1][:,None]
            if i['rect']:d=np.maximum(np.maximum(X[0]-x,x-X[1]),0)**2+np.maximum(np.maximum(Y[0]-y,y-Y[1]),0)**2
            else:
                (ax,ay),(cx,cy)=i['a'],i['c'];dx,dy=cx-ax,cy-ay;L=dx*dx+dy*dy;t=np.clip(((x-ax)*dx+(y-ay)*dy)/L,0,1) if L else 0
                d=(x-ax-t*dx)**2+(y-ay-t*dy)**2
            yy,xx=np.nonzero(d<(r-1e-6)**2);c=(yy+y0)*NX+xx+x0
            if i['lock']:hard[k][c]=1
            else:
                S=soft[k]
                for q in c.tolist():S.setdefault(q,[]).append(i)
        for i in I:
            if i['n']==n:
                if i['h']:mark('v',dict(i,lock=True,w=i['h'],rect=False,a=i.get('ctr',i['a']),c=i.get('ctr',i['c'])),.15+.26)
                elif i['k']=='pad':mark('v',dict(i,lock=True),.3+.12)
                continue
            q=max(clr,CL[cof(i['n'])][0])+.01
            if i.get('npth'):q=max(q,.26)
            for l in i['L'] or [F,B]:mark(l,i,q+w/2)
            mark('v',i,q+.3)
        for k,m in((F,w/2),(B,w/2),('v',.3)):
            A=hard[k].reshape(NY,NX);X=GX[None,:];Y=GY[:,None];A[(X<.55+m)|(X>101.45-m)|(Y<.55+m)|(Y>65.45-m)|((X>73.8)&(X<93.2)&(Y<6.9+m))]=1
            if k!=B:A[(X<57)&(Y<24.6)]=1
        H=(hard[F].tobytes(),hard[B].tobytes());HV=hard['v'].tobytes();S=(soft[F],soft[B]);SV=soft['v'];lay=(F,B)
        def cells(comp):
            o={}
            for i in comp:
                P=[i['ctr']] if i['k']=='pad' else [i['a'],i['c']]
                if i['k']=='trk':
                    L=math.hypot(i['a'][0]-i['c'][0],i['a'][1]-i['c'][1]);m=int(L/.5);P+=[(i['a'][0]+(i['c'][0]-i['a'][0])*k/m,i['a'][1]+(i['c'][1]-i['a'][1])*k/m) for k in range(1,m)]
                for p in P:
                    for l in i['L']:o.setdefault((round(p[1]/G)*NX+round(p[0]/G),0 if l==F else 1),p)
            return o
        n=='GND' or C.sort(key=len);src=cells(C[0]);tg={}
        for c in C[1:]:tg.update(cells(c))
        pq=[(0,c) for c in src];heapq.heapify(pq);D={c:0 for c in src};par={};done=set();end=None
        while pq:
            d,c=heapq.heappop(pq)
            if c in done:continue
            done.add(c)
            if c in tg:end=c;break
            k,l=c
            for dl,s in((1,1),(-1,1),(NX,1),(-NX,1),(NX+1,1.414),(NX-1,1.414),(1-NX,1.414),(-NX-1,1.414)):
                m=k+dl
                if not 0<=m<NX*NY or H[l][m]:continue
                z=S[l].get(m);e=d+s+(sum(RC*(1+hist[i['n']]) for i in z) if z else 0);q=(m,l)
                if e<D.get(q,1e18):D[q]=e;par[q]=c;heapq.heappush(pq,(e,q))
            if not HV[k]:
                z=SV.get(k);e=d+15+(sum(5*RC*(1+hist[i['n']]) for i in z) if z else 0);q=(k,1-l)
                if e<D.get(q,1e18):D[q]=e;par[q]=c;heapq.heappush(pq,(e,q))
        if end is None:print('  FAILED',n,'pieces',len(C));OUT.append(n);continue
        p=[end]
        while p[-1] in par:p.append(par[p[-1]])
        hit={}
        for a,c in zip(p,p[1:]+[None]):
            for i in S[a[1]].get(a[0],[]):hit[id(i)]=i
            if c and a[1]!=c[1]:
                for i in SV.get(a[0],[]):hit[id(i)]=i
        names={i['n'] for i in hit.values()}
        for i in hit.values():b.Remove(i['t']);KEEP.append(i['t'])
        for h in names:hist[h]+=1
        nt=b.FindNet(n);xy=lambda c:(c[0]%NX*G,c[0]//NX*G)
        def add(a,c,l):
            if math.hypot(a[0]-c[0],a[1]-c[1])<.0005:return
            t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetWidth(FM(w));t.SetLayer(l);t.SetNet(nt);b.Add(t)
        add(tg[end],xy(end),lay[end[1]]);add(src[p[-1]],xy(p[-1]),lay[p[-1][1]]);i=0
        while i<len(p)-1:
            if p[i][1]!=p[i+1][1]:via(b,n,*xy(p[i]));list(b.GetTracks())[-1].SetLocked(False);i+=1;continue
            j=i+1;d=p[j][0]-p[i][0]
            while j<len(p)-1 and p[j+1][1]==p[j][1] and p[j+1][0]-p[j][0]==d:j+=1
            add(xy(p[i]),xy(p[j]),lay[p[i][1]]);i=j
        print('  ',round(time.time()-t0,1),'s',n,'joined, pieces were',len(C),'displaced',sorted(names))
        if names:danglers(b)
        todo=([n] if len(C)>2 else [])+todo+[h for h in names if h not in todo]
    return not OUT
