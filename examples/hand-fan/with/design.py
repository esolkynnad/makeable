"""Hand-cranked fan "Two Circles". build123d, mm, z up, the user sits at -y, y grows away from the user.

Run:  uv run --no-project --python 3.12 --with build123d python design.py              writes all STEP files to parts/
      ... python design.py rotor knob                                                 only these parts, for quick trials

WALLS  shells 1.6, faces 1.6, inner gear chamber 1.6, gear plate 1.6, slats 1.6, blades 1.2
EDGES  shell outline chamfer 2.0 (bed edge and light line) | slats chamfer 0.4 | disc rim chamfer 1.5 | knob and grip round | inside sharp, no load there
GRIP   handle 31 x 38, 106 long | knob 20 dia, 36 long, turns freely on its screw | crank radius 46
FITS   bearing 695 in a seat of 13.1, held on the inner ring by the pin seats | bearing 6802 in a seat of 24.1, on a shaft of 14.9 | pin 5 in a bore of 5.1
       shells: lip 0.25 per side | tongue of the handle 0.3 per side | hex 12.0 in 12.3
MAKING PETG, 0.4 nozzle, 0.2 layers, no supports. Both shells on their visible face, turned 45 degrees on the bed. Disc face down. Rotor front down.
       Gears flat, handle upright. 4 walls for handle, gears and disc, 3 for the rest. Infill 15 %, gears and knob 40 %."""
import os
import sys
import time
from math import *

from build123d import *

# ---------------------------------------------------------------- main sizes
R_RING, R_BAY, R_DISC = 86.2, 53.0, 58.0         # large circle, small circle, turning disc
WALL, FACE, DEPTH, SPLIT = 1.6, 1.6, 67.0, 50.0  # the shells meet at y = SPLIT
R_DUCT, R_OPEN = R_RING - WALL, 82.4             # air duct, opening of the guards
NECK_W, NECK_Z = 18.0, -64.0                     # half width of the neck, height where the handle begins
CH = 2.0                                         # chamfer of the outline
# gears: big gear on the crank -> small gear | middle gear -> idler -> pinion on the rotor.  76/19 x 58/20 = 11.6
M1, Z1, Z2 = 1.25, 76, 19
M2, Z3, Z4, Z5 = 1.0, 58, 50, 20
BACKLASH = 0.16                                  # per pair, at the pitch circle
ZC = M1 * (Z1 + Z2) / 2                          # axis of the step gear above the crank axis
ZI = ZC + M2 * (Z3 + Z4) / 2                     # axis of the idler
H = ZI + M2 * (Z4 + Z5) / 2                      # axis of the fan
YB, YA = (48.0, 55.0), (56.0, 64.0)              # planes of the second and the first stage
PLATE = (45.4, 47.0)
# rotor
R_TIP, R_HUB, N_BLADE = 82.6, 21.0, 11
ROT_Y = (14.0, 40.0)
BETA_TIP, BETA_HUB, CAMBER, BLADE = 46.0, 62.0, 4.0, 1.2     # chord angle from the plane of rotation, camber is half the turning of the flow
# guards
SLAT, PITCH, GUARD = 1.6, 6.4, 4.0               # opening 4.8 mm: a finger probe of 5.6 mm stays out
RIBS = (12, 36, 60)
# crank and screws
R_KNOB, KNOB_ANGLE = 46.0, 55.0
SCREW_W = (37.0, 47.0)                           # waist, +-x and z
SCREW_N = (10.0, -58.0)                          # neck
SCREW_T = 45.6                                   # top of the ring, y of the one screw that comes from above
SCREW_P = (15.2, 153.5)                          # gear plate, beside the hub
SCREW_H = (6.5, -27.0)                           # handle, inside


# ---------------------------------------------------------------- helpers
def front(y):
    """Drawing plane as the user sees it: x right, z up."""
    return Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))


def prism(sk, y0, y1):
    return extrude(front(y0) * sk, -(y1 - y0))


def at(x, z, sk):
    return Pos(x, z) * sk


