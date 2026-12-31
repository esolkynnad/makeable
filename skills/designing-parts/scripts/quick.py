"""Studio pictures in seconds with Sculta (npm package sculta-3d, a few MB, needs only Node.js). studio.py calls this, see there for the scene file.

Sculta knows one slanted camera: parallel rays, 28.8 degrees from above, everything fitted to the picture. Free views come from the model: it is turned, and stretched along the two directions that
give the same picture as a lower or higher eye. So the ground and its shadow stay flat. Views from below, level or straight from above turn the thing itself, as in the hand."""
import json, math, os, pathlib, shutil, subprocess
import numpy as np
from PIL import Image

VERSION = "0.5.1"                                                       # the version this was measured with
INSTALL = f"npm install --ignore-scripts --prefix ~/.local/share/sculta sculta-3d@{VERSION}"
EYE = math.atan(.55)                                                    # height of the camera, measured
FULL, FIT, MIDDLE = 2048, (1760, 1738), (1024, 1035)                    # picture, room for the model, its centre: pixels, measured
MOST = 190_000                                                          # triangles Sculta accepts per part, with a reserve
FILES = 32                                                              # files Sculta accepts per picture, measured. One more, and it finds none of them


def find_sculta():
    """Command as a list, or None. SCULTA = path to the program or to sculta.mjs."""
    places = [os.environ.get("SCULTA"), shutil.which("sculta"), *(b / "node_modules/sculta-3d/bin/sculta.mjs" for b in (pathlib.Path.home() / ".local/share/sculta", pathlib.Path.cwd()))]
    for p in places:
        if p and pathlib.Path(p).exists():
            js = pathlib.Path(p).parent / "node_modules/sculta-3d/bin/sculta.mjs"      # Windows: the npm shim is a .cmd, Node runs the file behind it
            p = js if js.exists() else pathlib.Path(p)
            node = shutil.which("node")
            if p.suffix != ".mjs":
                return [str(p)]
            if node:
                return [node, str(p)]
    return None


def stance(look):
    """3 x 3 matrix that puts the model so that the fixed camera sees it from the side look."""
    x, y, z = np.asarray(look, float) / np.linalg.norm(look)
    up = math.asin(np.clip(z, -1, 1))
    turn = lambda a, i, j: np.array([[1 if r == c and r not in (i, j) else math.cos(a) if r == c else -math.sin(a) if (r, c) == (i, j) else math.sin(a) if (r, c) == (j, i) else 0 for c in range(3)] for r in range(3)])
    flat = turn(-math.pi / 2 - (math.atan2(y, x) if math.hypot(x, y) > 1e-9 else -math.pi / 2), 0, 1)       # the eye is now at -y
    if math.radians(8) <= up <= math.radians(65):
        own = np.diag([1, math.sin(up) / math.sin(EYE), math.cos(up) / math.cos(EYE)])
    else:
        own = turn(up - EYE, 1, 2)
    return turn(math.pi / 4, 0, 1) @ own @ flat


def screen(points):
    """mm right and up in the picture, for points of the turned model."""
    p = np.asarray(points)
    return np.c_[(p[:, 0] + p[:, 1]) / 2 ** .5, p[:, 2] * math.cos(EYE) + (p[:, 1] - p[:, 0]) / 2 ** .5 * math.sin(EYE)]


def lighter(m, name):
    """Fewer triangles where a part has more than Sculta takes. Up to 0.1 mm away from the original, for the picture only."""
    import manifold3d, trimesh
    if len(m.faces) <= MOST:
        return m
    s = manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    for far in (.01, .03, .1):
        if s.status() == manifold3d.Error.NoError and (t := s.simplify(far)).num_tri() <= MOST:
            g = t.to_mesh()
            return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts)
    raise SystemExit(f"{name} has {len(m.faces)} triangles, Sculta takes {MOST}. Export it coarser, or leave out --quick for Blender")


def crop(m, middle, half):
    """Only what the close-up shows, cut along the view, so the cuts are never seen. That gives a close-up all pixels."""
    import manifold3d, trimesh
    s = manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    if s.status() != manifold3d.Error.NoError:
        return m
    right, high = np.array([1, 1, 0]) / 2 ** .5, np.array([-math.sin(EYE) / 2 ** .5, math.sin(EYE) / 2 ** .5, math.cos(EYE)])
    for n, at in ((right, middle[0]), (high, middle[1])):
        s = s.trim_by_plane(n, at - half).trim_by_plane(-n, -at - half)
    g = s.to_mesh()
    return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts) if len(g.tri_verts) else None


def packs(looks, sizes):
    """Which parts share a file: each its own as long as there is room, otherwise the smallest ones of the same look together."""
    out = [[i] for i in range(len(looks))]
    size = lambda g: sum(sizes[i] for i in g)
    while len(out) > FILES:
        out.sort(key=size)
        pair = next(((a, b) for j, b in enumerate(out) for a in out[:j] if looks[a[0]] == looks[b[0]] and size(a) + size(b) <= MOST), None)
        if not pair:
            raise SystemExit(f"{len(looks)} parts do not fit into {FILES} files. Use fewer surfaces, or leave out what is hidden")
        out.remove(pair[0]), out.remove(pair[1]), out.append(sorted(pair[0] + pair[1]))
    return sorted(out)


