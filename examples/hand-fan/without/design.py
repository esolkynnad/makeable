"""Handkurbel-Ventilator, PETG, 0,4-mm-Düse.  build123d, mm, z nach oben.

Achsen: y = Drehachse. Wind bläst nach -y (zum Nutzer), Kurbel sitzt hinten (+y).
Lüfter- und Kurbelachse liegen beide auf x=z=0, die Zwischenwelle bei z=-30.
Übersetzung (47/13)^2 = 13,07 : 1, zwei gleiche Stirnradstufen, Modul 1.

Einzelne Teile: Namensteil anhängen, z. B. `design.py rotor haube`
Start: uv run --no-project --python 3.12 --with build123d python design.py
"""
import math
import sys
from pathlib import Path
from build123d import *

OUT = Path(__file__).resolve().parent / "parts"

# ---------------------------------------------------------------- Stellwerte
LAGER_LUFT = 0.05      # Durchmesserzugabe Lagersitze; sitzt es zu stramm: 0.10-0.15
ZAHN_LUFT = 0.10       # Zahndickenabnahme je Rad, ergibt ca. 0,2 mm Flankenspiel
MOD, Z_G, Z_P, XV = 1.0, 47, 13, 0.30   # Profilverschiebung Ritzel +, Rad -
A = MOD * (Z_G + Z_P) / 2               # Achsabstand 30
KURBEL_R = 45.0
ROTOR_R, KORB_RI, KORB_RA = 74.0, 76.0, 78.4
Y_KORB = -43.0         # Vorderkante Korb
Y_HAUBE = 26.5         # Rückseite Getriebehaube
LAGE = 0.2             # Schichthöhe für die Brückenhilfen
CAP_R = 25.5           # Innenradius Haube
COLS = [(23.4, 19.6), (-23.4, 19.6), (23.4, -49.6), (-23.4, -49.6)]
GRIFF_Z = (-98.0, -168.0)               # Griffschrauben
LUGS = [(81 * math.cos(math.radians(a)), 81 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]


# ---------------------------------------------------------------- Helfer
def ex(face, y0, y1):
    """2D-Form (x,z) von y0 bis y1 extrudieren (y0 < y1)."""
    return extrude(Plane(origin=(0, y1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * face, amount=y1 - y0)


def cyl(r, y0, y1, x=0, z=0):
    return ex(Pos(x, z) * Circle(r), y0, y1)


def ring(ra, ri, y0, y1, x=0, z=0):
    return ex(Pos(x, z) * (Circle(ra) - Circle(ri)), y0, y1)


def cone(r0, r1, y0, y1, x=0, z=0):
    """Radius r0 bei y0, r1 bei y1."""
    return Pos(x, (y0 + y1) / 2, z) * Rot(-90, 0, 0) * Cone(r0, r1, y1 - y0)


def hexa(af, y0, y1, x=0, z=0):
    return ex(Pos(x, z) * RegularPolygon(af / 2, 6, major_radius=False), y0, y1)


def hull2(r):
    """Langloch-Umriss um Lüfter- und Zwischenachse."""
    return Circle(r) + Pos(0, -A) * Circle(r) + Pos(0, -A / 2) * Rectangle(2 * r, A)


def bridge(r_big, r_small, y, d, x=0, z=0):
    """Stützfreie Decke über einer Senkung: erst Streifen, dann Quadrat, dann Loch.
    y = Decke der Senkung, d = Druckrichtung (+1/-1) entlang y."""
    s = 2 * r_small
    a = (Pos(x, z) * Circle(r_big)) & (Pos(x, z) * Rectangle(s, 4 * r_big))
    b = Pos(x, z) * Rectangle(s, s)
    f = lambda sk, i: ex(sk, *sorted((y + d * i * LAGE, y + d * (i + 1) * LAGE)))
    return f(a, 0) + f(b, 1)


def zahnrad(z, x, phase):
    """Evolventen-Umriss, 20 Grad; ein Zahn zeigt auf `phase` (Grad)."""
    al = math.radians(20)
    inv = lambda t: math.tan(t) - t
    rp = MOD * z / 2
    rb = rp * math.cos(al)
    ra, rf = rp + MOD * (1 + x), rp - MOD * (1.25 - x)
    half = (MOD * (math.pi / 2 + 2 * x * math.tan(al)) - ZAHN_LUFT) / (2 * rp)
    psi = lambda r: half + inv(al) - inv(math.acos(min(1, rb / r)))
    r0 = max(rb, rf) + 0.02
    rs = [r0 + (ra - r0) * (i / 6) ** 1.3 for i in range(7)]
    P = lambda r, t: (r * math.cos(t), r * math.sin(t))
    edges = []
    for k in range(z):
        c = math.radians(phase) + 2 * math.pi * k / z
        n = c + 2 * math.pi / z
        up = [P(r, c - psi(r)) for r in rs]
        dn = [P(r, c + psi(r)) for r in reversed(rs)]
        f0, f1 = P(rf, c - psi(r0)), P(rf, c + psi(r0))
        edges += [Line(f0, up[0]), Spline(*up), ThreePointArc(up[-1], P(ra, c), dn[0]), Spline(*dn), Line(dn[-1], f1),
                  ThreePointArc(f1, P(rf, (c + n) / 2), P(rf, n - psi(r0)))]
    return make_face(Wire(edges))



# ---------------------------------------------------------------- Griff
def griff_voll():
    pts = [(8, -79), (13.5, -86), (15.2, -102), (16.5, -128), (15.2, -155), (15, -176), (9, -188)]
    with BuildPart() as p:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Spline(*pts)
                Polyline((9, -188), (0, -188), (0, -79), (8, -79))
            make_face()
        revolve(axis=Axis.Z)
    return p.part


def halb(vorn):
    return Pos(0, -50 if vorn else 50, -130) * Box(80, 100, 160)


# ---------------------------------------------------------------- Druckteile
def rahmen():
    """Korb, Gitter, Lagernase, Getriebeplatte, vordere Griffhälfte. Druck: Rückseite (y=0) aufs Bett."""
    b = ring(KORB_RA, KORB_RI, Y_KORB, 0)
    # Seitenfenster: zusätzlicher Ansaugquerschnitt, 8 mm breit
    n = 44
    wins = []
    for i in range(n):
        a = 360 * (i + 0.5) / n
        d = lambda t: abs((a - t + 180) % 360 - 180)
        if d(270) < 13 or min(d(t) for t in (45, 135, 225, 315)) < 6:
            continue
        wins.append(Rot(0, -a, 0) * Pos(77, -11.5, 0) * Box(8, 14, 8))
    b = b.cut(*wins)
    add = [ring(r + .8, r - .8, -4, 0) for r in (37.5, 47, 56.5, 66)]
    add += [Rot(0, -(360 * i / 12 + 15), 0) * Pos(52, -2, 0) * Box(50, 4, 2.4) for i in range(12)]
    add += [ex(hull2(28.6), -5.5, 0), cone(7.8, 11, -12, -5.5), cyl(7.8, -22, -5)]
    add += [cyl(4.5, -11.5, 0, x, z) for x, z in COLS]
    add += [cyl(4.5, Y_KORB, 0, x, z) - cyl(KORB_RI + .5, Y_KORB - 1, -4) for x, z in LUGS]
    add += [(Pos(0, 0, -72) * Cylinder(12, 36)) & (Pos(0, -10, -72) * Box(40, 20, 40)), griff_voll() & halb(True)]
    b = b.fuse(*add)
    cut = [ex(hull2(28.05) - hull2(25.35), -1, 0.1)]                       # Nut für Haubenrand
    cut += [cyl(5 + LAGER_LUFT / 2, -4.1, 1), bridge(5, 3.75, -4.1, -1), cyl(3.75, -18.1, -3),
            cyl(5 + LAGER_LUFT / 2, -23, -18)]                             # Lüfterlager
    cut += [cyl(5 + LAGER_LUFT / 2, -3, 1, 0, -A), bridge(5, 3.75, -3, -1, 0, -A), cyl(3.75, -4, -3.3, 0, -A)]  # Zwischenlager vorn
    cut += [cyl(1.35, -10.2, 1, x, z) for x, z in COLS]
    cut += [cyl(1.35, Y_KORB - 1, Y_KORB + 12, x, z) for x, z in LUGS]
    cut += [cyl(1.35, -12.5, 1, 0, z) for z in GRIFF_Z]
    return b.cut(*cut)


def griff_hinten():
    """Druck: ebene Seite (y=0) aufs Bett."""
    b = griff_voll() & halb(False)
    return b.cut(*[cyl(1.7, -1, 20, 0, z) for z in GRIFF_Z], *[cyl(3.2, 9, 20, 0, z) for z in GRIFF_Z])


def haube():
    """Getriebehaube mit Kurbellagern. Druck: Rückseite aufs Bett."""
    o = ex(hull2(CAP_R + 2.4), -0.9, Y_HAUBE)
    o = chamfer(o.faces().sort_by(Axis.Y)[-1].edges(), 1.5)
    b = o - ex(hull2(CAP_R), -2, Y_HAUBE - 3)
    b = b.fuse(*[cyl(4.5, 0, Y_HAUBE, x, z) for x, z in COLS],
               cyl(12.2, 13, Y_HAUBE), cyl(7.7, 18.2, Y_HAUBE, 0, -A))
    lag = 9.5 + LAGER_LUFT / 2
    cut = [cyl(lag, 12, 18), cyl(8, 17, 23.5), cyl(lag, 22.6, 28), bridge(9.5, 8, 22.6, -1),
           cyl(5 + LAGER_LUFT / 2, 17.5, 21.5, 0, -A), cyl(3.75, 21, 22.5, 0, -A)]
    for x, z in COLS:
        cut += [cyl(1.7, -1, 28, x, z), cone(1.7, 3.4, Y_HAUBE - 1.7, Y_HAUBE + .01, x, z)]
    return b.cut(*cut)


def ritzel():
    """Lüfterritzel. Druck: Sechskanttasche aufs Bett."""
    b = ex(zahnrad(Z_P, XV, -90), 1, 8) + cyl(2.6, 0, 1.1)
    return b.cut(cyl(1.6, -1, 9), hexa(5.7, 6, 9), bridge(2.85, 1.6, 6, -1))


def zwischenrad():
    """47er-Rad und 13er-Ritzel in einem Stück. Druck: großes Rad aufs Bett."""
    b = ex(Pos(0, -A) * zahnrad(Z_G, -XV, 90 + 180 / Z_G), 1, 8)
    b = b.fuse(ex(Pos(0, -A) * zahnrad(Z_P, XV, 90), 7.9, 17), cyl(2.6, 16.9, 17.5, 0, -A))
    cut = [cyl(1.5, 0, 18, 0, -A), ring(6.2, 2.6, 0, 1.6, 0, -A)]
    cut += [cyl(4.6, 0, 9, 14.8 * math.sin(math.radians(a)), -A + 14.8 * math.cos(math.radians(a))) for a in range(0, 360, 60)]
    return b.cut(*cut)


def kurbelrad():
    """47er-Rad als Topf mit 10-mm-Welle. Druck: Scheibe aufs Bett, Welle nach oben."""
    b = ex(zahnrad(Z_G, -XV, -90 + 180 / Z_G), 9, 17) - cyl(19.2, 12, 18)
    d = Circle(4.95) & Rectangle(12, 8)
    b = b.fuse(cyl(8.5, 11.9, 12.7), cyl(5.8, 12.6, 13), cyl(4.95, 12.9, 27.7), ex(d, 27.6, 33))
    cut = [cyl(2.2, 8, 34), hexa(7.2, 8, 12), bridge(3.6, 2.2, 12, 1)]
    return b.cut(*cut)


def kurbelarm():
    """Druck: Getriebeseite aufs Bett, Zapfen nach oben. Im Modell zeigt der Arm nach +x."""
    R = KURBEL_R
    u = make_hull((Circle(12) + Pos(R, 0) * Circle(9)).edges())
    b = ex(u, 27.7, 35.7)
    b = chamfer(b.faces().sort_by(Axis.Y)[-1].edges(), 1)
    b = b.fuse(cyl(9.5, 35, 42.5), cyl(6, 35.6, 36, R), cyl(4.5, 35.6, 67.3, R))
    cut = [ring(10.2, 5.9, 27, 28.3), ex(Circle(5.05) & Rectangle(12, 8.2), 27, 33.3),
           bridge(4.1, 2.2, 33.3, 1), cyl(2.2, 33, 43), cyl(6.2, 36.3, 43),
           hexa(7.2, 27, 33, R), bridge(3.6, 2.2, 33, 1, R), cyl(2.2, 32, 68, R),
           ex(Pos(24, 0) * make_face(Polyline((-4.5, -3), (4.5, -3), (0, 5), close=True)), 35.1, 36)]
    return b.cut(*cut)


def knauf():
    """Dreht frei auf dem Zapfen. Druck: offene Seite nach oben."""
    b = cyl(11, 36.3, 73, KURBEL_R)
    b = fillet(b.edges().filter_by(GeomType.CIRCLE), 2.5)
    return b.cut(cyl(4.7, 36, 74, KURBEL_R), cyl(6.6, 67.1, 74, KURBEL_R))


def rotor():
    """5 Blätter, Steigung 38 -> 18 Grad. Druck: Vorderseite (-y) aufs Bett, Stützen unter den Blättern."""
    Y0 = -29.5
    tab = [(11, 39, 24), (20, 37, 27), (34, 31, 31), (52, 24, 36), (66, 19.8, 38), (77, 17.6, 39)]
    secs = []
    for r, beta, c in tab:
        be = math.radians(beta)
        cx, cy, nx, ny = math.cos(be), -math.sin(be), math.sin(be), math.cos(be)
        def pt(t, h):
            s = (t - .5) * c
            n = h + 0.065 * c * (4 * t * (1 - t) - .6)
            return (s * cx + n * nx, Y0 + s * cy + n * ny, r)
        th = 2.2 - 0.8 * (r - 11) / 66
        prof = lambda t: th / 2 * (0.45 + 0.55 * math.sin(math.pi * t) ** .6)
        ts = [0, .12, .3, .5, .7, .88, 1]
        o, u = [pt(t, prof(t)) for t in ts], [pt(t, -prof(t)) for t in reversed(ts)]
        secs.append(Face(Wire([Spline(*o), Line(o[-1], u[0]), Spline(*u), Line(u[-1], o[0])])))
    blatt = loft(secs) & cyl(ROTOR_R, -60, 0)
    b = cyl(14, -39, -23).fuse(*[Rot(0, 72 * i, 0) * blatt for i in range(5)])
    b = b.fuse(cyl(2.6, -23.1, -22))
    return b.cut(cyl(1.6, -40, -21), cyl(5.2, -40, -34.5), bridge(5.2, 1.6, -34.5, 1))


def gitter():
    """Vorderes Schutzgitter. Druck: flach."""
    y0, y1 = Y_KORB - 3, Y_KORB
    add = [ring(r + .6, r - .6, y0, y1) for r in (22.5, 31.5, 40.5, 49.5, 58.5, 67.5)]
    add += [ring(KORB_RA, 75.2, y0, y1)]
    add += [Rot(0, -(45 * i + 22.5), 0) * Pos(44.5, Y_KORB - 1.5, 0) * Box(65, 3, 2) for i in range(8)]
    add += [cyl(4.5, y0, y1, x, z) for x, z in LUGS]
    return cyl(13, y0, y1).fuse(*add).cut(*[cyl(1.7, y0 - 1, y1 + 1, x, z) for x, z in LUGS])


# ---------------------------------------------------------------- Kaufteile (vereinfacht)
def lager(ra, ri, y0, y1, x=0, z=0):
    w = (ra - ri) * .28
    return ring(ra, ri, y0, y1, x, z).cut(ring(ra - w, ri + w, y0 - 1, y0 + .2, x, z), ring(ra - w, ri + w, y1 - .2, y1 + 1, x, z))


def mutter(af, d, y0, y1, x=0, z=0):
    return hexa(af, y0, y1, x, z) - cyl(d / 2, y0 - 1, y1 + 1, x, z)


def alle():
    R = KURBEL_R
    t = {
        "druck_rahmen": rahmen, "druck_griff_hinten": griff_hinten, "druck_haube": haube,
        "druck_luefterritzel": ritzel, "druck_zwischenrad": zwischenrad, "druck_kurbelrad": kurbelrad,
        "druck_kurbelarm": kurbelarm, "druck_knauf": knauf, "druck_rotor": rotor, "druck_schutzgitter": gitter,
        "druck_huelse_luefter": lambda: ring(2.6, 1.6, -18, -4),
        "druck_huelse_kurbel": lambda: ring(5.9, 5.1, 18, 22.7),
        "kauf_lager_623zz_luefter_vorn": lambda: lager(5, 1.5, -22, -18),
        "kauf_lager_623zz_luefter_hinten": lambda: lager(5, 1.5, -4, 0),
        "kauf_lager_623zz_zwischen_vorn": lambda: lager(5, 1.5, -3, 1, 0, -A),
        "kauf_lager_623zz_zwischen_hinten": lambda: lager(5, 1.5, 17.5, 21.5, 0, -A),
        "kauf_lager_6800zz_kurbel_vorn": lambda: lager(9.5, 5, 13, 18),
        "kauf_lager_6800zz_kurbel_hinten": lambda: lager(9.5, 5, 22.7, 27.7),
        "kauf_zylinderstift_3x24": lambda: cyl(1.5, -2.75, 21.25, 0, -A),
        "kauf_sechskantschraube_m3x45": lambda: hexa(5.5, 6, 8) + cyl(1.5, -39, 6.1),
        "kauf_stoppmutter_m3": lambda: mutter(5.5, 3, -38.5, -34.5),
        "kauf_sechskantschraube_m4x30": lambda: hexa(7, 9.2, 12) + cyl(2, 11.9, 42),
        "kauf_stoppmutter_m4_kurbel": lambda: mutter(7, 4, 36.3, 41.3),
        "kauf_zylinderschraube_m4x40_knauf": lambda: cyl(3.5, 68.5, 72.5, R) + cyl(2, 28.5, 68.6, R),
        "kauf_scheibe_m4_gross_knauf": lambda: ring(6, 2.15, 67.3, 68.5, R),
        "kauf_stoppmutter_m4_knauf": lambda: mutter(7, 4, 28, 33, R),
    }
    for i, (x, z) in enumerate(COLS, 1):
        t[f"kauf_senkschraube_m3x35_{i}"] = lambda x=x, z=z: cyl(1.5, -8.5, 25, x, z) + cone(1.5, 3, Y_HAUBE - 1.7, Y_HAUBE - .2, x, z)
    for i, (x, z) in enumerate(LUGS, 1):
        t[f"kauf_zylinderschraube_m3x12_{i}"] = lambda x=x, z=z: cyl(1.5, Y_KORB - 3.1, Y_KORB + 9, x, z) + cyl(2.75, Y_KORB - 6, Y_KORB - 3, x, z)
    for i, z in enumerate(GRIFF_Z, 1):
        t[f"kauf_zylinderschraube_m3x20_{i}"] = lambda z=z: cyl(1.5, -11, 9.1, 0, z) + cyl(2.75, 9, 12, 0, z)
    return t


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    teile = alle()
    for alt in OUT.glob("*.step"):
        if alt.stem not in teile:
            alt.unlink()
    nur = sys.argv[1:]      # optional: nur Teile bauen, deren Name eines der Wörter enthält
    for name, f in teile.items():
        if nur and not any(w in name for w in nur):
            continue
        p = f()
        n = len(p.solids())
        s = p.solids()[0] if n == 1 else p
        s.label = name
        export_step(s, OUT / f"{name}.step")
        bb = s.bounding_box()
        print(f"{name:42s} Körper={n} gültig={s.is_valid} V={s.volume/1000:7.2f} cm3  "
              f"x {bb.min.X:.1f}..{bb.max.X:.1f}  y {bb.min.Y:.1f}..{bb.max.Y:.1f}  z {bb.min.Z:.1f}..{bb.max.Z:.1f}", flush=True)
