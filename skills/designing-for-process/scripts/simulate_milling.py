# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8", "matplotlib"]
# ///
"""Mills the part out of its block, setup by setup and tool by tool, with holder and clamps, and says what stays.

  uv run simulate_milling.py mill.json [--picture mill.png]

mill.json: {"part": "part.step", "blank": "blank.step" or [x0, y0, z0, x1, y1, z1], "voxel": 0.5,
  "setups": [{"name": "outline", "from": [1, 0, 0], "clamps": [[x0, y0, z0, x1, y1, z1], ...], "down_to": 12,
              "tools": [{"d": 10, "reach": 35, "holder": 40}, {"d": 6, "reach": 25, "holder": 32, "type": "ball"}, {"d": 4.5, "reach": 40, "holder": 30, "type": "drill", "at": [[x, y, z]]}]}]}
from = side the spindle is on, only along x, y or z. reach = free length below the holder. holder = its diameter. clamps = boxes of jaws or fixture in part coordinates, they belong to this setup.
down_to = the tool stays above this coordinate along the spindle axis. type countersink with "angle" 90. at = places of drills and countersinks in part coordinates. Optional "mrr" cm3/min per tool, "feed" mm/min, "change_s" 8, "setup_min" 5 for loading.

How: part, block and clamps become small cubes. Each tool goes over all places as deep as part, clamps and holder allow, and takes the material. That repeats while the holder gets free.
Times are rough: volume by removal rate, skin by feed, defaults for aluminium on a small machine [P]. Not covered: forces, bending of thin walls or cutters, chatter, real tool paths, tolerances
finer than two cubes. So small rests in sharp corners do not show up here, `process_check.py mill` finds them. OK, OPEN, INFO lines, exit code 1 while something is open."""
import argparse, json, pathlib, sys
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from voxels import Grid, one

opened = 0


def say(good, text):
    global opened
    print(("OK    " if good else "OPEN  ") + text)
    opened += not good


def disc(d, px):
    n = max(int(np.ceil(d / 2 / px)), 0)
    y, x = np.ogrid[-n:n + 1, -n:n + 1]
    r = np.sqrt(x * x + y * y) * px
    return r <= max(d / 2 - .25 * px, 0) + 1e-9, r


class Side:
    """Views a grid so that the spindle comes down along the last axis."""
    def __init__(self, way):
        way = np.asarray(way, float)
        self.axis = int(np.abs(way).argmax())
        if np.abs(way).sum() - np.abs(way[self.axis]) > 1e-6:
            sys.exit(f"from {way.tolist()}: only along x, y or z")
        self.up = way[self.axis] > 0

    def view(self, a):
        a = np.moveaxis(a, self.axis, 2)
        return a if self.up else a[:, :, ::-1]


def tops(a):
    """Height in cubes of the highest filled cube in each column, 0 = empty."""
    n = a.shape[2]
    return np.where(a.any(2), n - a[:, :, ::-1].argmax(2), 0).astype(float)


