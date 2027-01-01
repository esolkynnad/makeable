# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "pillow>=10.1", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8"]
# ///
"""Photo-like pictures of design variants: same camera, same light, real colours, next to the thing they are for. Two ways, one scene file.

  uv run studio.py scene.json --quick [--out design.png]            seconds: clean studio look with soft shadow. Needs Sculta, a few MB
  uv run studio.py scene.json [--draft] [--out design.png]          minutes: real light, printed layers. Needs Blender 3.6 or newer, 1 GB. --draft = small and grainy

Without Blender it takes the quick way by itself.

scene.json: {"surfaces": {"body": {"color": "#2b2d30", "kind": "matte print", "layers": [0, 0, 1]}, "line": {"color": "#c8452e", "kind": "satin plastic"}},
  "context": [["headphones.stl", {"color": "#d8d8d6", "kind": "satin plastic"}]],                            the same in every variant
  "variants": {"A Fold": [["a_body.step", "body"]], "B Shell": [["b_body.step", "body"], ["b_line.step", "line"]]},
  "views": {"as you see it": {"from": [1, -1.3, 0.5]}, "back": {"from": [-1, 1.2, 0.5]}, "joint": {"from": [1, -1, 0.3], "look_at": [20, -30, 65], "width": 40}},
  "ground": "#b9b5ae", "size": 800}

All files in the position of use, mm, z up, the side of the user at -y. kinds: matte print, satin plastic, gloss plastic, powder coat, anodised, bare metal, wood, rubber, fabric.
layers = direction in which a print grows: shows 0.2 mm lines, so nobody is disappointed later. look_at + width = close-up of a place, in mm."""
import argparse, json, os, pathlib, shutil, subprocess, sys, tempfile

KINDS = {"matte print": (.62, 0, .35), "satin plastic": (.38, 0, .5), "gloss plastic": (.12, 0, .5), "powder coat": (.55, 0, .4), "anodised": (.42, .85, .5), "bare metal": (.28, 1, .5), "wood": (.6, 0, .3), "rubber": (.85, 0, .2), "fabric": (.95, 0, .1)}


def find_blender():
    name = os.environ.get("BLENDER") or shutil.which("blender")
    if name:
        return name
    found = [p for base in ("C:/Program Files/Blender Foundation", "/Applications") if pathlib.Path(base).exists() for p in (*pathlib.Path(base).glob("Blender*/blender.exe"), *pathlib.Path(base).glob("Blender*.app/Contents/MacOS/Blender"))]
    return str(sorted(found)[-1]) if found else None


def check(d):
    out = []
    looks = [*d.get("surfaces", {}).values(), *(s for v in [d.get("context", []), *d["variants"].values()] for _, s in v if isinstance(s, dict))]
    out += [f"kind {s.get('kind')} is unknown. There are: {', '.join(KINDS)}" for s in looks if s.get("kind", "matte print") not in KINDS]
    out += [f"surface {s} is not described" for v in [d.get("context", []), *d["variants"].values()] for _, s in v if isinstance(s, str) and s not in d.get("surfaces", {})]
    return out


