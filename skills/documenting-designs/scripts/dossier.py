# /// script
# requires-python = ">=3.10"
# ///
"""Writes the project folder of a design from one file and says what is missing.

  uv run dossier.py new                       writes an example dossier.json to fill in
  uv run dossier.py write [--out DOSSIER.md]  checks it, writes requirements, part sheets, aids, assembly times and cost. Exit code 1 while something is open

Cost per piece = material (raw + bought) + making (machine, hand work, finishing, assembly, set-up shared by the order) + tools shared by the quantity. Every line shows its calculation and origin.
own_machines {"fdm": 0.05} or "workshop" = the person makes it on machines they own: those cost power and wear, own work is named in minutes, not in money. Assembly steps with "who": "user" never cost money.
Times and rates that are not from an offer or a measurement are assumptions, and the document says so. It covers no tax, freight, development or profit unless "surcharge" holds it."""
import argparse, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "designing-parts/scripts"))

# seconds per action by hand, assumptions for small parts at a tidy bench. Replace with a measured time as soon as there is one
ACTIONS = {"take": 3, "place": 3, "turn": 3, "insert": 5, "align": 6, "press": 6, "snap": 4, "screw": 12, "screw by hand": 25, "nut": 12, "drill": 25, "mark": 15, "clean": 20, "glue": 25, "solder": 20, "plug": 5, "check": 8, "pack": 20}
RATES = {"work": 45, "fdm": 3, "laser": 90, "press brake": 80, "mill": 75, "lathe": 65, "injection": 60, "casting": 60, "metal printing": 80, "hand": 45}
WORDS = {
    "en": dict(req="Requirements", id="No.", text="Requirement", value="Value", priority="Priority", source="Source", proof="Proof", result="Result", parts="Parts list", name="Name", quantity="Pieces", material="Material",
               process="Process", mass="Mass", sheets="Part sheets", raw="Raw material", size="Size", tolerances="Sizes that matter", surface="Surface", interfaces="Touches", inspect="Measure", files="Files", making="Making",
               aids="Aids and templates", purpose="For", saves="Saves", cost="Cost", decision="Decision", assembly="Assembly", step="Step", used="Parts", tool="Tool", time="Time", costs="Cost per piece", pieces="pieces", setup="Set-up",
               machine="Machine time", work="Hand work", how="How one piece adds up", block="Kind", item="For", calc="Calculation", each="per piece", once="once", from_rates="rate and time, see below", assumption="assumption", by_quantity="By quantity",
               sum_material="Material", sum_making="Making", sum_tooling="Tools, shared by the quantity", largest="Largest item", rates_note="Rates and times", mine="On top about {} minutes of your own work, not counted as money.",
               excluded="Not included: packaging, freight, development, sales, profit and tax. Mounting by the user is time, not cost", finishing="Finishing", bought="Bought", assembling="Assembly", tooling="Tools and aids", surcharge="Surcharge", total="Total", batch="All pieces together", risks="Open points and risks",
               decisions="Decisions and improvements", made="made", assumed="Assumption, no offer", ok="met", bad="NOT met", none="open", total_time="Assembly time for one piece", rates="Rates per hour", must="must", should="should", wish="wish"),
    "de": dict(req="Pflichtenheft", id="Nr.", text="Anforderung", value="Wert", priority="Priorität", source="Herkunft", proof="Nachweis", result="Ergebnis", parts="Stückliste", name="Name", quantity="Stück", material="Werkstoff",
               process="Verfahren", mass="Masse", sheets="Teileblätter", raw="Rohmaterial", size="Größe", tolerances="Wichtige Maße", surface="Oberfläche", interfaces="Berührt", inspect="Messen", files="Dateien", making="Fertigung",
               aids="Vorrichtungen und Schablonen", purpose="Wofür", saves="Spart", cost="Kosten", decision="Entscheidung", assembly="Montage", step="Schritt", used="Teile", tool="Werkzeug", time="Zeit", costs="Kosten je Stück", pieces="Stück",
               setup="Rüsten", machine="Maschinenzeit", work="Handarbeit", how="So setzt sich ein Stück zusammen", block="Art", item="Wofür", calc="Rechnung", each="je Stück", once="einmalig", from_rates="Satz und Zeit, siehe unten", assumption="Annahme", by_quantity="Nach Stückzahl",
               sum_material="Materialkosten", sum_making="Fertigungskosten", sum_tooling="Werkzeugkosten, auf die Menge verteilt", largest="Größter Posten", rates_note="Stundensätze und Zeiten", mine="Dazu kommen rund {} Minuten eigene Arbeit, nicht als Geld gerechnet.",
               excluded="Nicht enthalten: Verpackung, Versand, Entwicklung, Vertrieb, Gewinn und Steuer. Die Montage beim Nutzer ist Zeit, kein Geld", finishing="Nacharbeit", bought="Zukauf", assembling="Montage", tooling="Werkzeuge und Vorrichtungen", surcharge="Aufschlag", total="Summe", batch="Alle Stücke zusammen",
               risks="Offene Punkte und Risiken", decisions="Entscheidungen und Verbesserungen", made="Eigenteil", assumed="Annahme, kein Angebot", ok="erfüllt", bad="NICHT erfüllt", none="offen",
               total_time="Montagezeit für ein Stück", rates="Stundensätze", must="Muss", should="Soll", wish="Wunsch"),
}
EXAMPLE = {
    "title": "Name of the thing", "language": "en", "currency": "EUR", "version": "0.1", "status": "draft, not approved", "purpose": "One sentence: who does what with it, and where",
    "requirements": [{"id": "R1", "text": "Carries the load", "value": "3.5 N always, 50 N by mistake", "priority": "must", "source": "person", "proof": "calculation", "result": "", "ok": None}],
    "parts": [{"id": "P1", "name": "Bracket", "quantity": 1, "kind": "made", "material": "EN AW-5754 H111", "process": "laser, press brake", "raw": "sheet 2 mm, 150 x 80", "size": "74 x 62 x 68 mm", "mass_g": 60,
               "tolerances": ["hole distance 40 +-0.2"], "surface": "powder coat", "interfaces": "P2, desk", "inspect": ["hole distance"], "files": ["part.step"],
               "making": [{"do": "cut", "rate": "laser", "setup_min": 5, "run_min": 0.5}], "raw_mass_g": 90, "price_kg": 6, "price_source": "", "finish_each": 3, "tooling": 0},
              {"id": "P2", "name": "Wood screw 4 x 20", "quantity": 2, "kind": "bought", "material": "steel, zinc plated", "price": 0.05}],
    "aids": [{"name": "Drill template", "for": "marks both holes under the desk", "saves": "2 minutes and one crooked hole", "cost": 1, "decision": "yes, printed, comes with it"}],
    "assembly": [{"do": "Mark the holes with the template", "parts": [], "tool": "pencil", "who": "user", "actions": {"take": 1, "mark": 2}}, {"do": "Screw it on", "parts": ["P1", "P2"], "tool": "screwdriver PZ2", "who": "user", "actions": {"take": 3, "screw": 2}}],
    "quantities": [1, 50, 1000], "own_machines": {}, "rates": {}, "rates_source": "", "surcharge_percent": 0, "risks": ["Nobody has loaded a real piece yet"],
}


