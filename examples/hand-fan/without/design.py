"""Hand-cranked breeze blower - build123d source.   Writes parts/*.step (mm, z up, assembled).

Global frame: air leaves towards -y (the user), crank on +x (user's right), grip points down (-z).
Everything except the grip is modelled in a local frame (u, v, w) = (y, z, x): sketches lie in the
side view as seen from the crank side, extrusion runs along the shafts. to_world() maps back.
"""
from math import acos, asin, atan, atan2, cos, degrees, hypot, pi, radians, sin, sqrt, tan
from pathlib import Path
from build123d import *

# ---------------------------------------------------------------- parameters
M, Z_BIG, Z_PIN = 1.0, 61, 17            # both stages: 61/17 -> 12.9 : 1 in total
A = M * (Z_BIG + Z_PIN) / 2 + 0.12       # centre distance incl. running clearance
THIN = 0.08                              # tooth thinning per gear (backlash)
C = (0.0, 0.0)                           # fan axis
CK = 42.0                                # fan axis to crank axis
K = (CK * cos(radians(-45)), CK * sin(radians(-45)))
_a = radians(-45) + acos(CK / 2 / A)
L = (A * cos(_a), A * sin(_a))           # layshaft axis

R_FAN, R_IN, N_BLADE, T_BLADE = 58.0, 47.0, 36, 1.2
WALL = 8.0                               # scroll wall, thick enough to hide screws and nuts
MOUTH, FLOOR = -104.0, 37.0              # nozzle mouth position, nozzle floor height
R0, GROW = 64.0, 30.0                    # scroll: start radius, growth per turn
TH0 = 180 - degrees(asin(FLOOR / R0))    # scroll starts at the tongue
XL, XR, BACK = -24.0, 24.0, 20.0         # housing rims, inner face of the back wall
XCOV, XFACE = -28.0, 51.5                # outer faces: intake cover, gear cover
CC, RC = (8.0, 1.0), 78.0                # gear cover: centre, outer radius
CRANK = 50.0                             # crank radius
ROD, BRG = 5.0, 10.1                     # rod diameter, pocket for MR105 (5x10x4)
GAP_IN, N_VANE, T_VANE = 3.8, 8, 1.6     # intake slot width, outlet vanes
PAD_Y, PAD_Z, GRIP_X = 4.0, -88.0, -2.0  # grip position, joint plane

# ---------------------------------------------------------------- helpers
def prism(face, w0, w1):
    return Pos(0, 0, w0) * extrude(face, w1 - w0)

def cyl(p, r, w0, w1):
    return Pos(p[0], p[1], (w0 + w1) / 2) * Cylinder(r, w1 - w0)

def cone(p, r0, r1, w0, w1):
    return Pos(p[0], p[1], (w0 + w1) / 2) * Cone(r0, r1, w1 - w0)

def hexa(p, af, w0, w1, rot=0):
    return prism(Pos(*p) * RegularPolygon(af / 2, 6, major_radius=False, rotation=rot), w0, w1)

def to_world(s):
    return Plane.YZ.location * s

def polar(r, deg):
    return (r * cos(radians(deg)), r * sin(radians(deg)))

def gear(z, phase, w0, w1):
    """Involute spur gear, 20 deg, one tooth centred on `phase` (deg)."""
    r, rb, ra, rf = M * z / 2, M * z / 2 * cos(radians(20)), M * (z / 2 + 1), M * (z / 2 - 1.25)
    inv = lambda a: tan(a) - a
    half = (pi * M / 2 - THIN) / 2 / r + inv(radians(20))
    r_lo = max(rb, rf)
    ang = lambda q: half - inv(acos(min(1, rb / q)))
    rs = [r_lo + (ra - r_lo) * (i / 5) ** 1.5 for i in range(6)]
    p = lambda q, t: (q * cos(t), q * sin(t))
    edges, step = [], 2 * pi / z
    for i in range(z):
        c = radians(phase) + i * step
        up = [p(q, c - ang(q)) for q in rs]
        dn = [p(q, c + ang(q)) for q in reversed(rs)]
        edges += [Spline(*up), ThreePointArc(up[-1], p(ra, c), dn[0]), Spline(*dn)]
        a0, a1 = c + ang(r_lo), c + step - ang(r_lo)
        s, e = p(rf, a0), p(rf, a1)
        if r_lo > rf + 1e-6:
            edges += [Line(dn[-1], s), Line(e, p(r_lo, a1))]
        edges.append(ThreePointArc(s, p(rf, (a0 + a1) / 2), e))
    return prism(make_face(Wire(edges)), w0, w1)

