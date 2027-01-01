# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8", "pillow>=10.1"]
# ///
"""Assembly guide in pictures, drawn as line art from the STEP or STL files. It also checks that each part really goes in from the side the picture shows.

  uv run guide.py guide.json [--out GUIDE.html] [--sheet guide.png]

guide.json: {"title": "Holder", "language": "en", "view": [1, -1.5, 0.8],
  "parts": {"desk": "desk.step", "holder": "part.step", "screw_1": "screw_1.step", ...},           all in mounted position
  "names": {"screw_1": "Screw 4 x 20", "screw_2": "Screw 4 x 20"},                                 same name = counted together, 2x
  "steps": [{"add": ["desk"], "text": "Turn the desk upside down."},
            {"add": ["holder"], "from": [0, 0, -1], "text": "Hold it in place."},
            {"add": ["screw_1", "screw_2"], "from": [0, 0, -1], "distance": 30, "turn": true, "into": ["desk"], "tool": "PZ2", "text": "Tighten by hand.", "view": [1, -1, -1], "look_at": ["holder"]}]}

from = side the parts come from. view = from the thing towards the eye. up = [0, 0, 1] can be changed per guide or step, for example when the thing lies on its head. look_at = zoom to these
parts. into = parts it cuts or presses itself into, not checked there. Text short, one action per step. HTML prints on A4. OK and OPEN lines, exit code 1 while something is open."""
import argparse, base64, html, io, json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "checking-assembly/scripts"))
from assembly_check import depth_maps, frame_of, load, width

W, H, FINE = 900, 620, 2                    # picture in pixels, drawn at FINE times the size
NEW, OLD, LINE = (255, 214, 140), (255, 255, 255), (25, 25, 25)
WORDS = {"en": ("You need", "Tools", "Step"), "de": ("Du brauchst", "Werkzeug", "Schritt")}


def font(size):
    """The font inside Pillow has no umlauts, so take a common one of the system first."""
    for name in ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def camera(view, up):
    d = np.asarray(view, float) / np.linalg.norm(view)
    right = np.cross(up, d)
    if np.linalg.norm(right) < 1e-3:
        right = np.cross([0, 1, 0], d)
    right /= np.linalg.norm(right)
    return np.array([right, np.cross(d, right), d])


