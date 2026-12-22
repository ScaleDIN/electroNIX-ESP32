import pcbnew,sys
from layout import *
P=sys.argv[1]+'/kicad/electroNIX-USB.kicad_pcb';b=pcbnew.LoadBoard(P);n=0
for r in['D%d'%i for i in(1,3,4,5,6,7,8,9)]+['TP2']:
    f=b.FindFootprintByReference(r);c=f.GetPosition()
    for g in f.GraphicalItems():
        if g.GetClass()=='PCB_TEXT' and b.GetLayerName(g.GetLayer())=='B.Fab' and 'REFERENCE' in g.GetText():
            g.SetTextSize(pcbnew.VECTOR2I(FM(.7),FM(.7)));g.SetTextThickness(FM(.1));g.SetPosition(pcbnew.VECTOR2I(c.x+FM(1.75 if r!='TP2' else 1.6),c.y+FM(.85 if r!='TP2' else 0)));n+=1
print('labels moved',n);pcbnew.SaveBoard(P,b)
