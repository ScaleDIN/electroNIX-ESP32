import pcbnew,json,math,sys
from layout import *
import maze
FPL='C:/Program Files/KiCad/10.0/share/kicad/footprints/'
MAP={'R_0805_2012Metric':'R_0805_2012Metric_Pad1.20x1.40mm_HandSolder','C_0805_2012Metric':'C_0805_2012Metric_Pad1.18x1.45mm_HandSolder','R_1206_3216Metric':'R_1206_3216Metric_Pad1.30x1.75mm_HandSolder',
'C_1206_3216Metric':'C_1206_3216Metric_Pad1.33x1.80mm_HandSolder','C_1210_3225Metric':'C_1210_3225Metric_Pad1.33x2.70mm_HandSolder','CP_EIA-7343-31_Kemet-D':'CP_EIA-7343-31_Kemet-D_HandSolder','Fuse_1206_3216Metric':'Fuse_1206_3216Metric_Pad1.42x1.75mm_HandSolder'}
b=pcbnew.LoadBoard('hs/in.kicad_pcb')
maze.HVN|={p['pattern'] for p in json.load(open('k/electroNIX-USB.kicad_pro',encoding='utf8'))['net_settings']['netclass_patterns'] if p['netclass']=='HV'}
KEEP=[];mm=lambda v:v/1e6-100
def swap():
    n=0
    for o in list(b.GetFootprints()):
        name=o.GetFPIDAsString().split(':')[-1];lib={'R_':'Resistor_SMD','C_':'Capacitor_SMD','CP':'Capacitor_Tantalum_SMD','Fu':'Fuse'}.get(name[:2])
        if name not in MAP or o.GetReference() in('C6','C7','C8','C9','C20','R3','R11'):continue
        f=pcbnew.FootprintLoad(FPL+lib+'.pretty',MAP[name]);f.SetFPID(pcbnew.LIB_ID(lib,MAP[name]))
        old={p.GetNumber():(p.GetPosition(),p.GetNetCode()) for p in o.Pads()}
        b.Add(f);f.SetPosition(o.GetPosition())
        if o.IsFlipped():f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(o.GetOrientationDegrees())
        d=lambda:sum(math.hypot(p.GetPosition().x-old[p.GetNumber()][0].x,p.GetPosition().y-old[p.GetNumber()][0].y) for p in f.Pads())
        if d()>2e6:f.SetOrientationDegrees(o.GetOrientationDegrees()+180)
        assert d()<1.2e6,(o.GetReference(),d())
        f.SetReference(o.GetReference());f.SetValue(o.GetValue());f.SetPath(o.GetPath());f.SetSheetname(o.GetSheetname());f.SetSheetfile(o.GetSheetfile());f.SetAttributes(o.GetAttributes())
        for p in f.Pads():p.SetNetCode(old[p.GetNumber()][1])
        b.Remove(o);KEEP.append(o);n+=1
    print('hand-solder footprints',n)
b.FindFootprintByReference('C14').SetPosition(V(11.2,8.0));swap();FP={f.GetReference():f for f in b.GetFootprints()}
name=lambda t:sh(str(t.GetNetname()))
# --- 1. ESP32 ground pad: two holes big enough for an iron tip, replacing the 0.2 mm ones
u=FP['U4'];gnd=b.FindNet('GND');ep=[p for p in u.Pads() if p.GetNumber()=='39']
big=max(ep,key=lambda p:p.GetSize().x*p.GetSize().y).GetPosition();print('EP centre',mm(big.x),mm(big.y),'0.2 mm holes removed',sum(p.GetDrillSize().x>0 for p in ep))
for p in ep:
    if p.GetDrillSize().x:u.Remove(p);KEEP.append(p)
for dx in(-1.05,1.05):
    p=pcbnew.PAD(u);p.SetNumber('39');p.SetAttribute(pcbnew.PAD_ATTRIB_PTH);p.SetShape(pcbnew.PAD_SHAPE_CIRCLE);p.SetSize(pcbnew.VECTOR2I(FM(2.0),FM(2.0)));p.SetDrillSize(pcbnew.VECTOR2I(FM(1.5),FM(1.5)))
    p.SetLayerSet(pcbnew.PAD.PTHMask());p.SetPosition(pcbnew.VECTOR2I(int(big.x+FM(dx)),big.y));p.SetNet(gnd);u.Add(p)
# --- 2. power copper: zones with wide spokes carry the current, no fat tracks over the pads
for t in list(b.GetTracks()):
    if t.GetClass()!='PCB_VIA' and t.GetLayer()==B and (name(t)=='HV_SW' or name(t)=='+5V'):b.Remove(t);KEEP.append(t)
