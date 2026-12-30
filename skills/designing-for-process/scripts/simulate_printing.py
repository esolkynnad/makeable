# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8"]
# ///
"""Builds a part layer by layer and looks for places that start in the air, steep overhang, little hold on the bed and danger of tipping. For filament, resin and other layered processes.

  uv run simulate_printing.py part.stl [--up 0,0,1] [--layer 0.2] [--angle 45] [--try-all]

up = the side of the part that points up on the machine. --try-all compares the six main orientations. Bridges between two sides are reported as overhang, judge them yourself.
Not covered: walls thinner than a line, seams, warping, time. The slicer does that, so slice the file as well. OK, OPEN, INFO lines, exit code 1 while something is open."""
import argparse, pathlib, sys
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from voxels import Grid, one
from assembly_check import frame_of


def build(part, up, layer, angle):
    """dict: height, bed area mm2, islands [(place, area)], overhang area mm2 and its lowest place, tipping = height over the narrow side of the footprint."""
    f = frame_of(up)
    m = part.copy()
    m.vertices = part.vertices @ f.T
    if np.linalg.det(f) < 0:
        m.invert()
    px = float(max(layer, (np.prod(m.extents) / 6e6) ** (1 / 3)))
    g = Grid(*m.bounds, px, room=1)
    v = g.fill(m)
    levels = np.flatnonzero(v.any((0, 1)))
    first = levels[0]
    foot = np.argwhere(v[:, :, first:first + 2].any(2))
    reach = max(1, int(np.ceil(np.tan(np.radians(angle)) - .01))) + 1          # one cube of slack for the grid
    disc = np.hypot(*np.mgrid[-reach:reach + 1, -reach:reach + 1]) <= reach + .3
    islands, steep, lowest = [], 0, None
    for k in levels[1:]:
        now, below = v[:, :, k], v[:, :, k - 1]
        marks, n = ndimage.label(now, np.ones((3, 3)))
        held = np.unique(marks[ndimage.binary_dilation(below, np.ones((3, 3)))])
        for i in set(range(1, n + 1)) - set(held):
            q = np.argwhere(marks == i)
            islands.append((g.place([*q.mean(0), k]) @ f, len(q) * px * px))
        free = now & ~ndimage.binary_dilation(below, disc)
        if free.any():
            steep += free.sum() * px * px
            lowest = g.place([*np.argwhere(free)[0], k]) @ f if lowest is None else lowest
    side = float(min(np.ptp(foot, axis=0) + 1)) * px
    return dict(height=float(m.extents[2]), bed=float(v[:, :, first:first + 2].any(2).sum() * px * px), islands=islands, steep=steep, lowest=lowest, tip=float(m.extents[2]) / side, cube=px)


def main():
    vec = lambda s: np.array([float(x) for x in s.split(",")])
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("part")
    a.add_argument("--up", type=vec, default=np.array([0, 0, 1.]))
    a.add_argument("--layer", type=float, default=.2)
    a.add_argument("--angle", type=float, default=45)
    a.add_argument("--try-all", action="store_true")
    a = a.parse_args([f" {v}" if v.startswith("-") and v[1:2].isdigit() else v for v in sys.argv[1:]])
    part, bad = one(a.part), 0
    at = lambda p: f"x {p[0]:.0f} y {p[1]:.0f} z {p[2]:.0f}"
    if a.try_all:
        for u in np.vstack([np.eye(3), -np.eye(3)]):
            r = build(part, u, max(a.layer, .4), a.angle)
            print(f"INFO  up {','.join(f'{x + 0:g}' for x in u):8} height {r['height']:.0f}, on the bed {r['bed']:.0f} mm2, starts in the air {len(r['islands'])}, overhang {r['steep']:.0f} mm2, height over foot {r['tip']:.1f}")
        return
    r = build(part, a.up, a.layer, a.angle)
    for good, text in ((not r["islands"], "nothing starts in the air" if not r["islands"] else f"{len(r['islands'])} place(s) start in the air: " + "; ".join(f"{at(p)}, {s:.1f} mm2" for p, s in r["islands"][:4])),
                       (r["steep"] < 2, f"overhang beyond {a.angle:g} degrees on {r['steep']:.1f} mm2" + (f", lowest at {at(r['lowest'])}" if r["steep"] >= 2 else "")),
                       (r["bed"] > 60, f"{r['bed']:.0f} mm2 on the bed"),
                       (r["tip"] < 6, f"height {r['height']:.0f} mm is {r['tip']:.1f} times the narrow side of the foot" + ("" if r["tip"] < 6 else ". Danger of tipping: brim, lie down or widen"))):
        print(("OK    " if good else "OPEN  ") + text)
        bad += not good
    print(f"{bad} open" if bad else f"Nothing open (cubes of {r['cube']:.2f} mm). Slice it as well and read the warnings")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
