# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["cadquery", "matplotlib"]
# ///
"""Finds unclean transitions on a STEP part: sharp edges and inner corners, slivers, stub edges, kinks, all roundings, uneven walls.

uv run check_edges.py part.step [picture.png] [--radii 4,30,0.9] [--skip x0,x1,y0,y1,z0,z1 ...]
Red = sharp inner corner, orange = sharp outer edge, blue = kink of 3 to 25 degrees. --skip leaves out a box, for example lettering.
--radii lists the radii from the edge plan. Every other rounding is reported as NOT IN PLAN.
Wall thickness: measures thin walls (up to 6 mm) on flat faces and in every round outer corner. UNEVEN WALL means the wall in the
corner is more than 10 % thinner or thicker than beside it. Then the parallel inner radius (outer minus wall) is missing."""
import math, sys
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.TopAbs import TopAbs_IN

a = sys.argv[1:]; boxes = []
while "--skip" in a:
    i = a.index("--skip"); boxes.append([float(v) for v in a[i + 1].split(",")]); del a[i:i + 2]
plan = None
if "--radii" in a:
    i = a.index("--radii"); plan = [float(v) for v in a[i + 1].split(",")]; del a[i:i + 2]
o = cq.importers.importStep(a[0]).val(); testers = [BRepClass3d_SolidClassifier(k.wrapped) for k in o.Solids()]


def is_inside(p):
    for k in testers:
        k.Perform(gp_Pnt(p.x, p.y, p.z), 1e-6)
        if k.State() == TopAbs_IN:
            return True
    return False


skipped = lambda p: any(k[0] <= p.x <= k[1] and k[2] <= p.y <= k[3] and k[4] <= p.z <= k[5] for k in boxes)
neighbours = {}
for f in o.Faces():
    for e in f.Edges():
        neighbours.setdefault(e.hashCode(), (e, []))[1].append(f)
found = []
for e, fs in neighbours.values():
    if len(fs) != 2 or e.Length() < 1e-4 or skipped(m := e.positionAt(.5)):
        continue
    n = [f.normalAt(m) for f in fs]
    w = math.degrees(math.acos(max(-1, min(1, n[0].dot(n[1])))))
    if w <= 3:
        continue
    innen = is_inside(m + (n[0] - n[1]) * .02)      # there is material beside the edge
    found.append(("kink" if w <= 25 else "INNER" if innen else "outer", w, e, m))
ges = sum(e.Length() for e, fs in neighbours.values() if len(fs) == 2) or 1
print(f"{a[0]}: sharp {sum(e.Length() for k, w, e, m in found if w > 25) / ges * 100:.0f} % of the edge length (for information, not a target)")
for art in ("INNER", "outer", "kink"):
    g = sorted((x for x in found if x[0] == art), key=lambda x: (round(x[3].z, 1), round(x[3].y), x[3].x))
    print(f"{art}: {len(g)} edges, {sum(x[2].Length() for x in g):.0f} mm")
    for _, w, e, m in g:
        b = e.BoundingBox()
        print(f"  {w:4.0f} deg  L {e.Length():6.2f}  at x {m.x:7.2f} y {m.y:7.2f} z {m.z:6.2f}  (z {b.zmin:.2f} to {b.zmax:.2f})")
smooth = {}                                     # rounding = cylinder, torus or sphere with a smooth transition to a neighbour
for e, fs in neighbours.values():
    if len(fs) == 2 and e.Length() > 1e-4 and math.degrees(math.acos(max(-1, min(1, fs[0].normalAt(e.positionAt(.5)).dot(fs[1].normalAt(e.positionAt(.5))))))) <= 3:
        for f in fs:
            smooth[f.hashCode()] = f
rund = {}
for f in smooth.values():
    s = f._geomAdaptor()
    art = f.geomType()
    g = {"CYLINDER": "Cylinder", "TORUS": "Torus", "SPHERE": "Sphere"}.get(art)
    if g and not skipped(f.Center()):
        k = getattr(s, g)()
        rund.setdefault(round(k.MinorRadius() if g == "Torus" else k.Radius(), 1), []).append(f)
print(f"roundings: {len(rund)} different radii")
for r, fs in sorted(rund.items()):
    b = [f.BoundingBox() for f in fs]
    note = "" if plan is None or any(abs(r - p) <= .06 for p in plan) else "  NOT IN PLAN"
    print(f"  R {r:5.1f}  {len(fs):3} faces, {sum(f.Area() for f in fs):6.0f} mm2, x {min(q.xmin for q in b):.0f} to {max(q.xmax for q in b):.0f}"
          f"  y {min(q.ymin for q in b):.0f} to {max(q.ymax for q in b):.0f}  z {min(q.zmin for q in b):.0f} to {max(q.zmax for q in b):.0f}{note}")
ray = IntCurvesFace_ShapeIntersector(); ray.Load(o.wrapped, 1e-6)


def thickness(p, n):
    """Way through the material from surface point p against the outer normal n, and whether the opposite side is parallel."""
    ray.Perform(gp_Lin(gp_Pnt(p.x, p.y, p.z), gp_Dir(-n.x, -n.y, -n.z)), 1e-3, 1e4)
    hits = sorted((ray.WParameter(i), i) for i in range(1, ray.NbPnt() + 1))
    if not ray.IsDone() or not hits:
        return None, False
    w, i = hits[0]; q = ray.Pnt(i)
    try:
        return w, cq.Face(ray.Face(i)).normalAt(cq.Vector(q.X(), q.Y(), q.Z())).dot(n) < -.99
    except Exception:
        return w, False


