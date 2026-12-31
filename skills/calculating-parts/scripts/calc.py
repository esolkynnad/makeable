# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "trimesh", "shapely>=2", "scipy", "networkx", "rtree"]
# ///
"""Hand calculations with the numbers shown: bending, tipping, screws, and the section of a real model. mm, N, MPa, kg.

  calc.py section part.stl --at 0,0,20 --normal 0,0,1                       area, second moments and section moduli where a plane cuts the model
                                                                            printed with infill: add --wall 1.6 --infill 0.15
  calc.py beam --load 50 --length 60 --E 1700 --limit 45 --section 20,6 [--held one|both|clamped] [--notch 1.5]     section = width,height, height in load direction. Or --ring 20,16, or --IW 360,120
  calc.py path --load 0,0,-50@0,0,206 --E 1810 --limit 34 0,20,206:70x4 0,40,200:70x4 0,72,30:70x4 0,65,6:70x4 0,30,2:70x4
                                                                            where along the part does it give way? Points from the load to the held end, each with width x thickness (thickness in the direction it bends).
                                                                            Curved or curled up shell: width x wall x overall height, as 70x4x12
  calc.py tip --mass 0.15@0,5 --mass 0.35@15,180 --feet -60,60 --push-at 200     masses at x,z. feet = tipping edges
  calc.py screws --pull 50@60 --edge -10 --screw 5 --screw 30                    force that pulls off the surface at x, edge = where the part presses on, screws at x

It is a first answer for simple shapes and small deflections. For branched shapes, sharp corners and contact use FEA, and compare it with these numbers."""
import argparse, math, sys

SUPPORT = {"one": (1, 3, "clamped at one end, load at the tip"), "both": (4, 48, "resting on both ends, load in the middle"), "clamped": (8, 192, "clamped at both ends, load in the middle")}


def beam(load, length, E, I, W, held="one", notch=1.0):
    """stress MPa, deflection mm"""
    m, k, _ = SUPPORT[held]
    return load * length / m / W * notch, load * length ** 3 / (k * E * I)


def tip(masses, feet, push_at):
    """masses [(kg, x, z)]. For the edges left and right: holding moment Nmm, sideways push at that height that tips it, tilt angle in degrees."""
    total = sum(m for m, *_ in masses)
    x, z = (sum(m * p[i] for m, *p in masses) / total for i in (0, 1))
    out = []
    for name, arm in (("left", x - min(feet)), ("right", max(feet) - x)):
        out.append((name, total * 9.81 * arm, total * 9.81 * arm / push_at, math.degrees(math.atan2(arm, z))))
    return (x, z, total), out


def shell(w, t, h=0):
    """I, W, area of a rectangle, or of a shell bent into a shallow curve of the overall height h (parabola). A shell with curled up edges is at least about as stiff."""
    s = max(h - t, 0)
    I = w * t ** 3 / 12 + w * t * s * s * 4 / 45
    return I, I / (s * 2 / 3 + t / 2), w * t


def path(force, at, points, E, steps=40):
    """Bending along a line of (x, y, z, width, thickness, overall height). Per stretch: longest arm mm, largest moment Nmm, stress MPa, share of the give, share of the material. Last value: give at the load in its direction, mm."""
    size = math.sqrt(sum(f * f for f in force))
    rows = []
    for a, b in zip(points, points[1:]):
        ds, give, vol, top, high = math.dist(a[:3], b[:3]) / steps, 0, 0, 0, 0
        for k in range(steps):
            x, y, z, *cut = (p + (q - p) * (k + .5) / steps for p, q in zip(a, b))
            I, W, area = shell(*cut)
            r = [at[0] - x, at[1] - y, at[2] - z]
            m = math.hypot(r[1] * force[2] - r[2] * force[1], r[2] * force[0] - r[0] * force[2], r[0] * force[1] - r[1] * force[0])
            give, vol, top, high = give + m * m / (E * I) * ds / size, vol + area * ds, max(top, m), max(high, m / W)
        rows.append([top / size, top, high, give, vol])
    total, all_ = sum(r[3] for r in rows), sum(r[4] for r in rows)
    return [(*r[:3], r[3] / total, r[4] / all_) for r in rows], total