def scroll_r(deg):                       # deg runs TH0 (tongue) .. 450 (top)
    return R0 + GROW * (deg - TH0) / 360

TOP = scroll_r(450)
SLOPE = GROW / (2 * pi) / TOP

def flow(d):
    """Side view of the air path, grown by d."""
    f = FLOOR - d
    t0 = 180 - degrees(asin(f / (R0 + d)))
    pts = [polar(scroll_r(t) + d, t) for t in [t0 + (450 - t0) * i / 30 for i in range(31)]]
    scroll = make_face([Spline(*pts), Line(pts[-1], pts[0])])
    nozzle = make_face(Polyline((0, TOP + d), (MOUTH, TOP + d - SLOPE * MOUTH), (MOUTH, f),
                                (pts[0][0] + 2, f), (0, 20), close=True))
    return scroll + nozzle

def corner(solid, u, v, tol, r, w=None):
    """Fillet the shaft-parallel edge nearest to (u, v)."""
    es = [e for e in solid.edges().filter_by(Axis.Z)]
    e = min(es, key=lambda e: hypot(e.center().X - u, e.center().Y - v))
    assert hypot(e.center().X - u, e.center().Y - v) < tol, "edge not found"
    return fillet(e, r)

def screw(p, d, length, seat, direction, head="socket"):
    """Screw along w. `seat` = head contact face (socket) or head top face (countersunk)."""
    k, dk, s = {5: (5, 8.5, 4), 3: (3, 5.5, 2.5)}[d]
    if head == "csk":
        b = Cone(d / 2, 3.0, 1.7).moved(Location((0, 0, -0.85))) + Pos(0, 0, -length / 2) * Cylinder(d / 2, length)
        b -= Pos(0, 0, -1.2) * extrude(RegularPolygon(1.0, 6, major_radius=False), 2)
    else:
        b = Pos(0, 0, k / 2) * Cylinder(dk / 2, k) + Pos(0, 0, -length / 2) * Cylinder(d / 2, length)
        b -= Pos(0, 0, k / 2) * extrude(RegularPolygon(s / 2, 6, major_radius=False), k)
    if direction > 0:                    # screw points towards +w
        b = Rot(180, 0, 0) * b
    return Pos(p[0], p[1], seat) * b

def nut(p, d, w0, rot=0):
    m, af = {5: (4.7, 8), 3: (2.4, 5.5)}[d]
    return hexa(p, af, w0, w0 + m, rot) - cyl(p, d / 2, w0 - 1, w0 + m + 1)

def bearing(p, di, da, b, w0):
    t = (da - di) / 2
    s = cyl(p, da / 2, w0, w0 + b) - cyl(p, di / 2, w0 - 1, w0 + b + 1)
    for w in (w0, w0 + b - 0.3):         # shields sit slightly back
        s -= cyl(p, da / 2 - 0.25 * t, w, w + 0.3) - cyl(p, di / 2 + 0.25 * t, w, w + 0.3)
    return s

parts, colors = {}, {}
def add(name, solid, color, world=False):
    s = solid if world else to_world(solid)
    ss = s.solids()
    assert len(ss) == 1 and ss[0].is_valid, f"{name}: {len(ss)} solids"
    s = ss[0]
    s.label, s.color = name, Color(color)
    parts[name] = s

