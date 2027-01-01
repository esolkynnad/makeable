# /// script
# requires-python = ">=3.10"
# ///
"""Targets first, design second. Like a test that is written before the code: it fails until the design delivers.

  uv run targets.py new                                    writes an example targets.json to fill in
  uv run targets.py check                                  are the targets complete? The first time nothing is missing, they are frozen
  uv run targets.py set T1 "concept A" 1.8 "fan law, flow.py"   a result for one stage: a concept by name, "concept" for the chosen one, "final" for the finished model
  uv run targets.py check --stage final                    does this stage meet every target? Exit code 1 while one is missed or has no value
  uv run targets.py table                                  all stages side by side

group: function (how well it does its job), handling (how it is held, reached, turned, read), safety, making (mass, time, cost), life.
Each target needs min or max (both for a range), a unit, a source (the person, an existing product, a standard, a measurement, or "assumed: ..." if nobody said it) and how it is worked out.
in_use = how a person holds and uses it, in one or two sentences. Nobody touches it in use? Then "no_hands": "why". Then no target for handling is needed.
lead = the target that matters most to the person. It leads the search for the best sizes and the comparison with products.
A frozen target moves only with a line in "changed": {"id": "T1", "why": "..."}. Say that in the answer."""
import argparse, json, pathlib, re, sys

FILE = pathlib.Path("targets.json")
GROUPS = ("function", "handling", "safety", "making", "life")
PAIRS = [(r"m[3³]/h|l/min|l/s|m[3³]/s", r"m/s|pa|bar|mbar|hpa", "a flow says little without speed or pressure"), (r"rpm|1/min|u/min|min-1", r"nm|ncm|n|w", "a speed of turning says little without torque, force or power")]
LENGTH = r"mm|cm|m|l|cm[3³]"
EXAMPLE = {
    "title": "Name of the thing", "in_use": "Who holds it how, which hand does what, in which posture, for how long, where does the result have to arrive", "no_hands": "", "lead": "T1",
    "targets": [{"id": "T1", "group": "function", "what": "What it is made for, as a number at the place where it counts", "min": 50, "max": None, "unit": "N", "source": "the person: 'holds my coat', 2 kg with factor 2.5", "how": "calc.py beam", "values": {}},
                {"id": "T2", "group": "handling", "what": "Force to use it", "min": None, "max": 10, "unit": "N", "source": "ergonomics.md", "how": "lever by hand, friction 0.3", "values": {}},
                {"id": "T3", "group": "making", "what": "Mass", "min": None, "max": 120, "unit": "g", "source": "like the bought one", "how": "volume x density", "values": {}},
                {"id": "T4", "group": "making", "what": "Longest side", "min": None, "max": 150, "unit": "mm", "source": "assumed: the bought one is 140", "how": "bounding box", "values": {}}],
    "changed": []}
limits = lambda t: [t.get("min"), t.get("max")]


def span(t):
    a, b = limits(t)
    return f"{a:g} to {b:g} {t['unit']}" if None not in (a, b) else f"at least {a:g} {t['unit']}" if a is not None else f"at most {b:g} {t['unit']}"


def faults(d):
    out, seen = [], {t.get("group") for t in d["targets"]}
    for t in d["targets"]:
        name = f"{t.get('id')} {t.get('what', '')[:50]}"
        if t.get("group") not in GROUPS:
            out.append(f"{name}: group is one of {', '.join(GROUPS)}")
        if limits(t) == [None, None]:
            out.append(f"{name}: no number. 'Good' or 'strong' cannot be met or missed. Which value would disappoint?")
        out += [f"{name}: {k} is missing" for k in ("unit", "source", "how") if not t.get(k)]
    if len(d["targets"]) < 3:
        out.append(f"{len(d['targets'])} targets. At least three: what it is made for, how it is used, what it may weigh or cost")
    if d.get("lead") and d["lead"] not in {t.get("id") for t in d["targets"]}:
        out.append(f"lead is {d['lead']}, but there is no such target")
    if "function" not in seen:
        out.append("no target for the function. What is the thing made for, in numbers?")
    if not d.get("no_hands"):
        if len(d.get("in_use", "").split()) < 8 or d.get("in_use") == EXAMPLE["in_use"]:
            out.append("in_use is missing: who holds it how, which hand does what, for how long, where does the result have to arrive? See ergonomics.md")
        if "handling" not in seen:
            out.append("no target for handling. Force, angle, reach, grip size or time with a number, or no_hands with the reason")
        if not any(t.get("group") in ("handling", "making") and re.fullmatch(LENGTH, t.get("unit", "").lower()) for t in d["targets"]):
            out.append("no target for the size. How big may it get in the hand, on the table, in the bag? Compare with a good product you can buy")
    units = [t.get("unit", "").lower() for t in d["targets"]]
    out += [why + f". One of them is there, the other is missing" for a, b, why in PAIRS if any(re.fullmatch(a, u) for u in units) and not any(re.fullmatch(b, u) for u in units)]
    allowed = {c["id"] for c in d.get("changed", []) if c.get("why")}
    now = {t.get("id"): limits(t) for t in d["targets"]}
    out += [f"{i} was {old} and is {now.get(i, 'gone')} now. Targets do not follow the design. Say why in changed, and in the answer" for i, old in d.get("frozen", {}).items() if now.get(i) != old and i not in allowed]
    return out