def seconds(step):
    if "seconds" in step:
        return step["seconds"], True
    unknown = [a for a in step.get("actions", {}) if a not in ACTIONS]
    if unknown:
        sys.exit(f"Unknown action {', '.join(unknown)}. There are: {', '.join(ACTIONS)}. Or give seconds")
    return sum(ACTIONS[a] * n for a, n in step.get("actions", {}).items()), False


def num(v, d, form="g"):
    return f"{v:{form}}".replace(".", "," if d.get("language") == "de" else ".")


def lines(d):
    """Every cost line with its calculation: block, item, how, each (per piece), once (per order or for good), source. And the minutes the person works without pay."""
    rate, cur, out, mine = {**RATES, **d.get("rates", {})}, d.get("currency", "EUR"), [], 0
    own, x = machines(d), lambda v: num(v, d)
    add = lambda block, item, how, each=0, once=0, source="": out.append(dict(block=block, item=item, how=how, each=each, once=once, source=source))
    for p in d["parts"]:
        q = p.get("quantity", 1)
        name, times = f"{p['id']} {p['name']}", f"{q} x " if q > 1 else ""
        if p.get("kind") == "bought":
            add("bought", name, f"{times}{x(p.get('price', 0))} {cur}", each=q * p.get("price", 0), source=p.get("price_source"))
            continue
        g = p.get("raw_mass_g", p.get("mass_g", 0))
        add("material", f"{name}: {p.get('material', '')}", f"{times}{x(g)} g x {x(p.get('price_kg', 0))} {cur}/kg", each=q * g / 1000 * p.get("price_kg", 0), source=p.get("price_source"))
        for m in p.get("making", []):
            r = m["rate"]
            if r not in rate and r not in own:
                sys.exit(f"{p['id']}: no rate for {r}. Add it to rates")
            t, h, u = m.get("run_min", 0), m.get("hand_min", 0), m.get("setup_min", 0)
            price = own.get(r, rate.get(r))
            if t:
                add("machine", f"{name}: {m['do']}", f"{times}{x(t)} min x {x(price)} {cur}/h ({r})", each=q * t / 60 * price, source=m.get("source"))
            if r in own:
                mine += q * h + u
                continue
            if h:
                add("work", f"{name}: {m['do']}", f"{times}{x(h)} min x {x(rate['work'])} {cur}/h", each=q * h / 60 * rate["work"], source=m.get("source"))
            if u:
                add("setup", f"{name}: {m['do']}", f"{x(u)} min x {x(rate['work'])} {cur}/h", once=u / 60 * rate["work"], source=m.get("source"))
        if p.get("finish_each"):
            add("finishing", f"{name}: {p.get('surface', '')}", f"{times}{x(p['finish_each'])} {cur}", each=q * p["finish_each"], source=p.get("finish_source"))
        if p.get("tooling"):
            add("tooling", name, "", once=p["tooling"], source=p.get("tooling_source"))
    for aid in d.get("aids", []):
        if aid.get("cost"):
            add("tooling", aid["name"], "", once=aid["cost"], source=aid.get("source"))
    t = sum(seconds(s)[0] for s in d.get("assembly", []) if s.get("who") != "user") / 60
    if own:
        mine += t
    elif t:
        add("assembling", "", f"{num(t, d, '.1f')} min x {x(rate['work'])} {cur}/h", each=t / 60 * rate["work"])
    return out, mine