SHELL, DARK, ACCENT, STEEL = 0xF2EFE8, 0x2F3E46, 0xF08A4B, 0xB8BCC0

# ---------------------------------------------------------------- outline shared by housing and intake cover
def outline(w0, w1):
    pad = Pos(PAD_Y, (PAD_Z - 60) / 2) * Rectangle(50, -60 - PAD_Z)
    b = prism(flow(WALL) + pad, w0, w1)
    b = corner(b, -65, 27, 12, 12)                          # hollow under the nozzle
    for u in (PAD_Y - 25, PAD_Y + 25):                      # drum blends into the neck
        b = corner(b, u, -sqrt(max(0, 82 ** 2 - u ** 2)), 6, 9)
    b = corner(b, MOUTH, TOP + WALL - SLOPE * MOUTH, 3, 4)
    b = corner(b, MOUTH, FLOOR - WALL, 3, 4)
    return b

# ---------------------------------------------------------------- housing
cover_screws = [(*polar(scroll_r(t) + 3.6, t), t) for t in (205, 318, 380, 432)]
cover_screws += [(-78, TOP + 78 * SLOPE + 3.6, 90), (-78, FLOOR - 3.6, 270)]
gear_screws = [(CC[0] + 70 * a, CC[1] + 70 * b) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))]

housing = outline(XL, XR)
housing = chamfer(housing.faces().sort_by(Axis.Z)[-1].outer_wire().edges(), 1.5)
cavity = corner(prism(flow(0), XL - 1, BACK), -52.6, FLOOR, 4, 3)    # rounded tongue
housing -= cavity
mouth_h = TOP - SLOPE * MOUTH - FLOOR
pitch = (mouth_h + T_VANE) / (N_VANE + 1)                            # slot = pitch - T_VANE
for i in range(1, N_VANE + 1):
    v = FLOOR + i * pitch - T_VANE / 2
    housing += prism(Pos(MOUTH + 9.5, v) * SlotOverall(17, T_VANE), XL, BACK + 0.5)
for w in (XL, -3.0):                                                 # tie bars keep the vanes apart
    housing += prism(Pos(MOUTH + 9.5, FLOOR + mouth_h / 2) * Rectangle(3, mouth_h + 1), w, w + 2)
for p in (K, L):
    housing += cyl(p, 6, 17, BACK + 0.5)
for p in gear_screws:
    housing += cyl(p, 4.7, 17, BACK + 0.5)
housing -= cyl(C, 11, 10, 30)                                        # fan pinion passes here
for p in (K, L):                                                     # pin sockets; relief for outer rings
    housing -= cyl(p, ROD / 2 + 0.05, 18, 30)
    housing -= cyl(p, 6, XR - 0.8, 30) - cyl(p, 3.6, 0, 31)
for p in gear_screws:
    housing -= cyl(p, 1.7, 10, 30) + hexa(p, 5.6, 16, 19.6)
housing -= cyl(CC, 76.6, 22.6, 30) - cyl(CC, 74.8, 0, 31)            # locating groove for gear cover
for u, v, t in cover_screws:
    housing -= cyl((u, v), 1.7, XL - 1, -14.5)
    # nut slides in from the air side
    housing -= prism(Pos(u, v) * Rot(0, 0, t) * Pos(-1.55, 0) * Rectangle(9.5, 5.7), -20.2, -17.5)
