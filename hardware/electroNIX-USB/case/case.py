#!/usr/bin/env python3
"""3D-printable case for the electroNIX-USB 4-tube LED clock.
  pip install manifold3d numpy ; python case.py OUTDIR
All mm. x right, y towards the USB (back) edge, z up; z = 0 is the tube side of the clock PCB, origin at the board centre."""
import sys, os, math, zipfile, struct
import numpy as np
from manifold3d import Manifold, CrossSection, OpType
# ---- main sizes -------------------------------------------------------------
PCB_T = 1.6
TUBES = [(-37, -2), (-15, -2), (15, -2), (37, -2)]
HOLES = [(-47, 29), (47, 29), (-47, -29), (47, -29)]
R_TUBE = 10.3            # tube opening; the glass is 9.5 radius
OX, OY, OR = 55.2, 37.2, 8.5      # outside half sizes and corner radius
IX, IY, IR = 52.0, 34.0, 4.5      # inside
TOP, DECK = 13.0, 2.4             # deck top, thickness
BOT, FLOOR = -11.6, 2.4           # underside, base thickness. L1 at 7 mm tall sets this depth (0.6 mm spare);
                                  # use -12.6 for a C19 of 8 mm diameter
# snap clips: a strip of the base, fixed at both ends, bends inwards by HOOK - GAP
CLIP_X, CLIP_L, CLIP_T = 22.0, 30.0, 2.0      # centre, free length, strip thickness
GAP, HOOK = 0.25, 0.9             # base-to-shell gap; ridge height (more = tighter clip)
HOOK_Z = BOT + 1.4
SENSOR = (0, 7.9)                 # light sensor D2
DIVY = -2.25                      # midway between the colon LEDs (y = 0.5 and -5)
LED_F, LED_R, DOT_R = -5.0, 0.5, 2.0  # colon LEDs D22 (front) and D21 (rear); dot radius
WINDOW = 0.4                      # black plastic left over each dot: two 0.2 mm layers
N = 96
def rr(hx, hy, r, n=24):
    return CrossSection([[(sx*(hx-r)+r*math.cos(a), sy*(hy-r)+r*math.sin(a)) for (sx, sy, a0) in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for a in [math.radians(a0+90*i/n) for i in range(n+1)]]])
def ext(cs, z0, z1): return Manifold.extrude(cs, z1-z0).translate((0, 0, z0))
def cyl(x, y, z0, z1, r0, r1=None, n=N): return Manifold.cylinder(z1-z0, r0, r0 if r1 is None else r1, n).translate((x, y, z0))
def box(x0, x1, y0, y1, z0, z1): return Manifold.cube((x1-x0, y1-y0, z1-z0)).translate((x0, y0, z0))
def union(l): return Manifold.batch_boolean(list(l), OpType.Add)
def reeded(hx, hy, r, depth=0.9, pitch=4.0):
    """rounded rectangle with convex vertical reeds"""
    segs = [2*(hx-r), math.pi*r/2, 2*(hy-r), math.pi*r/2]*2; P = sum(segs[:4])*2; k = 4*round(P/pitch/4); pts = []
    def at(s):
        s %= P
        for i, L in enumerate(segs):
            if s <= L: break
            s -= L
        q = i//2; cx, cy, a0 = ((-hx+r, hy-r, 90), (-hx+r, -hy+r, 180), (hx-r, -hy+r, 270), (hx-r, hy-r, 0))[q]
        if i % 2 == 0:   # straight side before corner q
            a = math.radians(a0); n = (math.cos(a), math.sin(a)); t = (-n[1], n[0]); L = segs[i]
            return (cx + n[0]*r - t[0]*(L-s), cy + n[1]*r - t[1]*(L-s)), n
        a = math.radians(a0) + s/r; return (cx+r*math.cos(a), cy+r*math.sin(a)), (math.cos(a), math.sin(a))
    m = k*12
    for j in range(m):
        s = P*j/m; p, n = at(s); d = -depth*(1-abs(math.sin(math.pi*k*s/P))); pts.append((p[0]+n[0]*d, p[1]+n[1]*d))
    return CrossSection([pts])
