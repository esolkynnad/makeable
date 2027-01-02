# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8", "pillow>=10.1"]
# ///
"""Exploded view with numbers and parts list. Order and directions come from the assembly check, so the picture shows how the parts really come apart.

  uv run explode.py parts/*.step [--plan plan.json] [--view 1,-1.5,0.8] [--names names.json] [--bought "screw|nut|bearing"] [--out exploded.png] [--json exploded.json]

Parts in mounted position, the plan is the one of assembly_check.py: groups are pulled apart in themselves first, then as a whole. Parts that differ only in a number after the last _
(nut_1, nut_2) get one number in the picture. names.json: {"body_nut_M3": "M3 nut"} = what the list shows. Parts you make are coloured, bought ones white.
OPEN lines and exit code 1 while a part cannot be seen or has no way out."""
import argparse, collections, json, math, pathlib, re, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guide
from assembly_check import Assembly, frame_of, load

BOUGHT = r"(?<![a-z])(screw|bolt|nut|lock_?nut|washer|bearing|rod|pin|magnet|spring|heat_?insert|o_?ring|rope|cable|motor|switch|battery|schraube|mutter|lager|stange|stift|scheibe|feder)s?(?![a-z])"
CLEAR = .25                                 # less than this share visible = hidden behind something, or only seen through a grid
stem = lambda n: re.sub(r"[ _-]+\d{1,2}$", "", n) or n            # nut_M3_1 and nut_M3_2 are one kind, bolt_M8 and bearing_625 keep their size


def spread(check, gap):
    """How far each part moves in the picture. In the order of assembly, each part leaves its place along its way out until it is clear of all parts that are there already."""
    groups = {g: list(m) for g, m in check.groups.items()}
    inside = {p for m in groups.values() for p in m}
    units = {**{n: [n] for n in check.names if n not in inside}, **groups}
    runs = [({p: [p] for p in m}, check.order({p: [p] for p in m})) for m in groups.values()] + [(units, check.order(units))]
    liked = collections.Counter(tuple(np.round(d, 3)) for _, (seq, _) in runs for _, e in seq[1:] for d in (e if isinstance(e, list) else [e[2]]))
    move, faults = {n: np.zeros(3) for n in check.names}, []
    for u, (seq, bad) in runs:
        faults += [text for _, text in bad]
        placed, last = [], None
        for name, e in seq:
            if not placed:
                placed.append(name)
                continue
            if not e:                                                       # snapped in or too tight for the grid: out where the fewest parts are in the way, so nothing hangs in front of a closed cover
                there = {p for x in placed for p in u[x]}
                least = min(len(set().union(*(b[p] for p in u[name])) & there) for b in check.block)
                e = [d for d, b in zip(check.dirs, check.block) if len(set().union(*(b[p] for p in u[name])) & there) == least][:1]
            ways = e if isinstance(e, list) else [e[2]]
            d = np.array(max(ways, key=lambda w: (max(liked[tuple(np.round(w, 3))], liked[tuple(np.round(-np.asarray(w), 3))]), liked[tuple(np.round(w, 3))])), float)
            f = frame_of(d / np.linalg.norm(d))
            at = lambda x: np.vstack([check.parts[p].vertices + move[p] for p in u[x]]) @ f.T
            a, far = at(name), 0
            lo, hi = a.min(0), a.max(0)
            for q in placed:
                b = at(q)
                if (b.max(0)[:2] > lo[:2] + .2).all() and (b.min(0)[:2] < hi[:2] - .2).all():
                    far = max(far, b[:, 2].max() + gap - lo[2])
            far = max(far, gap)
            same = last and last[0] == stem(name) and np.allclose(last[1], f[2])      # four equal screws end side by side
            if same:
                far = max(far, last[2])
            for p in u[name]:
                move[p] = move[p] + f[2] * far
            last = (stem(name), f[2], far)
            placed.append(name)
    return move, faults


def best_view(shown, kinds):
    """The view and up to which most kinds of parts can be seen, tried on small pictures."""
    found = []
    for view in ([1, -1.5, .8], [-1, -1.5, .8], [1, -1.5, -.5], [1.5, -1, .7], [-1.5, -1, .7], [1, 1.5, .8], [-1, 1.5, .8], [.5, -1.5, 1.4]):
        spots = {}
        guide.draw(shown, [], view, [0, 0, 1], size=(700, 520), spots=spots)
        share = [max((spots[n][3] for n in names if n in spots), default=0) for names in kinds.values()]
        found.append((sum(s < CLEAR for s in share), -sum(share), view))
    return min(found)[2]


