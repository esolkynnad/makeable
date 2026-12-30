# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "rtree", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8"]
# ///
"""Does the shape fit the process? Measures one part, STEP or STL (sheet needs STEP).

  uv run process_check.py mould part.step --pull 0,0,1 [--draft 1]           two mould halves: undercuts, draft, even walls. Also for casting blanks
  uv run process_check.py mill  part.step --setups 0,0,1 0,0,-1 [--tool 6]   faces that no setup reaches with this cutter, depth of reach
  uv run process_check.py sheet part.step [--k 0.42]                         one thickness, bend radii, bend table for the flat length

--setups and --pull name the side the tool comes from, 0,0,1 = from above. --tool is the cutter diameter in mm. Lines start with OK, OPEN or INFO, exit code 1 while
something is open. Every place is given as a box in part coordinates.

Method: a surface point is reached from a side when nothing lies above it in that direction, checked on a height map. For a cutter the map is closed with the cutter
disc, so corners that are narrower than the cutter stay open. Not covered: slanted slides, five-axis cuts, clamping, sink marks, spring-back, whether the flat pattern overlaps."""
import argparse, math, pathlib, sys
import numpy as np, trimesh
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "checking-assembly/scripts"))
from assembly_check import depth_maps, frame_of, load

opened = 0


def say(good, text):
    global opened
    print(("OK    " if good else "OPEN  ") + text)
    opened += not good


def info(text):
    print("INFO  " + text)


def pieces(m, size):
    """The surface cut into small triangles: mesh, centres, outward normals, areas."""
    v, f = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, size, max_iter=20)
    s = trimesh.Trimesh(v, f, process=False)
    s.merge_vertices(digits_vertex=5)
    s.update_faces(s.nondegenerate_faces(height=1e-7))
    return s, s.triangles_center, s.face_normals, s.area_faces


def places(s, mask, least, lines=5):
    """Connected areas of the marked triangles, largest first, as text."""
    marked = np.flatnonzero(mask)
    pairs = s.face_adjacency[mask[s.face_adjacency].all(1)]
    groups = trimesh.graph.connected_components(pairs, nodes=marked)
    out = []
    for g in groups:
        a = s.area_faces[g].sum()
        if a >= least:
            p = s.triangles[g].reshape(-1, 3)
            out.append((a, " ".join(f"{n} {lo:.1f} to {hi:.1f}" for n, lo, hi in zip("xyz", p.min(0), p.max(0)))))
    out.sort(reverse=True)
    return sum(a for a, _ in out), [f"             {a:.0f} mm2 at {t}" for a, t in out[:lines]] + ([f"             and {len(out) - lines} more"] if len(out) > lines else [])


def height_map(m, side, px):
    f = frame_of(side)
    v = m.vertices @ f.T
    origin = v[:, :2].min(0) - 4 * px
    shape = tuple(np.ceil((v[:, :2].max(0) - origin) / px).astype(int) + 5)
    return f, origin, depth_maps(m, f, origin, shape, px)[1]


def look(top, f, origin, px, points):
    q = points @ f.T
    i, j = np.clip(np.floor((q[:, :2] - origin) / px).astype(int).T, 0, np.array(top.shape)[:, None] - 1)
    return top[i, j], q[:, 2]


def disc(radius, px):
    n = max(int(radius / px), 0)
    y, x = np.ogrid[-n:n + 1, -n:n + 1]
    return x * x + y * y <= n * n


def through(m, p, d):
    """Free way inside the material from each point along d."""
    way = np.full(len(p), np.inf)
    hit, ray, _ = m.ray.intersects_location(p, d, multiple_hits=False)
    way[ray] = np.linalg.norm(hit - p[ray], axis=1)
    return way


def walls(m, count=400):
    """Wall thickness at random places. On the narrow side of a plate the way through is its length, so the two directions across are measured in the middle of
    that way and the shortest one counts."""
    p, i = trimesh.sample.sample_surface(m, count, seed=1)
    n = m.face_normals[i]
    hit, ray, tri = m.ray.intersects_location(p - n * 1e-3, -n, multiple_hits=False)
    parallel = np.einsum("ij,ij->i", m.face_normals[tri], n[ray]) < -.9
    p, n, hit = p[ray][parallel], n[ray][parallel], hit[parallel]
    t, middle = np.linalg.norm(hit - p, axis=1), (hit + p) / 2
    helper = np.where(np.abs(n[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]])
    u = np.cross(n, helper)
    u /= np.linalg.norm(u, axis=1)[:, None]
    for angle in (0, 45, 90, 135):
        d = u * math.cos(math.radians(angle)) + np.cross(n, u) * math.sin(math.radians(angle))
        t = np.minimum(t, through(m, middle, d) + through(m, middle, -d))
    return t, p