area, patches = {}, []
for f in o.Faces():
    if f.geomType() == "PLANE":
        n, (pkt, triangles) = f.normalAt(), f.tessellate(.2)
        patches += [((pkt[j] - pkt[i]).cross(pkt[k] - pkt[i]).Length / 4, (pkt[i] + pkt[j] + pkt[k]) / 3, n) for i, j, k in triangles]
patches.sort(key=lambda t: -t[0])
total, seen = sum(t[0] for t in patches), 0
for number, (half, m, n) in enumerate(patches):         # largest pieces first, the last percent is only slivers of triangles
    if seen > .99 * total or number >= 1500:
        break
    seen += half
    w, parallel = thickness(m, n)
    if parallel and w < 6 and not skipped(m):
        r = round(w, 1); area[r] = area.get(r, 0) + half
if total and seen < .95 * total:
    print(f"wall thickness measured on {seen / total * 100:.0f} % of the flat area, the largest pieces")
print("wall thickness on flat faces (mm: cm2):", ", ".join(f"{w}: {v / 100:.0f}" for w, v in sorted(area.items(), key=lambda x: -x[1]) if v > 50) or "none below 6 mm")
uneven = []
for f in smooth.values():
    if f.geomType() != "CYLINDER" or skipped(f.Center()):
        continue
    z = f._geomAdaptor().Cylinder(); a0, ri = z.Axis().Location(), z.Axis().Direction(); axis = cq.Vector(ri.X(), ri.Y(), ri.Z()); r = z.Radius()
    if r < 1.5:
        continue
    lang = [e for e in f.Edges() if e.geomType() == "LINE" and abs((e.endPoint() - e.startPoint()).normalized().dot(axis)) > .999]
    if len(lang) < 2:
        continue
    for piece in (.1, .5, .9):
        try:
            e0 = max(lang, key=lambda e: e.Length()); centre = cq.Vector(a0.X(), a0.Y(), a0.Z()); p0 = e0.positionAt(piece)
            m = centre + axis * (p0 - centre).dot(axis)
            arms = [(cq.Vector(*(e.positionAt(.5) - centre).toTuple()) - axis * (e.positionAt(.5) - centre).dot(axis)).normalized() for e in lang[:2]]
            aus = (arms[0] + arms[1]).normalized(); p = m + aus * r
            if f.normalAt(p).dot(aus) < .9:            # inner rounding
                break
            corner, _ = thickness(p, aus)
            sides = []
            for v, u in (arms, arms[::-1]):            # 1 mm beside the rounding on the flat side
                across = (v - u * v.dot(u)).normalized() if abs(v.dot(u)) < .999 else None
                if across:
                    q = m + v * r - (u - v * u.dot(v)).normalized() * 1.0
                    w, parallel = thickness(q, v)
                    if parallel and w < 6:
                        sides.append(w)
        except Exception:
            continue
        if corner and sides and not min(sides) * .9 <= corner <= max(sides) * 1.1:
            uneven.append((r, corner, sides, p))
print(f"UNEVEN WALL in round corners: {len(uneven)} places")
for r, corner, sides, p in uneven:
    print(f"  outer R {r:.1f}, corner {corner:.2f} mm, beside it {' and '.join(f'{w:.2f}' for w in sides)} mm, inner radius should be {max(r - min(sides), 0):.1f}, at x {p.x:.1f} y {p.y:.1f} z {p.z:.1f}")
sp = [f for f in o.Faces() if f.Area() < .5 and not skipped(f.Center())]
print(f"slivers below 0.5 mm2: {len(sp)}", [f"{f.Area():.3f} at {f.Center().x:.1f} {f.Center().y:.1f} {f.Center().z:.1f}" for f in sp])
st = [e for e, fs in neighbours.values() if 1e-4 < e.Length() < .3 and not skipped(e.Center())]
print(f"stub edges below 0.3 mm: {len(st)}", [f"{e.Length():.3f} at {e.Center().x:.1f} {e.Center().y:.1f} {e.Center().z:.1f}" for e in st])
if len(a) > 1:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Line3DCollection
    fig = plt.figure(figsize=(18, 9)); colour = {"INNER": "red", "outer": "darkorange", "kink": "blue"}
    for i, azi in enumerate((-55, 125)):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d", proj_type="ortho"); ax.view_init(35, azi)
        art = {id(e): k for k, w, e, m in found}
        lines = [([p.toTuple() for p in e.positions([v / 12 for v in range(13)])], art.get(id(e))) for e, fs in neighbours.values() if e.Length() > 1e-4]
        for k in (None, "kink", "outer", "INNER"):
            if piece := [p for p, q in lines if q == k]:
                ax.add_collection3d(Line3DCollection(piece, colors=colour.get(k, "0.75"), lw=2 if k else .5))
        b = o.BoundingBox(); ax.set_xlim(b.xmin, b.xmax); ax.set_ylim(b.ymin, b.ymax); ax.set_zlim(b.zmin, b.zmax)
        ax.set_aspect("equal"); ax.set_title(("front" if i == 0 else "back") + ", red inner corner, orange outer edge, blue kink")
    plt.savefig(a[1], dpi=80)
