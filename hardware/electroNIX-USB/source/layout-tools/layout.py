"""Second-pass layout: placement, net classes, locked critical copper."""
import pcbnew,json,math,sys,os
FM=pcbnew.FromMM;V=lambda x,y:pcbnew.VECTOR2I(FM(100+x),FM(100+y))
F,B=pcbnew.F_Cu,pcbnew.B_Cu
sh=lambda n:n.split('/')[-1]
CL={# name: clearance, track, via, drill
 'Default':(.2,.2,.6,.3),'GND':(.2,.5,.6,.3),'Power_5V':(.2,.8,.8,.4),'Power_3V3':(.2,.5,.6,.3),
 'HV':(.4,.3,.6,.3),'HV_Switch':(.4,1.0,.8,.4),'USB':(.2,.25,.6,.3),'Clock':(.3,.25,.6,.3),'Analog':(.3,.2,.6,.3)}
def cls(n):
    s=sh(n)
    if s=='GND':return 'GND'
    if s in('+5V','VBUS'):return 'Power_5V'
    if s=='+3V3':return 'Power_3V3'
    if s=='HV_SW':return 'HV_Switch'
    if s in('USB_DP','USB_DN'):return 'USB'
    if s=='PWM':return 'Clock'
    if s in('KOMP_170V','JASNOSC'):return 'Analog'
    if s in('+170V','KBIAS') or s.startswith(('CW_','A_','NEK_')):return 'HV'
    return None
def classes(pro,b):
    d=json.load(open(pro,encoding='utf8'));ns=d['net_settings'];old=ns['netclass_patterns']
    hv={p['pattern'] for p in old if p['netclass']=='HV' and p['pattern'].startswith('Net-')}
    base=dict(ns['classes'][0]);out=[]
    for i,(n,(c,t,v,h)) in enumerate(CL.items()):
        k=dict(base);k.update(name=n,clearance=c,track_width=t,via_diameter=v,via_drill=h,priority=2147483647 if n=='Default' else i-1)
        if n=='USB':k.update(diff_pair_width=.25,diff_pair_gap=.2,diff_pair_via_gap=.2)
        out.append(k)
    ns['classes']=out
    ns['netclass_patterns']=[{'netclass':'HV','pattern':p} for p in sorted(hv)]+[{'netclass':cls(n),'pattern':n} for n in sorted(str(x) for x in b.GetNetsByName()) if n and cls(n)]
    json.dump(d,open(pro,'w',encoding='utf8'),indent=2)
P={}
for i,r in enumerate('D9 D8 D7 D6 D5 D4 D3'.split()):P[r]=(16.5,2.2+3.7*i,0 if i%2==0 else 180)
for r,y in dict(C15=3.0,C14=7.8,C13=14.0,C12=21.3).items():P[r]=(11.2,y,90)
for r,y in dict(C18=4.6,C17=11.4,C16=18.7).items():P[r]=(21.8,y,90)
P.update(L1=(30.6,7.2,180),Q3=(28.4,21.6,180),R8=(32.6,16.95,0),R9=(32.6,14.85,180),C10=(37.3,20.2,-90),C11=(40.8,20.2,-90),
 C1=(39.9,5.3,90),F1=(43.6,5.5,-90),D1=(41.1,12.7,0),C2=(43.1,19.5,-90),U2=(48.8,19.5,0),C3=(54.5,19.5,-90),C4=(56.8,19.5,-90),
 U1=(51,12.4,90),R1=(47.2,12.4,-90),R2=(54.7,12.4,-90),C9=(94.4,23.8,-90),R10=(8.2,24.3,-90))
def place(b):
    fp={f.GetReference():f for f in b.GetFootprints()}
    def mv(r,x,y,a=None):
        f=fp[r];f.SetPosition(V(x,y))
        if a is not None:f.SetOrientationDegrees(a)
    for r,v in P.items():mv(r,*v)
    # cathode drivers: choose the slot order that shortens the cathode + drive nets
    pads={}
    for p in b.GetPads():pads.setdefault(sh(p.GetNetname()),[]).append((p.GetParentFootprint().GetReference(),p.GetPosition().x/1e6-100,p.GetPosition().y/1e6-100))
    grp=[]
    for n in range(10):
        q=[r for r,_,_ in pads[f'K_{n}'] if r[0]=='Q'][0];d=[r for r,_,_ in pads[f'K_{n}'] if r[0]=='D'][0];r=[r for r,_,_ in pads[f'C_{n}'] if r[0]=='R'][0]
        e=[x for rr,x,_ in pads[f'C_{n}'] if rr=='U4'][0];grp.append((q,d,r,[x for rr,x,_ in pads[f'K_{n}'] if rr[0]=='N'],e))
    slot=[16.5+k*(94-16.5)/9 for k in range(10)]
    import os;wt=float(os.environ.get('WT','.5'));cost=lambda n,s:min(abs(x-slot[s]) for x in grp[n][3])+wt*abs(grp[n][4]-slot[s])
    o=list(range(10));go=True
    while go:
        go=False
        for i in range(10):
            for j in range(i):
                if cost(o[i],j)+cost(o[j],i)<cost(o[i],i)+cost(o[j],j)-1e-6:o[i],o[j]=o[j],o[i];go=True
    for s,n in enumerate(o):
        q,d,r=grp[n][:3];x=slot[s];mv(q,x,46);mv(r,x-3.1,46);mv(d,x,50.6)
    print('cathode slot order (left to right): ',o)
