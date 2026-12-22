import pcbnew,json,subprocess
from layout import *
P='fin/electroNIX-USB.kicad_pcb';CLI='C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
def drc():
    subprocess.run([CLI,'pcb','drc','--severity-all','--format','json','-o','fin/f.json',P],capture_output=True);return json.load(open('fin/f.json',encoding='utf8'))
b=pcbnew.LoadBoard(P);K=[]
for z in b.Zones():
    if z.GetNetname()=='+5V':
        o=z.Outline();o.RemoveAllContours();o.NewOutline()
        for q in [(33.6,4.0),(37.4,4.0),(38.1,6.9),(42.2,6.9),(42.4,5.8),(45,5.8),(45,8.0),(42.6,10.2),(40.7,10.6),(40.7,14.7),(41.6,15.2),(47.1,15.2),(47.1,18.4),(44.6,19.2),(44.4,20.0),(38.6,20.0),(38.4,19.0),(35.0,19.0),(35.0,10.4),(33.6,10.4)]:o.Append(V(*q))
def save():pcbnew.ZONE_FILLER(b).Fill(b.Zones());pcbnew.SaveBoard(P,b);classes(P.replace('_pcb','_pro'),b)
save();n=0
for r in range(12):
    d=drc();u={v['items'][0]['uuid'] for v in d['violations'] if v['type'] in('track_dangling','via_dangling')};print('round',r,'open',len(d['unconnected_items']),'dead ends',len(u),flush=True)
    assert not d['unconnected_items']
    if not u:break
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in u:b.Remove(t);K.append(t);n+=1
    save()
print('removed',n)