def machines(d):
    """Machines the person owns, with their cost per hour. Work on them is free time, not money."""
    own = d.get("own_machines") or {}
    if own != "workshop":
        return own
    import workshop
    own = {m["process"]: m.get("per_hour", 0) for m in workshop.load().get("machines", [])}
    return own or sys.exit("own_machines says workshop, but there is no workshop.json with machines. See workshop.py of designing-parts")


BLOCKS = ("material", "bought", "machine", "work", "finishing", "assembling", "setup", "tooling")


def cost(d, n):
    """Cost of one piece in a quantity of n, by kind."""
    c = dict.fromkeys(BLOCKS, 0.0)
    for x in lines(d)[0]:
        c[x["block"]] += x["each"] + x["once"] / n
    c["surcharge"] = sum(c.values()) * d.get("surcharge_percent", 0) / 100
    return c


def faults(d, folder):
    out = []
    for r in d["requirements"]:
        if not r.get("value") or not r.get("proof"):
            out.append(f"{r['id']}: value or way of proof is missing. 'Strong' cannot be proven")
        if r.get("priority") != "wish" and r.get("ok") is None:
            out.append(f"{r['id']}: no result yet")
        if r.get("ok") is False and r.get("priority") == "must":
            out.append(f"{r['id']}: a must is not met: {r.get('result')}")
        if r.get("ok") and not r.get("result"):
            out.append(f"{r['id']}: met, but without result")
    ids = [p["id"] for p in d["parts"]]
    out += [f"{i}: used twice as part number" for i in set(ids) if ids.count(i) > 1]
    for p in d["parts"]:
        need = ("material", "price") if p.get("kind") == "bought" else ("material", "process", "raw", "size", "mass_g", "tolerances", "surface", "making", "files", "price_kg")
        lack = [k for k in need if p.get(k) in (None, "", [])]
        if lack:
            out.append(f"{p['id']} {p['name']}: {', '.join(lack)} missing")
        out += [f"{p['id']}: file {f} does not exist" for f in p.get("files", []) if not (folder / f).exists()]
    used = {i for s in d.get("assembly", []) for i in s.get("parts", [])}
    out += [f"assembly uses {i}, which is not in the parts list" for i in sorted(used - set(ids))]
    out += [f"{i} is never assembled" for i in ids if i not in used]
    if "aids" not in d:
        out.append("aids: think about templates, stops and jigs. An empty list is an answer")
    return out