def tr(b,net,l,w,*pts):
    n=b.FindNet(net) or [x for k,x in b.GetNetsByName().items() if sh(str(k))==net][0]
    pts=list(pts)
    for i,k in((0,0),(-1,len(pts))):           # router only sees ends that sit on the pad centre
        for p in b.GetPads():
            if p.GetNetCode()==n.GetNetCode() and p.IsOnLayer(l) and p.HitTest(V(*pts[i])):
                q=p.GetPosition();q=(q.x/1e6-100,q.y/1e6-100)
                if q!=pts[i]:pts.insert(0 if i==0 else len(pts),q)
                break
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetWidth(FM(w));t.SetLayer(l);t.SetNet(n);t.SetLocked(True);b.Add(t)
def via(b,net,x,y,d=.6,h=.3):
    n=b.FindNet(net) or [m for k,m in b.GetNetsByName().items() if sh(str(k))==net][0]
    v=pcbnew.PCB_VIA(b);v.SetPosition(V(x,y));v.SetWidth(FM(d));v.SetDrill(FM(h));v.SetLayerPair(F,B);v.SetNet(n);v.SetLocked(True);b.Add(v)
def copper(b):
    T=lambda *a:tr(b,*a);W=lambda *a:via(b,*a)
    # switching node: L1 -> Q3 tab, L1 -> C18 / D9
    T('HV_SW',B,3.0,(25.7,8.5),(25.7,20));T('HV_SW',B,1.8,(18.5,2.2),(21.8,2.6),(25.3,5.5))
    # +5 V: fuse -> bulk -> inductor -> TVS -> converter input caps -> LDO
    T('+5V',B,1.4,(43.6,6.9),(42.2,8.3),(39.9,8.4));T('+5V',B,2.0,(39.9,8.4),(35.6,8.4));T('+5V',B,2.0,(38.6,8.6),(38.6,12.7),(37.3,17.1))
    T('+5V',B,1.0,(37.3,17.1),(40.2,17.1),(40.8,19.2));T('+5V',B,1.2,(40.2,17.1),(43.1,17.4),(45.6,17.2))
    # USB VBUS, crossing the data pair on top
    T('VBUS',B,.4,(48.6,7.35),(48.35,8.75));T('VBUS',B,.4,(53.4,7.35),(53.65,8.75));T('VBUS',B,.4,(51,11.26),(51,12.25))
    W('VBUS',48.35,8.75);W('VBUS',53.65,8.75);W('VBUS',51,12.25);W('GND',51,14.45);T('GND',B,.3,(51,13.54),(51,14.45))
    T('VBUS',F,1.0,(53.65,8.75),(45.2,8.75));T('VBUS',F,1.1,(45.2,8.75),(45.2,4.1));T('VBUS',F,.4,(51,12.4),(51,8.75))
    W('VBUS',45.2,3.9,.8,.4);W('VBUS',45.2,5.0,.8,.4);T('VBUS',B,1.0,(43.6,4.1),(45.2,4.1),(45.2,5.0))
    # CC
    T('CC1',B,.2,(49.75,7.35),(49.75,9.2),(47.46,11.49));T('CC2',B,.2,(52.75,7.35),(52.75,9.54),(54.7,11.49))
    # USB pair, straight through the ESD part and in under the CH340C; no vias
    T('USB_DN',B,.2,(50.25,7.35),(50.25,6.35),(51.25,6.35),(51.25,7.35));T('USB_DP',B,.2,(50.75,7.35),(50.75,8.45),(51.75,8.45),(51.75,7.35))
    T('USB_DN',B,.25,(50.25,7.35),(50.25,10.6),(50.05,10.8),(50.05,13.54));T('USB_DP',B,.25,(51.75,8.45),(51.75,10.6),(51.95,10.8),(51.95,13.54))
    T('USB_DP',B,.25,(51.95,13.54),(51.95,14.2),(52.5,14.75),(56.2,14.75),(57.0,13.95),(57.0,10.0),(57.8,9.2),(64.0,9.2),(64.64,8.56),(64.64,6.5))
    T('USB_DN',B,.25,(50.05,13.54),(50.05,14.55),(50.7,15.2),(56.39,15.2),(57.45,14.14),(57.45,10.19),(57.99,9.65),(65.0,9.65),(65.91,8.74),(65.91,6.5))
    # gate drive
    T('Net-(Q3-G)',B,.5,(33.5,14.85),(33.5,19.3))
    T('PWM',B,.25,(31.7,16.95),(30.9,16.95));W('PWM',30.9,16.95);T('PWM',F,.25,(30.9,16.95),(30.9,23.8),(31.4,24.3),(75.5,24.3),(77.8,26.6),(77.8,27.4));W('PWM',77.8,27.4);T('PWM',B,.25,(77.8,27.4),(77.8,25.6))
    # multiplier: straight hops between neighbouring rows
    y=[2.2+3.7*i for i in range(7)]
    for n,x,cx,ys,cs in [('CW_T1',14.5,11.2,(0,1),(4.5,6.3)),('CW_T2',14.5,11.2,(2,3),(9.3,12.5)),('CW_T3',14.5,11.2,(4,5),(15.5,19.8)),
                      ('CW_B1',18.5,21.8,(1,2),(6.1,9.9)),('CW_B2',18.5,21.8,(3,4),(12.9,17.2)),('CW_B3',18.5,21.8,(5,6),(20.2,))]:
        T(n,B,1.2,(x,y[ys[0]]),(x,y[ys[1]]))
        if len(cs)>1:T(n,B,1.2,(cx,cs[0]),(cx,cs[1]))
        m=(y[ys[0]]+y[ys[1]])/2 if len(cs)>1 else cs[0]
        T(n,B,1.0,(x,m),(cx,m))
    # +170 V to the output capacitor
    T('+170V',B,1.0,(14.5,24.4),(12.6,23.2),(11.2,22.8),(8.2,22.84));T('+170V',B,.6,(8.2,22.84),(5.4,25.6),(5.4,43.4),(5.75,43.8));T('+170V',B,.6,(5.75,43.8),(5.75,54.6),(10.05,58.9),(19.2,58.9),(20.7,60.4),(20.7,61.2))
    # USB shell / connector ground, power-loop ground vias
    for a in [((47.8,7.35),(46.68,7.35)),((54.2,7.35),(55.32,7.35))]:T('GND',B,.5,*a)
    T('GND',B,1.2,(33.44,23.88),(37.3,23.3));T('GND',B,.6,(37.3,23.3),(40.8,21.15))
    for p in [(33.0,25.3),(34.1,25.3),(35.2,25.3),(35.2,22.2),(36.6,25.2),(37.7,25.2)]:
        W('GND',*p);T('GND',B,.6,p,(33.44,23.88) if p[0]<35.3 else (37.3,23.3))
    for p in [(9.9,1.5),(9.9,2.4),(12.5,1.0)]:W('GND',*p);T('GND',B,.6,p,(11.2,1.5))
    for p in [(39.4,.9),(40.4,.9),(38.1,2.2)]:W('GND',*p);T('GND',B,.6,p,(39.9,2.2))
    for p in [(43.0,14.4),(44.0,14.4),(45.0,12.7)]:W('GND',*p);T('GND',B,.6,p,(43.25,12.7))
    for p in [(45.2,23.1),(46.2,23.1)]:W('GND',*p);T('GND',B,.6,p,(45.65,21.8))
