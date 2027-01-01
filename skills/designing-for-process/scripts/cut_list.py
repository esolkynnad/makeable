# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10.1"]
# ///
"""Which cut comes first? Lays flat parts on sheets or boards so that every cut runs from edge to edge, as a circular saw on a rail, a table saw or a shop cuts.

  uv run cut_list.py wood.json [--picture cuts.png]
  uv run cut_list.py --example > wood.json

kerf = width of the saw cut, measured in a scrap piece. trim = strip taken off all four edges of a new sheet, 0 for clean edges. Sheet: length runs with the grain. grain true = parts keep their
direction (length with the grain), false = they may turn. A part may set "turn": true or false for itself. count of a sheet = how many are there, leave it out if they are bought.
Lines start with OK, OPEN or INFO, exit code 1 while something is open. It tries many orders and keeps the best, that is good but not proven to be the best possible.
Not covered: curved cuts (give the rectangle around them), knots, allowance for planing, edge banding (take its thickness off the sizes)."""
import argparse, itertools, json, pathlib, sys

EXAMPLE = {"kerf": 2.2, "trim": 10,
           "sheets": [{"id": "ply18", "material": "birch plywood", "length": 2500, "width": 1250, "thickness": 17.6, "grain": True, "price": 90}],
           "parts": [{"name": "side", "sheet": "ply18", "length": 1800, "width": 400, "count": 2}, {"name": "shelf", "sheet": "ply18", "length": 764, "width": 380, "count": 5}]}
ORDERS = [lambda p: (-p[1] * p[2], p), lambda p: (-p[1], -p[2], p), lambda p: (-p[2], -p[1], p), lambda p: (-max(p[1:3]), p)]


def place(parts, sheet, kerf, trim, order, along, tight):
    """One try. Returns the sheets used, each with parts [name, x, y, length, width], cuts in order and free pieces."""
    used = []
    for name, l, w, turn in sorted(parts, key=order):
        fits = []
        for n, s in enumerate(used + [None]):
            for k, (x, y, L, W) in enumerate(s["free"] if s else [(trim, trim, sheet["length"] - 2 * trim, sheet["width"] - 2 * trim)]):
                fits += [(n, (min(L - a, W - b) if tight else L * W - a * b), k, a, b) for a, b in ([(l, w), (w, l)] if turn else [(l, w)]) if a <= L + 1e-6 and b <= W + 1e-6]
            if fits:
                break
        n, _, k, a, b = min(fits)
        if n == len(used):
            used.append({"parts": [], "cuts": [], "free": [(trim, trim, sheet["length"] - 2 * trim, sheet["width"] - 2 * trim)]})
        s = used[n]
        x, y, L, W = s["free"].pop(k)
        right, above = L - a - kerf, W - b - kerf
        # the first cut goes through the whole piece, the second only through the strip that came off
        across = along == "cross" or along == "best" and right * W >= above * L
        if L - a > 1e-6 and across or L - a > 1e-6 and W - b <= 1e-6:
            s["cuts"].append((x + a, y, x + a, y + W))
        if W - b > 1e-6:
            s["cuts"].append((x, y + b, x + (a if across else L), y + b))
        if L - a > 1e-6 and not across and W - b > 1e-6:
            s["cuts"].append((x + a, y, x + a, y + b))
        s["free"] += [f for f in ((x + a + kerf, y, right, W if across else b), (x, y + b + kerf, a if across else L, above)) if f[2] > 1 and f[3] > 1]
        s["parts"].append((name, x, y, a, b))
    return used


def plan(parts, sheet, kerf, trim):
    tries = (place(parts, sheet, kerf, trim, o, al, t) for o, al, t in itertools.product(ORDERS, ("cross", "long", "best"), (True, False)))
    return min(tries, key=lambda u: (len(u), -max((f[2] * f[3] for s in u for f in s["free"]), default=0), sum(len(s["cuts"]) for s in u)))