def draw(meshes, new, view, up, focus=None, arrows=(), turn=False, size=(W, H), seen=None, dims=(), spots=None):
    """Line drawing. meshes: name -> mesh already in its place in this picture. new: names to colour. seen: dict that gets the visible share of each new part. arrows: (tail, head) in space.
    dims: (from, to, offset, text) in space, drawn as dimension lines beside the part.
    spots: dict that gets for each part (x, y, visible pixels, visible share) of a visible place, and under None the function from space to picture."""
    f = camera(view, up)
    pts = np.vstack([m.vertices for n, m in meshes.items() if focus is None or n in focus] + [np.array(a) for a in arrows] + [np.array([p, q]) + o for p, q, o, _ in dims]) @ f.T
    lo, hi = pts[:, :2].min(0), pts[:, :2].max(0)
    w, h = size[0] * FINE, size[1] * FINE
    px = max((hi - lo) / [w * .88, h * .86])
    origin = (lo + hi) / 2 - np.array([w, h]) * px / 2
    top, who, own = np.full((w, h), -np.inf), np.full((w, h), -1), {}
    for i, m in enumerate(meshes.values()):
        far = depth_maps(m, f, origin, (w, h), px)[1]
        front = far > top
        top[front], who[front] = far[front], i
        own[i] = np.isfinite(far).sum()
    if seen is not None:
        seen.update({n: (who == i).sum() / max(own[i], 1) for i, n in enumerate(meshes) if n in new})
    if spots is not None:
        for i, n in enumerate(meshes):
            x, y = np.nonzero(who == i)
            if len(x):
                k = np.argmin((x - x.mean()) ** 2 + (y - y.mean()) ** 2)
                spots[n] = (x[k] / FINE, (h - 1 - y[k]) / FINE, len(x) / FINE ** 2, len(x) / max(own[i], 1))
        spots[None] = lambda p: (np.array([1, -1]) * (((np.asarray(p) @ f.T)[:2] - origin) / px) + [0, h]) / FINE
    solid = who >= 0
    z = np.where(solid, top, top[solid].min() if solid.any() else 0)
    edge, fold = np.zeros((w, h), bool), np.zeros((w, h), bool)
    shade = np.ones((w, h))
    for axis in (0, 1):
        slope = np.arctan(np.diff(z, axis=axis, append=z[-1:] if axis == 0 else z[:, -1:]) / px)
        jump = np.abs(slope) > math.radians(86)
        bend = np.abs(slope - np.roll(slope, 2, axis)) > math.radians(17)
        other = who != np.roll(who, -1, axis)
        near = solid | np.roll(solid, -1, axis)
        edge |= (other | jump) & near
        fold |= bend & near
        shade *= 1 - .09 * np.abs(np.sin(slope))
    # small roundings give specks instead of a line: drop short pieces and everything right beside an outline
    fold &= ~ndimage.binary_dilation(edge, iterations=5 * FINE)
    marks, _ = ndimage.label(fold, np.ones((3, 3)))
    long = np.bincount(marks.ravel()) >= 45 * FINE
    long[0] = False
    edge = ndimage.binary_dilation(edge | long[marks], iterations=1)
    colour = np.full((w, h, 3), 255.)
    names = list(meshes)
    for i, n in enumerate(names):
        colour[who == i] = NEW if n in new else OLD
    colour[solid] *= shade[solid][:, None]
    colour[edge] = LINE
    img = Image.fromarray(colour.transpose(1, 0, 2)[::-1].astype(np.uint8))
    pen = ImageDraw.Draw(img)
    flat = lambda p: np.array([1, -1]) * (((np.asarray(p) @ f.T)[:2] - origin) / px) + [0, h]
    for tail, head in arrows:
        a, b = flat(tail), flat(head)
        d = b - a
        long = np.linalg.norm(d)
        if long < 12:
            continue
        d, wide = d / long, min(max(long * .11, 9), 20)
        s, point = np.array([-d[1], d[0]]), min(long * .45, wide * 2.4)
        neck = b - d * point
        shape = [a + s * wide * .4, neck + s * wide * .4, neck + s * wide, b, neck - s * wide, neck - s * wide * .4, a - s * wide * .4]
        pen.polygon([tuple(p) for p in shape], fill=LINE, outline="white", width=3)
        if turn:
            r = max(wide * 3.2, 38)
            pen.arc([*(a - r), *(a + r)], 30, 320, fill=LINE, width=8)
            e = a + r * np.array([math.cos(math.radians(320)), math.sin(math.radians(320))])
            pen.polygon([tuple(e + p) for p in ((-4, -20), (20, 8), (-16, 14))], fill=LINE)
    for p, q, o, text in dims:
        o = np.asarray(o, float)
        a, b, c, d = flat(p), flat(q), flat(p + o), flat(q + o)
        for s, e in ((a, c), (b, d)):
            over = (e - s) / max(np.linalg.norm(e - s), 1e-9) * 10
            pen.line([tuple(s + over), tuple(e + over)], fill=(120, 120, 120), width=2)
        along = (d - c) / max(np.linalg.norm(d - c), 1e-9)
        side = np.array([-along[1], along[0]])
        pen.line([tuple(c), tuple(d)], fill=LINE, width=3)
        for tip, way in ((c, along), (d, -along)):
            pen.polygon([tuple(tip), tuple(tip + way * 26 + side * 8), tuple(tip + way * 26 - side * 8)], fill=LINE)
        letters = font(21 * FINE)
        box = pen.textbbox(tuple((c + d) / 2), text, font=letters, anchor="mm")
        pen.rectangle([box[0] - 8, box[1] - 6, box[2] + 8, box[3] + 6], fill="white")
        pen.text(tuple((c + d) / 2), text, font=letters, fill=LINE, anchor="mm")
    return img.resize(size, Image.LANCZOS)


