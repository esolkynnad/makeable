# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["build123d>=0.8", "shapely"]
# ///
"""Crank fan, design A. Clean build. mm. User at -y, wind to -y, z up, rotor axis = y through the origin.
usage: uv run build/fan.py body|cover|guard|rotor|shell|wheel|small|bought

WALLS   body, shell: 2.0 flanks, 1.2 to 1.6 faces. tube 1.2. grilles 1.3 bars
EDGES   shell back outer edge 1.0 chamfer (palm), strap slots open, joint edges crisp, loaded inner corners by ribs, rest sharp: hidden
GRIP    shell 155 x 127 flat under the palm, strap 20 wide, knob 10.4 x 30
FITS    bearing seats +0.10, shaft in hubs +0.05 glued, pins: barrel 3.0 (prints tight), eye 3.25 loose, guard lip 0.3 snug with bumps, cover 0.4 snug,
        hinge joint 0.8 all round, knob in slot 0.5, magnets +0.1 glued
MAKING  PETG, 0.4 nozzle, 0.2 layers. body back down with supports on hidden faces only, rotor front down with supports under the blades,
        cover back down, guard, wheel front down, shell back down: no supports"""
import sys, pathlib
from math import *
from build123d import *
from shapely.geometry import box, Point, Polygon as SP, LineString
from shapely.ops import unary_union
OUT = pathlib.Path("build/asm"); OUT.mkdir(parents=True, exist_ok=True)
# --- main sizes
RI, WALL, RF = 84.0, 1.2, 97.0                     # air tube, its wall, rim of the inlet
YF, YT, YR = -14.0, -12.8, 20.0                    # front face of the guard, front edge of the tube, rim at the back
RTIP = 82.8                                        # blade tip
ZH, YH, RB, J = -102.0, 30.2, 3.4, 0.8             # hinge axis, barrel, one joint everywhere
ZB, ZT, YB = ZH-RB, ZH-RB-J, YH+RB                 # bottom of the body, top of the shell, back plane
ZW, R2, RW, RP, YC = -172.0, 60.5, 55.5, 5.2, 24.0 # hand wheel, end radius of the outline, cord radii, cord plane
DY = 1.5                                           # rotor sits 1.5 mm further back: room for the ribs of the front guard
ZK, YK = ZW+40.0, 25.2                             # pivot of the knob
PIN, BO, BI, BW = 3.0, 7.0, 3.0, 3.0               # steel rod 3, bearing 683
BE = asin((RF-R2)/-ZW)                             # lean of the flank
xh = lambda z, t=0: (RF-t)/cos(BE)+z*tan(BE)       # half width of the outline at height z
XH = xh(ZH); XC = RP+(RW-RP)*(-ZH)/(-ZW)
MAG, RIB, RIB2 = (66, -80), (64.6, 67.4), (50.2, 52.2)
TABS = [(s*x, z) for s in (-1, 1) for x, z in ((81.7, -57), (79, -71), (56.5, -83.5))]
# --- helpers
def cyl(r, y0, y1, x=0, z=0): return Pos(x, (y0+y1)/2, z)*Rot(90, 0, 0)*Cylinder(r, abs(y1-y0))
def xcyl(r, x0, x1, y=YH, z=ZH): return Pos((x0+x1)/2, y, z)*Rot(0, 90, 0)*Cylinder(r, abs(x1-x0))
def bx(x0, x1, y0, y1, z0, z1): return Pos((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)*Box(abs(x1-x0), abs(y1-y0), abs(z1-z0))
def outline(t, y):
    """The drop, real arcs and lines, moved in by t, in the plane y."""
    a, b = RF-t, R2-t; c, s = cos(BE), sin(BE)
    w = Wire([ThreePointArc((a*c, y, -a*s), (0, y, a), (-a*c, y, -a*s)), Line((-a*c, y, -a*s), (-b*c, y, ZW-b*s)), ThreePointArc((-b*c, y, ZW-b*s), (0, y, ZW-b), (b*c, y, ZW-b*s)), Line((b*c, y, ZW-b*s), (a*c, y, -a*s))])
    return Face(w)
def drop(t, y0, y1): return Solid.extrude(outline(t, y0), Vector(0, y1-y0, 0))
def dropc(y0, y1, c): return Solid.loft([outline(0, y0).outer_wire(), outline(c, y1).outer_wire()], True)
def flank(w, y0, y1, t=0): return drop(t, y0, y1)-drop(t+w, y0-1, y1+1)
def slab(p, y0, y1):
    o = None
    for q in (p.geoms if hasattr(p, "geoms") else [p]):
        if q.geom_type != "Polygon" or q.area < .5: continue
        q = q.simplify(.012)
        f = Face(Wire.make_polygon([Vector(*c, 0) for c in q.exterior.coords[:-1]]), [Wire.make_polygon([Vector(*c, 0) for c in h.coords[:-1]]) for h in q.interiors if SP(h).area > .3])
        s = Pos(0, y1, 0)*Rot(90, 0, 0)*extrude(f, y1-y0, dir=(0, 0, 1)); o = s if o is None else o+s
    return o
def prism(poly, x0, x1):
    with BuildPart() as m:
        with BuildSketch(Plane.YZ.offset(min(x0, x1))): Polygon(*poly, align=None)
        extrude(amount=abs(x1-x0))
    return m.part
def rev(poly):
    with BuildPart() as m:
        with BuildSketch(Plane.XY): Polygon(*poly, align=None)
        revolve(axis=Axis.Y)
    return m.part
def save(n, s):
    s = s.clean() if hasattr(s, "clean") else s; export_step(s, str(OUT/f"{n}.step")); b = s.bounding_box()
    print(f"{n}: {s.volume*1.27/1000:.2f} g, solids {len(s.solids())}, valid {s.is_valid}, size {[round(v, 1) for v in b.size]}", flush=True)
yb = lambda z: 19.95+6.05*(lambda t: t*t*(3-2*t))(min(1, max(0, (-z-25)/46)))           # back line of the flank
def under(d0, d1, z0, z1):
    """layer that follows the back line of the flank, from d0 to d1 below it"""
    zz = [z0+(z1-z0)*i/14 for i in range(15)]; return prism([(yb(z)-d1, z) for z in zz]+[(yb(z)-d0, z) for z in zz[::-1]], -120, 120)
def chan(w): return unary_union([LineString([(s*(XC+4*.29), ZH-4), (s*(XC-19*.29), ZH+19)]).buffer(w, cap_style=2) for s in (-1, 1)])
# --- body: tube, panel and hinge in one piece
def body():
    with BuildPart() as r:
        with BuildSketch(Plane.XY):
            with BuildLine():
                Line((RI, YT), (RI, 7)); TangentArc((RI, 7), (RF-1, YR), tangent=(0, 1)); Line((RF-1, YR), (RF, YR-1.5))
                Spline((RF, YR-1.5), (RI+2.6, 9), (RI+WALL, 3), tangents=((-1, -.25), (0, -1))); Line((RI+WALL, 3), (RI+WALL, YT)); Line((RI+WALL, YT), (RI, YT))
            make_face()
        revolve(axis=Axis.Y)
    tube = r.part - rev([(RI-1, YT+1.5), (RI, YT+1.5), (RI+.4, YT+1.9), (RI+.4, YT+2.5), (RI, YT+2.9), (RI-1, YT+2.9)])       # groove for the bumps of the front guard
    low = bx(-200, 200, -50, 60, ZB, -24)
    a = (drop(0, 15, 16.2) & low) - cyl(RF-6.6, 0, 40)
    zs = [-24-i*(-ZB-24)/16 for i in range(17)]
    prof = [(15, ZB), (15, -100), (12.5, -90), (9, -76), (7, -60), (7, -46), (9, -32), (11.2, -25), (14.4, -18), (18.6, -11), (19.95, -11)]+[(yb(z), z) for z in zs if ZH+4 < z < -24]+[(26, ZH+4), (26, ZB)]
    a += (flank(2.0, 5, 40) & bx(-200, 200, -50, 60, ZB, -10)) & prism(prof, -200, 200)
    ins = drop(.3, 5, 40)
    a += (drop(0, 15, 26) & bx(-200, 200, 0, 60, ZB, ZB+2)) + bx(-XH+6.3, XH-6.3, 15, YH, ZB, ZB+2) + xcyl(RB, -XH+6.3, XH-6.3)             # floor and barrel
    a += bx(-XH+8.4, XH-8.4, 24.4, 26, ZB, -90) + (bx(-XH+1, XH-1, 24.4, 26, ZH+3, -90) & ins) + bx(-XH+6.3, XH-6.3, 25.5, 28, ZB, ZH+3)     # back web
    a += (cyl(RF, 15, 26)-cyl(RF-2.4, 10, 30)) & prism([(15, -120), (26, -120), (26, -84), (18.4, -52), (15, -52)], -95, 95)               # the rim rises into the web
    for s in (-1, 1):
        a += prism([(15, ZB), (29, ZB), (YH+1.5, ZH-3), (YB-.2, ZH), (YH+1, ZH+3.3), (26, ZH+4.2), (26, MAG[1]), (15, MAG[1])], s*RIB[0], s*RIB[1])
        a += prism([(15, ZB), (29, ZB), (29, ZH+3), (26, ZH+3), (26, -84), (15, -84)], s*RIB2[0], s*RIB2[1])
        a += cyl(4.4, 15, 24, s*MAG[0], MAG[1])
    for s in (-1, 1):                                                                                                 # wedge where the rib carries the eye of the hinge
        for x0, d, l in ((RIB[0]+.1, -1, 3.6), (RIB[1]-.1, 1, 2.4)):
            q = [(s*x0, 24.5), (s*(x0+d*l), 24.5), (s*x0, 24.5-l)]; z1 = -90
            a += Pos(0, 0, ZB)*extrude(make_face(Polyline(*q, close=True)), z1-ZB, dir=(0, 0, 1))
    reg = Point(0, 0).buffer(RF+40).difference(Point(0, 0).buffer(RF-6.6, 96))
    a += slab(chan(5.2).intersection(reg).intersection(box(-200, ZH+RB, 200, 0)), 15, 26.2) + slab(chan(5.2).intersection(box(-200, ZH, 200, ZH+RB+.3)), 15, YH-1)
    a += slab(chan(7.5).intersection(box(-200, ZH+RB, 200, -86)), 15, 26.2)                                              # stronger beside the cord openings
    a += slab(chan(7.5).intersection(box(-200, ZB, 200, ZH+RB+.1)), 20, 28)
    a -= slab(chan(3.2), 21, 25.3) & bx(-90, 90, 0, 40, ZH-1.2, 0)
    a += bx(-25, 25, 16, 17.8, -95, -88.5) - cyl(RF-6.8, 0, 40)                                                       # no trapped hollow under the rim
    for s in (-1, 1):
        a -= bx(s*(XH-6.3), s*(XH+5), 25.2, 40, ZB-3, ZH+4.2) & xcyl(RB+J+.4, s*(XH-6.3), s*(XH+5))
        a -= bx(s*(XH-6.3), s*(XH+5), 26, 40, ZB-3, ZH+4.2)                                                            # room for the eye of the shell
        a -= xcyl(PIN/2, s*(XH-22), s*(XH+2))
        a -= bx(s*XC-3.2, s*XC+3.2, 20.5, YH+.1, ZB-1, ZB+3) + bx(s*(XC+2), s*(XC+4.2), 22.7, 25.3, ZB-1, ZB+3) + (xcyl(RB+.3, s*XC-3.2, s*XC+3.2)-xcyl(1.7, s*XC-4, s*XC+4))
        a -= bx(s*(XH-3.2), s*(XH-8.2), 16.6, 26.1, ZB-1, ZB+1.6) + bx(s*(XH-4.1), s*(XH-8.2), 16.6, 26.1, ZB-1, ZB+3)
    for x, z in TABS: a += cyl(3.4, 15, YR-1.5, x, z) & ins
    a -= cyl(RF-3, YR, 60); a = a - cyl(RI+.4, -40, 60) + tube
    a -= cyl(RF-3.1, YR-1.5, 40) & bx(-200, 200, 0, 60, -89.3, 200)                                                    # seat of the cover
    a -= drop(2.0, YR-1.5, 40) & bx(-200, 200, 0, 60, -51.3, -29.7)                                                   # the cover crosses the rim
    a -= bx(-2.3, 2.3, YT-1, YT+1.4, -RI-3, -RI+1)                                                                     # key of the guard
    for x, z in TABS: a -= cyl(.95, 15.4, 30, x, z)
    for q in (35, 90, 145):                                                                                            # three lips hold the upper edge of the rear grille
        a += Rot(0, -q, 0)*(bx(92.85, 96.3, 20.15, 21.4, -7, 7) + bx(94.0, 96.3, 18, 20.5, -7, 7)) & cyl(RF, 0, 40)
    a -= (under(-3, 1.4, -89.8, -51) & drop(2.0, 0, 40)) - cyl(RF+.05, 0, 60)                                          # room for the cheeks
    for s in (-1, 1): a += cyl(4.4, 20, 25.5, s*MAG[0], MAG[1]); a -= cyl(3.05, 22.5, 30, s*MAG[0], MAG[1])            # magnet 6x3
    save("body", a)
# --- grilles: front bars lean one way, rear bars the other, they cross at right angles and do not flicker
def spokes(pts, n=8, w=1.0, ph=22.5, mid=47):
    """thin deep ribs behind the bars: a finger cannot push the grille into the rotor. pts = (radius, y)"""
    o = None
    for k in range(n):
        b = prism([(y, rr) for rr, y in pts], -w/2, w/2); q = Rot(0, ph+360*k/n, 0)*b; o = q if o is None else o+q
        o += Rot(0, ph+360*(k+.5)/n, 0)*(b & bx(-5, 5, -50, 50, mid, 200))
    return o
def grille(rmax, s, hub, w=0.9, gap=8.3, extra=()):
    bars = lambda r0, r1, n: [LineString([(r*cos(a), r*sin(a)) for t in range(13) for r in [r0+(r1-r0)*t/12] for a in [2*pi*i/n+s*log(r/hub)]]).buffer(w/2, cap_style=2) for i in range(n)]
    out, r0, n = [Point(0, 0).buffer(hub, 48)], hub, 12
    while r0 < rmax-1:
        r1 = min(rmax, n*(gap+w)*sqrt(1+s*s)/(2*pi)); out += bars(r0-.6, r1+.4, n); r0 = r1; n *= 2
        if r1 < rmax: out.append(Point(0, 0).buffer(r1+.7, 64).difference(Point(0, 0).buffer(r1-.7, 64)))
    out += [Point(0, 0).buffer(q+.5, 64).difference(Point(0, 0).buffer(q-.5, 64)) for q in extra]
    return unary_union(out+[Point(0, 0).buffer(rmax+1, 96).difference(Point(0, 0).buffer(rmax-1, 96))])
def cover():
    rc = RF-3.5
    plan = Solid.extrude(outline(2.3, YR-1.4), Vector(0, 1.4, 0)) & bx(-200, 200, 0, 40, -89.1, -30)
    plan -= cyl(RF-4.5, 0, 40)
    cut = [chan(5.6)]+[Point(s*MAG[0], MAG[1]).buffer(4.8) for s in (-1, 1)]+[box(min(s*a, s*b)-.4, -120, max(s*a, s*b)+.4, z) for s in (-1, 1) for (a, b), z in ((RIB, MAG[1]), (RIB2, -83.6))]
    plan -= slab(unary_union(cut), 0, 40)
    b = ((slab(grille(rc-1, -1, 10, extra=(73, 84)), YR-2.4, YR) - (cyl(120, YR-5, YR-1.4)-cyl(89.3, YR-6, YR-1))) + spokes([(4, YR-.4), (4, 14.3), (35, 14.3), (58, 13), (84, 15.8), (89.5, YR-1.4), (89.5, YR-.4)]) & bx(-200, 200, 0, 60, -89.1, 200)) + plan + (bx(-200, 200, YR-1.4, YR, -89.1, -87.7) & cyl(rc, 0, 40))
    # the part of the rim that rises behind the cover
    b = b - ((cyl(RF+.3, YR-2, 40)-cyl(RF-3.5, YR-3, 41)) & bx(-95, 95, 0, 60, -120, -51))
    b += cyl(5.9, 14.3, YR); b -= cyl(BO/2+.05, 0, 19.2) + cyl(3.0, 0, 30)                     # bearing in the plane of the bars: the cord cannot tilt them
    for x, z in TABS: b = b - cyl(1.25, 15, 25, x, z) - Pos(x, YR-.55, z)*Rot(90, 0, 0)*Cone(2.05, 1.2, 1.2)
    save("cover", max(b.solids(), key=lambda q: q.volume))
def guard():
    b = slab(grille(RI-1.2, 1, 11, extra=(66,)), YF, YF+2.4) + spokes([(4, YF+.4), (4, -9), (35, -9), (58, -7.6), (RI-.5, -10.4), (RI-.5, YF+.4)]) + (cyl(RI+WALL, YF, YT)-cyl(RI-1.5, YF-1, YT+1)) - (cyl(RI+WALL+1, YF-1, YF+.5)-Pos(0, YF+.25, 0)*Rot(90, 0, 0)*Cone(RI+WALL, RI+WALL-.5, .5) - cyl(RI+WALL-.5, YF-2, YF+1)) 
    lip = cyl(RI-.15, YF, YT+3.4)-cyl(RI-1.05, YF-1, YT+5)                       # only six pieces beside the bumps: light, and they give way
    for k in range(3): b += lip & Rot(0, 60*k+30, 0)*bx(-20, 20, -30, 30, -100, 100)
    for k in range(6):
        c = Rot(0, 60*k+30, 0)*(rev([(RI-.4, YT+1.6), (RI+.2, YT+2.0), (RI+.2, YT+2.4), (RI-.4, YT+2.8)]) & bx(-5, 5, -20, 0, 60, 90)); b += c
        for d in (-6.2, 5.2): b -= Rot(0, 60*k+30, 0)*bx(d, d+1, YT+.01, 0, RI-3, RI+3)                       # slits: the bumps can give way
    b += bx(-2, 2, YT-.2, YT+1.2, -(RI+WALL-.25), -(RI-1))                                                             # key: cannot turn with the rotor
    b += cyl(5.9, YF, -6.3); b -= cyl(BO/2+.05, -9.0, 0) + cyl(2.7, -9.6, 0)
    save("guard", b)
# --- rotor, front down
def rotor():
    def blade():
        secs = []
        for r, ch in ((11, 19), (30, 26), (57, 29), (84, 25)):
            ph = atan2(2.1, 2*pi*920/60*r/1000)+radians(5); n = 9; up, lo = [], []
            for i in range(n):
                u = i/(n-1)-.5; cam = .06*ch*(1-4*u*u); x, y = u*ch, cam; X = x*cos(ph)-y*sin(ph); Y = x*sin(ph)+y*cos(ph); nx, ny = -sin(ph), cos(ph)
                up.append((X+nx*.45, Y+ny*.45)); lo.append((X-nx*.45, Y-ny*.45))
            with BuildSketch(Plane(origin=(0, 1, r), x_dir=(1, 0, 0), z_dir=(0, 0, 1))) as sk:
                with BuildLine(): Spline(*up); Line(up[-1], lo[-1]); Spline(*lo[::-1]); Line(lo[0], up[0])
                make_face()
            secs.append(sk.sketch)
        return loft(secs)
    b0 = blade(); bl = b0
    for k in range(1, 5): bl += Rot(0, 72*k, 0)*b0
    bl = (bl & cyl(RTIP, -8.7, 30)) - cyl(11.2, -30, 30)
    hub = cyl(12, -7.2, 7) - cyl(10.4, -6.0, 8) + cyl(3.7, -7.2, 7) + cyl(2.9, 6, 15.7-DY) + cyl(2.15, 15-DY, 16.2-DY)
    for k in range(5): hub += Rot(0, 72*k, 0)*bx(-.6, .6, -7.2, 5, 3, 11)
    hub -= cyl(4.3, -9, -6.7)-cyl(2.2, -10, -8)                                                        # only the inner ring of the bearing is touched
    save("rotor", Pos(0, DY, 0)*(bl+hub)-cyl(PIN/2+.025, -20, 20))
def pulley():
    p = cyl(2.5, 19.6, YC-2.4)+cyl(2.1, 19.2, 20)+cyl(RP+1.5, YC-2.4, YC-1.3)+cyl(RP+1.5, YC+1.0, YC+1.8)+cyl(RP-.5, YC-2, YC+1.5)
    p += rev([(0, YC-1.3), (RP+1.5, YC-1.3), (RP-.5, YC-.2), (RP-.5, YC+.2), (RP+1.3, YC+1.0), (0, YC+1)])
    save("pulley", p-cyl(PIN/2+.025, 0, 40))
# --- shell
def shell():
    top = bx(-200, 200, -50, 60, -300, ZT); PL = 1.6
    a = drop(0, YB-PL, YB-1) + dropc(YB-1, YB, 1.0)
    fl = [(15, ZT+1), (15, ZT-26), (16.4, ZT-60), (16.4, -240), (YB, -240), (YB, ZT+1)]
    a += flank(2.0, 10, YB-.9) & prism(fl, -200, 200); a += flank(3.2, 10, YB-.9) & prism(fl, -200, 200) & bx(-200, 200, 0, 60, ZW+14, ZT)
    a &= top; a += bx(-XH+4, XH-4, YB-7.5, YB-.4, ZT-2, ZT) & drop(.2, 0, 50)
    for s in (-1, 1):
        a += (xcyl(RB, s*(XH-5.5), s*(XH+2)) + bx(s*(XH-5.5), s*(XH+2), YH-RB, YB, ZT-1, ZH)) & drop(0, 0, 50)
        a -= xcyl(PIN/2+.125, s*(XH-9), s*(XH+2))
        x1, x0 = s*(XH-5.0), s*(XH-7.0)                                                                # latch tongue: 2.0 thick, 12.8 long, bends sideways
        a -= bx(s*(XH-3.9), s*(XH-8.2), 16.0, 25.4, ZT-9.1, ZT+1); a += bx(x0, x1, 17.2, 24.8, ZT-11, ZB+6.2) + bx(s*(XH-8.2), s*(XH-3.0), 17.2, 25, ZT-12.4, ZT-9)
        with BuildPart() as nub:
            with BuildSketch(Plane.XZ.offset(-17.6)): Polygon((x1-s*.2, ZB+6.2), (x1+s*.3, ZB+6.2), (x1+s*1.8, ZB+3.4), (x1+s*1.8, ZB+2.96), (x1-s*.2, ZB+1.91), align=None)
            extrude(amount=-6.8)
        a += nub.part
        zm = 2*ZH-MAG[1]; a += cyl(4.4, YB-3.4, YB-.4, s*MAG[0], zm) & drop(.2, 0, 50); a -= cyl(3.05, YB-3.6, YB-.4, s*MAG[0], zm)
    # axle of the wheel: post with the nut inside, pushed in from the side
    a += cyl(6.4, 29.2, YB-.5, 0, ZW) + cyl(2.2, 27.9, 30, 0, ZW); a -= cyl(1.6, 20, YB-.5, 0, ZW)
    hexn = Pos(0, 31.65, ZW)*Rot(90, 0, 0)*extrude(RegularPolygon(5.7/2, 6, major_radius=False, rotation=0), 1.3, both=True); a -= hexn + bx(0, 12, 30.35, 32.95, ZW-2.85, ZW+2.85)
    for sx in (-1, 1):                                                                                                 # collar inside around each strap slot
        for sz in (-1, 1):
            c = Pos(0, YB-.9, ZW-5)*Rot(0, 45*sx, 0)*Pos(47*sz, 0, 0)*Rot(90, 0, 0)*extrude(RectangleRounded(12, 34, 5.9), 2.3, dir=(0, 0, 1))
            a += c & drop(.2, 0, 50) & bx(-200, 200, 30.4, YB-.5, -300, 0)
    for i, (sx, sz) in enumerate([(-1, -1), (-1, 1), (1, -1), (1, 1)]):
        b = Pos(0, YB, ZW-5)*Rot(0, 45*sx, 0)*Pos(47*sz, 0, 0)*(Box(2.6, 8, 20.4)+Pos(0, 0, 10.2)*Rot(90, 0, 0)*Cylinder(1.3, 8)+Pos(0, 0, -10.2)*Rot(90, 0, 0)*Cylinder(1.3, 8)); a -= b if i > 1 else b & bx(-90, 90, 0, YB-.8, -300, 0)
    # lines that repeat the outline: grip for the palm, air under it
    for i in range(6):
        t = 9+7*i; g = (drop(t-.45, YB-.4, YB+1)-drop(t+.45, YB-1, YB+2)) & bx(-200, 200, 0, 60, -300, ZT-7); a -= g
    save("shell", a)
# --- wheel, front down
def wheel():
    w = cyl(RW+1.5, YC-4, YC+4, 0, ZW)-cyl(RW-2.4, YC-3, YC+5, 0, ZW)
    w -= Pos(0, 0, ZW)*(rev([(RW-.5, YC-.35), (RW+2, YC-2.2), (RW+2, YC+2.2), (RW-.5, YC+.35)]))
    sp = [LineString([(r*cos(a), ZW+r*sin(a)) for t in range(25) for r in [18+(RW-6-18)*t/24] for a in [2*pi*i/48+log(r/11)]]).buffer(.4) for i in range(48)]
    w -= slab(unary_union(sp).difference(box(-9.5, ZW, 9.5, ZW+50)), YC-4.5, YC-3.6)                     # swirl of the front grille: shows the direction without an arrow
    ar = LineString([(12.5*cos(radians(q)), ZW+12.5*sin(radians(q))) for q in range(-130, -29, 5)]).buffer(.6, cap_style=2)
    hd = SP([(r_*cos(radians(q)), ZW+r_*sin(radians(q))) for r_, q in ((9.9, -128), (15.1, -128), (12.5, -150))])
    w -= slab(unary_union([ar, hd]), YC-4.5, YC-3.6)
    for k in (126, 198, 270, 342, 54): w += Pos(0, 0, ZW)*Rot(0, -k, 0)*bx(6, RW-1.5, YC-3.2, YC+.5, -.6, .6)      # five ribs
    w += cyl(6.6, YC-4, 28.7, 0, ZW) + bx(-7.2, 7.2, YC-4, YC+4, ZW+8, ZK+7.4) + bx(-11, 11, YC-4, YC+1, ZW+8, ZW+21.6)
    w -= bx(-5.5, 5.5, 10, 40, ZW+9.2, ZK+5.5) + bx(-9.5, 9.5, 10, 40, ZW+9.2, ZW+20)                    # knob lies here, wider where the fingers take it
    w -= xcyl(PIN/2, -6.9, 9, YK, ZK)                                                                   # pivot pin: in from the open side
    for s in (-1, 1):
        for dy, dz in ((-3.4, 0), (0, -3.4), (0, 3.4)): w -= Pos(s*5.45, YK+dy, ZK+dz)*Sphere(.62)       # click in both positions
    w -= cyl(BO/2+.05, 21.8, 27.9, 0, ZW) + cyl(3.05, 19, 40, 0, ZW) + cyl(4.65, 10, 21.9, 0, ZW)
    save("wheel", max(w.solids(), key=lambda q: q.volume))
def small():
    save("wheel_cap", cyl(5.6, 18.5, 20, 0, ZW)+cyl(4.55, 19.9, 21.85, 0, ZW)-cyl(3.15, 19.2, 23, 0, ZW))
    save("wheel_washer", cyl(2.2, 21.0, 21.9, 0, ZW)-cyl(1.6, 20, 24, 0, ZW))
    # knob block, shown open: pivot in the middle, body towards -y
    k = bx(-5.2, 5.2, YK-9, YK, ZK-5.2, ZK+5.2) + xcyl(5.2, -5.2, 5.2, YK, ZK)
    k &= (bx(-6, 6, YK-5.3, YK+6, ZK-6, ZK+6) + cyl(5.2, YK-9, YK, 0, ZK))
    for s in (-1, 1):
        for dy, dz in ((-3.4, 0), (0, 3.4)): k += Pos(s*4.95, YK+dy, ZK+dz)*Sphere(.6)
    k -= xcyl(PIN/2+.1, -7, 7, YK, ZK) + cyl(1.25, YK-10, YK-2.2, 0, ZK); save("knob_block", k)
    s = cyl(5.2, YK-30, YK-9.3, 0, ZK)-cyl(1.75, -50, 50, 0, ZK)-cyl(3.1, YK-31, YK-23.0, 0, ZK)
    try: s = fillet([e for e in s.edges() if e.geom_type == GeomType.CIRCLE and abs(e.radius-5.2) < .01 and e.center().Y < YK-29], 1.4)
    except Exception as x: print("fillet", x)
    save("knob_sleeve", s); save("knob_plug", cyl(3.05, YK-29.6, YK-27.4, 0, ZK))
def cheeks():
    """two smooth caps over screws and ribs, pressed on the magnet posts"""
    for i, s in enumerate((-1, 1)):
        z0, z1 = -89.6, -53.0; reg = (drop(2.35, 0, 40) - cyl(RF+.35, 0, 60)) & bx(s*40, s*100, 0, 40, z0, z1)
        c = (under(0, 1.2, z0, z1) + (under(0, 5.2, z0, z1) & (cyl(RF+1.35, 0, 60)-cyl(RF+.3, 0, 60))) + (under(0, 4.5, z1-1, z1))) & reg & bx(-200, 200, 20.2, 40, -200, 0)
        c += cyl(5.6, 21.5, 25.6, s*MAG[0], MAG[1]) & reg; c -= cyl(4.45, 20, 25.55, s*MAG[0], MAG[1])
        c -= bx(s*(RIB[0]-.4), s*(RIB[1]+.4), 15, 24.75, z0-1, MAG[1]-3)
        c -= bx(s*(RIB2[0]-.4), s*(RIB2[1]+.4), 15, 24.75, z0-1, -83.4)
        save(f"cheek_{i+1}", max(c.solids(), key=lambda q: q.volume))
def bought():
    brg = lambda y, x=0, z=0: cyl(BO/2, y, y+BW, x, z)-cyl(BI/2, y-1, y+BW+1, x, z)
    save("bearing_front", brg(-9)); save("bearing_rear", brg(16.2)); save("bearing_w1", brg(21.9, 0, ZW)); save("bearing_w2", brg(24.9, 0, ZW))
    save("shaft", cyl(PIN/2, -8.9, YC+1.8))
    for i, s in enumerate((-1, 1)): save(f"hinge_pin_{i+1}", xcyl(PIN/2, s*(XH-21.5), s*(XH-1.5)))
    save("knob_pin", xcyl(PIN/2, -6.9, 6.9, YK, ZK))
    save("wheel_screw", cyl(1.5, 21.0, 33.0, 0, ZW)+cyl(2.8, 19.35, 21.0, 0, ZW)); save("wheel_nut", Pos(0, 31.65, ZW)*Rot(90, 0, 0)*extrude(RegularPolygon(5.5/2, 6, major_radius=False, rotation=0), 1.2, both=True)-cyl(1.5, 20, 40, 0, ZW))
    save("knob_screw", cyl(1.5, YK-23.0, YK-3.0, 0, ZK)+cyl(2.8, YK-26.0, YK-23.0, 0, ZK))
    for i, s in enumerate((-1, 1)): save(f"magnet_b{i+1}", cyl(3, 22.5, 25.5, s*MAG[0], MAG[1])); save(f"magnet_s{i+1}", cyl(3, YB-2.45, YB-.45, s*MAG[0], 2*ZH-MAG[1]))
    for i, (x, z) in enumerate(TABS): save(f"cover_screw_{i+1}", cyl(1.1, YR-4.5, YR, x, z)+Pos(x, YR-.55, z)*Rot(90, 0, 0)*Cone(1.9, 1.1, 1.1))
def test():
    """shell with a stiff block on the two hinge pins, only for the strength calculation"""
    h = import_step(str(OUT/"shell.step")); u = bx(-XH+10, XH-10, 16, 27, ZB, -5)
    u += drop(.4, 15.3, 18) & (bx(-200, 200, 0, 60, ZT+.1, ZH+12) - bx(-XH+12, XH-12, 0, 60, ZT-5, ZH+20))
    u += drop(9, 15.3, 27) & bx(-200, 200, 0, 60, ZH, ZH+12)
    for s in (-1, 1): u += xcyl(PIN/2+.25, s*(XH-14), s*(XH-.5)) + bx(s*(XH-5.8), s*(XH-14), 26, 31, ZH-1.5, ZH+10)
    save("../t_shell", h+u)
if __name__ == "__main__":
    for n in sys.argv[1:]: globals()[n]()
