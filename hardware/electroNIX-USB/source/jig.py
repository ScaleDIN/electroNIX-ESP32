#!/usr/bin/env python3
"""Pin-soldering jig: a blank 1.6 mm PCB with guide holes for the 0.5 mm pin tails.
Hole positions are read from the 4-tube board, so rerun it if the tubes move.
Run with KiCad's Python: python source/jig.py kicad/electroNIX-USB.kicad_pcb jig/pin-jig.kicad_pcb"""
import pcbnew, sys
FM = pcbnew.FromMM
TAIL = 0.65                                  # guide hole for the 0.50 mm tail
src = pcbnew.LoadBoard(sys.argv[1])
rings = [(f.GetPosition(), [p.GetPosition() for p in f.Pads()]) for f in src.GetFootprints() if f.GetReference()[0] == 'N' and f.GetReference()[1:].isdigit()]
mounts = [f.GetPosition() for f in src.GetFootprints() if f.GetReference()[0] == 'H']
rings = [(pcbnew.VECTOR2I(c), [pcbnew.VECTOR2I(p) for p in ps]) for c, ps in rings]
mounts = [pcbnew.VECTOR2I(m) for m in mounts]
edges = []
for d in src.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        edges.append((d.GetShape(), pcbnew.VECTOR2I(d.GetStart()), pcbnew.VECTOR2I(d.GetArcMid()) if d.GetShape() == pcbnew.SHAPE_T_ARC else None, pcbnew.VECTOR2I(d.GetEnd())))
b = pcbnew.CreateEmptyBoard()
b.GetDesignSettings().SetBoardThickness(FM(1.6))
for shape, s, m, e in edges:
    g = pcbnew.PCB_SHAPE(b); g.SetShape(shape); g.SetLayer(pcbnew.Edge_Cuts); g.SetWidth(FM(0.1))
    if m: g.SetArcGeometry(s, m, e)
    else: g.SetStart(s); g.SetEnd(e)
    b.Add(g)
def holes(ref, pts, d):
    f = pcbnew.FOOTPRINT(b); f.SetReference(ref); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    f.SetPosition(pts[0])
    for q in pts:
        p = pcbnew.PAD(f); p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(FM(d), FM(d))); p.SetDrillSize(pcbnew.VECTOR2I(FM(d), FM(d))); p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask()); p.SetPosition(q); f.Add(p)
    b.Add(f)
def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(FM(size), FM(size))); t.SetTextThickness(FM(size * .15)); t.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
    t.SetMirrored(layer in (pcbnew.B_SilkS, pcbnew.B_Cu)); b.Add(t)
holes('MOUNT', mounts, 3.2)
for i, (c, ps) in enumerate(sorted(rings, key=lambda r: r[0].x)):
    assert len(ps) == 13
    holes('RING%d' % (i + 1), ps, TAIL)
    g = pcbnew.PCB_SHAPE(b); g.SetShape(pcbnew.SHAPE_T_CIRCLE); g.SetLayer(pcbnew.F_SilkS); g.SetWidth(FM(.2)); g.SetCenter(c); g.SetEnd(pcbnew.VECTOR2I(c.x + FM(8), c.y)); b.Add(g)   # adapter outline
    text('FRONT', c.x, c.y + FM(9.6)); text('GAP', c.x, c.y - FM(6.3), .8)
bb = b.GetBoardEdgesBoundingBox(); cx = bb.GetCenter().x; top = bb.GetTop()
text('PIN JIG  -  THIS SIDE UP', cx, top + FM(6), 1.5)
text('STACK: JIG + 2 SPARE CLOCK PCBs + WORKPIECE', cx, top + FM(10)); text('CLOCK PCB OR ROUND ADAPTER ON TOP, PIN COLLARS UP', cx, top + FM(12.5))
text('TAIL HOLES 0.65   BOARD 1.6 mm', cx, top + FM(60))
for l in (pcbnew.F_Cu, pcbnew.B_Cu): text('electroNIX JIG', cx, top + FM(55), 1.5, l)       # some fabs reject empty copper files
pcbnew.SaveBoard(sys.argv[2], b)
print('rings', len(rings), 'mounts', len(mounts))