def cut(stock, wall, floor, tool, px, centres=None):
    """Takes material from stock (a view, changed in place). wall: height of what must stay. Returns removed cubes and whether the holder kept it from going deeper."""
    # a drill is as wide as its hole, so it gets the slack that the cubes need
    shape, r = disc(tool["d"] - (1.5 * px if tool.get("type") == "drill" else 0), px)
    lift, kind = np.where(shape, 0., -np.inf), tool.get("type")
    if kind == "ball":
        R = tool["d"] / 2
        lift = np.where(shape, -(R - np.sqrt(np.maximum(R * R - np.minimum(r, R) ** 2, 0))) / px, -np.inf)
    elif kind == "countersink":
        lift = np.where(shape, -r / np.tan(np.radians(tool.get("angle", 90) / 2)) / px, -np.inf)
    shaped = kind in ("ball", "countersink")
    room = int(max(tool.get("holder", tool["d"]) / 2 / px, tool["d"] / 2 / px)) + 2
    stay = np.pad(np.maximum(wall, floor), room, constant_values=floor)
    free = ndimage.grey_dilation(stay, footprint=shape, structure=np.where(shape, lift, 0)) if shaped else ndimage.maximum_filter(stay, footprint=shape)
    holder = disc(tool.get("holder", tool["d"]), px)[0]
    taken, held = 0, False
    for _ in range(12):
        now = np.pad(tops(stock), room)
        tip = np.maximum(free, ndimage.maximum_filter(np.maximum(now, stay), footprint=holder) - tool["reach"] / px)
        held = (tip > free + .5)
        if centres is not None:
            keep = np.zeros(tip.shape, bool)
            for i, j in centres:
                keep[i + room, j + room] = True
            tip, held = np.where(keep, tip, 1e6), held & keep
        low = ndimage.grey_erosion(tip, footprint=shape, structure=np.where(shape, lift, 0)) if shaped else ndimage.minimum_filter(tip, footprint=shape)
        low = low[room:-room, room:-room]
        gone = stock & (np.arange(stock.shape[2])[None, None] >= np.round(low)[:, :, None])
        n = int(gone.sum())
        stock &= ~gone
        taken += n
        if not n:
            break
    return taken, bool(held[room:-room, room:-room].any())


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("job", type=pathlib.Path)
    a.add_argument("--picture")
    a = a.parse_args()
    d, here = json.loads(a.job.read_text("utf-8")), a.job.resolve().parent
    part = one(here / d["part"])
    raw = d["blank"]
    blank = None if isinstance(raw, list) else one(here / raw)
    lo, hi = (np.array(raw[:3], float), np.array(raw[3:], float)) if blank is None else blank.bounds
    px = d.get("voxel") or float(np.clip((np.prod(hi - lo) / 1.5e6) ** (1 / 3), .25, 1.5))
    g = Grid(np.minimum(lo, part.bounds[0]), np.maximum(hi, part.bounds[1]), px, room=1)
    target, stock = g.fill(part), g.box(raw) if blank is None else g.fill(blank)
    cm3 = px ** 3 / 1000
    out = ndimage.binary_opening(target & ~stock, iterations=1)
    say(not out.any(), "the part lies inside its block" if not out.any() else f"the part sticks out of the block at {g.extent(out)}")
    start, minutes, pictures = stock.sum(), 0, []
    print(f"INFO  block {start * cm3:.1f} cm3, part {target.sum() * cm3:.1f} cm3, {100 - target.sum() / start * 100:.0f} % becomes chips, cubes of {px:.2f} mm")
    for i, s in enumerate(d["setups"], 1):
        side = Side(s["from"])
        view, wall3 = side.view(stock), side.view(target)
        n = view.shape[2]
        level = lambda c: (c - g.lo[side.axis]) / px if side.up else n - (c - g.lo[side.axis]) / px
        clamps = np.zeros(stock.shape, bool)
        for b in s.get("clamps", []):
            lo_, hi_ = np.array(b[:3]), np.array(b[3:])
            near = [lo_[k] <= g.place([0] * 3)[k] + g.shape[k] * px and hi_[k] >= g.lo[k] for k in range(3)]
            box = g.box(np.r_[lo_, hi_])
            touch = ndimage.binary_dilation(box, iterations=2) & stock
            say(all(near) and touch.any(), f"setup {i} {s.get('name', '')}: clamp {'touches the piece on ' + format(touch.sum() * px * px / 100 / 2, '.1f') + ' cm2' if touch.any() else 'does not touch the piece'}")
            clamps |= box
        stock_before = stock.copy()
        stock &= ~clamps | stock                        # clamps never add material
        wall = np.maximum(tops(wall3), tops(side.view(clamps)))
        floor = max(level(s["down_to"]), 0) if "down_to" in s else 0
        for t in s["tools"]:
            centres = None
            if t.get("type") in ("drill", "countersink"):
                other = [k for k in range(3) if k != side.axis]
                centres = [tuple(np.floor((np.array(p)[other] - g.lo[other]) / px).astype(int)) for p in t["at"]]
            taken, held = cut(view, wall, floor, t, px, centres)
            vol = taken * cm3
            feed = t.get("feed", 800)
            rate = t.get("mrr", min(.25 * t["d"] ** 2 * 1.5, 60) if centres is None else .785 * t["d"] ** 2 * .2)
            fresh = ndimage.binary_dilation(stock_before & ~stock) & target
            time = vol / rate + (fresh.sum() * px * px / (.5 * t["d"] * feed) if t is s["tools"][-1] and centres is None else 0) + t.get("change_s", 8) / 60
            minutes += time
            print(f"INFO  setup {i} {s.get('name', '')}: {t.get('type', 'end mill')} {t['d']:g} takes {vol:.1f} cm3, about {time:.1f} min" + (", the holder keeps it from going deeper in places" if held else ""))
            if taken == 0:
                say(False, f"setup {i}: {t.get('type', 'end mill')} {t['d']:g} has nothing to do or gets nowhere")
        pieces, count = ndimage.label(stock)
        sizes = np.bincount(pieces.ravel())[1:]
        loose = [k for k in range(count) if sizes[k] * cm3 > .05 and not (target & (pieces == k + 1)).sum() > .5 * target.sum()] if count > 1 else []
        say(not loose, f"setup {i}: " + ("nothing comes loose" if not loose else f"{len(loose)} piece(s) come loose, the largest at {g.extent(pieces == max(loose, key=lambda k: sizes[k]) + 1)}. Leave tabs or change the order"))
        minutes += s.get("setup_min", d.get("setup_min", 5))
        pictures.append((f"{i}. {s.get('name', '')}", stock.copy(), side.axis))
    rest = stock & ~ndimage.binary_dilation(target, iterations=1)
    marks, count = ndimage.label(rest)
    big = sorted(((float((marks == k).sum() * cm3 * 1000), k) for k in range(1, count + 1)), reverse=True)[:5] if count < 400 else [(rest.sum() * cm3 * 1000, 0)]
    big = [(v, k) for v, k in big if v > max(20 * px ** 3, 2)]
    say(not big, "all material outside the part is gone" if not big else f"{sum(v for v, _ in big):.0f} mm3 stay where the drawing has nothing")
    for v, k in big:
        print(f"             {v:.0f} mm3 at {g.extent(marks == k if k else rest)}")
    print(f"INFO  about {minutes:.0f} min per piece including loading of {len(d['setups'])} setups, without programming. An estimate, no offer")
    if a.picture:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, len(pictures), figsize=(5 * len(pictures), 5), squeeze=False)
        for ax, (name, body, axis) in zip(axes[0], pictures):
            depth = tops(np.moveaxis(body, axis, 2))
            left = (body & ~target).any(axis)
            img = np.where(depth > 0, .35 + .6 * depth / body.shape[axis], np.nan)
            rgb = np.dstack([np.where(left, 1, img), np.where(left, .75 * img + .1, img), np.where(left, .3 * img, img)])
            ax.imshow(np.nan_to_num(rgb, nan=1).transpose(1, 0, 2), origin="lower")
            ax.set_title(name + ", orange = still to cut")
            ax.axis("off")
        fig.tight_layout()
        fig.savefig(a.picture, dpi=100)
    print(f"{opened} open" if opened else "Nothing open. The programmer still decides on tools and paths.")
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