def outside():
    import numpy as np
    from PIL import Image, ImageDraw
    root = pathlib.Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root / "documenting-designs/scripts")]
    import guide, quick, trimesh
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("scene", type=pathlib.Path)
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("design.png"))
    a.add_argument("--draft", action="store_true"), a.add_argument("--quick", action="store_true")
    a = a.parse_args()
    d = json.loads(a.scene.read_text("utf-8"))
    if bad := check(d):
        sys.exit("\n".join(bad))
    blender, sculta = None if a.quick else find_blender(), quick.find_sculta()
    if not blender and not sculta:
        sys.exit(f"Sculta not found{'' if a.quick else ', Blender neither'}. Ask the person whether to install Sculta, it needs Node.js and a few MB: {quick.INSTALL}\nUntil then pictures.py of choosing-concepts draws the variants as lines")
    if not blender and not a.quick:
        print("INFO  no Blender here, so this is the quick way")
    here = a.scene.resolve().parent
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        lo, hi, n = np.full(3, np.inf), np.full(3, -np.inf), 0
        for group in [d.setdefault("context", []), *d["variants"].values()]:
            for entry in group:
                m = trimesh.util.concatenate(list(guide.load([here / entry[0]]).values()))
                lo, hi, n = np.minimum(lo, m.bounds[0]), np.maximum(hi, m.bounds[1]), n + 1
                if blender:
                    m.export(t / f"{n}.stl")
                    entry[0] = str(t / f"{n}.stl")
                else:
                    entry[:] = [m, entry[1], pathlib.Path(entry[0]).name]
        views = d.setdefault("views", {"as you see it": {"from": [1, -1.3, .5]}, "back": {"from": [-1, 1.2, .5]}})
        size = d.get("size", 800) // (2 if a.draft else 1)
        if blender:
            d |= {"bounds": [lo.tolist(), hi.tolist()], "size": size, "samples": 12 if a.draft else d.get("samples", 32), "to": str(t), "kinds": KINDS}
            (t / "job.json").write_text(json.dumps(d), "utf-8")
            r = subprocess.run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", str(t / "job.json")], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                sys.exit("Blender failed:\n" + (r.stdout + r.stderr)[-1500:])
        else:
            for i, j, im in quick.tiles(sculta, {"surfaces": {}, **d, "size": size}, KINDS, t):
                im.save(t / f"{i}_{j}.png")
        alone = len(d["variants"]) == len(views) == 1               # one picture is a product picture, without a title bar
        head = 0 if alone else size // 11
        sheet = Image.new("RGB", (size * len(d["variants"]), (size + 6) * len(views) - 6 + head), "#efefec")
        pen = ImageDraw.Draw(sheet)
        for i, name in enumerate(d["variants"]):
            if not alone:
                pen.text((i * size + head // 3, head // 5), name, font=guide.font(head // 2), fill="#222")
            for j in range(len(views)):
                sheet.paste(Image.open(t / f"{i}_{j}.png").convert("RGB"), (i * size + 3 * (i > 0), head + j * (size + 6)))
    sheet.save(a.out)
    print(f"{a.out} written: {len(d['variants'])} variants, {len(views)} views. Look at it: outline, joints, ends. A picture hides wrong sizes, so the checks still count")


def inside():
    import math
    import bpy
    from mathutils import Vector
    d = json.loads(pathlib.Path(sys.argv[sys.argv.index("--") + 1]).read_text("utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    lo, hi = map(Vector, d["bounds"])
    mid, reach = (lo + hi) / 2, (hi - lo).length / 2
    k = 1 / reach                                                       # the scene always fits into a ball of radius 1
    place = lambda p: (Vector(p) - Vector((mid.x, mid.y, lo.z))) * k
    linear = lambda h: tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)))

    def material(s):
        rough, metal, spec = d["kinds"][s.get("kind", "matte print")]
        m = bpy.data.materials.new("m")
        if not m.use_nodes:
            m.use_nodes = True
        nodes, links = m.node_tree.nodes, m.node_tree.links
        b = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        for name, value in (("Base Color", (*linear(s.get("color", "#808080")), 1)), ("Roughness", rough), ("Metallic", metal), ("Specular IOR Level", spec), ("Specular", spec)):
            if name in b.inputs:
                b.inputs[name].default_value = value
        if s.get("layers"):
            axis = Vector(s["layers"]).normalized()
            at, dot, wave, bump = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeBump")
            dot.operation, dot.inputs[1].default_value = "DOT_PRODUCT", axis * (2 * math.pi / (.2 * k))
            wave.operation, bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = "SINE", .35, .02 * k
            links.new(at.outputs["Position"], dot.inputs[0]), links.new(dot.outputs["Value"], wave.inputs[0]), links.new(wave.outputs[0], bump.inputs["Height"]), links.new(bump.outputs[0], b.inputs["Normal"])
        return m

    def add(path, s):
        (bpy.ops.wm.stl_import if hasattr(bpy.ops.wm, "stl_import") else bpy.ops.import_mesh.stl)(filepath=path)
        o = bpy.context.object
        o.data.transform(o.matrix_world)
        o.matrix_world.identity()
        for v in o.data.vertices:
            v.co = place(v.co)
        o.data.materials.append(material(d["surfaces"][s] if isinstance(s, str) else s))
        if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(25))
        return o

    for f, s in d["context"]:
        add(f, s)
    groups = [[add(f, s) for f, s in v] for v in d["variants"].values()]
    rig = bpy.data.objects.new("rig", None)
    sc.collection.objects.link(rig)
    profile = [(-14, 0)] + [(5 + 3 * math.sin(i / 24 * math.pi / 2), 3 - 3 * math.cos(i / 24 * math.pi / 2)) for i in range(25)] + [(8, 16)]
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(x, y, z - .002) for y, z in profile for x in (-25, 25)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(profile) - 1)])
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material({"color": d.get("ground", "#b9b5ae"), "kind": "rubber"}))
    ground = bpy.data.objects.new("ground", me)
    ground.parent = rig
    sc.collection.objects.link(ground)
    centre = place(mid)
    for loc, size, power in (((-3.4, -3.4, 4.2), 2.4, 260), ((3.4, 1.6, 2.6), 1.6, 190), ((1.6, -4.6, 1.6), 3, 70)):
        light = bpy.data.lights.new("l", "AREA")
        light.shape, light.size, light.energy = "DISK", size, power
        o = bpy.data.objects.new("l", light)
        o.location, o.parent = loc, rig
        o.rotation_euler = (centre - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
    sc.world = bpy.data.worlds.new("w")
    if not sc.world.use_nodes:
        sc.world.use_nodes = True
    back = sc.world.node_tree.nodes["Background"]
    back.inputs["Color"].default_value, back.inputs["Strength"].default_value = (.92, .95, 1, 1), .35
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.lens, cam.data.clip_start = 85, .01
    sc.collection.objects.link(cam)
    sc.camera, r = cam, sc.render
    r.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", d["samples"], True
    r.threads_mode, r.threads = "FIXED", max(1, (os.cpu_count() or 4) - 2)
    r.resolution_x = r.resolution_y = d["size"]
    try:
        sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = .3
    half = math.atan(18 / 85)
    for j, v in enumerate(d["views"].values()):
        look = Vector(v["from"]).normalized()
        aim = place(v["look_at"]) if v.get("look_at") else centre
        away = v["width"] * k / 2 / math.tan(half) if v.get("width") else .92 / math.sin(half)
        cam.location = aim + look * away
        cam.rotation_euler = (-look).to_track_quat("-Z", "Y").to_euler()
        rig.rotation_euler.z = math.atan2(look.y, look.x) - math.atan2(-1.3, 1)
        for i in range(len(groups)):
            for g, objects in enumerate(groups):
                for o in objects:
                    o.hide_render = g != i
            r.filepath = str(pathlib.Path(d["to"]) / f"{i}_{j}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    inside() if "bpy" in sys.modules else outside()
