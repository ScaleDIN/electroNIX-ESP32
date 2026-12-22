import pcbnew,json,math,time
from layout import *
import maze,hand_nets,patch
b=pcbnew.LoadBoard('hs/s2.kicad_pcb');maze.HVN|=hand_nets.H
Z={z.GetLayer():z for z in b.Zones() if z.GetNetname()=='GND' and not z.GetIsRuleArea()}
for z in Z.values():z.SetLocalClearance(FM(.3))
for r in('TP2','TP3'):
    for p in b.FindFootprintByReference(r).Pads():p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
def groups():
    pcbnew.ZONE_FILLER(b).Fill(b.Zones());b.BuildConnectivity();PS={l:Z[l].GetFilledPolysList(l) for l in(F,B)}
    par={}
    def fd(n):
        par.setdefault(n,n)
        while par[n]!=n:n=par[n]
        return n
    I=[i for i in patch.items(b) if i['n']=='GND'];key=lambda i:tuple(round(v,2) for v in i.get('ctr',i['a']))
    for i in I:
        c=i.get('ctr',i['a']);ks=[('p',key(i))]
        if i['k']=='trk':ks=[('t',id(i))]
        for l in i['L']:
            pts=[c] if i['k']=='trk' else []
            if i['k']!='trk':
                q=i['w'] or 0
                pts=[c]+[(c[0]+(q+.12)*math.cos(a*.3927),c[1]+(q+.12)*math.sin(a*.3927)) for a in range(16)]
                if i.get('rect'):
                    hw,hh=(i['c'][0]-i['a'][0])/2,(i['c'][1]-i['a'][1])/2;pts=[c]+[(c[0]+sx*(hw+.15),c[1]) for sx in(-1,1)]+[(c[0],c[1]+sy*(hh+.15)) for sy in(-1,1)]
            for p in pts:
                for k in range(PS[l].OutlineCount()):
                    if PS[l].Contains(V(*p),k):ks.append((l,k))
        if i['k']=='trk':
            for j in I:
                if j is not i and set(i['L'])&set(j['L']) and any(patch.dist(j,*p)<=.02 for p in(i['a'],i['c'])):ks.append(('p',key(j)) if j['k']!='trk' else ('t',id(j)))
        for k in ks[1:]:par[fd(k)]=fd(ks[0])
    g={}
    for i in I:
        if i['k']!='trk':g.setdefault(fd(('p',key(i))),set()).add(key(i))
    return sorted(g.values(),key=lambda s:-len(s))
print('leftovers',maze.danglers(b))
t0=time.time()
for r in range(14):
    g=groups();print('pass',r,'ground groups',[len(s) for s in g],[sorted(s)[0] for s in g[1:]],round(time.time()-t0),'s',flush=True)
    if len(g)==1 or time.time()-t0>75:break
    patch.join(b,['GND'],RC=60,limit=40,gnd=(g[1],set().union(g[0],*g[2:])));patch.OUT.clear();maze.danglers(b)
for t in list(b.GetTracks()):                       # crumbs: one end touching nothing but itself
    n=str(t.GetNetname())
    if t.GetClass()=='PCB_VIA' or t.GetLength()>FM(.2) or n=='GND':continue
    I=[i for i in patch.items(b) if i['n']==n and not(i['k']!='pad' and i['t'].m_Uuid.AsString()==t.m_Uuid.AsString())]
    for e in(t.GetStart(),t.GetEnd()):
        if not any(t.GetLayer() in i['L'] and (patch.dist(i,e.x/1e6-100,e.y/1e6-100)<=(0 if i['k']!='trk' else 0) and (i['k']!='trk' or min(math.hypot(e.x/1e6-100-q[0],e.y/1e6-100-q[1]) for q in(i['a'],i['c']))<.01 or seg(e.x/1e6-100,e.y/1e6-100,i['a'],i['c'])<.01)) for i in I):b.Remove(t);maze.KEEP.append(t);break
pcbnew.SaveBoard('hs/s4.kicad_pcb',b);classes('hs/s4.kicad_pro',b)
