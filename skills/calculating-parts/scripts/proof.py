# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "shapely", "scikit-fem>=10", "gmsh>=4.12", "pillow>=10.1"]
# ///
"""The proof as a picture a person understands: how far it bends, where it is stressed, how easily it falls over. One column per round, so everybody sees what each change brought.

  uv run proof.py proof.json [--out proof.png]

proof.json: {"language": "en", "material": {"name": "PETG, printed", "E": 1810, "limit": 34, "density": 1.27},
  "rounds": {"1 first shape": {"part": "v1.step", "with": [["feet.stl", {"density": 1.2}]]}, "2 wider foot": {"part": "v2.step"}},
  "fixed": [[-99, -99, -1], [99, 99, 3]],                                                          box: faces in it are held
  "loads": {"in use": {"force": [0, 0, -3.4], "at": [[-35, -20, 190], [35, 20, 210]]}, "by mistake": {"force": [0, 0, -50], "at": [...], "safety": 2}},
  "bend_max": 2, "thing": ["headphones.stl", {"mass": 350}],                                       what it carries, for the picture and for tipping
  "stands": true, "tip_min": 15, "push_min": 2, "push_height": 213}

mm, N, MPa, g/cm3, g. z is up, the user at -y. part = STEP, one solid. A round may have its own fixed, loads, material and thing.
"compare": true marks a round outside the chosen process, for example with a steel weight: same shape as the round before, last column, does not count. The first load shows how far it bends, the one that needs the most
of the material shows the colours. stands = it stands loose: tipping over every edge of the feet, with and without the thing. Anything below its limit is printed as WEAK, exit code 1 if that is so in the last round.
It also finds the place that gives most: a WHERE line for each load, a ring in the picture for the first one. Stiffen there first.
Linear calculation: small bends, tough material, no creep, held faces do not move, a print counts as solid along the layers. A check of the design, not a certificate."""
import argparse, json, math, pathlib, sys
import numpy as np
import trimesh
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

G = 9.81
WORDS = {
    "en": {"bend": "Bending", "tip": "Tipping", "side": "to the side", "front": "to front or back", "moves": "moves", "shown": "shown {}x", "safety": "safety", "falls": "falls from", "push": "a push of", "empty": "empty", "ok": "OK", "weak": "WEAK", "limit": "limit", "mass": "mass", "low": "calm", "high": "at the limit", "compare": "only to compare", "where": "{} % of the bending comes from {} % of the material (ring)"},
    "de": {"bend": "Durchbiegung", "tip": "Kippen", "side": "zur Seite", "front": "nach vorn oder hinten", "moves": "gibt nach", "shown": "{}-fach gezeigt", "safety": "Sicherheit", "falls": "fällt ab", "push": "Druck oben von", "empty": "leer", "ok": "OK", "weak": "ZU WENIG", "limit": "Grenze", "mass": "Masse", "low": "ruhig", "high": "an der Grenze", "compare": "nur zum Vergleich", "where": "{} % der Biegung entstehen in {} % des Materials (Ring)"}}


