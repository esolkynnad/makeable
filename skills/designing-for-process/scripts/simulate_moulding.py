# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "rtree", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8"]
# ///
"""Opens the mould and lets the part freeze. For injection moulding and casting.

  uv run simulate_moulding.py open part.step --half cavity.step:0,0,1 --half core.step:0,0,-1 [--slide slide.step:1,0,0] --eject 0,0,1
  uv run simulate_moulding.py open part.step --parting 1,0,0@0 --eject 1,0,0
  uv run simulate_moulding.py freeze part.step --gate X,Y,Z [--material abs|pc|pp|pa|pom|alu] [--pressure 40]

open    The halves and slides leave one after the other in the given order along their direction, then the part leaves the last half along --eject. The whole path is checked, not single positions.
        --parting DIRECTION@PLACE makes two halves with a flat parting plane by itself, for example 1,0,0@0 for the plane x = 0.
        It also checks that the tool closes: halves do not cut into the part or into each other, and there is no gap between tool and part.
freeze  Thick places that are cut off from the gate or feeder by a thinner one: they shrink without getting more material, so sink marks or cavities appear there. Plastic: cooling time from the thickest
        wall and clamping force from the shadow area. The gate goes to the place that freezes last.

Not covered: flow, weld lines, warping, gas, cooling channels, sticking. OK, OPEN, INFO lines, exit code 1 while something is open."""
import argparse, math, pathlib, sys
import numpy as np, trimesh
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from voxels import Grid, one
from assembly_check import depth_maps, frame_of, solid, width

# thermal diffusivity mm2/s, melt, mould, ejection temperature. Guide values [P], the data sheet wins
PLASTIC = {"abs": (.09, 240, 60, 90), "pc": (.11, 300, 90, 125), "pp": (.07, 230, 35, 80), "pa": (.09, 280, 80, 130), "pom": (.07, 205, 90, 120)}
opened = 0


def say(good, text):
    global opened
    print(("OK    " if good else "OPEN  ") + text)
    opened += not good


def in_the_way(moving, still, side, slack=.05):
    """Width and place of what stops `moving` on its whole way towards `side`."""
    f = frame_of(side)
    a, b = moving.vertices @ f.T, still.vertices @ f.T
    lo, hi = np.maximum(a.min(0), b.min(0))[:2], np.minimum(a.max(0), b.max(0))[:2]
    if (hi <= lo).any():
        return 0, ""
    px = float(np.clip((hi - lo).max() / 500, .05, .5))
    shape = tuple(np.ceil((hi - lo) / px).astype(int) + 1)
    # the still one is hit where it has material above the lower side of the moving one. Lines are compared layer by layer, so nested bodies do not count
    near, far = depth_maps(moving, f, lo, shape, px)[0], depth_maps(still, f, lo, shape, px)[1]
    mask = ndimage.binary_opening(far > near + max(slack, px * .5), iterations=1)
    if not mask.any():
        return 0, ""
    i, j = np.argwhere(mask).mean(0)
    k = tuple(np.argwhere(mask)[np.linalg.norm(np.argwhere(mask) - (i, j), axis=1).argmin()])
    p = np.array([lo[0] + (k[0] + .5) * px, lo[1] + (k[1] + .5) * px, far[k]]) @ f
    return width(mask, px), f"x {p[0]:.0f} y {p[1]:.0f} z {p[2]:.0f}"


