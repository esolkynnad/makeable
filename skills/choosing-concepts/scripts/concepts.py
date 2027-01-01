# /// script
# requires-python = ">=3.10"
# ///
"""Compares solution concepts: first feasible or not, then weighted scores, then how sure the result is.

  uv run concepts.py new                       writes an example concepts.json to fill in
  uv run concepts.py write [--out CONCEPTS.md]  checks and evaluates it. Exit code 1 while something is open

gate: every must of every concept, ok true / false / null (unknown). false = out. null needs "test", the smallest try that answers it. Out concepts get no scores.
scores: 0 to 4 as in VDI 2225 (0 useless, 1 just bearable, 2 enough, 3 good, 4 ideal), each with a reason, best a number. Write the anchors before the scores.
group: each criterion belongs to function, handling, making, risk or later. At least three groups, so that no single property decides.
potential: what each concept can still gain when it is refined as far as the others. Score the principle, not the first draft.
weights: "weight" per criterion, or "pairs": [["K1", "K2", 2], ...] (2 = the first matters more, 1 = the same, 0 = less) for every pair, then the weight comes from the comparison.
How sure: 4000 trials in which each weight moves by up to half and each score by one step in half of the cases. Shown is how often each concept wins."""
import argparse, itertools, json, pathlib, random, sys

WORDS = {
    "en": dict(musts="What must be true", gate="1. Feasible?", concept="Concept", out="out", open="open", passed="passes", test="Smallest try that answers it", criteria="2. What counts", criterion="Criterion", weight="Weight", anchors="0 / 2 / 4 means",
               scores="3. Scores", total="Total", wins="Wins in trials", result="4. Result", why="Reasons", first="is ahead", clear="The lead is clear", close="The lead is thin", weak="Weak points of the leader", change="Tipping points", borrow="Take over from the others",
               group="Part", potential="Can still gain", risk="Greatest risk", decision="Decision", nobody="open, the person decides", factor="{b} wins if {k} counts {f} times as much", none="no single weight up to 5 times changes the winner", condition="only if the open point holds"),
    "de": dict(musts="Was erfüllt sein muss", gate="1. Machbar?", concept="Konzept", out="scheidet aus", open="offen", passed="machbar", test="Kleinster Versuch, der es klärt", criteria="2. Was zählt", criterion="Kriterium", weight="Gewicht", anchors="0 / 2 / 4 bedeutet",
               scores="3. Bewertung", total="Summe", wins="Gewinnt in Versuchen", result="4. Ergebnis", why="Begründung", first="liegt vorn", clear="Der Vorsprung ist deutlich", close="Der Vorsprung ist knapp", weak="Schwächen des Ersten", change="Kipppunkte", borrow="Von den anderen übernehmen",
               group="Teilwertung", potential="Noch drin", risk="Größtes Risiko", decision="Entscheidung", nobody="offen, der Mensch entscheidet", factor="{b} gewinnt, wenn {k} {f}-mal so viel zählt", none="kein einzelnes Gewicht bis zum Fünffachen ändert den Ersten", condition="nur wenn der offene Punkt hält"),
}
EXAMPLE = {
    "title": "Name of the thing", "language": "en", "decision": "",
    "musts": [{"id": "M1", "text": "Carries 50 N by mistake"}, {"id": "M2", "text": "Can be made with what we have"}],
    "criteria": [{"id": "K0", "name": "The number it is made for", "group": "function", "weight": 3, "anchors": ["half of the target", "target", "1.5 times the target"]},
                 {"id": "K1", "name": "Easy to use", "group": "handling", "weight": 3, "anchors": ["two hands and care", "one hand, look at it", "one hand, blind"]},
                 {"id": "K2", "name": "Cost at 10 pieces", "group": "making", "weight": 2, "anchors": ["over 50", "20", "under 5"]},
                 {"id": "K3", "name": "Looks", "group": "handling", "weight": 2, "anchors": ["looks like a repair", "neutral", "one would show it"]}],
    "concepts": [{"id": "A", "name": "Bent sheet", "idea": "One sentence", "gate": {"M1": {"ok": True, "value": "139 MPa of 235", "how": "hand calculation"}, "M2": {"ok": None, "value": "last bend is narrow", "how": "estimate", "test": "cardboard model, simulate_bending.py"}},
                  "scores": {"K0": [3, "58 N of 50"], "K1": [3, "why"], "K2": [3, "21 each"], "K3": [2, "why"]}, "potential": "1.5 mm sheet with a rib, a quarter lighter", "risk": "spring-back"},
                 {"id": "B", "name": "Printed shell", "idea": "One sentence", "gate": {"M1": {"ok": True, "value": "", "how": ""}, "M2": {"ok": True, "value": "", "how": ""}}, "scores": {"K0": [3, ""], "K1": [3, ""], "K2": [4, ""], "K3": [3, ""]}, "potential": "", "risk": ""}],
    "borrow": ["What the leader can take over from a loser"],
}