# spigot for the grip, 45 deg underside so it prints without support
sp = Plane.XZ * make_face(Polyline((-20, PAD_Z + 1), (20, PAD_Z + 1), (20, PAD_Z), (6, PAD_Z - 14), (-20, PAD_Z - 14), close=True))
spigot = Pos(0, PAD_Y + 14, 0) * extrude(sp, 28)
housing = Plane.YZ.location.inverse() * (to_world(housing) + spigot)
GX = -8.0                                                            # grip screw position (global x)
nut_z = -84.0
housing -= prism(Pos(PAD_Y, nut_z + 2.45) * Rectangle(8.2, 4.9), XL - 1, GX)
housing -= hexa((0, 0), 8.2, 0, 4.9, rot=30).moved(Location((PAD_Y, nut_z + 4.9, GX), (90, 0, 0)))
housing = Plane.YZ.location.inverse() * (to_world(housing) - Pos(GX, PAD_Y, -91.5) * Cylinder(2.75, 27))
add("housing", housing, SHELL)

# ---------------------------------------------------------------- intake cover with finger-safe grille
cover = outline(XCOV, XL)
cover = chamfer(cover.faces().sort_by(Axis.Z)[0].outer_wire().edges(), 2.5)
ro = 9 + 7 * GAP_IN + 6 * T_VANE                                     # intake radius
cover += cyl(C, ro + 1.4, XL, -21.8) - cyl(C, ro, XL - 1, 0)            # short intake lip
lipring = prism(flow(-0.3), XL, -22.4) - prism(flow(-1.8), XL - 1, -20)
lipring -= Pos(MOUTH, 60, XL) * Box(44, 200, 20)
cover += lipring
cover -= cyl(C, ro, XCOV - 1, XL)
for i in range(6):
    r = 9 + GAP_IN + i * (GAP_IN + T_VANE)
    cover += cyl(C, r + T_VANE, XCOV, XL) - cyl(C, r, XCOV - 1, XL + 1)
for i in range(12):
    r0 = 7 if i % 2 == 0 else 24
    cover += prism(Rot(0, 0, 30 * i + 15) * Pos((r0 + ro + 0.5) / 2, 0) * Rectangle(ro + 0.5 - r0, 2.0), XCOV, XL)
cover += cyl(C, 9, XCOV, XL) + cone(C, 9, 5.5, XL, -18) + cyl(C, 3.6, -18, -16.3)
cover -= cyl(C, ROD / 2 + 0.05, -25, 0)
for u, v, _ in cover_screws:
    cover -= cyl((u, v), 1.7, XCOV - 1, 0) + cone((u, v), 3.25, 1.65, XCOV, XCOV + 1.8)
add("intake_cover", cover, SHELL)

# ---------------------------------------------------------------- fan wheel (forward-curved blades)
def blade():
    n, pts, th = 14, [], 0.0
    for i in range(n + 1):
        r = R_IN + (R_FAN + 1 - R_IN) * i / n
        beta = radians(120 - 85 * i / n)                              # blade angle to direction of rotation
        pts.append((r, th, beta))
        th += (R_FAN + 1 - R_IN) / n / tan(beta) / r
    a, b = [], []
    for r, t, beta in pts:
        d = t + pi / 2 - beta                                         # direction of travel
        x, y, h = r * cos(t), r * sin(t), T_BLADE / 2
        a.append((x - h * sin(d), y + h * cos(d)))
        b.append((x + h * sin(d), y - h * cos(d)))
    return make_face([Spline(*a), Line(a[-1], b[-1]), Spline(*reversed(b)), Line(b[0], a[0])])

JOINT = 15.5                                                          # fan wheel / pinion joint
fan = cyl(C, R_FAN, 13.5, JOINT)
bl = (prism(blade(), -20.4, 14) & cyl(C, R_FAN - 0.3, -30, 30)).solid()   # just inside the rim: clean booleans
fan += [Rot(0, 0, 360 / N_BLADE * i) * bl for i in range(N_BLADE)]
fan += cyl(C, R_FAN, -21.5, -19.9) - cyl(C, 48.4, -30, 0)
fan += cyl(C, 17, 10, JOINT) + cone(C, 7.5, 10, -16, 10)
fan -= cyl(C, 3.1, -30, 30) + cyl(C, BRG / 2, -30, -12)
fan_screws = [polar(13.2, a) for a in (90, 210, 330)]
for p in fan_screws:
    fan -= cyl(p, 1.65, 0, 30) + hexa(p, 5.6, 0, 11.4, rot=degrees(atan(p[1] / p[0])) if abs(p[0]) > 1 else 90)