def open_mould(a, part):
    tools = []
    for kind, given in (("half", a.half or []), ("slide", a.slide or [])):
        for g in given:
            path, _, way = g.rpartition(":")
            tools.append((f"{kind} {pathlib.Path(path).stem}", one(path), np.array([float(v) for v in way.split(",")])))
    if a.parting:
        way, _, place = a.parting.partition("@")
        n = np.array([float(v) for v in way.split(",")]) / np.linalg.norm([float(v) for v in way.split(",")])
        block = trimesh.creation.box(part.extents + 20, trimesh.transformations.translation_matrix(part.bounds.mean(0)))
        room = trimesh.boolean.difference([block, part, *[m for _, m, _ in tools]])
        # the half on the far side leaves first, the part stays in the other one and leaves it towards --eject
        for side in sorted((n, -n), key=lambda v: float(v @ a.eject), reverse=True):
            half = solid(room).split_by_plane(side.tolist(), float(place or 0) * float(side @ n))[0]
            pieces = [p.volume() for p in half.decompose() if p.volume() > 1]
            name = "half " + ",".join(f"{v + 0:g}" for v in side)
            if len(pieces) > 1:
                say(False, f"{name} falls into {len(pieces)} pieces, the smallest {min(pieces):.0f} mm3. A slide or another parting line is needed")
            raw = half.to_mesh()
            tools.append((name, trimesh.Trimesh(raw.vert_properties[:, :3], raw.tri_verts), side))
    if len([t for t in tools if t[0].startswith("half")]) < 2:
        sys.exit("At least two --half with their direction, or --parting")
    bodies = [("part", solid(part))] + [(n, solid(m)) for n, m, _ in tools]
    for n, b in bodies:
        if b is None:
            sys.exit(f"{n} is not a closed body")
    for i in range(len(bodies)):
        for j in range(i):
            v = (bodies[i][1] ^ bodies[j][1]).volume()
            say(v < max(.002 * part.volume, 1), f"{bodies[j][0]} and {bodies[i][0]} " + ("do not overlap" if v < max(.002 * part.volume, 1) else f"overlap by {v:.0f} mm3"))
    p, k = trimesh.sample.sample_surface(part, 1500, seed=1)
    q = p + part.face_normals[k] * .15
    inside = np.zeros(len(q), bool)
    for _, m, _ in tools:
        inside |= m.contains(q)
    say(inside.mean() > .97, f"tool touches the part on {inside.mean() * 100:.0f} % of its surface" + ("" if inside.mean() > .97 else f", gap for example at x {q[~inside][0][0]:.0f} y {q[~inside][0][1]:.0f} z {q[~inside][0][2]:.0f}"))
    order = [t for t in tools if t[0].startswith("slide")] + [t for t in tools if not t[0].startswith("slide")]
    for i, (n, m, way) in enumerate(order[:-1]):                    # slides first, then the halves, the part stays on the last one
        hits = [f"{o} ({w:.1f} mm wide at {at})" for o, other in [("part", part)] + [(x[0], x[1]) for x in order[i + 1:]] for w, at in [in_the_way(m, other, way)] if w > .2]
        say(not hits, f"{n} leaves along {','.join(f'{v:g}' for v in way)}" + (": free" if not hits else " and tears at " + "; ".join(hits)))
    w, at = in_the_way(part, order[-1][1], a.eject)
    say(w <= .2, f"part leaves {order[-1][0]} along {','.join(f'{v:g}' for v in a.eject)}" + (": free" if w <= .2 else f" and hangs {w:.1f} mm wide at {at}"))