def yz(poly, x0, x1):
    """extrude a (y, z) polygon along x"""
    c = CrossSection([poly]); c = c if c.area() > 0 else CrossSection([poly[::-1]])
    return Manifold.extrude(c, x1-x0).transform(np.array([[0,0,1,x0],[1,0,0,0],[0,1,0,0]], float))

# ---- shell ------------------------------------------------------------------
def colon_block():         # one closed light channel per LED, down to 0.1 mm above the board
    return box(-3.8, 3.8, -8.3, 3.9, .1, TOP-1)
def colon_cut(win):        # the window is what is left between the round pocket and the deck top
    c = Manifold()
    for y, y0, y1 in ((LED_F, -7.1, DIVY-.8), (LED_R, DIVY+.8, 2.7)):
        c += box(-2.4, 2.4, y0, y1, -1, TOP-DECK) + cyl(0, y, TOP-DECK-.01, TOP-win, DOT_R, n=64)
    return c
def ridge(h, z, grow=0):          # 45 degree ridges along the four clips
    m = Manifold()
    for sx in (-1, 1):
        for sy in (-1, 1):
            y = IY-GAP
            m += yz([(sy*(y-.3), z-h-.3), (sy*(y+h), z), (sy*(y-.3), z+h+.3)], sx*CLIP_X-6-grow, sx*CLIP_X+6+grow)
    return m
def shell(win=WINDOW):
    ch = 3.0
    s = ext(reeded(OX, OY, OR), BOT+2.4, TOP-ch-1.2)
    s += ext(rr(OX, OY, OR), BOT, BOT+2.4) + ext(rr(OX, OY, OR), TOP-ch-1.2, TOP-ch)
    s += Manifold.hull(ext(rr(OX, OY, OR), TOP-ch-.01, TOP-ch) + ext(rr(OX-ch, OY-ch, OR-ch), TOP-.01, TOP))
    cav = ext(rr(IX, IY, IR), BOT-1, 8.4) + Manifold.hull(ext(rr(IX, IY, IR), 8.39, 8.4) + ext(rr(IX-2.2, IY-2.2, IR-2.2), TOP-DECK-.01, TOP-DECK))
    s -= cav
    for x, y in HOLES: s += (cyl(x, y, 0, TOP-1, 3.6) + cyl(x, y, 5, TOP-1, 3.6, 6.5)) ^ ext(rr(OX-2, OY-2, OR-2), 0, TOP-1)
    s += cyl(*SENSOR, 3.0, TOP-1, 3.9) + colon_block()
    for x, y in TUBES: s -= cyl(x, y, 0, TOP+1, R_TUBE, n=180) + cyl(x, y, TOP-1.0, TOP+.01, R_TUBE, R_TUBE+1.0, n=180)
    s -= colon_cut(win)
    s -= cyl(*SENSOR, 0, TOP+1, 2.7) + cyl(*SENSOR, TOP-.8, TOP+.01, 2.7, 3.5)
    g = rr(50.0, 14.4, 14.2); s -= ext((g - g.offset(-1.0)).translate((0, -1.2)), TOP-.6, TOP+1)
    for x, y in HOLES: s -= cyl(x, y, -1, 3.2, 1.7, n=48)              # sockets for the pegs
    s -= ridge(HOOK+.2, HOOK_Z+.25, .4)                               # clip grooves, set 0.05 mm high so the clips pull the base in
    s -= Manifold.extrude(rr(7.0, 4.35, 2.5), 12).rotate((-90, 0, 0)).translate((0, 30, -3.15))      # USB-C plug body
    for i in range(-3, 4):                                                                      # rear vents
        for sx in (-1, 1): s -= Manifold.extrude(rr(.9, 4.5, .89), 12).rotate((-90, 0, 0)).translate((sx*27+i*4.5, 30, 2.5))
    return s