def tets(step, size):
    import gmsh
    gmsh.initialize(interruptible=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.importShapes(str(step))
        gmsh.model.occ.synchronize()
        if len(gmsh.model.getEntities(3)) != 1:
            sys.exit(f"{step} holds {len(gmsh.model.getEntities(3))} solids. proof.py wants exactly one: fuse them or take the one that carries")
        for k, v in {"MeshSizeMax": size, "MeshSizeMin": size / 6, "MeshSizeFromCurvature": 12, "Algorithm3D": 10, "Optimize": 1}.items():
            gmsh.option.setNumber("Mesh." + k, v)
        gmsh.model.mesh.generate(3)
        tag, xyz, _ = gmsh.model.mesh.getNodes()
        index = np.zeros(int(tag.max()) + 1, int)
        index[tag.astype(int)] = np.arange(len(tag))
        t = index[gmsh.model.mesh.getElementsByType(4)[1].astype(int)].reshape(-1, 4)
        used, t = np.unique(t, return_inverse=True)
        return xyz.reshape(-1, 3)[used].T, t.reshape(-1, 4).T
    finally:
        gmsh.finalize()


def weak_place(centres, volume, energy, radius):
    """Load times give is twice the energy in the part, so the share of energy in a place is its share of the give. Finds the ball of this radius that holds most."""
    from scipy.spatial import cKDTree
    tree, best = cKDTree(centres), (0, None)
    for c in centres[np.argsort(-energy / volume)[::max(len(centres) // 400, 1)]]:
        inside = tree.query_ball_point(c, radius)
        best = max(best, (energy[inside].sum(), tuple(inside)), key=lambda x: x[0])
    k = list(best[1])
    return dict(at=(centres[k] * energy[k, None]).sum(0) / energy[k].sum(), radius=radius, share=energy[k].sum() / energy.sum(), mass=volume[k].sum() / volume.sum())


def bend(p, t, E, nu, fixed, loads):
    """Displacement and von Mises stress in every corner of the mesh, for each load."""
    import skfem as fem
    from scipy.sparse.linalg import splu
    from skfem.models.elasticity import lame_parameters, linear_elasticity
    m = fem.MeshTet(p, t)
    e = fem.ElementVector(fem.ElementTetP2())
    basis = fem.Basis(m, e, intorder=2)
    lam, mu = lame_parameters(E, nu)
    outer = m.boundary_facets()
    corner = m.p[:, m.facets[:, outer]]
    mid = corner.mean(1)
    inside = lambda box: np.all((mid.T >= np.array(box[0]) - 1e-6) & (mid.T <= np.array(box[1]) + 1e-6), 1)
    held = outer[inside(fixed)]
    if not len(held):
        sys.exit(f"No face lies in the box fixed {fixed}. The part goes from {p.min(1).round(1)} to {p.max(1).round(1)}")
    free = basis.complement_dofs(basis.get_dofs(held))
    solve = splu(linear_elasticity(lam, mu).assemble(basis)[free][:, free].tocsc())
    at = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)
    corners = fem.Basis(m, e, quadrature=(at, np.ones(4) / 4))
    near = np.zeros(m.nvertices, bool)
    near[m.facets[:, held]] = True
    near[t[:, near[t].any(0)]] = True                                    # the held edge itself gives false peaks
    out = {}
    for name, l in loads.items():
        f = np.array(l["force"], float)
        fb = fem.FacetBasis(m, e, facets=outer[inside(l["at"])])
        if not fb.nelems:
            sys.exit(f"No face lies in the box of the load {name}")
        presses = np.einsum("iab,i->ab", fb.normals, f)[:, :1] < -.2 * np.linalg.norm(f)
        if presses.any():
            fb = fem.FacetBasis(m, e, facets=outer[inside(l["at"])][presses[:, 0]])
        area = fb.dx.sum()
        b = fem.LinearForm(lambda v, w: sum(f[i] / area * v[i] for i in range(3))).assemble(fb)
        u = np.zeros(basis.N)
        u[free] = solve.solve(b[free])
        g = basis.interpolate(u).grad
        eps = (g + np.swapaxes(g, 0, 1)) / 2
        energy = ((mu * np.einsum("ij...,ij...", eps, eps) + lam / 2 * np.einsum("ii...", eps) ** 2) * basis.dx).sum(1)
        where = weak_place(p[:, t].mean(1).T, basis.dx.sum(1), energy, .12 * np.linalg.norm(np.ptp(p, axis=1)))
        g = corners.interpolate(u).grad
        eps = (g + np.swapaxes(g, 0, 1)) / 2
        s = 2 * mu * eps + lam * np.einsum("ii...", eps) * np.eye(3)[:, :, None, None]
        dev = s - np.einsum("ii...", s) / 3 * np.eye(3)[:, :, None, None]
        mises, n = np.sqrt(1.5 * np.einsum("ij...,ij...", dev, dev)), np.zeros(m.nvertices)
        v = np.zeros(m.nvertices)
        np.add.at(v, t.T, mises), np.add.at(n, t.T, 1)
        v /= np.maximum(n, 1)
        out[name] = dict(u=u[basis.nodal_dofs].T, stress=v, peak=v[~near].max() if (~near).any() else v.max(), where=where)
    return m.facets[:, outer].T, out


def tipping(bodies, push_height, floor=None):
    """For each edge of the feet: angle at which it falls and the push that starts it. bodies = [(mesh, grams)]."""
    from shapely.geometry import MultiPoint
    z = min(b.bounds[0][2] for b, _ in bodies) if floor is None else floor
    feet = np.vstack([b.vertices[b.vertices[:, 2] < z + .3][:, :2] for b, _ in bodies])
    hull = np.array(MultiPoint(feet).convex_hull.exterior.coords)
    grams = sum(g for _, g in bodies)
    c = sum(b.center_mass * g for b, g in bodies) / grams
    sides = []
    for a, b in zip(hull, hull[1:]):
        d = b - a
        if np.linalg.norm(d) < 1e-6:
            continue
        n = np.array([d[1], -d[0]]) / np.linalg.norm(d)
        n = n if n @ (hull.mean(0) - a) < 0 else -n                      # outwards
        reach = n @ (a - c[:2])
        sides.append(dict(out=n, reach=reach, angle=math.degrees(math.atan2(reach, c[2] - z)), push=grams / 1000 * G * reach / (push_height - z)))
    return dict(centre=c, grams=grams, floor=z, hull=hull, sides=sides)


def worst(t, axis):
    """The weakest edge that lies mostly in this direction: 0 = left and right, 1 = front and back."""
    return min((s for s in t["sides"] if abs(s["out"][axis]) >= .7), key=lambda s: s["angle"], default=min(t["sides"], key=lambda s: s["angle"]))


def colour(x):
    x = np.clip(x, 0, 1)[..., None]
    stops = np.array([(66, 113, 174), (120, 183, 177), (240, 214, 120), (226, 122, 60), (176, 28, 40)], float)
    i = np.minimum((x * 4).astype(int), 3)
    f = x * 4 - i
    return (stops[i[..., 0]] * (1 - f) + stops[i[..., 0] + 1] * f)


def font(size):
    for f in ("arial.ttf", "Helvetica.ttc", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


class Camera:
    def __init__(self, view, bounds, box):
        f = -np.array(view, float) / np.linalg.norm(view)
        r = np.cross(f, [0, 0, 1])
        r /= np.linalg.norm(r)
        self.f, self.m = f, np.array([r, np.cross(r, f)])
        c = np.array([[x, y, z] for x in bounds[:, 0] for y in bounds[:, 1] for z in bounds[:, 2]]) @ self.m.T
        lo, hi = c.min(0), c.max(0)
        x0, y0, x1, y1 = box
        self.s = min((x1 - x0) / (hi[0] - lo[0]), (y1 - y0) / (hi[1] - lo[1]))
        self.o = np.array([(x0 + x1) / 2, (y0 + y1) / 2]) - np.array([1, -1]) * (lo + hi) / 2 * self.s

    def __call__(self, p):
        return np.atleast_2d(p) @ self.m.T * self.s * [1, -1] + self.o

    def paint(self, pen, v, faces, rgb):
        """Painter's algorithm: far faces first."""
        tri = v[faces]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        light = .72 + .28 * np.abs(n @ np.array([.4, -.6, .7]))
        q = self(tri.reshape(-1, 3)).reshape(-1, 6).tolist()
        rgb = np.broadcast_to(rgb, (len(faces), 3)) * light[:, None]
        for i in np.argsort(-(tri.mean(1) @ self.f)):
            c = tuple(int(k) for k in rgb[i])
            pen.polygon(q[i], fill=c, outline=c)


def outline(cam, sheet, meshes, fill=None, outline="#888888", width=2):
    mask = Image.new("1", sheet.size)
    pen = ImageDraw.Draw(mask)
    for m in meshes:
        for tri in cam(m.vertices)[m.faces].reshape(-1, 6).tolist():
            pen.polygon(tri, fill=1, outline=1)
    if not (box := mask.getbbox()):
        return
    box = [max(box[0] - 9, 0), max(box[1] - 9, 0), min(box[2] + 9, sheet.width), min(box[3] + 9, sheet.height)]
    mask = mask.crop(box).convert("L")
    if fill:
        sheet.paste(fill, tuple(box[:2]), mask)
    inner = mask.filter(ImageFilter.MinFilter(2 * width + 1))
    sheet.paste(outline, tuple(box[:2]), ImageChops.subtract(mask, inner))


def nice(x):
    """1, 2, 5, 10, 20, 50 ... not above x."""
    p = 10 ** math.floor(math.log10(max(x, 1)))
    return max(1, int(max(k * p for k in (1, 2, 5) if k * p <= max(x, 1))))


def mesh_of(path):
    return trimesh.load(path, force="mesh")


def grams(mesh, look, density):
    return look["mass"] if "mass" in look else abs(mesh.volume) / 1000 * look.get("density", density)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("proof", type=pathlib.Path)
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("proof.png"))
    a.add_argument("--size", type=float, help="largest element in mm, default from the size of the part")
    a = a.parse_args()
    d, here = json.loads(a.proof.read_text("utf-8")), a.proof.resolve().parent
    T = WORDS.get(d.get("language", "en"), WORDS["en"])
    num = lambda x, n=1: f"{x:.{n}f}".replace(".", "," if d.get("language") == "de" else ".")
    W, HEAD, BEND, TIP = 560, 60, 620, 430
    stands = d.get("stands", False)
    sheet = Image.new("RGB", (W * len(d["rounds"]) * 2, (HEAD + BEND + (2 * TIP if stands else 0) + 70) * 2), "white")
    pen, final = ImageDraw.Draw(sheet), 0

    def say(x, y, parts, size=19):
        for text, good in parts:
            pen.text((x * 2, y * 2), text, font=font(size * 2), fill={None: "#333", True: "#1c7a3c", False: "#b3202c"}[good])
            x += pen.textlength(text, font=font(size * 2)) / 2

    results = []
    for name, r in d["rounds"].items():
        r = {**d, **r}
        mat = r["material"]
        p, t = tets(here / r["part"], a.size or r.get("size", 7))
        faces, res = bend(p, t, mat["E"], mat.get("nu", .38), r["fixed"], r["loads"])
        part = trimesh.Trimesh(p.T, faces, process=False)
        part.fix_normals()
        others = [(mesh_of(here / f), look) for f, look in r.get("with", [])]
        thing = r.get("thing") and (mesh_of(here / r["thing"][0]), r["thing"][1])
        results.append((name, r, mat, p.T, faces, res, part, others, thing))
    everything = np.array([m.bounds for *_, part, others, thing in results for m in (part, *(o for o, _ in others), *((thing[0],) if thing else ()))])
    bounds = np.array([everything[:, 0].min(0), everything[:, 1].max(0)])
    span = np.ptp(bounds, 0).max()
    use = next(iter(d["loads"]))
    zoom = nice(.10 * span / max(max(np.linalg.norm(x[5][use]["u"], axis=1).max() for x in results), 1e-9))       # the same for all rounds, otherwise they cannot be compared
    for k, (name, r, mat, v, faces, res, part, others, thing) in enumerate(results):
        x0, weak = k * W, 0                                              # older rounds may be weak, the last one counts
        if r.get("compare"):
            pen.rectangle([2 * x0 + 4, 0, 2 * (x0 + W), sheet.height], fill="#f3f5f8")
            say(x0 + 20, 46, [(T["compare"], None)], 15)
        say(x0 + 20, 16, [(name, None)], 26)
        # bending: colours from the load that needs most, movement from the first one
        need = {n: l.get("safety", 2) * res[n]["peak"] / mat["limit"] for n, l in r["loads"].items()}
        hard = max(need, key=need.get)
        cam = Camera(r.get("view", [1, -.45, .22]), bounds, (2 * (x0 + 30), 2 * (HEAD + 40), 2 * (x0 + W - 30), 2 * (HEAD + BEND - 130)))
        if thing:
            outline(cam, sheet, [thing[0]], fill="#f1f1ef", outline="#c9c9c5")
        outline(cam, sheet, [part], outline="#9a9a9a", width=3)
        cam.paint(pen, v + res[use]["u"] * zoom, faces, colour(res[hard]["stress"][faces].mean(1) * r["loads"][hard].get("safety", 2) / mat["limit"]))
        y = HEAD + BEND - 112
        for n in r["loads"]:
            spot = res[n]["where"]
            pointed = spot["share"] > .35 and spot["share"] > 1.7 * spot["mass"]
            if pointed and n == use:
                q, wide = cam(spot["at"] + zoom * res[use]["u"][np.argmin(np.linalg.norm(v - spot["at"], axis=1))])[0], spot["radius"] * cam.s
                pen.ellipse([*(q - wide), *(q + wide)], outline="#222222", width=5)
                say(x0 + 20, y + 82, [(T["where"].format(round(spot["share"] * 100), round(spot["mass"] * 100)), None)], 16)
            print(f"WHERE {name}: {n}: {spot['share'] * 100:.0f} % of the give comes from {spot['mass'] * 100:.0f} % of the material, within {spot['radius']:.0f} mm of {spot['at'].round().astype(int).tolist()}. "
                  + (f"Stiffen there first: twice as stiff only there takes off {spot['share'] * 50:.0f} %" if pointed else "Spread out: no single place to stiffen"))
        say(x0 + 20, HEAD + 6, [(f"{T['bend']}  ({T['shown'].format(zoom)})", None)], 18)
        big = np.linalg.norm(res[use]["u"], axis=1).max()
        good = "bend_max" not in r or big <= r["bend_max"]
        lines = [[(f"{use}: {T['moves']} ", None), (f"{num(big)} mm", good if "bend_max" in r else None)]]
        weak += not good
        print(f"{'OK  ' if good else 'WEAK'}  {name}: {use}: moves {big:.2f} mm" + (f", limit {r['bend_max']}" if "bend_max" in r else ""))
        for n, l in r["loads"].items():
            sf, want = mat["limit"] / res[n]["peak"], l.get("safety", 2)
            weak += sf < want
            print(f"{'OK  ' if sf >= want else 'WEAK'}  {name}: {n}: {res[n]['peak']:.1f} MPa of {mat['limit']}, safety {sf:.1f}, wanted {want}")
            if n == hard:
                lines.append([(f"{n}: {T['safety']} ", None), (num(sf), sf >= want), (f"  ({T['limit']} {num(want)})", None)])
        for i, l in enumerate(lines):
            say(x0 + 20, y + 28 * i, l)
        for i in range(160):
            pen.rectangle([2 * (x0 + 20 + i), 2 * (y + 64), 2 * (x0 + 21 + i), 2 * (y + 74)], fill=tuple(int(c) for c in colour(np.array(i / 160))))
        say(x0 + 190, y + 59, [(f"{T['low']} → {T['high']}", None)], 15)
        # tipping
        if not stands:
            final = final if r.get("compare") else weak
            continue
        own = [(part, grams(part, r, mat["density"])), *((o, grams(o, look, mat["density"])) for o, look in others)]
        top = r.get("push_height", bounds[1][2])
        full = tipping(own + ([(thing[0], grams(*thing, 1))] if thing else []), top, min(o.bounds[0][2] for o, _ in own))
        empty = tipping(own, part.bounds[1][2])
        print(f"INFO  {name}: {empty['grams']:.0f} g empty, {full['grams']:.0f} g in use")
        for j, (axis, view, word) in enumerate(((0, [0, -1, 0.0001], "side"), (1, [1, 0, 0.0001], "front"))):
            top_y = HEAD + BEND + j * TIP
            pen.line([(2 * (x0 + 20), 2 * top_y), (2 * (x0 + W - 20), 2 * top_y)], fill="#dddddd", width=2)
            s, e = worst(full, axis), worst(empty, axis)
            wide = bounds.copy()
            wide[0] -= .12 * span
            wide[1] += .12 * span
            wide[0][2], wide[1][2] = bounds[0][2], bounds[1][2]
            cam = Camera(view, wide, (2 * (x0 + 20), 2 * (top_y + 38), 2 * (x0 + W - 20), 2 * (top_y + TIP - 74)))
            if thing:
                outline(cam, sheet, [thing[0]], fill="#e8e8e5", outline="#bdbdb8")
            outline(cam, sheet, [o for o, _ in own], fill="#54585e", outline="#2e3136")
            c, h = full["centre"], full["floor"]
            out = np.array([*s["out"], 0]) * ([1, 0, 0] if axis == 0 else [0, 1, 0])
            out = out / np.linalg.norm(out)
            foot = np.array([c[0], c[1], h]) + out * s["reach"]
            good = s["angle"] >= r.get("tip_min", 15) and s["push"] >= r.get("push_min", 0)
            line = "#1c7a3c" if good else "#b3202c"
            g, q, o = cam(c)[0], cam(foot)[0], cam([c[0], c[1], h])[0]
            pen.line([tuple(cam([*(bounds[0][:2] - span), h])[0]), tuple(cam([*(bounds[1][:2] + span), h])[0])], fill="#999999", width=3)
            pen.line([tuple(g), tuple(q)], fill=line, width=6)
            pen.line([tuple(g), tuple(o)], fill="#777777", width=3)
            pen.ellipse([*(q - 9), *(q + 9)], fill=line)
            pen.ellipse([*(g - 15), *(g + 15)], fill="white", outline="black", width=4)
            pen.pieslice([*(g - 15), *(g + 15)], 0, 90, fill="black"), pen.pieslice([*(g - 15), *(g + 15)], 180, 270, fill="black")
            tip_at = cam([c[0], c[1], top])[0]
            start = tip_at - (q - o) / max(np.linalg.norm(q - o), 1) * 130
            pen.line([tuple(start), tuple(tip_at)], fill=line, width=10)
            w = np.sign(tip_at[0] - start[0]) or 1
            pen.polygon([(tip_at[0] + 14 * w, tip_at[1]), (tip_at[0] - 14 * w, tip_at[1] - 16), (tip_at[0] - 14 * w, tip_at[1] + 16)], fill=line)
            say(x0 + 20, top_y + 8, [(f"{T['tip']} {T[word]}", None)], 18)
            ok_a, ok_p = s["angle"] >= r.get("tip_min", 15), s["push"] >= r.get("push_min", 0)
            say(x0 + 20, top_y + TIP - 64, [(f"{T['falls']} ", None), (f"{s['angle']:.0f}°", ok_a), (f",  {T['push']} ", None), (f"{num(s['push'])} N", ok_p), (f"  (≈ {s['push'] / G * 1000:.0f} g)", None)])
            ok_e = e["angle"] >= r.get("tip_min", 15)
            say(x0 + 20, top_y + TIP - 36, [(f"{T['empty']}: {T['falls']} ", None), (f"{e['angle']:.0f}°", ok_e), (f"   {T['limit']}: {r.get('tip_min', 15)}°" + (f", {num(r['push_min'])} N" if "push_min" in r else ""), None)], 16)
            weak += (not ok_a) + (not ok_p) + (not ok_e)
            print(f"{'OK  ' if good else 'WEAK'}  {name}: tips {'sideways' if axis == 0 else 'to front or back'} from {s['angle']:.0f} degrees, a push of {s['push']:.2f} N at {top:.0f} mm is enough")
            print(f"{'OK  ' if ok_e else 'WEAK'}  {name}: empty from {e['angle']:.0f} degrees")
        say(x0 + 20, HEAD + BEND + 2 * TIP + 6, [(f"{T['mass']}: {empty['grams']:.0f} g", None)], 19)
        if not r.get("compare"):
            final = weak
    for k in range(1, len(results)):
        pen.line([(2 * k * W, 40), (2 * k * W, sheet.height - 40)], fill="#c8c8c8", width=3)
    sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS).save(a.out)
    print(f"{a.out} written, {len(results)} rounds. Last round: " + (f"{final} WEAK points. Change the shape and add a round" if final else "all limits met"))
    sys.exit(bool(final))


if __name__ == "__main__":
    main()