def weights(d):
    ids = [k["id"] for k in d["criteria"]]
    if not d.get("pairs"):
        w = {k["id"]: float(k.get("weight", 1)) for k in d["criteria"]}
    else:
        given = {frozenset(p[:2]): p for p in d["pairs"]}
        lack = [f"{a}-{b}" for a, b in itertools.combinations(ids, 2) if frozenset((a, b)) not in given]
        if lack:
            sys.exit(f"pairs missing: {', '.join(lack)}")
        w = {i: 1.0 for i in ids}                             # every criterion keeps one point, else the last one would not count at all
        for a, b, v in d["pairs"]:
            w[a] += v
            w[b] += 2 - v
    s = sum(w.values())
    return {i: v / s for i, v in w.items()}


def state(c, musts):
    oks = [c.get("gate", {}).get(m["id"], {}).get("ok") for m in musts]
    return "out" if False in oks else "open" if None in oks else "passed"


def total(c, w):
    return sum(w[k] * c["scores"][k][0] for k in w) / 4


def faults(d):
    out, ids = [], [k["id"] for k in d["criteria"]]
    if len(d["concepts"]) < 2:
        out.append("one concept is no choice. Find a second principle, not another size")
    if not 3 <= len(ids) <= 8:
        out.append(f"{len(ids)} criteria. 3 to 8 can be weighed honestly")
    groups = {k.get("group") for k in d["criteria"]} - {None, ""}
    if len(groups) < 3:
        out.append(f"the criteria come from {len(groups)} groups. At least three of function, handling, making, risk, later, else one property decides")
    out += [f"{k['id']} {k['name']}: say what 0, 2 and 4 mean before you score" for k in d["criteria"] if len([a for a in k.get("anchors", []) if a]) != 3]
    for c in d["concepts"]:
        for m in d["musts"]:
            g = c.get("gate", {}).get(m["id"])
            if g is None:
                out.append(f"{c['id']}: {m['id']} was not looked at")
            elif not g.get("value") or not g.get("how"):
                out.append(f"{c['id']}: {m['id']} needs a number or fact, and how you know it")
            elif g.get("ok") is None and not g.get("test"):
                out.append(f"{c['id']}: {m['id']} is unknown. Name the smallest try that answers it")
        if state(c, d["musts"]) == "out":
            continue
        for k in ids:
            s = c.get("scores", {}).get(k)
            if not s or s[0] not in (0, 1, 2, 3, 4):
                out.append(f"{c['id']}: {k} has no score from 0 to 4")
            elif len(s) < 2 or not s[1]:
                out.append(f"{c['id']}: {k} has a score without a reason")
        if not c.get("potential"):
            out.append(f"{c['id']}: potential is missing. What can it still gain when it is refined like the others?")
        if not c.get("risk"):
            out.append(f"{c['id']}: greatest risk is missing")
    return out


def evaluate(d, trials=4000):
    w, live = weights(d), [c for c in d["concepts"] if state(c, d["musts"]) != "out"]
    rank = sorted(live, key=lambda c: -total(c, w))
    dice, wins = random.Random(1), dict.fromkeys((c["id"] for c in live), 0.0)
    for _ in range(trials):
        v = {k: x * dice.uniform(.5, 1.5) for k, x in w.items()}
        t = {c["id"]: sum(v[k] * min(max(c["scores"][k][0] + dice.choice((-1, 0, 0, 1)), 0), 4) for k in w) for c in live}
        best = max(t.values())
        top = [i for i, x in t.items() if x > best - 1e-9]
        for i in top:
            wins[i] += 1 / len(top) / trials
    tips = []
    for c in rank[1:]:
        for k in w:
            gain = c["scores"][k][0] - rank[0]["scores"][k][0]
            if gain > 0:
                lead = sum(w[j] * (rank[0]["scores"][j][0] - c["scores"][j][0]) for j in w)
                f = 1 + lead / (w[k] * gain)
                if f <= 5:
                    tips.append((f, c, k))
    return w, rank, wins, sorted(tips, key=lambda t: t[0])[:4]