def freeze(a, part):
    px = float(np.clip((np.prod(part.extents) / 2.5e6) ** (1 / 3), .1, 1))
    g = Grid(*part.bounds, px, room=2)
    body = g.fill(part)
    half = ndimage.distance_transform_edt(body) * px
    middle = 2 * float(np.median(half[(half == ndimage.maximum_filter(half, 3)) & body]))
    if middle < 4 * px:
        print(f"INFO  wall {middle:.1f} mm is only {middle / px:.0f} cubes thick, the result is coarse")
    q = np.argwhere(body)
    gate = tuple(q[np.linalg.norm(g.place(q) - a.gate, axis=1).argmin()])
    away = float(np.linalg.norm(g.place(gate) - a.gate))
    if away > 3 * middle:
        sys.exit(f"The gate lies {away:.0f} mm beside the part")
    core = gate                                                     # from the skin into the middle of the wall the gate sits on
    while True:
        lo = np.maximum(np.array(core) - 1, 0)
        window = half[tuple(slice(l, c + 2) for l, c in zip(lo, core))]
        up = tuple(lo + np.unravel_index(window.argmax(), window.shape))
        if half[up] <= half[core]:
            break
        core = up
    near = np.zeros(body.shape, bool)
    near[core] = True
    near = ndimage.binary_dilation(near, iterations=2) & body
    spots, done = [], np.zeros(body.shape, bool)
    for limit in np.linspace(half.max(), px, 40):
        # what is still liquid when a plate of 2 x limit has just frozen, and has no liquid way to the gate
        marks, n = ndimage.label(half > limit, np.ones((3, 3, 3)))
        fed = set(np.unique(marks[near])) - {0}
        for k, box in enumerate(ndimage.find_objects(marks), 1):
            here = marks[box] == k
            if k in fed or done[box][here].any():
                continue
            top = float(half[box][here].max())
            if top > 1.25 * limit and top - limit > 1.2 * px:
                at = np.array(np.unravel_index(np.where(here, half[box], 0).argmax(), here.shape)) + [s.start for s in box]
                spots.append((top * 2, limit * 2, g.place(at)))
                done[box] |= here
    for thick, neck, at in sorted(spots, key=lambda s: -s[0])[:6]:
        say(False, f"thick place {thick:.1f} mm at x {at[0]:.0f} y {at[1]:.0f} z {at[2]:.0f} is cut off by {neck:.1f} mm on its way to the gate")
    if not spots:
        say(True, "every thick place stays connected to the gate until it is solid")
    print(f"INFO  thickest place {2 * half.max():.1f} mm, common wall about {middle:.1f} mm, cubes of {px:.2f} mm")
    if a.material in PLASTIC:
        k, melt, mould, out = PLASTIC[a.material]
        wall = 2 * float(half.max())
        t = wall ** 2 / (math.pi ** 2 * k) * math.log(8 / math.pi ** 2 * (melt - mould) / (out - mould))
        f = frame_of(a.pull)
        v = part.vertices @ f.T
        s = max(np.ptp(v[:, :2], axis=0).max() / 400, .05)
        shape = tuple(np.ceil(np.ptp(v[:, :2], axis=0) / s).astype(int) + 1)
        area = np.isfinite(depth_maps(part, f, v[:, :2].min(0), shape, s)[0]).sum() * s * s
        print(f"INFO  {a.material}: cooling about {t:.0f} s, shadow area {area / 100:.1f} cm2, clamping force about {area * a.pressure / 1000:.0f} kN per cavity at {a.pressure:g} MPa")


def main():
    vec = lambda s: np.array([float(v) for v in s.split(",")])
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("do", choices=("open", "freeze"))
    a.add_argument("part")
    a.add_argument("--half", action="append")
    a.add_argument("--slide", action="append")
    a.add_argument("--parting", help="flat parting plane, DIRECTION@PLACE")
    a.add_argument("--eject", type=vec, default=np.array([0, 0, 1.]))
    a.add_argument("--pull", type=vec, default=np.array([0, 0, 1.]))
    a.add_argument("--gate", type=vec)
    a.add_argument("--material", choices=[*PLASTIC, "alu"], default="abs")
    a.add_argument("--pressure", type=float, default=40)
    argv = [f" {v}" if v.startswith("-") and (v[1:2].isdigit() or v[1:2] == ".") else v for v in sys.argv[1:]]
    a = a.parse_args(argv)
    part = one(a.part)
    if a.do == "freeze":
        if a.gate is None:
            sys.exit("freeze needs --gate X,Y,Z")
        freeze(a, part)
    else:
        open_mould(a, part)
    print(f"{opened} open" if opened else "Nothing open. The mould maker still decides.")
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
