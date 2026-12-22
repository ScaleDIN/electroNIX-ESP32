import pcbnew,sys,shutil,math
from layout import *
o=sys.argv[1]
b=pcbnew.LoadBoard(o+'.kicad_pcb')
hand={'GND','VBUS','+5V','PWM','/HV supply/HV_SW','Net-(Q3-G)','/Power & USB/USB_DP','/Power & USB/USB_DN','/Power & USB/CC1','/Power & USB/CC2'}
key=lambda v,n,x1,y1,x2,y2,l:(v,n,0 if v else l,frozenset([(round(x1/2000),round(y1/2000)),(round(x2/2000),round(y2/2000))]))
have=[key(t.GetClass()=='PCB_VIA',str(t.GetNetname()),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetLayer()) for t in b.GetTracks()];L0=len(have);have=set(have);new=0
for v,n,x1,y1,x2,y2,l,w,d in json.load(open(o+'.json')):
    if n in hand or key(v,n,x1,y1,x2,y2,l) in have or (not v and math.hypot(x1-x2,y1-y2)<1000):continue
    if v:t=pcbnew.PCB_VIA(b);t.SetPosition(pcbnew.VECTOR2I(x1,y1));t.SetWidth(w);t.SetDrill(d);t.SetLayerPair(F,B)
    else:t=pcbnew.PCB_TRACK(b);t.SetStart(pcbnew.VECTOR2I(x1,y1));t.SetEnd(pcbnew.VECTOR2I(x2,y2));t.SetWidth(w);t.SetLayer(l)
    t.SetNet(b.FindNet(n));b.Add(t);new+=1
print('hand-laid',L0,'router added',new)
import maze
maze.HVN|={p['pattern'] for p in json.load(open('k/electroNIX-USB.kicad_pro',encoding='utf8'))['net_settings']['netclass_patterns'] if p['netclass']=='HV'}
print('leftovers removed first',maze.danglers(b))
if len(sys.argv)>2:print('finished',maze.route(b,sys.argv[2].split(',')))
pp=lambda r,n:next((p.GetPosition().x/1e6-100,p.GetPosition().y/1e6-100) for p in b.FindFootprintByReference(r).Pads() if p.GetNumber()==n)
isl=[pp(r,'2') for r in('Q12','Q14','Q16','Q18','Q17','Q15')]
print('ground links',maze.route(b,['GND','GND'],link=[(isl[1],isl),(isl[5],isl)]))
print('leftovers removed',maze.danglers(b))
for p in b.FindFootprintByReference('J1').Pads():
    if p.GetNetname()=='GND' and p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD:p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_NONE)
for z in list(b.Zones()):
    if z.GetZoneName()=='ROUTE_ONLY':b.Delete(z)
def pour(net,l,pts,pr,clr,solid=False):
    n=b.FindNet(net) or [m for k,m in b.GetNetsByName().items() if sh(str(k))==net][0]
    z=pcbnew.ZONE(b);z.SetLayer(l);ol=z.Outline();ol.NewOutline()
    for p in pts:ol.Append(V(*p))
    z.SetNet(n);z.SetLocalClearance(FM(clr));z.SetMinThickness(FM(.25));z.SetAssignedPriority(pr);z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL);z.SetThermalReliefGap(FM(.3));z.SetThermalReliefSpokeWidth(FM(.4));z.SetZoneName(net+'_'+b.GetLayerName(l));b.Add(z)
pour('HV_SW',B,[(17.3,1.3),(24.2,1.3),(27.2,4.4),(27.2,10),(28.5,12.8),(30.3,18.6),(30.3,24.5),(24,24.5),(24,6.2),(23.2,4),(17.3,3.1)],3,.4,True)
pour('+5V',B,[(34.1,4.5),(37.4,4.5),(38.4,7.2),(42.4,7.2),(42.8,6.2),(44.5,6.2),(44.5,8),(42.6,10.1),(40.4,10.4),(40.4,14.2),(41.8,16.4),(46.7,16.4),(46.7,18),(44.2,18.6),(36,18.3),(35.9,15),(37.6,12),(36.5,10),(34.1,10)],3,.25,True)
pour('+3V3',B,[(50.9,17.5),(57.7,17.3),(57.7,19.4),(53.2,19.9),(53.2,21.6),(47,20.3),(47,18.7),(50.9,18.7)],3,.25,True)
pour('VBUS',F,[(44.6,3.2),(45.8,3.2),(45.8,8.2),(54.2,8.2),(54.2,9.3),(44.6,9.3)],3,.25,True)
for l in(F,B):pour('GND',l,[(.4,.4),(101.6,.4),(101.6,65.6),(.4,65.6)],0,.25)
fl=pcbnew.ZONE_FILLER(b);fl.Fill(b.Zones())
# stitching vias wherever both pours exist
tk=[(t.GetStart().x/1e6-100,t.GetStart().y/1e6-100,t.GetEnd().x/1e6-100,t.GetEnd().y/1e6-100,(t.GetWidth(F) if t.GetClass()=='PCB_VIA' else t.GetWidth())/2e6) for t in b.GetTracks()]
Z={z.GetLayer():z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if z.GetNetname()=='GND' and not z.GetIsRuleArea()}
ns=0;v=[t[:2] for t in tk if t[:2]==t[2:4]]
def isle(p):  # outline index on bottom layer
    for i in range(Z[B].OutlineCount()):
        if Z[B].Outline(i).PointInside(p):return i
    return -1
cnt={}
for iy in range(1,131):
    for ix in range(1,203):
        x,y=ix*.5,iy*.5;p=V(x,y)
        if not all(Z[l].Collide(p) and all(Z[l].Contains(V(x+.42*math.cos(a*.785),y+.42*math.sin(a*.785))) for a in range(8)) for l in(F,B)):continue
        i=isle(p);need=4 if cnt.get(i,0)>=2 else 1.5
        if any(math.hypot(x-a,y-c)<need for a,c in v):continue
        via(b,'GND',x,y);v.append((x,y));ns+=1;cnt[i]=cnt.get(i,0)+1
print('stitch vias',ns)
fl=pcbnew.ZONE_FILLER(b);fl.Fill(b.Zones())
for t in b.GetTracks():t.SetLocked(False)
b.BuildConnectivity();print('unconnected',b.GetConnectivity().GetUnconnectedCount(True))
for l in(F,B):
    p=[z for z in b.Zones() if z.GetZoneName()=='GND_'+b.GetLayerName(l)][0].GetFilledPolysList(l);a=sorted((round(p.Outline(i).Area()/1e12) for i in range(p.OutlineCount())),reverse=True);print(b.GetLayerName(l),'GND pieces',a)
pcbnew.SaveBoard(o+'_f.kicad_pcb',b);classes(o+'_f.kicad_pro',b)