def rod(r, y0, y1, x=0, z=0):
    return Solid.make_cylinder(r, y1 - y0, Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def cone(r0, r1, y0, y1, x=0, z=0):
    return Solid.make_cone(r0, r1, y1 - y0, Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def hexa(af, y0, y1, x=0, z=0, turn=0):
    return prism(at(x, z, RegularPolygon(af / sqrt(3), 6, rotation=turn)), y0, y1)


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def slot(x, z, y0, y1, reach):
    """Way in for an M3 nut from the side of the middle plane."""
    far = x - copysign(reach, x)
    return block(min(x, far), max(x, far), y0, y1, z - 2.85, z + 2.85)


def upright(r, r0, r1):
    """Cylinder on the axis of the top screw, from r0 to r1 above the fan axis."""
    return Solid.make_cylinder(r, r1 - r0, Plane((0, SCREW_T, H + r0)))


def one(p):
    """The single solid of a part. Stops if something hangs loose."""
    s = sorted(p.solids(), key=lambda q: -q.volume)
    if len(s) != 1:
        raise SystemExit(f"{len(s)} bodies instead of one, cm3: {[round(q.volume / 1000, 3) for q in s[:6]]}")
    return s[0]


def both(x, z):
    return ((x, z), (-x, z))


def outline():
    """Front view of the body: two circles drawn together by arcs, running out into the neck. All joints are tangent."""
    polar = lambda c, r, t: (c[0] + r * cos(t), c[1] + r * sin(t))
    w = 60.0                                                                   # waist arc, touches both circles
    z = ((R_BAY + w) ** 2 - (R_RING + w) ** 2 + H * H) / (2 * H)
    x = sqrt((R_BAY + w) ** 2 - z * z)
    a = (x * R_BAY / (R_BAY + w), z * R_BAY / (R_BAY + w))
    b = (x * R_RING / (R_RING + w), H + (z - H) * R_RING / (R_RING + w))
    ta, tb = (atan2(p[1] - z, p[0] - x) % (2 * pi) for p in (a, b))
    m = polar((x, z), w, (ta + tb) / 2)
    q = (NECK_Z ** 2 - R_BAY ** 2 + NECK_W ** 2) / (2 * (R_BAY - NECK_W))       # neck arc, touches the small circle, ends vertical
    c = (NECK_W + q, NECK_Z)
    e = (c[0] * R_BAY / (R_BAY + q), c[1] * R_BAY / (R_BAY + q))
    f = (NECK_W, NECK_Z)
    n = polar(c, q, (atan2(e[1] - c[1], e[0] - c[0]) % (2 * pi) + pi) / 2)
    left = lambda p: (-p[0], p[1])
    with BuildSketch() as s:
        with BuildLine():
            ThreePointArc(b, (0, H + R_RING), left(b))
            for k in (lambda p: p, left):
                ThreePointArc(k(b), k(m), k(a))
                ThreePointArc(k(a), k((R_BAY, 0)), k(e))
                ThreePointArc(k(e), k(n), k(f))
            Line(f, left(f))
        make_face()
    return s.sketch


def hull2(c0, r0, c1, r1):
    """Two circles on the z axis with their common tangents."""
    s = (r0 - r1) / (c1 - c0)
    k = sqrt(1 - s * s)
    p, q = (r0 * k, c0 + r0 * s), (r1 * k, c1 + r1 * s)
    return at(0, c0, Circle(r0)) + at(0, c1, Circle(r1)) + make_face(Polyline(p, q, (-q[0], q[1]), (-p[0], p[1]), close=True))


OUT = outline()
IN = offset(OUT, -WALL)
RING = lambda r: at(0, H, Circle(r))


def spine(grow=0.0):
    return hull2(ZC, 31.6 + grow, ZI, 27.4 + grow) + hull2(ZI, 27.4 + grow, H, 20.2 + grow)


def chamber(grow=0.0):
    """Room of the gears: small circle, waist below the duct, spine up to the fan axis."""
    waist = offset(OUT, -WALL - 1.6 + grow) & at(0, 40, Rectangle(200, 120))
    return (waist - RING(R_DUCT + 1.6 - grow)) + Circle(49.7 + grow) + spine(grow)


def slats(yo, yi):
    """Guard from the outer side yo to the inner side yi. Broken edges outside."""
    out, h, c, s = [], SLAT / 2, .4, copysign(1, yi - yo)
    n = int(R_OPEN // PITCH)
    for i in range(-n, n + 1):
        z, w = PITCH * i, sqrt((R_OPEN + .8) ** 2 - (abs(PITCH * i) + h) ** 2)
        pts = [(yo, z - h + c), (yo + s * c, z - h), (yi, z - h), (yi, z + h), (yo + s * c, z + h), (yo, z + h - c)]
        out.append(Pos(0, 0, H) * extrude(Plane.YZ.offset(-w) * make_face(Polyline(*pts, close=True)), 2 * w))
    return out


def guard_ribs(y0, y1):
    """Short ribs behind the slats, so that nobody can push two slats apart."""
    half = lambda r: sqrt((R_OPEN + .8) ** 2 - (r + .8) ** 2)
    return [block(x - .8, x + .8, y0, y1, H - half(r), H + half(r)) for r in RIBS for x in (r, -r)]


def outline_edges(b, y):
    """Edges of the outline in the plane y, without the joint to the handle."""
    return [e for e in b.edges().filter_by_position(Axis.Y, y - .01, y + .01) if e.center().Z > NECK_Z + .1]


# ---------------------------------------------------------------- shells
def front_shell():
    b = prism(OUT, 0, SPLIT)
    b = Part() + chamfer(outline_edges(b, 0), CH)
    b -= prism(IN - RING(R_RING), FACE, SPLIT + 1)                             # room behind the small circle
    b -= rod(R_DUCT, GUARD, SPLIT + 1, 0, H)
    b -= rod(R_OPEN, -1, 6, 0, H)
    b -= prism(chamber(1.7) & IN & at(0, 75, Rectangle(130, 80)), PLATE[0] - .3, SPLIT + 1)   # the spine passes below the duct wall
    b -= block(-NECK_W + WALL, NECK_W - WALL, FACE, SPLIT + 1, NECK_Z - 1, -50)              # way in for the handle
    b += slats(0, GUARD) + guard_ribs(1.5, 8.5)
    b += [rod(15.5, 1, 8.5)] + [rod(4.2, 1, PLATE[0] - .2, x, z) for x, z in both(*SCREW_W)] + [rod(6, 1, 6, x, z) for x, z in both(*SCREW_H)]
    b -= [rod(9.3, -1, 4), rod(12.05, 3.5, 9)]                                 # front bearing of the crank
    for x, z in both(*SCREW_W):
        b -= [rod(1.75, 34, 46, x, z), hexa(5.7, 38.4, 41.1, x, z), slot(x, z, 38.4, 41.1, 6)]
    for x, z in both(*SCREW_H):
        b -= [rod(2.25, -1, 7, x, z), hexa(7.2, -1, 3.4, x, z)]
    b -= [upright(1.75, R_DUCT - 1, R_RING + 1), Pos(0, SCREW_T, H) * Solid.make_cone(1.5, 3.2, 1.7, Plane((0, 0, R_RING - 1.65)))]   # sunk head, flush
    return one(b)


def rear_shell():
    b = prism(OUT, SPLIT, DEPTH)
    b = Part() + chamfer(outline_edges(b, DEPTH), CH)
    b -= prism(IN - RING(R_RING), SPLIT - 1, DEPTH - FACE)
    b -= prism(chamber() & IN, SPLIT - 1, DEPTH - FACE)
    b -= rod(R_DUCT, SPLIT - 1, DEPTH - GUARD, 0, H)
    b -= rod(R_OPEN, DEPTH - 6, DEPTH + 1, 0, H)
    b -= prism(OUT, SPLIT - .1, SPLIT + .8) - prism(offset(OUT, -.8), SPLIT - .2, SPLIT + .9)     # fine shadow line between the shells
    lip = make_face(Polyline((83, 47), (R_DUCT - .25, 47), (R_DUCT - .25, SPLIT), (R_DUCT + .3, SPLIT + .9), (R_DUCT + .3, 52.9), (83, 51.3), close=True))
    lip = Part() + Pos(0, 0, H) * revolve(Plane.XY * lip, Axis.Y)              # centres the two shells, grows out of the wall at 45 degrees
    lip -= block(-46, 46, 46, SPLIT + 4, 50, 100)
    b += lip
    b += (Part() + slats(DEPTH, DEPTH - GUARD) + guard_ribs(DEPTH - 8.5, DEPTH - 1.5)) - prism(spine(.5), DEPTH - 9, DEPTH + 1)
    b += prism(spine(1.6) & RING(R_DUCT + 1), DEPTH - FACE, DEPTH)
    b += prism((chamber(1.6) - chamber()) & offset(OUT, -WALL - .25), PLATE[1], DEPTH - FACE + .5)
    b += [rod(4.2, PLATE[1], DEPTH - 1, x, z) for x, z in both(*SCREW_W)] + [rod(4.2, 58, DEPTH - 1, x, z) for x, z in both(*SCREW_N)]
    b += [rod(3.7, PLATE[1], DEPTH - 1, x, z) for x, z in both(*SCREW_P)]
    o = R_DUCT - .25                                                           # boss for the top screw, behind the rotor, rises at 45 degrees from the wall
    boss = make_face(Polyline((41.4, H + o), (SPLIT, H + o), (SPLIT + .9, H + o + .5), (58.6, H + o + .5), (SPLIT, H + 76.2), (41.4, H + 76.2), close=True))
    b += (Part() + extrude(Plane.YZ.offset(-4.6) * boss, 9.2)) & rod(o, 41, SPLIT, 0, H).fuse(rod(R_DUCT + .5, SPLIT, 60, 0, H))
    b += [rod(3.9, 62.5, DEPTH - 1, 0, z) for z in (ZC, ZI)]                   # pin seats, touch only the inner ring of the bearing
    b += [rod(7.45, 60, DEPTH - 1), rod(8.7, 64.2, DEPTH - 1)]                 # rear seat of the crank
    b += [rod(3.9, 55.5, DEPTH - 1, 0, H), cone(3.9, 9.5, 56.5, 62.1, 0, H), rod(9.5, 62, DEPTH - 1, 0, H)]
    b -= block(-NECK_W + WALL, NECK_W - WALL, SPLIT - 4, DEPTH - FACE, NECK_Z - 1, -61)           # way in for the handle
    b -= [rod(2.7, 54, DEPTH + 1, 0, H), rod(4.75, 61.8, DEPTH + 1, 0, H)]
    b -= [rod(2.55, 62, 66, 0, z) for z in (ZC, ZI)]
    for (x, z), seat in [(p, 58) for p in both(*SCREW_W)] + [(p, 62) for p in both(*SCREW_N)]:
        b -= [rod(1.75, 40, DEPTH, x, z), rod(3.3, seat, DEPTH + 1, x, z)]
    b -= [upright(1.75, 75, R_DUCT + .2), block(-2.85, 2.85, 41, SCREW_T + 3.2, H + 79, H + 81.7)]   # its nut drops in from the front
    for x, z in both(*SCREW_P):
        b -= [rod(1.75, 46, 56, x, z), hexa(5.7, 50, 52.7, x, z), slot(x, z, 50, 52.7, 5)]
    return one(b)


def gear_plate():
    b = Part() + prism(chamber(1.4) & offset(OUT, -WALL - .35), *PLATE)
    b += [rod(3.9, PLATE[0], 49.6, 0, z) for z in (ZC, ZI)]
    b -= [rod(9.8, 43, 48), rod(12, 43, 48, 0, H)] + [rod(2.55, 45.7, 50, 0, z) for z in (ZC, ZI)]
    b -= [rod(1.8, 43, 48, x, z) for x, z in both(*SCREW_W) + both(*SCREW_P)]
    return one(b)


# ---------------------------------------------------------------- gears
def gear_face(m, z, phase):
    """Involute, 20 degrees, one tooth centre at the angle phase in degrees, as the user sees it."""
    r, a0 = m * z / 2, radians(20)
    rb, ra, rf = r * cos(a0), r + m, r - 1.25 * m
    inv = lambda a: tan(a) - a
    half = (pi * m / 2 - BACKLASH / 2) / (2 * r) + inv(a0)                      # half tooth angle on the base circle
    rs = max(rb, rf) + 1e-3
    rad = [rs + (ra - rs) * i / 4 for i in range(5)]
    ang = [half - inv(acos(min(1, rb / q))) for q in rad]
    p = lambda q, t: (q * cos(t), q * sin(t))
    edges, step = [], 2 * pi / z
    for i in range(z):
        c = radians(phase) + i * step
        low = [p(q, c - t) for q, t in zip(rad, ang)]
        up = [p(q, c + t) for q, t in zip(rad, ang)]
        nxt = p(rad[0], c + step - ang[0])
        edges += [Spline(*low), ThreePointArc(low[-1], p(ra, c), up[-1]), Spline(*up[::-1])]
        if rf < rad[0] - .05:
            d, e = p(rf, c + ang[0]), p(rf, c + step - ang[0])
            edges += [Line(up[0], d), ThreePointArc(d, p(rf, c + step / 2), e), Line(e, nxt)]
        else:
            edges.append(ThreePointArc(up[0], p(rf, c + step / 2), nxt))
    return make_face(edges)


def mate(phase_low, r_low, m, z_up):
    """Phase of the gear above, so that its gap meets the tooth of the gear below."""
    x = -radians(phase_low - 90) * r_low
    return -90 + degrees((x + pi * m / 2) / (m * z_up / 2))


PH1 = PH3 = 90.0
PH2 = mate(PH1, M1 * Z1 / 2, M1, Z2)
PH4 = mate(PH3, M2 * Z3 / 2, M2, Z4)
PH5 = mate(PH4, M2 * Z4 / 2, M2, Z5)


def gear(m, z, ph, y0, y1, height):
    tip, c = m * z / 2 + m, .5                                                 # broken tips: bed edge and easy meshing
    blank = Part() + cone(tip - c, tip, y0, y0 + c, 0, height) + rod(tip, y0 + c, y1 - c, 0, height) + cone(tip, tip - c, y1 - c, y1, 0, height)
    return prism(at(0, height, gear_face(m, z, ph)), y0, y1) & blank


def pockets(z):
    """Seats for two bearings 695 and the free way for the pin between them."""
    return [rod(6.55, 47, 53.7, 0, z), rod(5.5, 53, 59, 0, z), rod(6.55, 58.4, 65, 0, z), cone(7.05, 6.55, 48, 48.5, 0, z), cone(6.55, 7.05, 63.5, 64, 0, z)]


def crank_gear():
    b = Part() + gear(M1, Z1, PH1, *YA, 0)
    b -= [Rot(0, 30 + 60 * i, 0) * rod(10, 55, 65, 0, 29.5) for i in range(6)]  # lighter: six windows
    b -= rod(42.5, 55, 60) - rod(13, 54, 61)                                    # thin web under a full rim
    b += [cone(8.6, 14.6, 50, 56), rod(14.6, 55.9, 64), rod(8.6, 8.5, 50.1), rod(7.45, 3.7, 8.6), hexa(12, -3.2, 3.8)]
    b -= [rod(12.05, 59, 65), cone(4.9, 11, 52.9, 59.01), hexa(8.05, 47.7, 53.5), rod(2.75, -4, 60)]
    return one(b)


def step_gear():
    web = rod(24.5, 51.5, 56, 0, ZC) - rod(14.5, 51, 57, 0, ZC)
    return one(Part() + gear(M2, Z3, PH3, *YB, ZC) - web + gear(M1, Z2, PH2, YB[1] - .1, YA[1], ZC) - pockets(ZC))


def idler_gear():
    b = Part() + gear(M2, Z4, PH4, *YB, ZI) + rod(9.2, 54.9, 64, 0, ZI)
    b -= [Pos(0, 0, ZI) * Rot(0, 60 * i, 0) * rod(5, 47, 56, 0, 16.2) for i in range(6)]
    return one(b - pockets(ZI))


# ---------------------------------------------------------------- rotor
def blade_section(r):
    """Section in the plane at the distance r from the axis: local x = direction of motion, local y = towards the user."""
    beta = radians(BETA_HUB + (BETA_TIP - BETA_HUB) * (r - R_HUB) / (R_TIP - R_HUB))
    step, k, n, t = (ROT_Y[1] - ROT_Y[0]) / sin(beta) / 6, radians(CAMBER), 6, BLADE / 2
    mid, x, y = [], 0.0, 0.0
    for i in range(n + 1):                                                     # from the outlet edge in front to the inlet edge behind: steep first, flatter later
        a = beta + k * (1 - 2 * i / n)
        mid.append((x, y, a))
        x, y = x + step * cos(a - k / n), y + step * sin(a - k / n)
    cx, cy = (mid[0][0] + mid[-1][0]) / 2, (mid[0][1] + mid[-1][1]) / 2
    side = lambda s: [(px - cx - s * t * sin(a), -(py - cy + s * t * cos(a))) for px, py, a in mid]
    up, lo = side(1), side(-1)
    plane = Plane(origin=(r, sum(ROT_Y) / 2, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0))
    return plane * make_face([Spline(*up), Line(up[-1], lo[-1]), Spline(*lo[::-1]), Line(lo[0], up[0])])


def rotor():
    """Turns counterclockwise, as the user sees it, and blows towards the user. The pinion is part of it, so no joint has to carry the torque."""
    blade = Part() + loft([blade_section(r) for r in (19.6, 41, 62, 84)])
    blade = blade & (Part() + rod(R_TIP, *ROT_Y) - rod(R_HUB - 1.2, 0, 60))
    b = Part() + rod(R_HUB, *ROT_Y) - rod(R_HUB - 2, ROT_Y[0] + 2, 41)
    b += [rod(8.6, 14, 42), cone(8.6, 11, 39.6, 42), rod(11, 41.9, 47.5)] + [Rot(0, 120 * i, 0) * block(8, R_HUB - 1, 15, 30, -.8, .8) for i in range(3)]
    b += [Rot(0, 360 / N_BLADE * i, 0) * blade for i in range(N_BLADE)]
    b = Pos(0, 0, H) * b
    b += gear(M2, Z5, PH5, 47.4, 55.5, H)
    b -= [rod(6.55, 11, 24, 0, H), rod(5.5, 23, 52, 0, H), rod(6.55, 51.5, 56, 0, H), cone(7.3, 6.55, 14, 14.75, 0, H)]
    return one(b)


def rotor_spacer():
    return one(Part() + rod(3.6, 24, 51.5, 0, H) - rod(2.65, 23, 52, 0, H))


# ---------------------------------------------------------------- crank and handle
KX, KZ = R_KNOB * cos(radians(KNOB_ANGLE)), R_KNOB * sin(radians(KNOB_ANGLE))


def crank_disc():
    y0, y1 = -12.0, -2.5
    b = rod(R_DISC, y0, y1)
    b = Part() + chamfer(b.edges().filter_by_position(Axis.Y, y0 - .01, y0 + .01), 1.5)
    b -= rod(R_DISC - 2.2, y0 + 1.6, y1 + 1)
    b += [rod(12, y0 + 1, y1), rod(8.6, y1 - 1, 3.5), rod(9, y0 + 1, y1, KX, KZ)]
    b += [Rot(0, -KNOB_ANGLE - 60 * i, 0) * block(10, R_DISC - 1.5, y0 + 1, y1 - 1.5, -.8, .8) for i in range(6)]   # ribs carry the knob into hub and rim
    b -= [hexa(12.3, -3.5, 4), rod(2.75, -20, 0), rod(4.75, -13, -6.5), cone(5.35, 4.75, -12, -11.4)]
    b -= [rod(2.65, -13, 0, KX, KZ), hexa(8.15, -7.5, 0, KX, KZ)]
    a0, a1, r = 268, 214, R_KNOB                                               # arrow: clockwise, as the user sees it
    p = lambda q, t: (q * cos(radians(t)), q * sin(radians(t)))
    o, i = r + 1.1, r - 1.1
    arc = make_face([ThreePointArc(p(o, a0), p(o, (a0 + a1) / 2), p(o, a1)), Line(p(o, a1), p(i, a1)), ThreePointArc(p(i, a1), p(i, (a0 + a1) / 2), p(i, a0)), Line(p(i, a0), p(o, a0))])
    b -= prism(arc + make_face(Polyline(p(r + 4, a1 + .5), p(r, a1 - 8), p(r - 4, a1 + .5), close=True)), y0 - 1, y0 + .6)
    return one(b)


def knob():
    y0, y1 = -48.3, -12.6
    side = [(9.6, y1 - .8), (8.6, y1 - 12), (8.9, y0 + 12), (10, y0 + 2.6)]
    b = make_face([Line((0, y1), (8.8, y1)), Line((8.8, y1), side[0]), Spline(*side), Line(side[-1], (7.6, y0)), Line((7.6, y0), (0, y0)), Line((0, y0), (0, y1))])
    b = Part() + Pos(KX, 0, KZ) * revolve(Plane.XY * b, Axis.Y)
    b -= [rod(2.75, -60, 0, KX, KZ), rod(4.9, -60, -42.0, KX, KZ), rod(5.3, -15.8, -12, KX, KZ)]
    return one(b)


def handle():
    # z, width, depth, middle y, corner radius
    secs = [(NECK_Z, 2 * NECK_W, DEPTH, DEPTH / 2, 2.2), (-84, 32.6, 48, 39.5, 10), (-106, 31, 38, 44, 13.5), (-138, 32, 40, 44, 14), (-168, 34, 43, 44, 15)]
    place = lambda z, w, d, y, r: Plane(origin=(0, y, z)) * RectangleRounded(w, d, r)
    b = Part() + loft([place(*s) for s in secs])
    b += loft([place(*secs[-1]), place(-170, 30, 39, 44, 13)], ruled=True)
    b += [block(-16.1, 16.1, 1.9, 57.8, NECK_Z - 1, -52.5), block(-13, 13, 6, 16, -53, -20.5)]
    b -= [rod(2.25, 5, 17, x, z) for x, z in both(*SCREW_H)]
    for x, z in both(*SCREW_N):
        b -= [rod(1.75, 42, 60, x, z), hexa(5.7, 48, 50.7, x, z, 30), block(x - 2.85, x + 2.85, 48, 50.7, z, -50)]
    return one(b)


# ---------------------------------------------------------------- bought parts, threads as plain cylinders
def bearing(d, outer, b, y, x=0, z=0):
    return one(Part() + rod(outer / 2, y, y + b, x, z) - rod(d / 2, y - 1, y + b + 1, x, z))


def cap_screw(d, length, seat, x, z, head_front):
    """ISO 4762. seat = y of the face under the head, head_front = the head looks at the user."""
    head, key = {3: (5.5, 2.5), 4: (7, 3), 5: (8.5, 4)}[d]
    if head_front:
        b = Part() + rod(head / 2, seat - d, seat, x, z) + rod(d / 2, seat - .1, seat + length, x, z) - hexa(key, seat - d - 1, seat - d / 2, x, z)
    else:
        b = Part() + rod(head / 2, seat, seat + d, x, z) + rod(d / 2, seat - length, seat + .1, x, z) - hexa(key, seat + d / 2, seat + d + 1, x, z)
    return one(b)


def nut(d, h, y, x, z, turn=0):
    return one(Part() + hexa({3: 5.5, 4: 7, 5: 8}[d], y, y + h, x, z, turn) - rod(d / 2, y - 1, y + h + 1, x, z))


def top_screw():
    """ISO 10642 M3x8, sunk head flush with the ring."""
    top = R_RING - .05
    head = Pos(0, SCREW_T, H) * Solid.make_cone(1.5, 3.0, 1.5, Plane((0, 0, top - 1.5)))
    return one(Part() + upright(1.5, top - 8, top - 1.45) + head - Pos(0, SCREW_T, H + top - .5) * extrude(RegularPolygon(2 / sqrt(3), 6), 2))


def top_nut():
    return one(Pos(0, SCREW_T, H + 79.2) * (extrude(RegularPolygon(5.5 / sqrt(3), 6, rotation=30), 2.4) - Pos(0, 0, 1.2) * Cylinder(1.5, 5)))


MADE = {f.__name__: f for f in (front_shell, rear_shell, gear_plate, crank_gear, step_gear, idler_gear, rotor, rotor_spacer, crank_disc, knob, handle)}
BOUGHT = {"bearing_6802_1": (bearing, 15, 24, 5, 3.5), "bearing_6802_2": (bearing, 15, 24, 5, 59),
          "bearing_695_1": (bearing, 5, 13, 4, 49.7, 0, ZC), "bearing_695_2": (bearing, 5, 13, 4, 58.4, 0, ZC),
          "bearing_695_3": (bearing, 5, 13, 4, 49.7, 0, ZI), "bearing_695_4": (bearing, 5, 13, 4, 58.4, 0, ZI),
          "bearing_695_5": (bearing, 5, 13, 4, 20, 0, H), "bearing_695_6": (bearing, 5, 13, 4, 51.5, 0, H),
          "pin_5x20_1": (rod, 2.5, 45.8, 65.8, 0, ZC), "pin_5x20_2": (rod, 2.5, 45.8, 65.8, 0, ZI),
          "screw_M5x50_rotor": (cap_screw, 5, 50, 61.8, 0, H, False), "locknut_M5_rotor": (nut, 5, 5, 15, 0, H),
          "screw_M5x60_crank": (cap_screw, 5, 60, -6.5, 0, 0, True), "locknut_M5_crank": (nut, 5, 5, 47.7, 0, 0),
          "screw_M5x40_knob": (cap_screw, 5, 40, -42.3, KX, KZ, True), "locknut_M5_knob": (nut, 5, 5, -7.5, KX, KZ), "thin_nut_M5_knob": (nut, 5, 2.7, -14.7, KX, KZ)}
for i in (1, 2):
    h, p, w, n = (both(*s)[i - 1] for s in (SCREW_H, SCREW_P, SCREW_W, SCREW_N))
    BOUGHT |= {f"screw_M4x16_handle_{i}": (cap_screw, 4, 16, 16, *h, False), f"nut_M4_handle_{i}": (nut, 4, 3.2, .2, *h),
               f"screw_M3x10_plate_{i}": (cap_screw, 3, 10, PLATE[0], *p, True), f"nut_M3_plate_{i}": (nut, 3, 2.4, 50.1, *p),
               f"screw_M3x20_waist_{i}": (cap_screw, 3, 20, 58, *w, False), f"nut_M3_waist_{i}": (nut, 3, 2.4, 38.6, *w),
               f"screw_M3x16_neck_{i}": (cap_screw, 3, 16, 62, *n, False), f"nut_M3_neck_{i}": (nut, 3, 2.4, 48.2, *n, 30)}
BOUGHT |= {"screw_M3x8_top": (top_screw,), "nut_M3_top": (top_nut,)}


def main():
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts")
    os.makedirs(folder, exist_ok=True)
    for name in sys.argv[1:] or [*MADE, *BOUGHT]:
        t = time.time()
        p = MADE[name]() if name in MADE else BOUGHT[name][0](*BOUGHT[name][1:])
        if not p.is_valid:
            raise SystemExit(f"{name}: the body is not valid")
        p.label = name
        export_step(p, os.path.join(folder, name + ".step"))
        b = p.bounding_box().size
        print(f"{name:22s} {b.X:6.1f} x {b.Y:5.1f} x {b.Z:6.1f} mm  {p.volume / 1000:7.2f} cm3  {time.time() - t:4.1f} s", flush=True)


if __name__ == "__main__":
    main()
