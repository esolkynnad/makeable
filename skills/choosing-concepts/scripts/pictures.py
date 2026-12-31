# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "pillow", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8"]
# ///
"""Rough concepts side by side in one picture, all at the same scale, so that a person can choose with their eyes.

  uv run pictures.py "A Bow=a.step" "B Fold=b_foot.stl,b_arm.stl" --with headphones.stl [--view 1,-1,0.6] [--out concepts.png]

Each concept is one or more STEP or STL files in the position of use. --with = the thing it is for, drawn grey, the same in every picture. The side of the user faces -y. Top row at an angle, below from the front and from the side.
Prints outer size, volume and the mass if every part were solid. Look at the picture before you show it."""
import argparse, pathlib, sys
import numpy as np
import trimesh
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "documenting-designs/scripts"))
import guide


def printed(parts, a):
    """Rough mass and time of a filament print: skin of one wall, the rest infill. 10 to 30 g an hour is experience with two printers, not a rule."""
    g = sum((skin := min(abs(m.volume), m.area * a.wall)) + (abs(m.volume) - skin) * a.infill for m in parts) / 1000 * a.density
    return f". Printed with {a.wall:g} mm walls about {g:.0f} g, {g / 30:.0f} to {g / 10:.0f} hours, estimate"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    vec = lambda s: [float(x) for x in s.split(",")]
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("concept", nargs="+", help='"name=file,file"')
    a.add_argument("--with", dest="thing", nargs="*", default=[])
    a.add_argument("--view", type=vec, default=[1, -1.3, .6], help="where the eye stands, seen from the thing")
    a.add_argument("--density", type=float, default=1.27, help="g/cm3 for the solid mass")
    a.add_argument("--wall", type=float, default=1.6, help="wall of a print, for the estimate"), a.add_argument("--infill", type=float, default=.15)
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("concepts.png"))
    a = a.parse_args([f" {v}" if v.startswith("-") and v[1:2].isdigit() else v for v in sys.argv[1:]])
    whole = lambda f: trimesh.util.concatenate(list(guide.load([f]).values()))
    thing = {f"thing {i}": whole(f) for i, f in enumerate(a.thing)}
    found = []
    for c in a.concept:
        name, files = c.split("=", 1)
        found.append((name.strip(), {f"part {i}": whole(f.strip()) for i, f in enumerate(files.split(","))}))
    boxes = [np.array([np.min([m.bounds[0] for m in all_], 0), np.max([m.bounds[1] for m in all_], 0)]) for all_ in ([*p.values(), *thing.values()] for _, p in found)]
    half = np.max([b[1] - b[0] for b in boxes], 0) / 2
    w, tall, low, top = 520, 520, 330, 90
    sheet = Image.new("RGB", (w * len(found), top + tall + 2 * low), "white")
    pen = ImageDraw.Draw(sheet)
    for k, ((name, parts), box) in enumerate(zip(found, boxes)):
        middle = box.mean(0)
        corners = [middle + half * s for s in np.array(np.meshgrid(*[(-1, 1)] * 3)).T.reshape(-1, 3)]
        same = [(c, c) for c in corners]                                        # arrows without length only fix the scale
        y = top
        for view, h in ((a.view, tall), ([0, -1, 0], low), ([1, 0, 0], low)):
            sheet.paste(guide.draw({**parts, **thing}, list(parts), view, [0, 0, 1], arrows=same, size=(w - 10, h - 10)), (k * w + 5, y + 5))
            y += h
        own = np.array([np.min([m.bounds[0] for m in parts.values()], 0), np.max([m.bounds[1] for m in parts.values()], 0)])
        size, cm3 = " x ".join(f"{v:.0f}" for v in own[1] - own[0]), sum(abs(m.volume) for m in parts.values()) / 1000
        pen.text((k * w + 16, 12), name, font=guide.font(28), fill="black")
        pen.text((k * w + 16, 50), f"{size} mm" + (f"  ({len(parts)})" if len(parts) > 1 else ""), font=guide.font(20), fill=(90, 90, 90))
        if k:
            pen.line([(k * w, 12), (k * w, sheet.height - 12)], fill=(200, 200, 200), width=2)
        print(f"INFO  {name}: {size} mm, {len(parts)} part(s), {cm3:.0f} cm3, solid {cm3 * a.density:.0f} g" + printed(parts.values(), a))
    sheet.save(a.out)
    print(f"{a.out} written, all at the same scale. Look at it: do they differ in idea, or only in size?")


if __name__ == "__main__":
    main()
