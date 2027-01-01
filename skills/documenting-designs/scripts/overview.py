# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10.1"]
# ///
"""The result on two to four pages, for somebody with two minutes: a cover with picture and verdict, targets, comparison, how it is built, what is open. One HTML file, prints on A4 landscape.

  uv run overview.py new                                   writes an example overview.json to fill in
  uv run overview.py write [--out OVERVIEW.html]           checks it and writes the pages. Exit code 1 while something is open

Numbers are not typed twice: they come from targets.json (targets.py), the comparison from concepts.json (concepts.py), parts and exploded view from exploded.json (explode.py). Files that the job does not have are left out.
verdict = the result in one sentence, for a study: works, works if, or does not work. key = up to three targets that go onto the cover in large numbers, the one that matters most to the person first. use = how it is held and used. details = more pictures, [file, one line].
better = what each concept that lost does better than the winner. table = before and after of an improvement, first row is the head."""
import argparse, base64, html, io, json, pathlib, re, sys
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(HERE / "choosing-concepts/scripts"), str(HERE / "designing-parts/scripts")]
import concepts, targets

WORDS = {
    "en": dict(result="Result", targets="What it had to reach", use="How it is used", choice="Why this way", built="How it is built", target="Target", wanted="Wanted", reached="Reached", how="How we know", total="Total", chosen="chosen", out="fails a must", better="Does better", gain="Can still gain", again="Decide again if", own="Own parts", bought="Bought", unknown="Not known yet", next="Next step",
               before="Before and after", atleast="at least", atmost="at most", to="to", changed="Target changed"),
    "de": dict(result="Ergebnis", targets="Was es können sollte", use="So benutzt man es", choice="Warum dieser Weg", built="So ist es gebaut", target="Ziel", wanted="Soll", reached="Erreicht", how="Woher wir das wissen", total="Summe", chosen="gewählt", out="erfüllt ein Muss nicht", better="Kann es besser", gain="Noch drin", again="Neu entscheiden, wenn", own="Eigenteile", bought="Zukauf",
               unknown="Noch nicht bekannt", next="Nächster Schritt", before="Vorher und nachher", atleast="mindestens", atmost="höchstens", to="bis", changed="Ziel geändert"),
}
EXAMPLE = {"title": "Name of the thing", "language": "en", "verdict": "One sentence: what it is, whether it reaches its targets, and the one thing that is open", "status": "Calculated on the computer, nothing made yet", "picture": "picture.png", "key": ["T1", "T2"], "use": "How it is held and used, in two or three sentences", "use_picture": "use.png", "details": [], "stage": "final",
           "chosen": "A", "why": "The reason in one or two sentences, with the strongest argument against it", "concept_pictures": {"A": "concept/a.png"}, "better": {"B": "What B does better than the winner"}, "again": "What would turn the choice",
           "table": [], "names": {}, "facts": [["Printing", "about 9 h, 210 g, estimate"]], "unknown": ["What nobody has measured yet, and the smallest try that answers it"], "next": "The one thing to do now"}