def base():
    b = ext(rr(IX-GAP, IY-GAP, IR-GAP), BOT, BOT+FLOOR)
    for x, y in HOLES: b += (cyl(x, y, BOT, -PCB_T, 3.2) + cyl(x, y, BOT, BOT+4.4, 4.9, 3.2) + cyl(x, y, -PCB_T-.1, 1.4, 1.45, n=48) + cyl(x, y, 1.4, 2.4, 1.45, .8, n=48)) ^ ext(rr(IX-GAP, IY-GAP, IR-GAP), BOT, 9)
    b -= box(-50, -40.5, -25.4, -9.2, BOT+FLOOR, 0)                    # room for C19
    for sx in (-1, 1):
        for sy in (-1, 1):
            y = sy*(IY-GAP-CLIP_T-.6); b -= ext(rr(CLIP_L/2, .6, .59), BOT-1, BOT+FLOOR+1).translate((sx*CLIP_X, y, 0))
            b -= cyl(sx*46, sy*18, BOT-1, BOT+.8, 5.2)                 # feet
    b += ridge(HOOK, HOOK_Z) ^ box(-60, 60, -60, 60, BOT, BOT+FLOOR)
    for sy in (-1, 1): b -= box(-5, 5, sy*(IY-1)-1.3, sy*(IY-1)+1.3, BOT-1, BOT+1.3)   # pry slots
    for i in range(-9, 10):
        # vents: none under the tube pins, which carry 170 V
        for y0, y1 in ((-22, -11), (8, 20)): b -= ext(CrossSection.square((1.8, y1-y0)).translate((i*4.4-.9, y0)), BOT-1, 0)
    return b
def clip_test():
    c = box(3, 41, -40, -24, BOT-1, -3); return (shell() ^ c), (base() ^ c ^ box(3, 41, -40, -24, BOT-1, BOT+FLOOR))
def test_piece():
    """three pairs of windows, 0.2 / 0.4 / 0.6 mm, each with the real channels: hold over the colon LEDs"""
    m = Manifold()
    for i, w in enumerate((.2, .4, .6)):
        u = box(-6.01, 6.01, -8.3, 3.9, TOP-DECK, TOP) + colon_block()
        for k in range(i+1): u -= cyl(-4.6+1.6*k, -7.2, TOP-DECK-1, TOP-DECK+.8, .5, n=16)
        m += (u - colon_cut(w)).translate((12*(i-1), 0, 0))
    return m
def parts():
    return dict(shell=shell(), base=base())
# ---- output: print orientation ---------------------------------------------
def flat(m):
    b = m.bounding_box(); return m.translate((-(b[0]+b[3])/2, -(b[1]+b[4])/2, -b[2]))
def printable(p):
    f = lambda m: flat(m.rotate((180, 0, 0)))
    q = {'1-shell-window-0.4': f(p['shell']), '1-shell-window-0.2': f(shell(.2)), '2-base': flat(p['base']), '0-window-test': f(test_piece())}
    a, b = clip_test(); q['0-clip-test-shell'] = flat(a); q['0-clip-test-base'] = flat(b)
    return q
def tri(m):
    g = m.to_mesh(); return np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts)
def stl(m, f):
    v, t = tri(m); a = v[t]; n = np.cross(a[:,1]-a[:,0], a[:,2]-a[:,0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    d = np.zeros(len(t), dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]); d['n'] = n; d['v'] = a
    open(f, 'wb').write(b'electroNIX case'.ljust(80) + struct.pack('<I', len(t)) + d.tobytes())
def threemf(items, f):
    o, b = [], []
    for i, (n, m, (x, y)) in enumerate(items, 1):
        v, t = tri(m)
        o.append(f'<object id="{i}" name="{n}" type="model"><mesh><vertices>' + ''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(p) for p in v) + '</vertices><triangles>' + ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(q) for q in t) + '</triangles></mesh></object>')
        b.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>')
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', '<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>' + ''.join(o) + '</resources><build>' + ''.join(b) + '</build></model>')
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); q = printable(parts())
    for n, m in q.items(): stl(m, f'{out}/{n}.stl')
    threemf([('shell, 0.4 mm windows', q['1-shell-window-0.4'], (128, 172)), ('base', q['2-base'], (128, 88))], f'{out}/clock-case.3mf')