for z in b.Zones():
    if z.GetIsRuleArea():continue
    n=name(z)
    if n in('+5V','HV_SW','+3V3'):
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL);z.SetThermalReliefGap(FM(.3));z.SetThermalReliefSpokeWidth(FM(1.0 if n!='+3V3' else .8))
    if n=='HV_SW':
        o=z.Outline();o.RemoveAllContours();o.NewOutline()
        for q in [(16.6,.8),(24.2,.8),(27.3,4.2),(27.3,10),(28.5,12.8),(30.3,18.6),(30.3,24.6),(23.8,24.6),(23.8,6.2),(23.4,4.2),(16.6,3.6)]:o.Append(V(*q))
    if n=='+5V':
        o=z.Outline();o.RemoveAllContours();o.NewOutline()
        for q in [(33.6,4.0),(37.4,4.0),(38.1,6.9),(42.2,6.9),(42.4,5.8),(45,5.8),(45,8.0),(42.6,10.2),(40.7,10.6),(40.7,14.7),(41.6,15.2),(47.1,15.2),(47.1,18.4),(44.6,19.2),(44.4,20.0),(38.6,20.0),(38.4,19.0),(35.6,19.0),(35.6,14.2),(37,12.5),(36.6,10.4),(33.6,10.4)]:o.Append(V(*q))
for r in('L1','Q3','U2'):
    for p in FP[r].Pads():
        if name(p) in('+5V','HV_SW','+3V3'):p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
# --- 3. ground vias that touch a pad: pull them clear
hand={'GND','VBUS','+5V','PWM','HV_SW','Net-(Q3-G)','USB_DP','USB_DN','CC1','CC2','+170V'}
rect=lambda p:(mm(p.GetBoundingBox().GetLeft()),mm(p.GetBoundingBox().GetTop()),mm(p.GetBoundingBox().GetRight()),mm(p.GetBoundingBox().GetBottom()))
gap=lambda x,y,q:math.hypot(max(q[0]-x,0,x-q[2]),max(q[1]-y,0,y-q[3]))
smd=[(p,rect(p),str(p.GetNetname()),FP_.GetReference()) for FP_ in b.GetFootprints() for p in FP_.Pads() if p.IsOnLayer(B) and not p.GetDrillSize().x and FP_.GetReference()!='U4']
def rmvia(v):
    x,y=v.GetPosition().x,v.GetPosition().y
    for t in list(b.GetTracks()):
        if t.GetClass()!='PCB_VIA' and t.GetNetCode()==v.GetNetCode() and ((t.GetStart().x,t.GetStart().y)==(x,y) or (t.GetEnd().x,t.GetEnd().y)==(x,y)):b.Remove(t);KEEP.append(t)
    b.Remove(v);KEEP.append(v)
moved=[];rip=set()
for v in [t for t in b.GetTracks() if t.GetClass()=='PCB_VIA']:
    x,y=mm(v.GetPosition().x),mm(v.GetPosition().y);r=v.GetWidth(B)/2e6
    for p,q,n,ref in smd:
        if n==str(v.GetNetname()) and gap(x,y,q)<r+(.1 if n=='GND' else 0):
            if n=='GND':rmvia(v);moved.append(ref)
            elif sh(n) not in hand:b.Remove(v);KEEP.append(v);rip.add(n)
            else:print('hand net via near pad',n,ref,x,y)
            break
print('ground vias pulled from',moved)
for t in list(b.GetTracks()):                       # PWM via off R8
    if name(t)=='PWM' and mm(t.GetStart().x)<31.8 and mm(t.GetEnd().x)<31.8 and mm(t.GetStart().y)<23.9 and mm(t.GetEnd().y)<23.9:b.Remove(t);KEEP.append(t)
r8=[p.GetPosition() for p in FP['R8'].Pads() if name(p)=='PWM'][0];r8=(mm(r8.x),mm(r8.y))
tr(b,'PWM',B,.25,r8,(30.35,16.95));via(b,'PWM',30.35,16.95);tr(b,'PWM',F,.25,(30.35,16.95),(30.9,17.5),(30.9,23.8))
via(b,'GND',51,14.6,.5,.25);tr(b,'GND',B,.3,(51,13.54),(51,14.6))
for vs,pt in [([(9.25,1.2),(9.25,2.1),(9.25,3.0)],(11.2,1.45)),([(41.85,1.6),(41.85,2.7)],(39.9,2.2))]:
    for q in vs:via(b,'GND',*q);tr(b,'GND',B,.6,q,pt)