CSS = """*{box-sizing:border-box}body{margin:0;background:#e9e7e2;color:#1d1f21;font:16px/1.45 "Segoe UI",system-ui,Helvetica,Arial,sans-serif}
section{background:#fff;max-width:1240px;margin:28px auto;padding:44px 52px;border-radius:4px;break-after:page}h1{font-size:40px;line-height:1.1;margin:0 0 10px;letter-spacing:-.01em}h2{font-size:28px;margin:0 0 18px;letter-spacing:-.01em}h3{font-size:15px;margin:22px 0 6px;color:#6b6f73;font-weight:600}
.lead{font-size:21px;line-height:1.35;max-width:62ch;margin:0 0 8px}.status{color:#6b6f73;margin:0 0 22px}.two{display:grid;grid-template-columns:1.05fr 1fr;gap:36px;align-items:start}img{max-width:100%;display:block;border-radius:3px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;padding:8px 12px 8px 0;border-bottom:1px solid #dcd9d3;vertical-align:top}th{font-weight:600}td small,th small{display:block;font-weight:400;color:#6b6f73;font-size:13px}.num{font-weight:650;white-space:nowrap}
.miss{color:#b3261e}.ok::before{content:"\\2713\\00a0";color:#2e7d4f}.miss::before{content:"\\2717\\00a0"}.win{background:#f6f2e8}.win td,.win th{background:#f6f2e8}td.win,th.win{padding-left:12px}td.win+td,th.win+th{padding-left:14px}.pips{letter-spacing:1px;color:#c9791f}.pips i{color:#d9d5cc;font-style:normal}
ul{margin:0;padding-left:20px}li{margin:3px 0}.parts{columns:3;column-gap:28px;font-size:14px;list-style:none;padding:0}.parts li{break-inside:avoid}.parts b{display:inline-block;min-width:26px}.next{font-size:19px;font-weight:600}
@media screen and (max-width:800px){section{margin:0 0 10px;padding:24px 18px;border-radius:0}.two{grid-template-columns:1fr;gap:18px}.parts{columns:1}h1{font-size:30px}.lead{font-size:18px}}@media print{@page{size:A4 landscape;margin:9mm}body{background:#fff;font-size:12px}section{margin:0;padding:0;max-width:none}section:last-child{break-after:auto}td small,th small{font-size:9.5px}th,td{padding:4px 8px 4px 0}h2{font-size:20px;margin-bottom:8px}h3{font-size:11px;margin:10px 0 3px}.next{font-size:14px}.drawing{max-height:88mm;margin:auto}h1{font-size:28px}.lead{font-size:16px}table{font-size:11px}.parts{font-size:10px}.cover{display:flex!important;min-height:0;height:188mm}.cover .shot{min-height:0}.cover h1{font-size:38px}.cover .lead{font-size:17px}.cover .side{padding:0 0 0 12mm}.shots{margin-top:10px}.shots img{max-height:62mm;width:auto}.shots,figure{break-inside:avoid}}
.cover{display:flex;padding:0;overflow:hidden;min-height:700px}.cover .shot{flex:1.25;min-width:0;min-height:420px;background-size:cover;background-position:center;print-color-adjust:exact;-webkit-print-color-adjust:exact}.cover .side{flex:1;min-width:0;padding:56px 52px;display:flex;flex-direction:column;justify-content:center}.cover h1{font-size:52px}.cover .status{margin:0}.keys{margin:30px 0 26px;border-top:1px solid #dcd9d3}.key{display:flex;gap:18px;align-items:baseline;border-bottom:1px solid #dcd9d3;padding:12px 0}.key b{font-size:32px;font-weight:600;letter-spacing:-.02em;white-space:nowrap;min-width:5.2em}.key b.ok::before,.key b.miss::before{font-size:18px;vertical-align:4px}.key span{color:#50545a;font-size:15px}.shots{display:flex;gap:20px;margin-top:26px}.shots figure{margin:0;flex:1;min-width:0}figcaption{color:#6b6f73;font-size:14px;margin-top:8px}@media screen and (max-width:800px){.cover{display:block;padding:0;min-height:0}.cover .shot{min-height:100vw}.cover .side{padding:26px 18px}.cover h1{font-size:34px}.key b{font-size:25px}.shots{display:block}.shots figure{margin-bottom:16px}}.parts.many{columns:4}@media screen and (max-width:800px){.parts.many{columns:1}}"""
e = lambda t: html.escape(str(t))


def picture(path, wide, cls=""):
    img = Image.open(path).convert("RGB")
    img.thumbnail((wide, wide * 2), Image.LANCZOS)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=86)
    return f'<img class="{cls}" src="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}" alt="">'


