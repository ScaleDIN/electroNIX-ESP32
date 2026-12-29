import sys;sys.path.insert(0,'REPO/hardware/electroNIX-USB/source');sys.dont_write_bytecode=True
import pcbnew,math,numpy as np
from layout import *
import pcb
b=pcbnew.LoadBoard(sys.argv[1]+'.kicad_pcb')
Z={z.GetLayer():z for z in b.Zones() if z.GetNetname()=='GND' and not z.GetIsRuleArea()}
for z in Z.values():z.SetLocalClearance(FM(.3))
def fill():pcbnew.ZONE_FILLER(b).Fill(b.Zones())
fill()
for rnd in range(6):
    nodes=[(l,i) for l in(F,B) for i in range(Z[l].GetFilledPolysList(l).OutlineCount())];PS={l:Z[l].GetFilledPolysList(l) for l in(F,B)}
    par={n:n for n in nodes}
    def fd(n):
        while par[n]!=n:n=par[n]
        return n
    def at(l,p,r=0):
        for i in range(PS[l].OutlineCount()):
            if PS[l].Contains(p,i):return (l,i)
    J=[t.GetPosition() for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetname()=='GND']+[p.GetPosition() for p in b.GetPads() if p.GetNetname()=='GND' and p.GetDrillSize().x]
    holes=[(t.GetPosition().x,t.GetPosition().y,t.GetDrill()/2) for t in b.GetTracks() if t.GetClass()=='PCB_VIA']+[(p.GetPosition().x,p.GetPosition().y,p.GetDrillSize().x/2) for p in b.GetPads() if p.GetDrillSize().x]
    for p in J:
        # a via or pin joins any pour it reaches on either layer (thermal spokes start 0.3-0.8 mm away)
        got={at(l,pcbnew.VECTOR2I(int(p.x+FM(r)*math.cos(a*.785)),int(p.y+FM(r)*math.sin(a*.785)))) for l in(F,B) for r in(0,.35) for a in range(8)}-{None};got=list(got)
        for g in got[1:]:par[fd(g)]=fd(got[0])
    grp={}
    for n in nodes:grp.setdefault(fd(n),[]).append(n)
    area=lambda n:PS[n[0]].Outline(n[1]).Area()/1e12
    G=sorted(grp.values(),key=lambda g:-sum(map(area,g)));print('round',rnd,'separate ground groups',[(round(sum(map(area,g)),1),len(g)) for g in G])
    if len(G)==1:break
    main=fd(G[0][0]);add=0
    for g in G[1:]:
        done=False
        for l,i in sorted(g,key=lambda n:-area(n)):
            bb=PS[l].Outline(i).BBox();o=B if l==F else F
            for y in range(bb.GetTop(),bb.GetBottom(),FM(.15)):
                for x in range(bb.GetLeft(),bb.GetRight(),FM(.15)):
                    p=pcbnew.VECTOR2I(x,y)
                    if not PS[l].Contains(p,i):continue
                    q=at(o,p)
                    if not q or fd(q)==fd((l,i)):continue
                    if not all(PS[l].Contains(k,i) and PS[o].Contains(k,q[1]) for k in(pcbnew.VECTOR2I(int(x+FM(.31)*math.cos(a*.785)),int(y+FM(.31)*math.sin(a*.785))) for a in range(8))):continue
                    if any(math.hypot(x-hx,y-hy)<r+FM(.15+.27) for hx,hy,r in holes):continue
                    via(b,'GND',x/1e6-100,y/1e6-100);holes.append((x,y,FM(.15)));add+=1;done=True;break
                if done:break
            if done:break
        if not done:print('  no via spot for island',[(b.GetLayerName(n[0]),round(area(n),1),[round(v/1e6-100,1) for v in(PS[n[0]].Outline(n[1]).BBox().GetLeft(),PS[n[0]].Outline(n[1]).BBox().GetTop(),PS[n[0]].Outline(n[1]).BBox().GetRight(),PS[n[0]].Outline(n[1]).BBox().GetBottom())]) for n in g])
    if not add:break
    fill()
for t in b.GetTracks():t.SetLocked(False)
first,best=set(),None
for _ in range(3):
    hard=pcb.place_refs(b,first=first)
    if best is None or len(hard)<len(best[0]):best=(hard,set(first))
    if not hard:break
    first|={h.rstrip('!') for h in hard}
if hard and best[0]!=hard:hard=pcb.place_refs(b,first=best[1])
print('labels squeezed:',hard)
pcbnew.SaveBoard(sys.argv[2]+'.kicad_pcb',b);classes(sys.argv[2]+'.kicad_pro',b)