add("fan_wheel", fan, ACCENT)

dirLC = degrees(_a)                                                   # C -> L
dirKL = degrees(atan2(L[1] - K[1], L[0] - K[0]))   # K -> L
pinion = gear(Z_PIN, dirLC + 180 / Z_PIN, JOINT, 41) + cyl(C, 17, JOINT, 18.5)
pinion -= cyl(C, 3.1, 0, 60) + cyl(C, BRG / 2, 37, 60)
for p in fan_screws:
    pinion -= cyl(p, 1.65, 0, 30) + cone(p, 1.65, 3.2, 16.9, 18.5)
add("fan_pinion", pinion, DARK)

# ---------------------------------------------------------------- layshaft and crank gear
lay = Pos(*L, 0) * (gear(Z_BIG, dirLC + 180, 34.6, 41) + gear(Z_PIN, dirKL + 180, 24.6, 35))
lay -= cyl(L, 3.1, 0, 60) + cyl(L, BRG / 2, 37, 60) + cyl(L, BRG / 2, 0, 28.1)
add("double_gear", lay, DARK)

J_END = 62.0
flat = Pos(*K) * (Circle(5.95) & Rectangle(20, 9))
cg = Pos(*K, 0) * gear(Z_BIG, dirKL + 180 / Z_BIG, 24.6, 33.6)
cg += cyl(K, 6.9, 33, 42) + cyl(K, 5.95, 42, 53.0) + prism(flat, 52.5, J_END)
cg -= cyl(K, BRG / 2, 0, 28.1) + hexa(K, 8.2, 28, 36.3) + cyl(K, 2.75, 30, 80)
add("crank_gear", cg, DARK)

# ---------------------------------------------------------------- gear cover
gc = cyl(CC, RC, XR, XFACE)
gc = chamfer(gc.faces().sort_by(Axis.Z)[-1].edges(), 4)
gc -= cyl(CC, RC - 3, 0, 44.5) + cone(CC, RC - 3, RC - 7, 44.5, 48.5)
gc += cyl(CC, 76.4, 22.8, XR + 0.5) - cyl(CC, 75, 0, 30)              # locating rim
body = cyl(K, 18, 42, 49)
for p in (C, L):
    body += cyl(p, 6, 42.2, 49) + cyl(p, 3.6, 41.2, 43)