def write(d, here):
    t, bad, pages = WORDS[d.get("language", "en")], [], []
    read = lambda name: json.loads((here / name).read_text("utf-8")) if (here / name).exists() else None
    goals, choice, exploded = read(d.get("targets", "targets.json")), read(d.get("concepts", "concepts.json")), read(d.get("exploded", "exploded.json"))

    def shown(name, wide, cls=""):
        if name and (here / name).exists():
            return picture(here / name, wide, cls)
        bad.append(f"picture {name or '(none)'} is missing")
        return ""
    for k, most in (("verdict", 35), ("why", 60), ("status", 20), ("next", 30)):
        n = len(str(d.get(k, "")).split())
        if not n or d.get(k) == EXAMPLE[k]:
            bad.append(f"{k} is missing")
        elif n > most:
            bad.append(f"{k} has {n} words, at most {most}. Somebody has two minutes")
    if not d.get("unknown") or d["unknown"] == EXAMPLE["unknown"]:
        bad.append("unknown is empty. Something is always not checked: name it, with the smallest try that answers it")
    if (p := here / str(d.get("picture"))).is_file() and (s := Image.open(p).size) and not .6 < s[0] / s[1] < 2.2:
        bad.append(f"{p.name} is {s[0]} x {s[1]}, a sheet with several views. Here one good picture of the thing in use, cut it out")
    rows, miss, span = "", set(), targets.span
    if goals:
        stage = d.get("stage", "final")
        bad += missing if (missing := [f"{x['id']} has no value for {stage}" for x in goals["targets"] if stage not in x.get("values", {})]) else []
        miss = {m.split()[0] for m in targets.missed(goals, stage)}
        span = lambda x: targets.span(x).replace("at least", t["atleast"]).replace("at most", t["atmost"]).replace(" to ", f" {t['to']} ")
        rows = "".join(f"<tr><td>{e(x['what'])}<small>{e(x['source'])}</small></td><td>{e(span(x))}</td><td class='num {'miss' if x['id'] in miss else 'ok'}'>{x.get('values', {}).get(stage, {}).get('value', 0):g} {e(x['unit'])}</td><td><small>{e(x.get('values', {}).get(stage, {}).get('how', ''))}</small></td></tr>" for x in goals["targets"])
        rows = f"<div class='scroll'><table><tr><th>{t['target']}</th><th>{t['wanted']}</th><th>{t['reached']}</th><th>{t['how']}</th></tr>{rows}</table></div>" + "".join(f"<p><b>{t['changed']}:</b> {e(c['id'])}, {e(c['why'])}</p>" for c in goals.get("changed", []))
        if miss and stage == "final" and not any(x in str(d.get("verdict", "")).lower() for x in ("not", "miss", "nicht", "verfehlt", "unter", "below")):
            bad.append(f"{', '.join(sorted(miss))} missed, but the verdict does not say so")
    else:
        bad.append("targets.json is missing. Without targets nobody can judge the result")
    keys = ""
    for i in d.get("key", [])[:3]:
        x = next((x for x in (goals or {}).get("targets", []) if x["id"] == i), None)
        v = (x or {}).get("values", {}).get(d.get("stage", "final"))
        if v:
            keys += f"<div class='key'><b class='{'miss' if i in miss else 'ok'}'>{v['value']:g} {e(x['unit'])}</b><span>{e(x['what'])}, {e(span(x))}</span></div>"
        else:
            bad.append(f"key: {i} has no value to show")
    hero = re.search(r'src="([^"]+)"', shown(d.get("picture"), 1500))
    shot = f"<div class='shot' role='img' aria-label='{e(d['title'])}' style='background-image:url({hero[1]})'></div>" if hero else ""
    pages.append(f"<!--cover-->{shot}<div class='side'><h1>{e(d['title'])}</h1><p class='lead'>{e(d.get('verdict', ''))}</p><div class='keys'>{keys}</div><p class='status'>{e(d.get('status', ''))}</p></div>")
    if d.get("use") == EXAMPLE["use"] or goals and not goals.get("no_hands") and not d.get("use"):
        bad.append("use is missing: how it is held and used, for somebody who has never seen it")
    use = f"<h3>{t['use']}</h3><p>{e(d.get('use', ''))}</p>" if d.get("use") else ""
    extra = "".join(f"<figure>{shown(f, 900)}<figcaption>{e(c)}</figcaption></figure>" for f, c in ([[d["use_picture"], ""]] if d.get("use_picture") and d["use_picture"] != EXAMPLE["use_picture"] else []) + d.get("details", []))
    if rows or use:
        pages.append(f"<h2>{t['targets']}</h2>{rows}{use}" + (f"<div class='shots'>{extra}</div>" if extra else ""))

    body = ""
    if choice:
        bad += [f"concepts.json: {x}" for x in concepts.faults(choice)]
        if not any(x.startswith("concepts.json") for x in bad):
            w, rank, _, _ = concepts.evaluate(choice)
            out = [c for c in choice["concepts"] if c not in rank]
            win = d.get("chosen") or rank[0]["id"]
            mark = lambda c: " class='win'" if c["id"] == win else ""
            lost = [c for c in rank + out if c["id"] != win]
            bad += [f"better: say what {c['id']} {c['name']} does better than the winner" for c in lost if not d.get("better", {}).get(c["id"])]
            pics = d.get("concept_pictures", {})
            head = "<tr><th></th>" + "".join(f"<th{mark(c)}>{shown(pics[c['id']], 420) if c['id'] in pics else ''}{e(c['id'])} {e(c['name'])}{' (' + t['chosen'] + ')' if c['id'] == win else ''}<small>{e(c.get('idea', ''))}</small></th>" for c in rank + out) + "</tr>"
            body = head
            for k in sorted(choice["criteria"], key=lambda k: -w[k["id"]]):
                body += f"<tr><td>{e(k['name'])}<small>{w[k['id']] * 100:.0f} %</small></td>" + "".join(f"<td{mark(c)}><span class='pips'>{'●' * c['scores'][k['id']][0]}<i>{'●' * (4 - c['scores'][k['id']][0])}</i></span><small>{e(c['scores'][k['id']][1])}</small></td>" for c in rank) + "<td></td>" * len(out) + "</tr>"
            body += f"<tr><th>{t['total']}</th>" + "".join(f"<th{mark(c)}>{concepts.total(c, w) * 100:.0f} %</th>" for c in rank) + f"<th>{t['out']}</th>" * len(out) + "</tr>"
            body += f"<tr><td>{t['better']}</td>" + "".join(f"<td{mark(c)}>{e(d.get('better', {}).get(c['id'], ''))}</td>" for c in rank + out) + "</tr>"
            body += f"<tr><td>{t['gain']}</td>" + "".join(f"<td{mark(c)}>{e(c.get('potential', ''))}</td>" for c in rank + out) + "</tr>"
            body = f"<div class='scroll'><table>{body}</table></div>"
    if d.get("table"):
        body += f"<h3>{t['before']}</h3><div class='scroll'><table>" + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{e(x)}</{'th' if i == 0 else 'td'}>" for x in r) + "</tr>" for i, r in enumerate(d["table"])) + "</table></div>"
    if body:
        pages.append(f"<h2>{t['choice']}</h2><p class='lead'>{e(d.get('why', ''))}</p>{body}" + (f"<p><b>{t['again']}</b> {e(d['again'])}</p>" if d.get("again") else ""))

    body = ""
    if exploded:
        names = d.get("names", {})
        line = lambda p: f"<li><b>{p['nr']}</b>{p['pieces']}x {e(names.get(p['id'], p['name']))}</li>"
        body = shown(exploded["picture"], 1700, "drawing") + "".join(f"<h3>{t[k]}</h3><ul class='parts{' many' if len(ps) > 12 else ''}'>{''.join(map(line, ps))}</ul>" for k, ps in (("own", [p for p in exploded["parts"] if not p["bought"]]), ("bought", [p for p in exploded["parts"] if p["bought"]])) if ps)
    facts = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in d.get("facts", []))
    pages.append((f"<h2>{t['built']}</h2>{body}" if body else "") + f"<div class='two'><div>{f'<table>{facts}</table>' if facts else ''}<h3>{t['unknown']}</h3><ul>{''.join(f'<li>{e(x)}</li>' for x in d.get('unknown', []))}</ul></div><div><h3>{t['next']}</h3><p class='next'>{e(d.get('next', ''))}</p></div></div>")
    page = f"<!DOCTYPE html><html lang='{d.get('language', 'en')}'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>{e(d['title'])}</title><style>{CSS}</style>" + "".join(f"<section{' class=cover' if p.startswith('<!--cover-->') else ''}>{p}</section>" for p in pages) + "</html>"
    return page, bad, len(pages)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("do", choices=("new", "write"))
    a.add_argument("--file", type=pathlib.Path, default=pathlib.Path("overview.json"))
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("OVERVIEW.html"))
    a = a.parse_args()
    if a.do == "new":
        if a.file.exists():
            sys.exit(f"{a.file} exists already")
        a.file.write_text(json.dumps(EXAMPLE, ensure_ascii=False, indent=1), "utf-8")
        print(f"{a.file} written. Fill it in, then overview.py write")
        return
    page, bad, n = write(json.loads(a.file.read_text("utf-8")), a.file.resolve().parent)
    a.out.write_text(page, "utf-8")
    for b in bad:
        print("OPEN  " + b)
    print(f"{a.out} written, {n} pages. " + (f"{len(bad)} open" if bad else "Nothing open. Open it in a browser and read it as a stranger"))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