def blocked(moving, still, side):
    """Width of the place where `moving`, coming from `side`, runs into `still`."""
    f = frame_of(side)
    a, b = moving.vertices @ f.T, still.vertices @ f.T
    lo, hi = np.maximum(a.min(0), b.min(0))[:2], np.minimum(a.max(0), b.max(0))[:2]
    if (hi <= lo).any() or b[:, 2].max() <= a[:, 2].min():
        return 0
    px = float(np.clip((hi - lo).max() / 250, .05, .5))
    shape = tuple(np.ceil((hi - lo) / px).astype(int) + 1)
    near, far = depth_maps(moving, f, lo, shape, px)[0], depth_maps(still, f, lo, shape, px)[1]
    mask = far > near + .1
    return width(mask, px) if mask.any() else 0


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("job", type=pathlib.Path)
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("GUIDE.html"))
    a.add_argument("--sheet", type=pathlib.Path)
    a = a.parse_args()
    d, here = json.loads(a.job.read_text("utf-8")), a.job.resolve().parent
    need, tools, step_word = WORDS[d.get("language", "en")]
    mesh, opened = {}, 0
    for n, f in d["parts"].items():
        bodies = list(load([here / f]).values())
        mesh[n] = bodies[0] if len(bodies) == 1 else __import__("trimesh").util.concatenate(bodies)
    names = {n: d.get("names", {}).get(n, n) for n in mesh}
    placed, pages, count = [], [], {}

    def report(good, text):
        nonlocal opened
        print(("OK    " if good else "OPEN  ") + text)
        opened += not good

    for i, s in enumerate(d["steps"], 1):
        view, up = s.get("view", d.get("view", [1, -1.5, .8])), s.get("up", d.get("up", [0, 0, 1]))
        shown, arrows = {n: mesh[n] for n in placed}, []
        unknown = [n for n in s.get("add", []) if n not in mesh or n in placed]
        if unknown:
            sys.exit(f"Step {i}: {', '.join(unknown)} is unknown or already in place")
        side = np.asarray(s["from"], float) / np.linalg.norm(s["from"]) if s.get("from") else None
        hits = []
        for n in s.get("add", []):
            m = mesh[n].copy()
            if side is not None:
                size = float(np.ptp(m.vertices @ side))
                way = s.get("distance", max(size * 1.2, 25))
                m.apply_translation(side * way)
                c = m.bounds.mean(0) - side * size / 2
                arrows.append((c - side * way * .08, c - side * way * .85))
                hits += [f"{n} runs into {o}, {b:.1f} mm wide" for o in placed if o not in s.get("into", []) for b in [blocked(mesh[n], mesh[o], side)] if b > .3]
            shown[n] = m
        placed += s.get("add", [])
        report(not hits, f"step {i}: " + ("; ".join(hits) if hits else "free from that side" if side is not None else "nothing to check"))
        if len(s.get("text", "").split()) > 25:
            report(False, f"step {i}: text has {len(s['text'].split())} words. One action per step, at most 25")
        kinds = {}
        for n in s.get("add", []):
            kinds.setdefault(names[n], []).append(n)
            count.setdefault(names[n], []).append(n)
        focus = [n for n in shown if n in s["look_at"] or n in s.get("add", [])] if s.get("look_at") else None
        seen = {}
        pages.append((i, draw(shown, s.get("add", []), view, up, focus, arrows, s.get("turn", False), seen=seen), kinds, s))
        hidden = [f"{n} ({v * 100:.0f} % visible)" for n, v in seen.items() if v < .35]
        if hidden:
            report(False, f"step {i}: hidden behind other parts: {', '.join(hidden)}. Choose another view, a larger distance, or one step for each")
    left = [n for n in mesh if n not in placed]
    report(not left, "every part has its step" if not left else f"never used: {', '.join(left)}")

    small = {k: draw({n[0]: mesh[n[0]]}, [], d.get("view", [1, -1.5, .8]), d.get("up", [0, 0, 1]), size=(220, 170)) for k, n in count.items()}

    def tag(img, cls=""):
        b = io.BytesIO()
        img.save(b, "PNG", optimize=True)
        return f'<img class="{cls}" src="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}" alt="">'

    e = html.escape
    all_tools = sorted({s["tool"] for *_, s in pages if s.get("tool")})
    body = [f"<h1>{e(d['title'])}</h1>", f"<section class='need'><h2>{need}</h2><div class='grid'>"
            + "".join(f"<figure>{tag(small[k])}<figcaption><b>{len(n)}x</b> {e(k)}</figcaption></figure>" for k, n in count.items()) + "</div>" + (f"<p><b>{tools}:</b> {e(', '.join(all_tools))}</p>" if all_tools else "") + "</section>"]
    for i, img, kinds, s in pages:
        box = "".join(f"<span><b>{len(n)}x</b> {e(k)}</span>" for k, n in kinds.items()) + (f"<span class='tool'>{e(s['tool'])}</span>" if s.get("tool") else "")
        body.append(f"<section class='step'><div class='nr'>{i}</div><div class='box'>{box}</div>{tag(img, 'big')}<p>{e(s.get('text', ''))}</p>" + (f"<p class='warn'>! {e(s['warn'])}</p>" if s.get("warn") else "") + "</section>")
    a.out.write_text(f"""<!DOCTYPE html><html lang="{d.get('language', 'en')}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(d['title'])}</title><style>
body{{font:16px/1.4 system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#191919;background:#fff}}h1{{font-size:34px;margin:0 0 16px}}h2{{font-size:18px}}
section{{border:2px solid #191919;border-radius:6px;padding:14px 18px;margin:0 0 18px;break-inside:avoid;position:relative}}.grid{{display:flex;flex-wrap:wrap;gap:12px}}figure{{margin:0;width:180px;text-align:center}}figure img{{width:100%}}
.nr{{font-size:44px;font-weight:700;line-height:1}}.box{{position:absolute;right:18px;top:16px;display:flex;gap:8px;flex-wrap:wrap}}.box span{{border:1.5px solid #191919;border-radius:4px;padding:2px 10px}}.box .tool{{background:#eee}}
.big{{width:100%;display:block}}p{{margin:6px 0;font-size:18px}}.warn{{font-weight:700}}@media print{{body{{margin:0}}section{{border-width:1px}}}}</style>{''.join(body)}</html>""", "utf-8")
    if a.sheet:
        cols = min(len(pages), 2 if len(pages) < 5 else 3)
        rows = math.ceil(len(pages) / cols)
        big = Image.new("RGB", (cols * (W + 20) + 20, rows * (H + 170) + 90), "white")
        pen = ImageDraw.Draw(big)
        pen.text((24, 18), d["title"], fill=LINE, font=font(44))
        for k, (i, img, kinds, s) in enumerate(pages):
            x, y = 20 + k % cols * (W + 20), 80 + k // cols * (H + 170)
            big.paste(img, (x, y + 78))
            pen.rectangle([x, y, x + W, y + H + 154], outline=LINE, width=3)
            pen.text((x + 18, y + 5), str(i), fill=LINE, font=font(64))
            note = "   ".join([f"{len(n)}x {m}" for m, n in kinds.items()] + ([f"[{s['tool']}]"] if s.get("tool") else []))
            pen.text((x + W - 18, y + 26), note, fill=LINE, font=font(24), anchor="ra")
            words, lines = s.get("text", "").split(), [""]
            for w in words:
                if pen.textlength(lines[-1] + " " + w, font=font(25)) > W - 40:
                    lines.append("")
                lines[-1] = (lines[-1] + " " + w).strip()
            pen.text((x + 18, y + H + 86), "\n".join(lines[:2]), fill=LINE, font=font(25))
        big.save(a.sheet, optimize=True)
    print(f"{a.out} written, {len(pages)} steps. " + (f"{opened} open" if opened else "Nothing open. Now let someone follow it who has not seen the thing"))
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