def screws(pull, at, edge, places):
    """Pull in each screw when a stiff part turns about the edge where it presses on."""
    r = [abs(p - edge) for p in places]
    m = pull * abs(at - edge)
    return [m * x / sum(y * y for y in r) for x in r]


def section(mesh, at, normal, wall=0, infill=1):
    """With a wall, everything deeper than that counts only with the share of the infill. Area mm2, (weak, strong) second moments mm4 about the centroid, (weak, strong) section moduli mm3, number of separate faces."""
    import numpy as np
    cut = mesh.section(plane_origin=at, plane_normal=normal)
    if cut is None:
        sys.exit("The plane does not touch the part")
    A, S, J, pts, n = 0, np.zeros(2), np.zeros((2, 2)), [], 0
    faces = [(p, 1) for p in cut.to_2D()[0].polygons_full]
    for p, _ in list(faces) if wall else []:
        core = p.buffer(-wall)
        faces += [(c, infill - 1) for c in getattr(core, "geoms", [core]) if not c.is_empty]
    for poly, share in faces:
        n += share == 1
        for ring, sign in ((poly.exterior, 1), *((h, -1) for h in poly.interiors)):
            p = np.asarray(ring.coords)
            a, b = p[:-1], p[1:]
            c = a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]
            s = share * sign * np.sign(c.sum())
            A += s * c.sum() / 2
            S += s * (c[:, None] * (a + b)).sum(0) / 6
            J += s * np.einsum("i,ijk->jk", c, np.einsum("ij,ik->ijk", a, a) + np.einsum("ij,ik->ijk", b, b) + (np.einsum("ij,ik->ijk", a, b) + np.einsum("ij,ik->ijk", b, a)) / 2) / 12
        pts.append(np.asarray(poly.exterior.coords))
    g = S / A
    val, vec = np.linalg.eigh(J - A * np.outer(g, g))           # val[i] = spread along vec[i] = second moment for bending in that direction
    far = np.abs((np.vstack(pts) - g) @ vec).max(0)
    return float(A), [float(v) for v in val], [float(v / f) for v, f in zip(val, far)], n


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    nums = lambda s: [float(x) for x in s.split(",")]
    placed = lambda s: (float(s.split("@")[0]), *nums(s.split("@")[1]))
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="do", required=True)
    p = s.add_parser("section")
    p.add_argument("part"), p.add_argument("--at", type=nums, required=True), p.add_argument("--normal", type=nums, required=True)
    p.add_argument("--wall", type=float, default=0), p.add_argument("--infill", type=float, default=.15)
    p = s.add_parser("beam")
    for x in ("load", "length", "E", "limit"):
        p.add_argument(f"--{x}", type=float, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--section", type=nums), g.add_argument("--ring", type=nums), g.add_argument("--IW", type=nums)
    p.add_argument("--held", choices=SUPPORT, default="one"), p.add_argument("--notch", type=float, default=1), p.add_argument("--need", type=float, default=2, help="safety wanted")
    p = s.add_parser("path")
    p.add_argument("--load", required=True), p.add_argument("--E", type=float, required=True), p.add_argument("--limit", type=float, required=True), p.add_argument("points", nargs="+")
    p = s.add_parser("tip")
    p.add_argument("--mass", type=placed, action="append", required=True), p.add_argument("--feet", type=nums, required=True), p.add_argument("--push-at", type=float, required=True)
    p = s.add_parser("screws")
    p.add_argument("--pull", type=placed, required=True), p.add_argument("--edge", type=float, required=True), p.add_argument("--screw", type=float, action="append", required=True)
    argv = [f" {v}" if v.startswith("-") and v[1:2].isdigit() else v for v in sys.argv[1:]]
    a = a.parse_args(argv)
    if a.do == "section":
        import trimesh
        A, I, W, n = section(trimesh.load(a.part, force="mesh"), a.at, a.normal, a.wall, a.infill)
        print(f"area {A:.1f} mm2 in {n} face(s)\nbending the weak way:   I {I[0]:.0f} mm4, W {W[0]:.1f} mm3\nbending the strong way: I {I[1]:.0f} mm4, W {W[1]:.1f} mm3\nNext: calc.py beam ... --IW I,W")
        print("" if a.wall else "Counted as solid. Printed with infill: add --wall and --infill")
    elif a.do == "beam":
        if a.section:
            b, h = a.section
            I, W = b * h ** 3 / 12, b * h ** 2 / 6
        elif a.ring:
            D, d = a.ring
            I = math.pi * (D ** 4 - d ** 4) / 64
            W = 2 * I / D
        else:
            I, W = a.IW
        stress, bend = beam(a.load, a.length, a.E, I, W, a.held, a.notch)
        safe = a.limit / stress
        print(f"{SUPPORT[a.held][2]}: I {I:.0f} mm4, W {W:.1f} mm3\nstress {stress:.1f} MPa of {a.limit:g}, safety {safe:.1f}\ndeflection {bend:.2f} mm" + (f", {bend / a.length * 100:.0f} % of the length: too much for this formula" if bend > .1 * a.length else ""))
        if safe < a.need:
            height = math.sqrt(a.need / safe)
            print(f"OPEN  safety under {a.need:g}. Shorter lever {a.length * safe / a.need:.0f} mm, or section {height:.2f} times as high, or {a.need / safe:.1f} times as wide")
            sys.exit(1)
    elif a.do == "path":
        force, at = (nums(x) for x in a.load.split("@"))
        points = [(*nums(p.split(":")[0]), *(float(x) for x in p.split(":")[1].lower().split("x"))) for p in a.points]
        points = [p if len(p) == 6 else (*p, p[4]) for p in points]
        if len(points) < 3:
            sys.exit("Give at least three points from the load to the held end, with one at each corner")
        rows, total = path(force, at, points, a.E)
        print("stretch            arm mm   moment Nmm   stress MPa   share of the give   share of the material")
        for k, (arm, m, high, give, mass) in enumerate(rows, 1):
            print(f"point {k} to {k + 1:<9}{arm:7.0f}{m:13.0f}{high:13.1f}{give * 100:17.0f} %{mass * 100:19.0f} %")
        k = max(range(len(rows)), key=lambda k: rows[k][3] / rows[k][4] ** .5)
        print(f"gives {total:.1f} mm at the load, highest stress {max(r[2] for r in rows):.1f} MPa of {a.limit:g}. Bending only, no notches, small bends")
        print(f"START HERE  between point {k + 1} and {k + 2}: {rows[k][3] * 100:.0f} % of the give in {rows[k][4] * 100:.0f} % of the material. Twice as stiff only there: {rows[k][3] * 50:.0f} % less give")
    elif a.do == "tip":
        (x, z, total), sides = tip(a.mass, a.feet, a.push_at)
        print(f"{total:.2f} kg, centre of gravity at x {x:.0f}, z {z:.0f}")
        for name, moment, push, angle in sides:
            print(("OK    " if angle >= 15 and moment > 0 else "OPEN  ") + (f"{name}: tips by itself" if moment <= 0 else f"{name}: tips at {push:.1f} N pushed that way at height {a.push_at:g}, or tilted by {angle:.0f} degrees"))
        if any(0 < push < 2 for _, _, push, _ in sides):
            print("WEAK  a push under 2 N at the top is a light touch [P]: wider or lower, or a weight in the foot. If it stays, tell the person")
        print("At least 15 degrees in every direction, as in ergonomics.md. This is one axis: do left and right, then front and back. Check the loaded, the empty and the half loaded state")
        sys.exit(any(m <= 0 or ang < 15 for _, m, _, ang in sides))
    else:
        for p, f in zip(a.screw, screws(a.pull[0], a.pull[1], a.edge, a.screw)):
            print(f"screw at {p:g}: {f:.0f} N pull")
        print("The part counts as stiff. Compare with the pull-out strength of this screw in this material, not with the strength of the screw")


if __name__ == "__main__":
    main()