def even(m, limit=1.3):
    t, p = walls(m)
    if len(t) < 20:
        return info("walls: too few parallel faces to judge")
    mid = float(np.median(t))
    thick = t > limit * mid
    say(thick.mean() < .05, f"even walls: typical {mid:.1f} mm, range {np.percentile(t, 2):.1f} to {np.percentile(t, 98):.1f}, {thick.mean() * 100:.0f} % of the places thicker than {limit} times"
        + (f", thickest {t.max():.1f} at x {p[t.argmax()][0]:.0f} y {p[t.argmax()][1]:.0f} z {p[t.argmax()][2]:.0f}" if thick.any() else ""))


def mould(m, a):
    size = float(max(m.extents))
    px = float(np.clip(size / 300, .05, .5))
    s, c, n, area = pieces(m, size / 40)
    seen = np.zeros(len(c), bool)
    d = np.asarray(a.pull, float) / np.linalg.norm(a.pull)
    for side in (d, -d):
        f, origin, top = height_map(m, side, px)
        h, z = look(top, f, origin, px, c + n * 1.5 * px)
        seen |= (h <= z + .5 * px) & (n @ side > -1e-3)
    total, lines = places(s, ~seen, max(.5, 4 * px * px))
    say(not lines, f"undercuts: {total:.0f} mm2 of the surface is reached by neither mould half" if lines else "undercuts: none, both halves reach every face")
    print(*lines, sep="\n", end="\n" if lines else "")
    flat = np.abs(n @ d) < math.sin(math.radians(a.draft)) - 1e-4
    total, lines = places(s, flat, 1)
    say(not lines, f"draft: {total:.0f} mm2 has less than {a.draft:g} degrees to the pull direction" if lines else f"draft: every wall has at least {a.draft:g} degrees")
    print(*lines, sep="\n", end="\n" if lines else "")
    even(m)


def mill(m, a):
    size = float(max(m.extents))
    px = float(np.clip(min(size / 250, a.tool / 8), .05, .6))
    s, c, n, area = pieces(m, size / 50)
    reach = np.full(len(c), np.inf)
    for side in a.setups:
        d = np.asarray(side, float) / np.linalg.norm(side)
        f, origin, top = height_map(m, d, px)
        room = int(a.tool / 2 / px) + 1
        wide = np.pad(top, room, constant_values=-np.inf)
        closed = ndimage.grey_closing(np.where(np.isfinite(wide), wide, -1e6), footprint=disc(a.tool / 2 - px, px))[room:-room, room:-room]
        near = ndimage.maximum_filter(np.where(np.isfinite(top), top, -1e6), size=max(int(2 * a.tool / px) | 1, 3))
        h, z = look(closed, f, origin, px, c + n * 1.5 * px)
        good = (h <= z + .5 * px) & (n @ d > -1e-3)
        deep = np.maximum(look(near, f, origin, px, c)[0] - c @ d, 0)
        info(f"from {','.join(f'{v:g}' for v in side)}: reaches {area[good].sum() / area.sum() * 100:.0f} % of the surface")
        reach[good] = np.minimum(reach[good], deep[good])
    total, lines = places(s, ~np.isfinite(reach), max(1, 6 * px * px))
    say(not lines, f"cutter {a.tool:g} mm: {total:.0f} mm2 is reached by no setup (undercut, or an inner corner with a radius below {a.tool / 2:g})" if lines else
        f"cutter {a.tool:g} mm: every face is reached in {len(a.setups)} setups")
    print(*lines, sep="\n", end="\n" if lines else "")
    deepest = float(reach[np.isfinite(reach)].max(initial=0))
    say(deepest <= 4 * a.tool, f"deepest reach beside a wall {deepest:.0f} mm, {deepest / a.tool:.1f} times the cutter diameter, normal is up to 4")
    b = m.extents
    info(f"smallest block without allowance {b[0]:.1f} x {b[1]:.1f} x {b[2]:.1f} mm, {m.volume / np.prod(b) * 100:.0f} % of it stays")


