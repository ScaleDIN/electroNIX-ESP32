import pcbnew,json,math
from layout import *
b=pcbnew.LoadBoard('hs/electroNIX-USB.kicad_pcb')
ids={v['items'][0]['uuid'] for v in json.load(open('hs/f.json',encoding='utf8'))['violations'] if v['type']=='track_dangling'}
pt=lambda v:(v.x/1e6-100,v.y/1e6-100)
T=list(b.GetTracks());O=[(t,pt(t.GetStart()),pt(t.GetEnd())) for t in T]
for t,a,c in O:
    if t.m_Uuid.AsString() not in ids:continue
    S=[(x,y) for o,x,y in O if o.m_Uuid.AsString()!=t.m_Uuid.AsString() and o.GetNetCode()==t.GetNetCode() and o.IsOnLayer(t.GetLayer())]
    L=math.hypot(a[0]-c[0],a[1]-c[1]);ok=lambda p:min((seg(*p,*s) for s in S),default=9)
    for e,o,setter in((a,c,t.SetStart),(c,a,t.SetEnd)):
        if ok(e)<.005:continue
        best=min(((ok((e[0]+(o[0]-e[0])*k/400,e[1]+(o[1]-e[1])*k/400)),k) for k in range(401) if k/400*L<=.4))
        k=best[1];p=(round(e[0]+(o[0]-e[0])*k/400,3),round(e[1]+(o[1]-e[1])*k/400,3));near=min(S,key=lambda s:seg(*p,*s));q=min(near,key=lambda z:math.hypot(z[0]-p[0],z[1]-p[1]))
        if math.hypot(q[0]-p[0],q[1]-p[1])<.12:p=q
        print(t.GetNetname(),'end',[round(v,2) for v in e],'->',[round(v,2) for v in p],'off centreline by',round(ok(p),3));setter(V(*p))
x=b.FindFootprintByReference('D1').Reference();x.SetTextSize(pcbnew.VECTOR2I(FM(.8),FM(.8)));x.SetTextThickness(FM(.15));x.SetTextAngleDegrees(90);x.SetPosition(V(45.5,12.7))
pcbnew.ZONE_FILLER(b).Fill(b.Zones());pcbnew.SaveBoard('fin/electroNIX-USB.kicad_pcb',b);classes('fin/electroNIX-USB.kicad_pro',b)
