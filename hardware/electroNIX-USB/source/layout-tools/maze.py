"""Two-layer grid router with rip-up for the last few nets (0.1 mm grid)."""
import heapq,math,collections
from layout import *
import numpy as np,time
G=.1;NX,NY=1021,661;GX=np.arange(NX)*G;GY=np.arange(NY)*G;T0=time.time()
def items(b):
    o=[]
    for p in b.GetPads():
        z=p.GetBoundingBox();n=str(p.GetNetname());h=p.GetDrillSize().x>0
        o.append(('pad',n,(z.GetLeft()/1e6-100,z.GetTop()/1e6-100,z.GetRight()/1e6-100,z.GetBottom()/1e6-100),[l for l in(F,B) if p.IsOnLayer(l)] or ([F,B] if h else []),p.GetDrillSize().x/2e6,None,p.GetParentFootprint().GetReference()+'.'+p.GetNumber()))
    for t in b.GetTracks():
        a,c=t.GetStart(),t.GetEnd();v=t.GetClass()=='PCB_VIA'
        o.append(('via' if v else 'trk',str(t.GetNetname()),(a.x/1e6-100,a.y/1e6-100,c.x/1e6-100,c.y/1e6-100,(t.GetWidth(F) if v else t.GetWidth())/2e6),[F,B] if v else [t.GetLayer()],t.GetDrill()/2e6 if v else 0,t.IsLocked()))
    return o
def cof(n):
    c=cls(n) or ('HV' if n.startswith('Net-(') and n in HVN else 'Default');return c
