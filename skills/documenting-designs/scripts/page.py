# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "trimesh", "pillow>=10.1", "cadquery-ocp-novtk>=7.8"]
# ///
"""The product page: one HTML file that shows the result like a product one wants to have. The real model in 3D, it turns, it comes apart while scrolling, and every part can be touched.

  uv run page.py new                                       writes an example page.json to fill in
  uv run page.py write [--out PAGE.html]                   checks it and writes the page. Exit code 1 while something is open

Works offline and on a phone. Before it: explode.py (way of each part), targets.json, concepts.json. Numbers and the comparison come from there, they are not typed twice.
paint = which surface which part gets, the first pattern that fits counts. kinds of surfaces as in studio.py. ground = colour behind the product, strong for the opening.
from = the side the camera looks from, as in studio.py. use, details: a view each. look_at + width = close-up of a place, in mm. turn = parts that move: a shaft with its axis, a point on it and its speed against the first one.
labels = own parts that get a name in the exploded view. does = what a part does, in one sentence, shown when somebody touches it. skins = other colours to choose from."""
import argparse, base64, gzip, html, io, json, pathlib, re, sys
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve()
ASSETS = HERE.parents[1] / "assets"
sys.path[:0] = [str(HERE.parents[2] / "choosing-concepts/scripts"), str(HERE.parents[2] / "designing-parts/scripts")]
import concepts, targets

stem = lambda n: re.sub(r"[ _-]+\d{1,2}$", "", n) or n
e = lambda t: html.escape(str(t))
KINDS = ("matte print", "satin plastic", "gloss plastic", "powder coat", "anodised", "bare metal", "wood", "rubber", "fabric")
WORDS = {"en": dict(why="Why this one", chosen="Our choice", all="All targets and results", crit="The whole comparison", better="Does better:", again="We would decide again if", open="What we do not know yet", next="Next", apart="Apart", drag="Turn it. Touch a part.", colour="Colour", want="wanted", atleast="at least", atmost="at most", to="to", total="Total", out="fails a must"),
         "de": dict(why="Warum so und nicht anders", chosen="Unsere Wahl", all="Alle Ziele und Ergebnisse", crit="Der ganze Vergleich", better="Kann es besser:", again="Neu entscheiden würden wir, wenn", open="Was wir noch nicht wissen", next="Als Nächstes", apart="Zerlegen", drag="Dreh es. Tippe ein Teil an.", colour="Farbe", want="Ziel", atleast="mindestens", atmost="höchstens", to="bis", total="Summe", out="erfüllt ein Muss nicht")}
EXAMPLE = {
    "title": "Name", "language": "en", "tagline": "What it gives the person, in one short sentence", "parts": "parts/*.step", "poster": "picture.png", "accent": "#d9572a",
    "surfaces": {"body": {"color": "#f1eee7", "kind": "matte print"}, "accent": {"color": "#d9572a", "kind": "satin plastic"}, "steel": {"color": "#b9bcc0", "kind": "bare metal"}},
    "paint": [["rotor|knob", "accent"], ["screw|nut|bearing|pin", "steel"], [".*", "body"]], "skins": [{"name": "Orange", "colors": {"body": "#f1eee7", "accent": "#d9572a"}}],
    "turn": [{"parts": ["rotor"], "axis": [0, 1, 0], "at": [0, 0, 100], "speed": 1}], "pace": 1.0,
    "first": {"from": [0.6, -1.3, 0.25], "ground": "#d9572a"},
    "use": {"title": "How it is used", "text": "Two short sentences", "from": [-0.9, -1, 0.3], "ground": "#ffffff"},
    "apart": {"title": "What is inside", "text": "One sentence", "from": [1, -1, 0.4], "open": [1, -0.5, 0.35], "ground": "#ffffff"},
    "details": [{"title": "The one detail worth showing", "text": "Why it is like that", "from": [1, -1, 0.3], "look_at": [0, 0, 50], "width": 80, "ground": "#ffffff"}],
    "labels": {"rotor": "Rotor"}, "does": {"rotor": "Moves the air"},
    "numbers": {"title": "The result in one sentence", "text": "How we know: calculated, measured or tried", "key": ["T1", "T2"]},
    "why": {"text": "The reason in two sentences, with the strongest argument against it", "chosen": "A", "pictures": {"A": "concept/a.png"}, "better": {"B": "what B does better"}, "again": "what would turn the choice"},
    "open": ["What nobody has measured yet, and the smallest try that answers it"], "next": "The one thing to do now", "note": "Calculated on the computer, nothing made yet"}


