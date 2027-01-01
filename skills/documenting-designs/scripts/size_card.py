# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8", "pillow>=10.1"]
# ///
"""How big is it? One picture with width, depth and height, beside something everybody has held. For printed parts and everything you make yourself. Shops get drawing.py instead.

  uv run size_card.py part.step [more.step] [--with headphones.stl] [--beside can] [--dim "0,-62,8 0,60,8 0,0,20 foot"] [--language de] [--out size.png]

Position of use, z up, the user at -y. --with = the thing it is for, drawn white. --beside: can (0.33 l, 66 x 115 mm), card (bank card, 86 x 54 mm), person (1.75 m, chosen by itself above 0.6 m), none.
--dim = from, to, offset of the line, name: one more size that matters, such as free height or grip width. The value is measured, not typed. Not more than three, it is a picture and no drawing."""
import argparse, pathlib, sys
import numpy as np, trimesh
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guide

WORDS = {"en": ("width", "depth", "height", "front", "side", "for comparison", {"can": "0.33 l can", "card": "bank card", "person": "person, 1.75 m"}), "de": ("Breite", "Tiefe", "Höhe", "von vorn", "von der Seite", "zum Vergleich", {"can": "0,33-l-Dose", "card": "Bankkarte", "person": "Mensch, 1,75 m"})}


def beside(kind, box):
    """Something known, standing on the same floor to the right of the part."""
    if kind == "card":
        m = trimesh.creation.box((85.6, .8, 54))
        half, tall = 42.8, 54
    elif kind == "person":                                          # legs, trunk and head: enough to see the size
        bodies = [trimesh.creation.capsule(hi - lo - 2 * r, r, count=[24, 24]) for r, lo, hi in ((78, 0, 920), (78, 0, 920), (165, 700, 1500), (100, 1480, 1750))]
        for b, x, hi in zip(bodies, (-80, 80, 0, 0), (920, 920, 1500, 1750)):
            b.apply_translation((x, 0, hi - b.bounds[1][2] - 875))
        m = trimesh.boolean.union(bodies)
        half, tall = 160, 1750
    else:
        m = trimesh.creation.cylinder(33, 115, sections=64)
        half, tall = 33, 115
    m.apply_translation([box[1][0] + half + .3 * np.ptp(box, 0).max(), (box[0][1] + box[1][1]) / 2, box[0][2] + tall / 2])
    return m


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("part", nargs="+")
    a.add_argument("--with", dest="thing", nargs="*", default=[])
    a.add_argument("--beside", choices=["can", "card", "person", "none"])
    a.add_argument("--dim", action="append", default=[])
    a.add_argument("--language", choices=list(WORDS), default="en")
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("size.png"))
    a = a.parse_args([f" {v}" if v.startswith("-") and v[1:2].isdigit() else v for v in sys.argv[1:]])
    width, depth, height, front, side, compare, known = WORDS[a.language]
    parts = {f"part {k}": m for k, m in guide.load(a.part).items()}
    box = np.array([np.min([m.bounds[0] for m in parts.values()], 0), np.max([m.bounds[1] for m in parts.values()], 0)])
    size = box[1] - box[0]
    a.beside = a.beside or ("person" if size.max() > 600 else "can")
    extra = {f"thing {k}": m for k, m in guide.load(a.thing).items()} if a.thing else {}
    if a.beside != "none":
        extra["known"] = beside(a.beside, box)
    far = np.array([np.min([m.bounds[0] for m in [*parts.values(), *extra.values()]], 0), np.max([m.bounds[1] for m in [*parts.values(), *extra.values()]], 0)])
    lo, hi, out, mm = box[0], box[1], .13 * size.max(), lambda v: f"{v:.0f} mm"
    own = []
    for d in a.dim:
        p, q, o, *name = d.strip().split(" ", 3)
        p, q, o = (np.array([float(x) for x in v.split(",")]) for v in (p, q, o))
        own.append((p, q, o, " ".join([*name, mm(np.linalg.norm(q - p))])))
        print(f"INFO  {' '.join(name) or 'size'}: {np.linalg.norm(q - p):.1f} mm")
    left, below, before = np.array([far[0][0] - lo[0] - out, 0, 0]), np.array([0, 0, -out]), np.array([0, far[0][1] - lo[1] - out, 0])
    X, Y, Z = np.diag(size)
    everything = {**parts, **extra}
    big = guide.draw(everything, list(parts), [1, -1.6, .75], [0, 0, 1], size=(860, 900), arrows=[(lo + 1.35 * left, lo + 1.35 * left)], dims=[
        (lo, lo + X, before, f"{width} {mm(size[0])}"), (lo + X, lo + X + Y, np.array([out * .8, 0, 0]), f"{depth} {mm(size[1])}"), (lo, lo + Z, left, f"{height} {mm(size[2])}"), *own])
    a_front = guide.draw(everything, list(parts), [0, -1, 0], [0, 0, 1], size=(560, 430), dims=[(lo, lo + X, below, mm(size[0])), (lo, lo + Z, left, mm(size[2]))])
    a_side = guide.draw({k: m for k, m in everything.items() if k != "known"}, list(parts), [1, 0, 0], [0, 0, 1], size=(560, 430), dims=[(lo, lo + Y, below, mm(size[1])), (lo, lo + Z, before, mm(size[2])), *[d for d in own if abs(d[1][0] - d[0][0]) < 1]])
    sheet = Image.new("RGB", (1460, 940), "white")
    pen = ImageDraw.Draw(sheet)
    sheet.paste(big, (10, 20)), sheet.paste(a_front, (890, 40)), sheet.paste(a_side, (890, 500))
    pen.line([(880, 30), (880, 910)], fill=(205, 205, 205), width=2)
    pen.text((900, 14), front, font=guide.font(20), fill=(90, 90, 90)), pen.text((900, 478), side, font=guide.font(20), fill=(90, 90, 90))
    if "known" in extra:
        pen.text((24, 14), f"{compare}: {known[a.beside]}", font=guide.font(20), fill=(90, 90, 90))
    sheet.save(a.out)
    print(f"INFO  width {size[0]:.1f}, depth {size[1]:.1f}, height {size[2]:.1f} mm")
    print(f"{a.out} written. Look at it: is every number readable?")


if __name__ == "__main__":
    main()