def write(d, folder):
    w, cur = WORDS[d.get("language", "en")], d.get("currency", "EUR")
    cell = lambda v: (", ".join(map(str, v)) if isinstance(v, list) else "" if v is None else str(v)).replace("|", "/")
    row = lambda *v: "| " + " | ".join(map(cell, v)) + " |"
    head = lambda *v: row(*v) + "\n|" + "---|" * len(v)
    o = [f"# {d['title']}", "", f"{d.get('purpose', '')}", "", f"Version {d.get('version', '')}, {d.get('status', '')}", "", f"## 1. {w['req']}", "", head(w["id"], w["text"], w["value"], w["priority"], w["source"], w["proof"], w["result"], "")]
    for r in d["requirements"]:
        o.append(row(r["id"], r["text"], r.get("value"), w.get(r.get("priority"), r.get("priority")), r.get("source"), r.get("proof"), r.get("result"), {True: w["ok"], False: w["bad"]}.get(r.get("ok"), w["none"])))
    o += ["", f"## 2. {w['parts']}", "", head(w["id"], w["name"], w["quantity"], w["material"], w["process"], w["mass"])]
    for p in d["parts"]:
        o.append(row(p["id"], p["name"], p.get("quantity", 1), p.get("material"), p.get("process") or w["bought"], f"{p['mass_g']:g} g" if p.get("mass_g") else ""))
    o += ["", f"## 3. {w['sheets']}"]
    for p in d["parts"]:
        if p.get("kind") != "bought":
            o += ["", f"### {p['id']} {p['name']}", "", head("", "")]
            o += [row(w[k], p[k]) for k in ("material", "process", "raw", "size", "tolerances", "surface", "interfaces", "inspect", "files") if p.get(k)]
            o.append(row(w["making"], "; ".join(f"{i}. {m['do']}: {w['setup']} {m.get('setup_min', 0):g} min, {m.get('run_min', 0) + m.get('hand_min', 0):g} min" for i, m in enumerate(p.get("making", []), 1))))
    o += ["", f"## 4. {w['aids']}", ""]
    if d.get("aids"):
        o += [head(w["name"], w["purpose"], w["saves"], w["cost"], w["decision"])] + [row(a["name"], a.get("for"), a.get("saves"), f"{a.get('cost', 0):g} {cur}", a.get("decision")) for a in d["aids"]]
    total, known = 0, True
    o += ["", f"## 5. {w['assembly']}", "", head(w["step"], "", w["used"], w["tool"], w["time"])]
    names = {p["id"]: p["name"] for p in d["parts"]}
    for i, s in enumerate(d.get("assembly", []), 1):
        t, measured = seconds(s)
        total, known = total + t, known and measured
        o.append(row(i, s["do"], [f"{x} {names.get(x, '')}" for x in s.get("parts", [])], s.get("tool"), f"{t:.0f} s" + ("" if measured else " *")))
    o += ["", f"**{w['total_time']}: {total / 60:.1f} min**" + ("" if known else f"  \n\\* {w['assumed']}")]
    q = d.get("quantities", [1])
    tables = [cost(d, n) for n in q]
    q = d.get("quantities", [1])
    tables, (items, mine) = [cost(d, n) for n in q], lines(d)
    two = lambda v: num(v, d, ".2f")
    money = lambda v: two(v) if v else ""
    o += ["", f"## 6. {w['costs']}", "", f"### {w['how']}", "", head(w["block"], w["item"], w["calc"], f"{w['each']}, {cur}", f"{w['once']}, {cur}", w["source"])]
    o += [row(w[x["block"]], x["item"], x["how"], money(x["each"]), money(x["once"]), x["source"] or (w["from_rates"] if x["block"] in ("machine", "work", "setup", "assembling") else w["assumption"])) for x in items]
    if mine:
        o += ["", w["mine"].format(f"{mine:.0f}")]
    o += ["", f"### {w['by_quantity']}", "", head(f"{w['each']}, {cur}", *[f"{n} {w['pieces']}" for n in q])]
    for title, keys in ((w["sum_material"], BLOCKS[:2]), (w["sum_making"], BLOCKS[2:7])):
        o.append(row(f"**{title}**", *[f"**{two(sum(t[k] for k in keys))}**" for t in tables]))
        o += [row(f"- {w[k]}", *[two(t[k]) for t in tables]) for k in keys if any(t[k] for t in tables)]
    o += [row(f"**{w['sum_tooling']}**", *[f"**{two(t['tooling'])}**" for t in tables])]
    o += [row(w["surcharge"], *[two(t['surcharge']) for t in tables])] if d.get("surcharge_percent") else []
    o += [row(f"**{w['total']}**", *[f"**{two(sum(t.values()))}**" for t in tables]), row(w["batch"], *[f"{sum(t.values()) * n:.0f}" for t, n in zip(tables, q)])]
    top = [max(BLOCKS, key=lambda k: t[k]) for t in tables]
    o += ["", f"{w['largest']}: " + (w[top[0]] if len(set(top)) == 1 else ", ".join(f"{w[k]} ({n} {w['pieces']})" for k, n in zip(top, q))) + "."]
    o += [f"{w['rates_note']}: {d.get('rates_source') or w['assumed']}. {w['excluded']}"]
    o += ["", f"## 7. {w['risks']}", ""] + [f"- {r}" for r in d.get("risks", [])]
    if (folder / "DECISIONS.md").exists():
        o += ["", f"## 8. {w['decisions']}", "", "[DECISIONS.md](DECISIONS.md)"]
    return "\n".join(o) + "\n", [sum(t.values()) for t in tables], total


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("do", choices=("new", "write"))
    a.add_argument("--file", type=pathlib.Path, default=pathlib.Path("dossier.json"))
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("DOSSIER.md"))
    a = a.parse_args()
    if a.do == "new":
        if a.file.exists():
            sys.exit(f"{a.file} exists already")
        a.file.write_text(json.dumps(EXAMPLE, indent=1, ensure_ascii=False), "utf-8")
        print(f"{a.file} written. Fill it in, then: dossier.py write")
        return
    d = json.loads(a.file.read_text("utf-8"))
    open_ = faults(d, a.file.resolve().parent)
    text, prices, time = write(d, a.file.resolve().parent)
    a.out.write_text(text, "utf-8")
    print(*(f"OPEN  {f}" for f in open_), sep="\n", end="\n" if open_ else "")
    print("INFO  cost per piece: " + ", ".join(f"{p:.2f} at {n}" for p, n in zip(prices, d.get("quantities", [1]))) + f" {d.get('currency', 'EUR')}, assembly {time / 60:.1f} min" + ("" if d.get("rates_source") else ". Rates are assumptions"))
    print(f"{a.out} written. " + (f"{len(open_)} open" if open_ else "Nothing open"))
    sys.exit(bool(open_))


if __name__ == "__main__":
    main()