def picture(command, parts, middle, half, size, where):
    """One tile: parts = [(turned mesh, colour, roughness, metal)], middle and half = the window in mm."""
    import trimesh
    lines, seen, groups = ['units("mm")'], [], packs([p[1:] for p in parts], [len(p[0].faces) for p in parts])
    for i, g in enumerate(groups):
        m, colour, rough, metal = parts[g[0]] if len(g) == 1 else (trimesh.util.concatenate([parts[k][0] for k in g]), *parts[g[0]][1:])
        m.export(where / f"p{i}.stl")
        seen.append(screen(m.vertices))
        rgb = ", ".join(f"{int(colour.lstrip('#')[k:k + 2], 16) / 255:.3f}" for k in (0, 2, 4))
        lines.append(f'p{i} = load("p{i}.stl") | smooth(35) | mat("m{i}", color=({rgb}), roughness={rough}, metallic={metal})')
    (where / "scene.sculta").write_text("\n".join(lines) + "\n", "utf-8")
    (where / "o.png").unlink(missing_ok=True)
    r = subprocess.run([*command, "eval", "--no-strict", "--scene", "--render", "o.png", "--view", "iso", "--size", str(FULL), "scene.sculta"], cwd=where, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    said = r.stdout + r.stderr
    if not (where / "o.png").exists():
        raise SystemExit("Sculta failed:\n" + said[-1500:])
    seen = np.concatenate(seen)
    lo, hi = seen.min(0), seen.max(0)
    k = min(FIT / (hi - lo))                                            # pixels per mm in the full picture
    im = np.asarray(Image.open(where / "o.png").convert("RGB")).copy()
    im[:60, :120] = im[:60, 120:121]                                    # the word ISO in the corner
    x, y = MIDDLE + (np.asarray(middle) - (lo + hi) / 2) * k * (1, -1)
    box = np.round([x - half * k, y - half * k, x + half * k, y + half * k]).astype(int)
    more = int(max(0, -box.min(), box.max() - FULL))
    if more:                                                            # the backdrop goes on, a shadow that reaches the rim fades out
        plain = np.median(im[:, :8], 1)[:, None]
        rim = np.minimum(np.arange(FULL), np.arange(FULL)[::-1]) / 110
        im = (plain + (im - plain) * np.clip(np.minimum(rim[:, None], rim), 0, 1)[..., None]).astype(np.uint8)
        im = np.pad(im, ((more, more), (more, more), (0, 0)), "edge")
    return Image.fromarray(im).crop(tuple(int(b) + more for b in box)).resize((size, size), Image.LANCZOS), {g[0] for i, g in enumerate(groups) if len(g) == 1 and f"'p{i}' has a self-intersecting" in said}


def tiles(command, scene, kinds, where):
    """scene like in studio.py, with a mesh instead of each file name: yields (variant number, view number, picture). Every variant has the same scale within one view."""
    for note in ({"printed layers are not shown"} if any(s.get("layers") for s in [*scene["surfaces"].values(), *(e[1] for v in scene["variants"].values() for e in v if isinstance(e[1], dict))]) else set()):
        print(f"INFO  {note}, that needs Blender")
    groups, told = [[*scene["context"], *v] for v in scene["variants"].values()], set()
    for j, v in enumerate(scene["views"].values()):
        T = stance(v["from"])
        turned = [[(m.copy().apply_transform(np.block([[T, np.zeros((3, 1))], [np.zeros((1, 3)), 1]])), s, name) for m, s, name in g] for g in groups]
        all_ = np.concatenate([screen(m.vertices) for g in turned for m, _, _ in g])
        middle, half = (all_.min(0) + all_.max(0)) / 2, (all_.max(0) - all_.min(0)).max() / 2 * 1.14
        if v.get("look_at"):
            middle, half = screen([T @ np.asarray(v["look_at"], float)])[0], v.get("width", half * 2) / 2
        for i, g in enumerate(turned):
            parts, names = [], []
            for m, s, name in g:
                s = scene["surfaces"][s] if isinstance(s, str) else s
                m = crop(m, middle, half * 1.15) if v.get("look_at") else m
                if m is not None:
                    rough, metal, _ = kinds[s.get("kind", "matte print")]
                    parts.append((lighter(m, name), s.get("color", "#808080"), rough, metal)), names.append(name)
            if not parts:
                raise SystemExit(f"View {list(scene['views'])[j]}: nothing there at {v['look_at']}")
            im, bad = picture(command, parts, middle, half, scene["size"], where)
            if not v.get("look_at"):
                told |= {names[b] for b in bad}
            yield i, j, im
    for name in sorted(told):
        print(f"OPEN  {name}: triangles pass through each other, says Sculta. Either a fold of some hundredths of a mm from the export, or a real fault. check_mesh.py does not test this: "
              "export again from the CAD model or use the STEP file. If it stays, look at that place in the slicer")