HVN=set();RC=float(os.environ.get('RC','12'))
def route(b,todo,maxit=60,link=None):
    hist=collections.Counter();it=0;todo=list(todo)
    if not link:
        for n in todo:rip(b,n)
    while todo and it<maxit:
        it+=1;n=todo.pop(0);cn=cof(n);clr,w=CL[cn][0],CL[cn][1];I=items(b);w=.3 if n=='GND' else w
        hard={('t',F):bytearray(NX*NY),('t',B):bytearray(NX*NY),'v':bytearray(NX*NY)};soft={k:{} for k in hard}
        lockn={i[1] for i in I if i[0]!='pad' and i[5]}
        def mark(k,i,r):
            s=i[2];x0,x1=min(s[0],s[2])-r,max(s[0],s[2])+r;y0,y1=min(s[1],s[3])-r,max(s[1],s[3])+r
            H=hard[k];S=soft[k];rp=i[0]!='pad' and i[1] not in lockn and i[1]!='GND'
            X0,X1=max(0,int(x0/G)),min(NX-1,int(x1/G)+1);Y0,Y1=max(0,int(y0/G)),min(NY-1,int(y1/G)+1)
            if X1<X0 or Y1<Y0:return
            x=GX[X0:X1+1][None,:];y=GY[Y0:Y1+1][:,None]
            if i[0]=='pad':d2=np.maximum(np.maximum(s[0]-x,x-s[2]),0)**2+np.maximum(np.maximum(s[1]-y,y-s[3]),0)**2
            else:
                dx,dy=s[2]-s[0],s[3]-s[1];L=dx*dx+dy*dy
                t=np.clip(((x-s[0])*dx+(y-s[1])*dy)/L,0,1) if L else 0
                d2=(x-s[0]-t*dx)**2+(y-s[1]-t*dy)**2
            yy,xx=np.nonzero(d2<(r-1e-6)**2);c=(yy+Y0)*NX+xx+X0
            if rp:
                for q in c.tolist():S.setdefault(q,set()).add(i[1])
            else:np.frombuffer(H,dtype=np.uint8)[c]=1
        for i in I:
            if i[1]==n:
                if i[4]:mark('v',i,.3)
                elif i[0]=='pad' and OWN:mark('v',i,.3+.12)
                continue
            q=max(clr,CL[cof(i[1])][0])+.01;hw=i[2][4] if i[0]!='pad' else 0
            for l in i[3]:mark(('t',l),i,q+hw+w/2);mark('v',i,q+hw+.3)
            if i[4] and i[0]=='pad' and not i[3]:
                for l in(F,B):mark(('t',l),i,.3+w/2)
        def bad(x,y,m):return x<.55+m or x>101.45-m or y<.55+m or y>65.45-m or (73.8<x<93.2 and y<6.9+m)
        P=[i for i in I if i[0]=='pad' and i[1]==n]
        if link and n=='GND':
            src,skip=link.pop(0);pos=lambda r:next(i for i in P if abs((i[2][0]+i[2][2])/2-r[0])<.05 and abs((i[2][1]+i[2][3])/2-r[1])<.05);S0=pos(src);P=[S0]+[i for i in P if i is not S0 and not any(abs((i[2][0]+i[2][2])/2-k[0])<.05 and abs((i[2][1]+i[2][3])/2-k[1])<.05 for k in skip)]
        lay={0:F,1:B}
        def cells(i):
            s=i[2];return [((round((s[1]+s[3])/2/G)*NX+round((s[0]+s[2])/2/G)),0 if l==F else 1) for l in i[3]]
        g=[i for i in P if i[6:] and i[6] in GROUP.get(n,())] or P[:1];tree={c for i in g for c in cells(i)};left=[i for i in P if i not in g];okk=True;path=[];hit=set()
        while left:
            tg={c:i for i in left for c in cells(i)};pq=[(0,c,None) for c in tree];heapq.heapify(pq);dist={c:0 for c in tree};par={};end=None;done=set()
            T1=hard[('t',F)],hard[('t',B)];S1=soft[('t',F)],soft[('t',B)]
            own=[i[2] for i in P]
            while pq:
                d,c,_=heapq.heappop(pq)
                if c in done:continue
                done.add(c)
                if c in tg:end=c;break
                k,l=c;x,y=k%NX,k//NX
                for dx,dy,s in((1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.42),(1,-1,1.42),(-1,1,1.42),(-1,-1,1.42)):
                    X,Y=x+dx,y+dy
                    if not(0<=X<NX and 0<=Y<NY):continue
                    m=Y*NX+X
                    if T1[l][m] or bad(X*G,Y*G,w/2) or (l==0 and X*G<57 and Y*G<24.6):continue
                    e=d+s;z=S1[l].get(m)
                    if z:e+=sum(RC*(1+hist[q]) for q in z)
                    q=(m,l)
                    if e<dist.get(q,1e18):dist[q]=e;par[q]=c;heapq.heappush(pq,(e,q,None))
                if not hard['v'][k] and not bad(x*G,y*G,.3) and not(x*G<57 and y*G<24.6):
                    z=soft['v'].get(k);e=d+15+(sum(5*RC*(1+hist[q]) for q in z) if z else 0);q=(k,1-l)
                    if e<dist.get(q,1e18):dist[q]=e;par[q]=c;heapq.heappush(pq,(e,q,None))
            if end is None:okk=False;break
            p=[end]
            while p[-1] in par:p.append(par[p[-1]])
            path.append((p,tg[end],[i for i in P if p[-1] in cells(i)]));tree|=set(p)|set(cells(tg[end]));left=[] if n=='GND' else [i for i in left if i is not tg[end]]
            for a,c in zip(p,p[1:]+[None]):
                hit|=S1[a[1]].get(a[0],set())
                if c and a[1]!=c[1]:hit|=soft['v'].get(a[0],set())
        if not okk:print('   FAILED',n,flush=True);return False
        for h in hit:hist[h]+=1;rip(b,h);todo.append(h)
        nt=b.FindNet(n);xy=lambda c:(c[0]%NX*G,c[0]//NX*G)
        for p,e,s in path:
            pt=[p[0]];
            def add(a,c,l):
                t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetWidth(FM(w));t.SetLayer(l);t.SetNet(nt);b.Add(t)
            i=0
            q=e[2];cc=((q[0]+q[2])/2,(q[1]+q[3])/2)
            if math.hypot(cc[0]-xy(p[0])[0],cc[1]-xy(p[0])[1])>.001:add(cc,xy(p[0]),lay[p[0][1]])
            if s:
                q=s[0][2];cc=((q[0]+q[2])/2,(q[1]+q[3])/2)
                if math.hypot(cc[0]-xy(p[-1])[0],cc[1]-xy(p[-1])[1])>.001:add(cc,xy(p[-1]),lay[p[-1][1]])
            while i<len(p)-1:
                if p[i][1]!=p[i+1][1]:
                    v=pcbnew.PCB_VIA(b);v.SetPosition(V(*xy(p[i])));v.SetWidth(FM(.6));v.SetDrill(FM(.3));v.SetLayerPair(F,B);v.SetNet(nt);b.Add(v);i+=1;continue
                j=i+1;D=p[j][0]-p[i][0]
                while j<len(p)-1 and p[j+1][1]==p[j][1] and p[j+1][0]-p[j][0]==D:j+=1
                add(xy(p[i]),xy(p[j]),lay[p[i][1]]);i=j
        print('  ',round(time.time()-T0),'s',n,'routed; displaced',sorted(hit),flush=True)
    return not todo
def rip(b,n):
    L=[t for t in b.GetTracks() if str(t.GetNetname())==n and not t.IsLocked()]
    for t in L:b.Remove(t);KEEP.append(t)
KEEP=[];OWN=False;GROUP={}
def danglers(b):
    """remove router leftovers: vias used on one layer only, tracks with a free end"""
    tot=0;by=collections.defaultdict(list);pb=collections.defaultdict(list)
    for p in b.GetPads():
        z=p.GetBoundingBox();pb[str(p.GetNetname())].append((z.GetLeft(),z.GetTop(),z.GetRight(),z.GetBottom(),p.IsOnLayer(F),p.IsOnLayer(B)))
    for t in b.GetTracks():
        v=t.GetClass()=='PCB_VIA';a,c=t.GetStart(),t.GetEnd()
        by[str(t.GetNetname())].append((t,v,(a.x,a.y),(c.x,c.y),None if v else t.GetLayer(),(t.GetWidth(F) if v else t.GetWidth())/2,t.IsLocked()))
    for n,T in by.items():
        if n=='GND':continue
        while True:
            def touch(pt,l,me):
                return any(q[0]<=pt[0]<=q[2] and q[1]<=pt[1]<=q[3] and q[4 if l==F else 5] for q in pb[n]) or any(o is not me and o[4] in(None,l) and seg(*pt,o[2],o[3])<=o[5] for o in T)
            D=[t for t in T if not t[6] and not(touch(t[2],F,t) and touch(t[2],B,t) if t[1] else touch(t[2],t[4],t) and touch(t[3],t[4],t))]
            if not D:break
            for t in D:b.Remove(t[0]);KEEP.append(t[0]);tot+=1
            ids={id(t) for t in D};T=[t for t in T if id(t) not in ids]
    return tot