def seg(px,py,a,c):
    dx,dy=c[0]-a[0],c[1]-a[1];L=dx*dx+dy*dy;t=max(0,min(1,((px-a[0])*dx+(py-a[1])*dy)/L)) if L else 0
    return math.hypot(px-a[0]-t*dx,py-a[1]-t*dy)
def gndstubs(b):
    """one short stub + via to the ground plane for every other SMD ground pad"""
    ob=[]
    for p in b.GetPads():
        z=p.GetBoundingBox();ob.append((z.GetLeft()/1e6-100,z.GetTop()/1e6-100,z.GetRight()/1e6-100,z.GetBottom()/1e6-100,p.GetNetname(),p))
    tk=[(t.GetStart().x/1e6-100,t.GetStart().y/1e6-100,t.GetEnd().x/1e6-100,t.GetEnd().y/1e6-100,t.GetWidth(F)/2e6 if t.GetClass()=='PCB_VIA' else t.GetWidth()/2e6,t.GetNetname()) for t in b.GetTracks()]
    hv=lambda n:.4 if (cls(n) or '').startswith('HV') or n.startswith('Net-(Q') else .2
    done=[t for t in tk if t[5]=='GND'];miss=[]
    def ok(x,y,r):
        if not(.8<x<101.2 and .8<y<65.2) or (73.3<x<93.7 and y<7.4):return False
        for l,t,rr,bt,n,p in ob:
            d=math.hypot(max(l-x,0,x-rr),max(t-y,0,y-bt))
            if d<r+(hv(n)+.05 if n!='GND' else .1):return False
        for x1,y1,x2,y2,w,n in tk:
            if n!='GND' and seg(x,y,(x1,y1),(x2,y2))<r+w+hv(n)+.05:return False
            if n=='GND' and (x1,y1)==(x2,y2) and math.hypot(x-x1,y-y1)<.7:return False
        return True
    for l,t,rr,bt,n,p in ob:
        if n!='GND' or p.GetAttribute()!=pcbnew.PAD_ATTRIB_SMD:continue
        cx,cy=(l+rr)/2,(t+bt)/2
        if any(l-.1<e[0]<rr+.1 and t-.1<e[1]<bt+.1 or l-.1<e[2]<rr+.1 and t-.1<e[3]<bt+.1 for e in done):continue
        c=[]
        for k in range(32):
            a=k*math.pi/16
            for s in range(3,26):
                x,y=cx+math.cos(a)*s*.1*1.2,cy+math.sin(a)*s*.1*1.2
                if ok(x,y,.3) and all(ok(cx+(x-cx)*f,cy+(y-cy)*f,.15) or l<=cx+(x-cx)*f<=rr and t<=cy+(y-cy)*f<=bt for f in(.5,.7,.85)):c.append((s,x,y));break
        if not c:miss.append(p.GetParentFootprint().GetReference()+'.'+p.GetNumber());continue
        s,x,y=min(c);via(b,'GND',x,y);tr(b,'GND',B,.4,(cx,cy),(x,y));tk+= [(x,y,x,y,.3,'GND'),(cx,cy,x,y,.2,'GND')]
    print('ground pads without own via:',miss)