def check(d):
    """Lines and the plan per kind of sheet."""
    out, plans = [], {}
    for s in d["sheets"]:
        L, W = s["length"] - 2 * d.get("trim", 0), s["width"] - 2 * d.get("trim", 0)
        parts = []
        for p in (p for p in d["parts"] if p["sheet"] == s["id"]):
            turn = p.get("turn", not s.get("grain", True))
            if not (p["length"] <= L and p["width"] <= W or turn and p["width"] <= L and p["length"] <= W):
                out.append(f"OPEN  {p['name']} {p['length']:g} x {p['width']:g} does not come out of {s['id']}, usable {L:g} x {W:g}" + ("" if turn else ". The grain forbids turning it"))
                continue
            parts += [(p["name"], p["length"], p["width"], turn)] * p.get("count", 1)
        if not parts:
            continue
        u = plans[s["id"]] = plan(parts, s, d["kerf"], d.get("trim", 0))
        share = sum(l * w for _, l, w, _ in parts) / (len(u) * s["length"] * s["width"])
        have = s.get("count")
        cost = f", {len(u) * s['price']:g} in all" if s.get("price") else ""
        out.append(f"{'OPEN ' if have is not None and len(u) > have else 'OK   '} {s['id']}: {len(u)} needed" + (f", {have} there" if have is not None else "") + f", {len(parts)} parts, {1 - share:.0%} waste{cost}")
        rest = max((f for x in u for f in x["free"]), key=lambda f: f[2] * f[3], default=None)
        if rest:
            out.append(f"INFO  {s['id']}: largest rest {rest[2]:.0f} x {rest[3]:.0f}, good for a test joint")
        small = sorted({n for n, l, w, _ in parts if min(l, w) < 100})
        if small:
            out.append(f"INFO  {', '.join(small)}: narrower than 100 mm, hard to hold beside a hand-held saw. Cut them last from a strip that is clamped")
    known = {s["id"] for s in d["sheets"]}
    out += [f"OPEN  {p['name']}: no sheet {p['sheet']}" for p in d["parts"] if p["sheet"] not in known]
    return out, plans


def picture(d, plans, path):
    from PIL import Image, ImageDraw, ImageFont
    sheets = [(s, n, u) for s in d["sheets"] for n, u in enumerate(plans.get(s["id"], []), 1)]
    k = 1400 / max(s["length"] for s, _, _ in sheets)
    im = Image.new("RGB", (1480, int(sum(s["width"] * k + 80 for s, _, _ in sheets)) + 20), "white")
    g, font, big = ImageDraw.Draw(im), ImageFont.load_default(19), ImageFont.load_default(24)
    top = 50
    for s, n, u in sheets:
        at = lambda x, y: (40 + x * k, top + y * k)
        g.text((40, top - 36), f"{s['id']} {s.get('material', '')}  {n}", fill="#111", font=big)
        g.rectangle([at(0, 0), at(s["length"], s["width"])], fill="#e9e9e6", outline="#111", width=2)
        for name, x, y, a, b in u["parts"]:
            g.rectangle([at(x, y), at(x + a, y + b)], fill="#e8cfa4", outline="#111")
            g.text((at(x, y)[0] + 8, at(x, y)[1] + 6), f"{name}\n{a:g} x {b:g}", fill="#111", font=font)
        for i, (x1, y1, x2, y2) in enumerate(u["cuts"], 1):
            g.line([at(x1, y1), at(x2, y2)], fill="#d8431b", width=3)
            cx, cy = at((x1 + x2) / 2, (y1 + y2) / 2)
            g.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill="#d8431b")
            g.text((cx, cy), str(i), fill="white", font=font, anchor="mm")
        top += s["width"] * k + 80
    im.save(path)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("file", nargs="?")
    a.add_argument("--picture")
    a.add_argument("--example", action="store_true")
    a = a.parse_args()
    if a.example or not a.file:
        sys.exit(print(json.dumps(EXAMPLE, indent=1)))
    d = json.loads(pathlib.Path(a.file).read_text("utf-8"))
    out, plans = check(d)
    print("\n".join(out))
    if a.picture and plans:
        picture(d, plans, a.picture)
        print(f"INFO  {a.picture} written, red numbers = order of the cuts. Look at it")
    sys.exit(any(o.startswith("OPEN") for o in out))


if __name__ == "__main__":
    main()
