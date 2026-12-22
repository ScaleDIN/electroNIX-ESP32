import pcbnew
from layout import *
b=pcbnew.LoadBoard('hs/s5.kicad_pcb')
for r,(x,y,a) in {'R9':(36.0,14.75,0),'R8':(28.6,16.4,0),'C11':(41.0,22.75,0),'C2':(43.3,22.75,0)}.items():
    t=b.FindFootprintByReference(r).Reference();t.SetTextSize(pcbnew.VECTOR2I(FM(.8),FM(.8)));t.SetTextThickness(FM(.15));t.SetTextAngleDegrees(a);t.SetPosition(V(x,y))
pcbnew.ZONE_FILLER(b).Fill(b.Zones());pcbnew.SaveBoard('hs/electroNIX-USB.kicad_pcb',b);classes('hs/electroNIX-USB.kicad_pro',b)
print('labels still under own part:',[f.GetReference() for f in b.GetFootprints() if f.Reference().IsVisible() and f.GetBoundingBox(False).Contains(f.Reference().GetPosition())])