def sheet(m, a):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    to_face = getattr(TopoDS, "Face_s", None) or TopoDS.Face
    t, p = walls(m, 600)
    if len(t) < 20:
        sys.exit("Not a sheet: hardly any parallel faces")
    mid = float(np.median(t))
    off = np.abs(t - mid) > max(.03 * mid, .03)
    say(off.mean() < .06, f"one thickness: {mid:.2f} mm" + (f", but {off.mean() * 100:.0f} % of the places differ, for example {t[off][0]:.2f} at x {p[off][0][0]:.0f} y {p[off][0][1]:.0f} z {p[off][0][2]:.0f}" if off.mean() >= .06 else ""))
    r = STEPControl_Reader()
    r.ReadFile(str(a.part))
    r.TransferRoots()
    inner, outer, ex = [], [], TopExp_Explorer(r.OneShape(), TopAbs_FACE)
    while ex.More():
        face = to_face(ex.Current())
        g = BRepAdaptor_Surface(face)
        if g.GetType() == GeomAbs_Cylinder:
            c = g.Cylinder()
            o, d = np.array([c.Axis().Location().X(), c.Axis().Location().Y(), c.Axis().Location().Z()]), np.array([c.Axis().Direction().X(), c.Axis().Direction().Y(), c.Axis().Direction().Z()])
            angle, length = g.LastUParameter() - g.FirstUParameter(), abs(g.LastVParameter() - g.FirstVParameter())
            solid_outside = (face.Orientation() == TopAbs_REVERSED) == c.Position().Direct()
            (inner if solid_outside else outer).append((c.Radius(), angle, length, o, d))
        ex.Next()
    same_axis = lambda x, y: abs(abs(x[4] @ y[4]) - 1) < 1e-4 and np.linalg.norm(np.cross(y[3] - x[3], x[4])) < .02
    bends = [(i, length) for i in inner for length in [i[2]] if any(same_axis(i, o) and abs(o[0] - i[0] - mid) < .03 * mid + .02 for o in outer)]
    if not bends:
        say(False, "bends: none found. Bent corners need an inner radius r and an outer radius r + thickness on the same axis")
        return
    seen = []
    for i, length in bends:                             # a bend cut by a hole or relief shows up in several faces
        if not any(same_axis(i, j) and abs(i[0] - j[0]) < .01 for j, _ in seen):
            seen.append((i, length))
    for i, length in seen:
        allowance = i[1] * (i[0] + a.k * mid)
        info(f"bend {math.degrees(i[1]):.1f} degrees, inner radius {i[0]:.2f} ({i[0] / mid:.1f} t), {length:.0f} long, at x {i[3][0]:.1f} y {i[3][1]:.1f} z {i[3][2]:.1f}: {allowance:.2f} mm of flat length")
    radii = sorted({round(i[0], 2) for i, _ in seen})
    say(len(radii) == 1, f"bend radius: {'the same ' + format(radii[0], 'g') + ' mm everywhere' if len(radii) == 1 else ', '.join(f'{r:g}' for r in radii) + ' mm, each one is another tool'}")
    say(radii[0] >= mid * .95, f"smallest inner radius is {radii[0] / mid:.1f} times the thickness, start with 1")
    info(f"flat area about {m.volume / mid / 100:.0f} cm2, compare it with your flat pattern. K = {a.k:g}")


def main():
    vec = lambda s: [float(v) for v in s.split(",")]
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("process", choices=("mould", "mill", "sheet"))
    a.add_argument("part", type=pathlib.Path)
    a.add_argument("--pull", type=vec, default=[0, 0, 1])
    a.add_argument("--draft", type=float, default=1)
    a.add_argument("--setups", type=vec, nargs="+", default=[[0, 0, 1]])
    a.add_argument("--tool", type=float, default=6)
    a.add_argument("--k", type=float, default=.42)
    argv = sys.argv[1:]                                 # let argparse accept values such as -1,0,0
    a = a.parse_args([" " + v if v.startswith("-") and v[1:2].isdigit() or v.startswith("-.") else v for v in argv])
    if a.process == "sheet" and a.part.suffix.lower() not in (".step", ".stp"):
        sys.exit("sheet needs the STEP file")
    for name, m in load([a.part]).items():
        print(name)
        {"mould": mould, "mill": mill, "sheet": sheet}[a.process](m, a)
    print(f"{opened} open" if opened else "Nothing open. The process file lists what a script cannot see.")
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