def number(img, spots, rows):
    """Numbers in circles above and below the drawing, each with a line to its part."""
    w, h = img.size
    r, edge = max(w // 75, 15), 2 * max(w // 75, 15) + 26
    out = Image.new("RGB", (w, h + 2 * edge), "white")
    out.paste(img, (0, edge))
    pen, letters = ImageDraw.Draw(out), guide.font(int(r * 1.15))
    marks = sorted(rows, key=lambda m: m["at"][0])
    top, low = [], []
    middle = np.median([m["at"][1] for m in marks])
    for m in marks:
        (top if m["at"][1] <= middle else low).append(m)
    for side, y in ((top, r + 4), (low, h + 2 * edge - r - 4)):
        step = 2 * r + 8
        x = [m["at"][0] for m in side]
        for _ in range(200):                                                         # push apart until nothing touches
            for i in range(len(x) - 1):
                lack = step - (x[i + 1] - x[i])
                if lack > 0:
                    x[i], x[i + 1] = x[i] - lack / 2, x[i + 1] + lack / 2
            x = [min(max(v, r + 4 + i * step), w - r - 4 - (len(x) - 1 - i) * step) for i, v in enumerate(x)]
        for m, cx in zip(side, x):
            p = (m["at"][0], m["at"][1] + edge)
            pen.line([(cx, y), p], fill=(70, 70, 70), width=2)
            pen.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=guide.LINE)
            pen.ellipse([cx - r, y - r, cx + r, y + r], fill="white", outline=guide.LINE, width=2)
            pen.text((cx, y), str(m["nr"]), font=letters, fill=guide.LINE, anchor="mm")
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("files", nargs="+")
    a.add_argument("--plan", type=pathlib.Path)
    a.add_argument("--names", type=pathlib.Path)
    a.add_argument("--view", type=lambda t: [float(v) for v in t.split(",")], help="default: the one of eight that hides least")
    a.add_argument("--bought", default=BOUGHT)
    a.add_argument("--gap", type=float, help="mm between the parts, default 5 %% of the size")
    a.add_argument("--px", type=float)
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("exploded.png"))
    a.add_argument("--json", type=pathlib.Path, default=pathlib.Path("exploded.json"))
    a = a.parse_args([f" {v}" if re.match(r"-\d", v) else v for v in sys.argv[1:]])
    plan = json.loads(a.plan.read_text("utf-8")) if a.plan else {}
    names = json.loads(a.names.read_text("utf-8")) if a.names else {}
    check = Assembly(load(a.files), plan, a.px)
    if len(check.names) < 2:
        sys.exit("One part cannot be pulled apart")
    size = float(np.linalg.norm(np.ptp(np.vstack([m.bounds for m in check.parts.values()]), 0)))
    move, faults = spread(check, a.gap or size * .05)
    shown = {n: check.parts[n].copy() for n in check.names}
    for n, m in shown.items():
        m.apply_translation(move[n])
    bought = re.compile(a.bought, re.I)
    kinds = collections.OrderedDict()
    for n in shown:
        kinds.setdefault(stem(n), []).append(n)
    a.view = a.view or best_view(shown, kinds)
    flat = np.vstack([m.vertices for m in shown.values()]) @ guide.camera(a.view, [0, 0, 1]).T
    wide, high = np.ptp(flat, 0)[:2]
    shape = (1800, int(np.clip(1800 * high / wide * 1.02, 500, 1500)))
    spots = {}
    img = guide.draw(shown, [n for n in shown if not bought.search(n)], a.view, [0, 0, 1], size=shape, spots=spots)
    to_picture = spots.pop(None)
    pixels = np.asarray(img).copy()                                                  # thin lines behind the parts show where each one belongs
    lines = Image.new("L", img.size, 255)
    pen = ImageDraw.Draw(lines)
    for n in shown:
        if np.linalg.norm(move[n]) > 1e-6:
            c = check.parts[n].bounds.mean(0)
            p, q = to_picture(c), to_picture(c + move[n])
            for k in range(0, int(np.linalg.norm(q - p)), 14):
                e = (q - p) / np.linalg.norm(q - p)
                pen.line([tuple(p + e * k), tuple(p + e * (k + 7))], fill=170, width=1)
    under, empty = np.asarray(lines), (pixels > 250).all(2)
    pixels[empty & (under < 255)] = 175
    img = Image.fromarray(pixels)
    rows, opened = [], [f"no way out found: {t}" for t in faults]
    order = sorted(kinds, key=lambda k: bool(bought.search(k)))                      # own parts get the first numbers
    for nr, k in enumerate(order, 1):
        best = max((spots[n] for n in kinds[k] if n in spots), key=lambda s: (s[3] >= CLEAR, s[2]), default=None)
        rows.append({"nr": nr, "id": k, "name": names.get(k, k.replace("_", " ")), "pieces": len(kinds[k]), "bought": bool(bought.search(k)), "at": best})
        if not best or best[2] < 12 or best[3] < CLEAR:
            opened.append(f"{k} is hidden, {best[3] * 100 if best else 0:.0f} % visible. Another --view, a larger --gap, or a group in the plan that keeps it in the long row")
    number(img, spots, [r for r in rows if r["at"]]).save(a.out, optimize=True)
    a.json.write_text(json.dumps({"picture": a.out.name, "parts": [{k: v for k, v in r.items() if k != "at"} for r in rows], "moves": {n: np.round(move[n], 2).tolist() for n in check.names}}, indent=1, ensure_ascii=False), "utf-8")
    for t in opened:
        print("OPEN  " + t)
    print(f"{a.out} and {a.json} written, {len(shown)} parts, {len(rows)} numbers, view {','.join(f'{v:g}' for v in a.view)}. " + (f"{len(opened)} open" if opened else "Nothing open. Look at it: is every number readable, does the row read from left to right?"))
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