# --- 5. test pads
def tp(ref,net,x,y,txt,tx,ty,d='1.5'):
    f=pcbnew.FootprintLoad(FPL+'TestPoint.pretty','TestPoint_Pad_D'+d+'mm');b.Add(f);f.SetPosition(V(x,y));f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetReference(ref);f.SetValue(txt);f.Reference().SetVisible(False);f.SetAttributes(pcbnew.FP_BOARD_ONLY|pcbnew.FP_EXCLUDE_FROM_POS_FILES|pcbnew.FP_EXCLUDE_FROM_BOM)
    for p in f.Pads():p.SetNet(b.FindNet(net))
    t=pcbnew.PCB_TEXT(b);t.SetText(txt);t.SetLayer(pcbnew.B_SilkS);t.SetMirrored(True);t.SetTextSize(pcbnew.VECTOR2I(FM(.8),FM(.8)));t.SetTextThickness(FM(.15));t.SetPosition(V(tx,ty));b.Add(t)
tp('TP1','GND',2.6,28.5,'GND',2.6,26.9);tp('TP2','+5V',42.4,16.0,'5V',44.6,15.4,'1.0');tp('TP3','+3V3',59.6,17.4,'3V3',62.0,17.4);tp('TP4','+170V',2.6,36.5,'170V',2.6,34.9)
tr(b,'+170V',B,.6,(2.6,36.5),(5.4,36.5));tr(b,'+3V3',B,.5,(59.6,17.4),(56.8,18.46))
# --- conflicts of the new copper with existing tracks
P=[(str(p.GetNetname()),rect(p),[l for l in(F,B) if p.IsOnLayer(l)],f.GetReference(),p.GetDrillSize().x) for f in b.GetFootprints() for p in f.Pads() if 'HandSolder' in f.GetFPIDAsString() or f.GetReference()[:2]=='TP' or (f.GetReference()=='U4' and p.GetDrillSize().x)]
HL=[t for t in b.GetTracks() if t.IsLocked()]                                    # everything just added
def near(t,n,q,l,c):
    a,e=t.GetStart(),t.GetEnd();a=(mm(a.x),mm(a.y));e=(mm(e.x),mm(e.y));w=(t.GetWidth(B) if t.GetClass()=='PCB_VIA' else t.GetWidth())/2e6
    k=max(2,int(math.hypot(a[0]-e[0],a[1]-e[1])/.05)+1);return any(gap(a[0]+(e[0]-a[0])*i/(k-1),a[1]+(e[1]-a[1])*i/(k-1),q)<w+c for i in range(k))
clr=lambda a,c:max(CL[maze.cof(a)][0],CL[maze.cof(c)][0])
bad=[]
for t in list(b.GetTracks()):
    n=str(t.GetNetname());hit=None
    for pn,q,ls,ref,dr in P:
        if pn!=n and any(t.IsOnLayer(l) for l in ls) and near(t,n,q,ls,clr(n,pn)-.002) and not(ref in('J1','U1','U3') and pn in('GND',)):hit=ref;break
    if not hit and not t.IsLocked():
        for h in HL:
            hn=str(h.GetNetname())
            if hn!=n and (h.GetClass()=='PCB_VIA' or t.GetClass()=='PCB_VIA' or h.GetLayer()==t.GetLayer()):
                a,e=h.GetStart(),h.GetEnd();k=9;w=(h.GetWidth(B) if h.GetClass()=='PCB_VIA' else h.GetWidth())/2e6
                if any(near(t,n,(mm(a.x+(e.x-a.x)*i/8),mm(a.y+(e.y-a.y)*i/8))*2,None,w+clr(n,hn)-.002) for i in range(9)):hit='new '+hn;break
    if hit:bad.append((t,n,hit))
for t,n,h in bad:
    if n=='+170V' and (t.GetClass()=='PCB_VIA' or t.GetWidth()<FM(.4)):rip.add(n);b.Remove(t);KEEP.append(t)
    elif sh(n) in hand and n!='GND':print('CHECK hand net',n,'vs',h,round(mm(t.GetStart().x),1),round(mm(t.GetStart().y),1))
    elif n=='GND':
        try:
            if t.GetClass()=='PCB_VIA':rmvia(t)
            else:b.Remove(t);KEEP.append(t)
        except Exception as ex:pass
    else:rip.add(n);b.Remove(t);KEEP.append(t)
print('to reroute',sorted(rip),'| ground stubs dropped',sum(n=='GND' for _,n,_ in bad))
for t in b.GetTracks():t.SetLocked(sh(str(t.GetNetname())) in hand and not(str(t.GetNetname())=='+170V' and (t.GetClass()=='PCB_VIA' or t.GetWidth()<FM(.4))))
gndstubs(b)
json.dump(sorted(rip),open('hs/rip.json','w'))
pcbnew.SaveBoard('hs/s1.kicad_pcb',b);classes('hs/s1.kicad_pro',b)