for p in gear_screws:
    body += cyl(p, 4.7, XR, 49)
    q = (CC[0] + (p[0] - CC[0]) * 74.5 / 70, CC[1] + (p[1] - CC[1]) * 74.5 / 70)
    body += Pos((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 36.5) * Rot(0, 0, 0 if abs(p[1] - CC[1]) < 1 else 90) * Box(5.5, 7, 25)
gc += body
gc -= cyl(K, 14.05, 0, 50) + cyl(K, 11, 0, 60)
for p in (C, L):
    gc -= cyl(p, ROD / 2 + 0.05, 0, 48.7)
for p in gear_screws:
    gc -= cyl(p, 1.7, 0, 60) + cyl(p, 3.1, 47.2, 60)
# engraved arrow: turning direction
arc = make_face([ThreePointArc(polar(62, 100), polar(62, 125), polar(62, 150)), Line(polar(62, 150), polar(59, 150)),
                 ThreePointArc(polar(59, 150), polar(59, 125), polar(59, 100)), Line(polar(59, 100), polar(62, 100))])
head = make_face(Polyline(polar(65.5, 150), polar(55.5, 150), polar(60.8, 160), close=True))
gc -= Pos(*CC, 0) * prism(arc + head, XFACE - 0.6, XFACE + 1)
add("gear_cover", gc, DARK)

# ---------------------------------------------------------------- crank
UP = 60                                                               # drawn crank position (deg)
P = (K[0] + CRANK * cos(radians(UP)), K[1] + CRANK * sin(radians(UP)))
ARM0, ARM1, SEAT = 53.3, 62.3, 65.5
mid = Pos((K[0] + P[0]) / 2, (K[1] + P[1]) / 2) * Rot(0, 0, UP)
web = make_face(Polyline(*[(x, y) for x, y in ((-CRANK / 2, -13), (CRANK / 2, -10), (CRANK / 2, 10), (-CRANK / 2, 13))], close=True))
arm = prism(Pos(*K) * Circle(14) + Pos(*P) * Circle(11) + mid * web, ARM0, ARM1)
arm = chamfer(arm.faces().sort_by(Axis.Z)[-1].outer_wire().edges(), 2)
arm += cone(K, 11.5, 8.5, ARM1 - 0.5, 71) + cyl(P, 5, ARM1 - 1, 93)
flat_in = Pos(*K) * (Circle(6.1) & Rectangle(20, 9.2))
arm -= prism(flat_in, 50, 62.5) + cyl(K, 2.75, 50, 80) + cyl(K, 4.6, SEAT, 80)
arm -= cyl(P, 2.75, 50, 100) + hexa(P, 8.2, 50, 58.3)
add("crank_arm", arm, SHELL)
add("spacer_ring", cyl(K, 8, 50, ARM0) - cyl(K, 6.1, 40, 60), DARK)

prof = make_face([Polyline((5.25, 62.8), (9.5, 62.8), (11, 64.5)),
                  Spline((11, 64.5), (12.3, 78), (12.5, 90), (11, 98.5)),
                  Polyline((11, 98.5), (9.5, 100.5), (8.2, 100.5), (8.2, 92.6), (5.25, 92.6), (5.25, 62.8))])
knob = Pos(*P, 0) * revolve(Plane.XZ * prof, Axis.Z)
add("crank_knob", knob, ACCENT)

# ---------------------------------------------------------------- grip and end cap (global frame)
def sec(z, x, y, r):
    return Pos(GRIP_X, PAD_Y, z) * RectangleRounded(x, y, r)
Z0 = -205.0
grip = loft([sec(Z0, 34, 41, 15.5), sec(-188, 31.5, 38, 15), sec(-155, 33.5, 41, 16), sec(-122, 32, 38, 15),
             sec(-106, 37, 40, 12), sec(PAD_Z - 0.1, 51, 49, 3)])
grip = chamfer(grip.faces().sort_by(Axis.Z)[0].edges(), 2)
c = 0.25
so = Plane.XZ * make_face(Polyline((-20 - c, PAD_Z + 1), (20 + c, PAD_Z + 1), (20 + c, PAD_Z), (6 + c, PAD_Z - 14.4), (-20 - c, PAD_Z - 14.4), close=True))
grip -= Pos(0, PAD_Y + 14 + c, 0) * extrude(so, 28 + 2 * c)
SEAT_Z = -139.0                                                       # M5x60 head
gp = lambda r, z0, z1: Pos(GX, PAD_Y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)
BX = GRIP_X                                                           # key bore, wide enough to reach the screw
grip -= gp(2.75, SEAT_Z - 1, -90) + gp(4.75, SEAT_Z - 7, SEAT_Z)
grip -= Pos(BX - 2, PAD_Y, (Z0 - 1 + SEAT_Z - 6.5) / 2) * Cylinder(9.5, SEAT_Z - 6.5 - Z0 + 1)
grip -= Pos(BX - 2, PAD_Y, SEAT_Z - 6.5 + 2.3) * Cone(9.5, 4.9, 4.6)
CAPC = (BX - 2, PAD_Y)
grip -= Pos(*CAPC, Z0 + 1.25) * Cone(12.05, 9.55, 2.5)
add("grip", grip, ACCENT, world=True)
cap = Pos(*CAPC, Z0 + 1.25) * Cone(11.9, 9.4, 2.5) + Pos(*CAPC, Z0 + 5.5) * (Cylinder(9.4, 7) - Cylinder(7.4, 7))
for a in range(4):                                                    # crush ribs give the press fit
    cap += Pos(*CAPC, Z0 + 5.5) * Rot(0, 0, 90 * a + 45) * Pos(9.2, 0, 0) * Cylinder(0.28, 6)
cap -= Pos(CAPC[0], CAPC[1] - 11.9, Z0) * Box(6, 2.4, 2)              # notch for prying
add("grip_cap", cap, DARK, world=True)

# ---------------------------------------------------------------- bought parts
add("rod_5x73_fan", cyl(C, 2.5, -24.7, 48.3), STEEL)
add("rod_5x30_double_gear", cyl(L, 2.5, 18.3, 48.3), STEEL)
add("pin_5x10_crank", cyl(K, 2.5, 18.1, 28.1), STEEL)
for n, p, w in (("fan_1", C, -16), ("fan_2", C, 37), ("double_gear_1", L, 24.1), ("double_gear_2", L, 37), ("crank", K, 24.1)):
    add(f"bearing_MR105ZZ_{n}", bearing(p, 5, 10, 4, w), STEEL)
add("bearing_6001ZZ_crank", bearing(K, 12, 28, 8, 42), STEEL)
add("screw_M5x35_crank", screw(K, 5, 35, SEAT, -1), STEEL)
add("nut_M5_crank", nut(K, 5, 31.6), STEEL)
add("washer_M5x15_knob", cyl(P, 7.5, 93, 94.2) - cyl(P, 2.65, 90, 99), STEEL)
add("screw_M5x40_knob", screw(P, 5, 40, 94.2, -1), STEEL)
add("nut_M5_knob", nut(P, 5, 53.6), STEEL)
for i, p in enumerate(gear_screws, 1):
    add(f"screw_M3x30_gear_cover_{i}", screw(p, 3, 30, 47.2, -1), STEEL)
    add(f"nut_M3_gear_cover_{i}", nut(p, 3, 17.2), STEEL)
for i, (u, v, t) in enumerate(cover_screws, 1):
    add(f"screw_M3x12_csk_intake_cover_{i}", screw((u, v), 3, 12, XCOV, 1, "csk"), STEEL)
    add(f"nut_M3_intake_cover_{i}", nut((u, v), 3, -20.1, rot=t), STEEL)
for i, p in enumerate(fan_screws, 1):
    add(f"screw_M3x10_csk_fan_{i}", screw(p, 3, 10, 18.5, -1, "csk"), STEEL)
    add(f"nut_M3_fan_{i}", nut(p, 3, 9.0, rot=degrees(atan(p[1] / p[0])) if abs(p[0]) > 1 else 90), STEEL)
add("screw_M5x60_grip", Pos(GX, PAD_Y, SEAT_Z) * Rot(180, 0, 0) * screw((0, 0), 5, 60, 0, -1), STEEL, world=True)
add("nut_M5_grip", Pos(GX, PAD_Y, nut_z + 0.02) * nut((0, 0), 5, 0), STEEL, world=True)

# ---------------------------------------------------------------- export
if __name__ == "__main__":
    out = Path(__file__).parent / "parts"
    out.mkdir(exist_ok=True)
    for f in out.glob("*.step"):
        f.unlink()
    for name, s in parts.items():
        export_step(s, out / f"{name}.step")
        b = s.bounding_box()
        print(f"{name:36s} {b.size.X:6.1f} {b.size.Y:6.1f} {b.size.Z:6.1f}  {s.volume/1000:7.2f} cm3")
    print("slots: intake %.2f, outlet %.2f mm; ratio %.2f" % (GAP_IN, pitch - T_VANE, (Z_BIG / Z_PIN) ** 2))