def assumed(d):
    return [t for t in d["targets"] if re.match(r"assum|angenommen|annahme|estimate|gesch", t.get("source", "").lower())]


def missed(d, stage):
    out = []
    for t in d["targets"]:
        v = t.get("values", {}).get(stage)
        if not v:
            out.append(f"{t['id']} {t['what']}: no value for {stage}")
        elif (t.get("min") is not None and v["value"] < t["min"]) or (t.get("max") is not None and v["value"] > t["max"]):
            out.append(f"{t['id']} {t['what']}: {v['value']:g} {t['unit']}, wanted {span(t)}")
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    c = a.add_subparsers(dest="do", required=True)
    c.add_parser("new"), c.add_parser("table")
    c.add_parser("check").add_argument("--stage")
    p = c.add_parser("set")
    p.add_argument("id"), p.add_argument("stage"), p.add_argument("value", type=float), p.add_argument("how")
    a = a.parse_args()
    if a.do == "new":
        if FILE.exists():
            sys.exit(f"{FILE} exists already")
        FILE.write_text(json.dumps(EXAMPLE, ensure_ascii=False, indent=1), "utf-8")
        print(f"{FILE} written. Replace every line, then targets.py check")
        return
    if not FILE.exists():
        sys.exit("No targets.json here. Begin with: targets.py new")
    d = json.loads(FILE.read_text("utf-8"))
    if a.do == "set":
        t = next((t for t in d["targets"] if t["id"] == a.id), None) or sys.exit(f"No target {a.id}")
        if "frozen" not in d:
            sys.exit("First targets.py check without open lines: targets come before results")
        t.setdefault("values", {})[a.stage] = {"value": a.value, "how": a.how}
        FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
        print(f"{a.id} {a.stage}: {a.value:g} {t['unit']}, wanted {span(t)}")
        return
    if a.do == "table":
        stages = list(dict.fromkeys(s for t in d["targets"] for s in t.get("values", {})))
        print("| | Target | Wanted | " + " | ".join(stages) + " |\n" + "|---" * (3 + len(stages)) + "|")
        for t in d["targets"]:
            print(f"| {t['id']} | {t['what']} | {span(t)} | " + " | ".join(f"{v['value']:g}" if (v := t.get("values", {}).get(s)) else "" for s in stages) + " |")
        return
    bad = faults(d)
    if not bad and "frozen" not in d:
        d["frozen"] = {t["id"]: limits(t) for t in d["targets"]}
        FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
        print("Targets are frozen now")
    if a.stage and not bad:
        bad = missed(d, a.stage)
    for b in bad:
        print("OPEN  " + b)
    if not a.stage and not bad and assumed(d):
        print("ASSUMED, show the person and ask which target matters most: " + "; ".join(f"{t['id']} {t['what']}, {span(t)}" for t in assumed(d)))
    told = "".join(f" Changed, tell the person: {c['id']}, {c.get('why')}." for c in d.get("changed", []))
    print((f"{len(bad)} open." if bad else f"All {len(d['targets'])} targets met by {a.stage}." if a.stage else f"{len(d['targets'])} targets, complete. They fail until the design delivers.") + told)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