def keepout(b,name,l,pts):
    z=pcbnew.ZONE(b);z.SetIsRuleArea(True);z.SetLayer(l);z.SetZoneName(name);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(False);z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(False)
    o=z.Outline();o.NewOutline()
    for p in pts:o.Append(V(*p))
    b.Add(z)
def overlaps(b):
    fs=[(f.GetReference(),f.GetCourtyard(B).BBox()) for f in b.GetFootprints() if f.IsFlipped()]
    return [(a,c) for i,(a,x) in enumerate(fs) for c,y in fs[:i] if x.Intersects(y) and min(x.GetRight(),y.GetRight())-max(x.GetLeft(),y.GetLeft())>20000 and min(x.GetBottom(),y.GetBottom())-max(x.GetTop(),y.GetTop())>20000]
if __name__=='__main__':
    b=pcbnew.LoadBoard('k/electroNIX-USB.kicad_pcb')
    place(b);print('overlaps',overlaps(b));copper(b);gndstubs(b)
    # signals stay off the top layer here (rows of rectangles around the locked copper)
    ymax=float(os.environ.get('KY','24.6'));out=sys.argv[1]
    it=[]
    for t in b.GetTracks():
        if t.IsOnLayer(F):
            a,c=t.GetStart(),t.GetEnd();w=(t.GetWidth(F) if t.GetClass()=='PCB_VIA' else t.GetWidth())/2e6
            it.append(((a.x/1e6-100,a.y/1e6-100),(c.x/1e6-100,c.y/1e6-100),w))
    y=.5
    while y<ymax-.4:
        x=.5;st=None
        while x<=57.2:
            free=x+.5<=57.2 and all(seg(x+.25,y+.4,a,c)>w+.5+.45 for a,c,w in it)
            if free and st is None:st=x
            if not free and st is not None:
                if x-st>.9:keepout(b,'ROUTE_ONLY',F,[(st,y),(x,y),(x,y+.8),(st,y+.8)])
                st=None
            x+=.5
        y+=.8
    pcbnew.SaveBoard(out+'.kicad_pcb',b);classes(out+'.kicad_pro',b)