def mesh(path):
    """Points, normals, triangles. The normals come from the CAD surface, so that curves look smooth and edges stay sharp."""
    if path.suffix.lower() not in (".step", ".stp"):
        import trimesh
        m = trimesh.load(path, force="mesh")
        m = trimesh.graph.smooth_shade(m, angle=np.radians(28))
        return np.asarray(m.vertices), np.asarray(m.vertex_normals), np.asarray(m.faces)
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    from OCP.BRepLib import BRepLib_ToolTriangulatedShape as Normals
    call = lambda c, n: getattr(c, n + "_s", None) or getattr(c, n)            # newer versions of OCP dropped the _s
    r = STEPControl_Reader()
    r.ReadFile(str(path)), r.TransferRoots()
    s = r.OneShape()
    BRepMesh_IncrementalMesh(s, .06, False, .2, True)
    ps, ns, ts, n, x = [], [], [], 0, TopExp_Explorer(s, TopAbs_FACE)
    while x.More():
        f = call(TopoDS, "Face")(x.Current())
        at = TopLoc_Location()
        t = call(BRep_Tool, "Triangulation")(f, at)
        if t:
            call(Normals, "ComputeNormals")(f, t)
            g, flip = at.Transformation(), f.Orientation() == TopAbs_REVERSED
            for i in range(1, t.NbNodes() + 1):
                p, v = t.Node(i).Transformed(g), t.Normal(i).Transformed(g)
                ps.append((p.X(), p.Y(), p.Z())), ns.append((v.X(), v.Y(), v.Z()))
            for i in range(1, t.NbTriangles() + 1):
                a, b, c = t.Triangle(i).Get()
                ts.append((n + a - 1, n + c - 1, n + b - 1) if flip else (n + a - 1, n + b - 1, n + c - 1))
            n += t.NbNodes()
        x.Next()
    ps, ns, ts = np.array(ps), np.array(ns), np.array(ts)
    side = np.einsum("ij,ij->i", np.cross(ps[ts[:, 1]] - ps[ts[:, 0]], ps[ts[:, 2]] - ps[ts[:, 0]]), ns[ts].sum(1))    # some versions turn the normals with the face, some do not
    wrong = np.zeros(len(ps))
    np.add.at(wrong, ts.ravel(), np.repeat(np.sign(side), 3))
    ns[wrong < 0] *= -1
    return ps, ns, ts