def write(d):
    t = WORDS[d.get("language", "en")]
    row = lambda *v: "| " + " | ".join(str(x).replace("|", "/") for x in v) + " |"
    head = lambda *v: row(*v) + "\n|" + "---|" * len(v)
    w, rank, wins, tips = evaluate(d)
    name = {k["id"]: k["name"] for k in d["criteria"]}
    o = [f"# {d['title']}", "", *[f"**{c['id']} {c['name']}:** {c.get('idea', '')}  " for c in d["concepts"]], "", f"## {t['gate']}", "", head(t["musts"], *[f"{c['id']} {c['name']}" for c in d["concepts"]])]
    sign = {True: "✓", False: "✗", None: "?"}
    for m in d["musts"]:
        o.append(row(m["text"], *[f"{sign[g.get('ok')]} {g.get('value', '')}" for c in d["concepts"] for g in [c.get("gate", {}).get(m["id"], {})]]))
    o.append(row("", *[f"**{t[state(c, d['musts'])]}**" for c in d["concepts"]]))
    tries = [f"- {c['id']}, {m['text']}: {g['test']}" for c in d["concepts"] for m in d["musts"] for g in [c.get("gate", {}).get(m["id"], {})] if g.get("ok") is None and g.get("test")]
    o += ["", f"**{t['test']}**", ""] + tries if tries else []
    o += ["", f"## {t['criteria']}", "", head(t["criterion"], t["weight"], t["anchors"])] + [row(k["name"], f"{w[k['id']] * 100:.0f} %", " / ".join(k.get("anchors", []))) for k in sorted(d["criteria"], key=lambda k: -w[k["id"]])]
    o += ["", f"## {t['scores']}", "", head(t["criterion"], *[f"{c['id']} {c['name']}" for c in rank])]
    o += [row(f"{k['name']}, {w[k['id']] * 100:.0f} %", *[f"**{c['scores'][k['id']][0]}** {c['scores'][k['id']][1]}" for c in rank]) for k in sorted(d["criteria"], key=lambda k: -w[k["id"]])]
    groups = list(dict.fromkeys(k["group"] for k in d["criteria"] if k.get("group")))
    for g in groups if len(groups) > 1 else []:
        part = {k["id"]: w[k["id"]] for k in d["criteria"] if k.get("group") == g}
        o.append(row(f"{t['group']} {g}", *[f"{sum(v * c['scores'][k][0] for k, v in part.items()) / sum(part.values()) / 4 * 100:.0f} %" for c in rank]))
    o += [row(f"**{t['total']}**", *[f"**{total(c, w) * 100:.0f} %**" for c in rank]), row(t["wins"], *[f"{wins[c['id']] * 100:.0f} %" for c in rank]), row(t["potential"], *[c.get("potential", "") for c in rank]), row(t["risk"], *[c.get("risk", "") for c in rank])]
    a, sure = rank[0], wins[rank[0]["id"]]
    o += ["", f"## {t['result']}", "", f"**{a['id']} {a['name']} {t['first']}.** {t['clear'] if sure >= .7 else t['close']}: {sure * 100:.0f} %." + (f" {t['condition'].capitalize()}." if state(a, d["musts"]) == "open" else "")]
    weak = [f"{name[k]}: {a['scores'][k][1]}" for k in w if a["scores"][k][0] <= 1]
    o += [f"- **{t['weak']}:** {'; '.join(weak)}"] if weak else []
    o.append(f"- **{t['change']}:** " + ("; ".join(t["factor"].format(b=f"{c['id']} {c['name']}", k=name[k], f=f"{f:.1f}") for f, c, k in tips) if tips else t["none"]))
    o += [f"- **{t['borrow']}:** {b}" for b in d.get("borrow", [])]
    o += ["", f"**{t['decision']}:** {d.get('decision') or t['nobody']}"]
    return "\n".join(o) + "\n"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("do", choices=("new", "write"))
    a.add_argument("--file", type=pathlib.Path, default=pathlib.Path("concepts.json"))
    a.add_argument("--out", type=pathlib.Path, default=pathlib.Path("CONCEPTS.md"))
    a = a.parse_args()
    if a.do == "new":
        if a.file.exists():
            sys.exit(f"{a.file} exists already")
        a.file.write_text(json.dumps(EXAMPLE, ensure_ascii=False, indent=1), "utf-8")
        print(f"{a.file} written. Fill in musts and criteria first, then the gate, then the scores")
        return
    d = json.loads(a.file.read_text("utf-8"))
    bad = faults(d)
    live = [c for c in d["concepts"] if state(c, d["musts"]) != "out"]
    if not live:
        bad.append("no concept is feasible. Look for another principle, or ask which must may be softened")
    for b in bad:
        print("OPEN  " + b)
    for c in d["concepts"]:
        print(f"INFO  {c['id']} {c['name']}: {state(c, d['musts'])}")
    if not any("score" in b or "feasible" in b for b in bad):
        w, rank, wins, _ = evaluate(d)
        for c in rank:
            print(f"INFO  {c['id']} {c['name']}: {total(c, w) * 100:.0f} %, wins {wins[c['id']] * 100:.0f} % of the trials")
        for k in d["criteria"]:
            if len(live) > 1 and len({c["scores"][k["id"]][0] for c in live}) == 1:
                print(f"INFO  {k['name']}: all the same, it decides nothing")
        a.out.write_text(write(d), "utf-8", newline="\n")
        print(f"{a.out} written")
    print(f"{len(bad)} open" if bad else "Nothing open. The numbers advise, the person decides")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