def pack(files):
    got = {f.stem: mesh(f) for f in files}
    lo = np.min([p.min(0) for p, _, _ in got.values()], 0)
    step = max(float(np.max([p.max(0) for p, _, _ in got.values()] - lo)) / 65535, 1e-6)
    parts, v, i = [], 0, 0
    for n, (p, _, t) in got.items():
        parts.append({"id": n, "v": v, "nv": len(p), "i": i, "ni": t.size, "lo": p.min(0).round(3).tolist(), "hi": p.max(0).round(3).tolist()})
        v, i = v + len(p), i + t.size
    pos = np.vstack([np.round((p - lo) / step) for p, _, _ in got.values()]).astype("<u2").tobytes()
    pos += b"\0" * (-len(pos) % 4)
    idx = np.concatenate([t.ravel() for _, _, t in got.values()]).astype("<u4").tobytes()
    nor = np.vstack([np.round(n * 127) for _, n, _ in got.values()]).astype("i1").tobytes()
    return parts, {"lo": lo.tolist(), "step": step, "verts": v, "tris": i // 3, "index": len(pos), "normals": len(pos) + len(idx)}, base64.b64encode(gzip.compress(pos + idx + nor, 9)).decode()


def picture(path, wide, clear=False):
    img = Image.open(path)
    img = img.convert("RGB")
    img.thumbnail((wide, wide * 2), Image.LANCZOS)
    if clear:                                                       # an even studio background becomes white, the shadow stays
        x = np.asarray(img, float)
        edge = np.median(np.hstack([x[:, :6], x[:, -6:]]), 1, keepdims=True)
        if np.abs(x[:, :6] - edge).max() < 24:
            img = Image.fromarray(np.clip(x / np.maximum(edge, 1) * 255, 0, 255).astype("u1"))
    b = io.BytesIO()
    img.save(b, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def write(d, here):
    bad, t = [], WORDS[d.get("language", "en")]
    read = lambda n: json.loads((here / n).read_text("utf-8")) if (here / n).exists() else None
    goals, choice, products, apart = read("targets.json"), read("concepts.json"), (read("idea.json") or {}).get("market", []), read(d.get("exploded", "exploded.json"))
    files = sorted(here.glob(d["parts"]))
    if not files:
        sys.exit(f"No parts found: {d['parts']}")
    for k, v in EXAMPLE.items():
        if k in ("tagline", "next", "open", "title") and d.get(k) in (None, "", v):
            bad.append(f"{k} is missing")
    for k, most in (("tagline", 14), ("next", 20)):
        if len(str(d.get(k, "")).split()) > most:
            bad.append(f"{k} is longer than {most} words. One breath")
    steps = [("first", d["first"])] + [(k, d[k]) for k in ("use", "apart") if d.get(k)] + [("detail", x) for x in d.get("details", [])] + [("play", {"from": d["first"]["from"], "ground": "#ffffff", **d.get("play", {})})]
    for k, s in steps:
        if k in ("use", "apart", "detail"):
            if not s.get("title") or s in (EXAMPLE.get(k), EXAMPLE["details"][0]):
                bad.append(f"{k}: title and text are still the example")
            if len(s.get("text", "").split()) > 40:
                bad.append(f"{k} '{s['title']}': {len(s['text'].split())} words. At most 40, the picture speaks")
    parts, info, blob = pack(files)
    moves = (apart or {}).get("moves", {})
    if len(parts) > 1 and not moves:
        bad.append("exploded.json has no ways of the parts. Run explode.py again, it writes them")
    names = {p["id"]: p["name"] for p in (apart or {}).get("parts", [])}
    for p in parts:
        k = stem(p["id"])
        p |= {"kindId": k, "move": moves.get(p["id"], [0, 0, 0]), "name": d.get("names", {}).get(k) or d.get("labels", {}).get(k) or names.get(k, k.replace("_", " ")), "label": d.get("labels", {}).get(k), "does": d.get("does", {}).get(k), "skin": next((s for pat, s in d["paint"] if re.search(pat, p["id"])), None)}
        p["twin"] = any(o is not p and o["id"] < p["id"] and stem(o["id"]) == k for o in parts)
        if p["skin"] not in d["surfaces"]:
            bad.append(f"{p['id']} has no surface. Add it to paint")
            p["skin"] = next(iter(d["surfaces"]))
    bad += [f"surface {n}: unknown kind {s.get('kind')}. One of {', '.join(KINDS)}" for n, s in d["surfaces"].items() if s.get("kind") not in KINDS]
    bad += [f"turn: no part {n}" for x in d.get("turn", []) for n in x["parts"] if n not in {p["id"] for p in parts}]
    bad += [f"{w}: no part {n}" for w in ("labels", "does") for n in d.get(w, {}) if n not in {p["kindId"] for p in parts}]
    poster = ""
    if d.get("poster") and (here / d["poster"]).exists():
        poster = picture(here / d["poster"], 1400)
    else:
        bad.append("poster is missing: one still picture (studio.py), for printing and for old devices")

    body = ""
    span = lambda x: targets.span(x).replace("at least", t["atleast"]).replace("at most", t["atmost"]).replace(" to ", f" {t['to']} ")
    num = lambda v: f"{v:g}".replace(".", "," if d.get("language") == "de" else ".")
    if goals:
        n, miss = d.get("numbers", {}), {m.split()[0] for m in targets.missed(goals, "final")}
        value = lambda x: x.get("values", {}).get("final", {})
        def best(x):                                                 # the best product one can buy, beside our number
            got = [(p["values"][x["id"]][0], p["name"]) for p in products if p.get("values", {}).get(x["id"])]
            top = (max if x.get("min") is not None else min)(got, default=None)
            return f"<br>{e(top[1])}: {num(top[0])} {e(x['unit'])}" if top else ""
        cells = ""
        for i in n.get("key", []):
            x = next((x for x in goals["targets"] if x["id"] == i), None)
            if not x or "value" not in value(x):
                bad.append(f"numbers: {i} has no final value")
                continue
            cells += f"<div class='{'miss' if i in miss else ''}'><b>{num(value(x)['value'])}<small>{e(x['unit'])}</small></b><p>{e(x['what'])}</p><p>{t['want']} {e(span(x))}{best(x)}</p></div>"
        if miss - set(n.get("key", [])) and not any(w in (n.get("title", "") + n.get("text", "")).lower() for w in ("not", "miss", "nicht", "verfehlt", "too", "zu ")):
            bad.append(f"{', '.join(sorted(miss))} missed, but numbers does not say so")
        rows = "".join(f"<tr><td>{e(x['what'])}<small>{e(x['source'])}</small></td><td>{e(span(x))}</td><td class='{'miss' if x['id'] in miss else ''}'>{num(value(x).get('value', 0))} {e(x['unit'])}</td><td>{e(value(x).get('how', ''))}</td></tr>" for x in goals["targets"])
        body += f"<section class='plain'><h2>{e(n.get('title', ''))}</h2><p class='lead'>{e(n.get('text', ''))}</p><div class='keys'>{cells}</div><details><summary>{t['all']}</summary><div class='scroll'><table>{rows}</table></div></details></section>"
    else:
        bad.append("targets.json is missing. Without targets nobody can judge the result")
    if choice and d.get("why"):
        y, faults = d["why"], concepts.faults(choice)
        bad += [f"concepts.json: {x}" for x in faults]
        if not faults:
            w, rank, _, _ = concepts.evaluate(choice)
            out = [c for c in choice["concepts"] if c not in rank]
            win = y.get("chosen") or rank[0]["id"]
            rank = sorted(rank, key=lambda c: c["id"] != win)
            bad += [f"why: say what {c['id']} {c['name']} does better" for c in rank + out if c["id"] != win and not y.get("better", {}).get(c["id"])]
            cards = ""
            for c in rank + out:
                pic, share = y.get("pictures", {}).get(c["id"]), concepts.total(c, w) * 100 if c in rank else 0
                if pic and not (here / pic).exists():
                    bad.append(f"why: picture {pic} is missing")
                    pic = None
                cards += f"<div class='{'won' if c['id'] == win else 'lost'}'>" + (f"<figure><img src='{picture(here / pic, 700, True)}' alt='{e(c['name'])}'></figure>" if pic else "") + f"<h3>{e(c['name'])}</h3><p>{e(c.get('idea', ''))}</p><div class='bar'><i style='width:{share:.0f}%'></i></div>" + (f"{share:.0f} %" if c in rank else t["out"]) + (f"<p>{t['chosen']}</p>" if c["id"] == win else f"<p>{t['better']} {e(y.get('better', {}).get(c['id'], ''))}</p>") + "</div>"
            head = "<tr><th></th>" + "".join(f"<th>{e(c['name'])}</th>" for c in rank) + "</tr>"
            rows = "".join(f"<tr><th>{e(k['name'])}<br><small>{w[k['id']] * 100:.0f} %</small></th>" + "".join(f"<td>{c['scores'][k['id']][0]} / 4<small>{e(c['scores'][k['id']][1])}</small></td>" for c in rank) + "</tr>" for k in sorted(choice["criteria"], key=lambda k: -w[k["id"]]))
            body += f"<section class='plain why'><h2>{t['why']}</h2><p class='lead'>{e(y['text'])}</p><div class='ways' style='--n:{len(rank + out)}'>{cards}</div>" + (f"<p class='again'>{t['again']} {e(y['again'])}</p>" if y.get("again") else "") + f"<details><summary>{t['crit']}</summary><div class='scroll'><table>{head}{rows}</table></div></details></section>"
    body += f"<section class='plain end'><h2>{t['open']}</h2><div class='two'><ul>{''.join(f'<li>{e(x)}</li>' for x in d.get('open', []))}</ul><div><p>{t['next']}</p><p class='next'>{e(d.get('next', ''))}</p></div></div><p class='note'>{e(d.get('note', ''))}</p></section>"

    story = ""
    for k, s in steps:
        if k == "first":
            say = f"<p>{e(d['tagline'])}</p>"
        elif k == "play":
            skins = "".join(f"<button aria-label='{t['colour']} {e(x['name'])}' aria-pressed='{'true' if i == 0 else 'false'}' style='--a:{e(list(x['colors'].values())[0])};--b:{e(list(x['colors'].values())[-1])}'></button>" for i, x in enumerate(d.get("skins", [])))
            say = f"<div id='which' aria-live='polite'>{t['drag']}</div><div class='desk'>" + (f"<label>{t['apart']}<input id='slide' type='range' min='0' max='100' value='0'></label>" if len(parts) > 1 else "") + (f"<div class='skins'>{skins}</div>" if len(d.get("skins", [])) > 1 else "") + "</div>"
        else:
            say = f"<h2>{e(s['title'])}</h2><p>{e(s.get('text', ''))}</p>"
        story += f"<div class='step {k}'><div class='say'>{say}</div></div>"
    light = lambda c, f: "#" + "".join(f"{round(int(c[i:i + 2], 16) * f + 255 * (1 - f)):02x}" for i in (1, 3, 5))
    lum = sum(k * (int(d["accent"][i:i + 2], 16) / 255) ** 2.2 for k, i in ((.2126, 1), (.7152, 3), (.0722, 5)))
    data = {"mesh": info, "parts": parts, "surfaces": d["surfaces"], "skins": d.get("skins", []), "turn": d.get("turn", []), "pace": d.get("pace", 1), "accent": d["accent"],
            "steps": [{"kind": k, "from": s["from"], "open": s.get("open", s["from"]), "end": s.get("end"), "look": s.get("look_at"), "width": s.get("width"), "ground": s.get("ground", "#ffffff")} for k, s in steps]}
    css = (ASSETS / "page.css").read_text("utf-8")
    font = base64.b64encode((ASSETS / "hanken-grotesk.woff2").read_bytes()).decode()
    page = f"""<!DOCTYPE html><html lang="{d.get('language', 'en')}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(d['title'])}</title>
<style>@font-face{{font-family:"Hanken Grotesk";src:url(data:font/woff2;base64,{font}) format("woff2");font-weight:100 900}}
{css}:root{{--accent:{d['accent']};--on:{'#161616' if lum > .3 else '#fff'};--soft:{light(d['accent'], .07)};--ground:{d['first'].get('ground', '#fff')}}}</style></head><body>
<main><div id="story"><div id="stage"><h1 id="name"><span>{e(d['title'])}</span></h1><canvas id="view" tabindex="0" role="img" aria-label="{e(d['title'])}, 3D"></canvas><img id="poster" src="{poster}" alt="{e(d['title'])}"><div id="labels" aria-hidden="true"></div></div><div id="steps">{story}</div></div>{body}</main>
<script type="application/json" id="data">{json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')}</script><script type="text/plain" id="mesh">{blob}</script>
<script>{(ASSETS / 'three.min.js').read_text('utf-8')}</script><script>{(ASSETS / 'page.js').read_text('utf-8')}</script></body></html>"""
    return page, bad, info


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("do", choices=("new", "write"))
    a.add_argument("--file", type=pathlib.Path, default=pathlib.Path("page.json"))
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("PAGE.html"))
    a = a.parse_args()
    if a.do == "new":
        if a.file.exists():
            sys.exit(f"{a.file} exists already")
        a.file.write_text(json.dumps(EXAMPLE, ensure_ascii=False, indent=1), "utf-8")
        print(f"{a.file} written. Fill it in, then page.py write")
        return
    page, bad, info = write(json.loads(a.file.read_text("utf-8")), a.file.resolve().parent)
    a.out.write_text(page, "utf-8")
    for b in bad:
        print("OPEN  " + b)
    print(f"{a.out} written, {len(page) / 1e6:.1f} MB, {info['tris']} triangles. " + (f"{len(bad)} open" if bad else "Nothing open. Scroll through it on a wide screen and on a phone, like somebody who wants to buy it"))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
