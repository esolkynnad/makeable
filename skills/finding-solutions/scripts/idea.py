# /// script
# requires-python = ">=3.10"
# ///
"""The idea phase with evidence: what the person really wants, what one can buy already, many ideas, the riskiest question first, better than the best product.

  uv run idea.py new                      writes an example idea.json to fill in
  uv run idea.py wish                     is the wish understood, without a solution in it?
  uv run idea.py market                   the best things one can buy, with links and with what people complain about
  uv run idea.py ideas [--least 8]        enough ideas, really different, from separate heads, three to five kept, and what four great makers would change
  uv run idea.py risk                     the question that could kill each kept idea, answered by the smallest try
  uv run idea.py use                      the chosen concept played through: hands, direction, seconds
  uv run idea.py better [--stage concept] every target met, and better than the best product on the target that matters most

Each command ends with exit code 1 while something is open. Products: "values": {"T1": [2.1, "maker's data sheet"]} with the ids of targets.json, filled in once the targets exist.
targets.json names the target that matters most as "lead": "T1". An idea solves one of the complaints or a part of the wish, "from" is the head it came from (scout or yourself)."""
import argparse, json, pathlib, re, sys

MAKERS = {                                                          # four ways of thinking, references/four-makers.md. "#" = wants a number
    "SpaceX": {"belief": "what all products share so much that nobody writes it down", "limit": "# what physics allows on the target that matters most, against the best product", "break": "what one would build if the belief were wrong, and in which idea"},
    "Tesla": {"loss": "# where force, energy, mass, time or money is lost, the largest entry", "saved": "# what changes in which idea, and what is left of this loss"},
    "DJI": {"leap": "# which performance, only known from large, expensive or professional things, comes into this size", "feel": "the first minute in the hand: weight, hinge, click, no play, and what in the construction does it"},
    "Apple": {"gesture": "# the use in one movement: steps before and after", "hand": "where palm, thumb and finger land by themselves, and what leads them there", "gone": "what everybody else shows that is not there here"}}
FILE, TARGETS = pathlib.Path("idea.json"), pathlib.Path("targets.json")
EXAMPLE = {
    "wish": {"said": "the words of the person", "situation": "who, where, when, with what in the other hand", "want": "When ..., I want to ..., so that ... (no solution in it)", "today": "what they do today instead, and what is bad about it", "asked": "the one question asked, and the answer. Or: nobody could answer"},
    "market": [{"name": "Product", "link": "https://", "principle": "how it works in a few words", "price": "20 EUR", "good": "what it does really well", "complaints": [{"text": "what buyers say is bad", "link": "https://"}], "values": {}}],
    "searched": ["the words searched for, also in other fields that have the same problem"],
    "ideas": [{"id": "A", "name": "Name", "from": "scout physics", "principle": "what moves, carries or works, in two or three words", "idea": "one sentence", "solves": "which complaint or wish", "keep": True, "why": "why it stays or goes"}],
    "makers": {m: dict(q) for m, q in MAKERS.items()},
    "use": [{"step": "what happens, from taking it out to putting it away", "hands": "what does each hand do, and what holds against it", "way": "which way it moves, seen from where, and what that does to the thing", "seconds": 2}],
    "risks": [{"idea": "A", "question": "what could kill it", "try": "the smallest try: a calculation, a simulation, a paper model", "answer": "what came out, with a number", "result": "holds"}]}
blank = lambda v, old: not v or v == old
words = lambda t: len(re.findall(r"\w+", str(t)))
same = lambda t: " ".join(sorted(re.findall(r"\w+", str(t).lower())))


def wish(d):
    w, old = d.get("wish", {}), EXAMPLE["wish"]
    out = [f"wish.{k} is missing" for k in old if blank(w.get(k), old[k])]
    if not out and words(w["want"]) < 10:
        out.append("wish.want is too short. In which moment, what shall happen, and what is it good for?")
    return out


def market(d):
    out, ps = [], d.get("market", [])
    if len(ps) < 3:
        out.append(f"{len(ps)} products. At least three, and one that solves the same problem in another way. Nobody sells it? Then what people use instead")
    for p in ps:
        n = p.get("name", "?")
        if not re.match(r"https?://\S+\.\S+", p.get("link", "")):
            out.append(f"{n}: no link. From memory is not searched")
        out += [f"{n}: {k} is missing" for k in ("principle", "price", "good") if not p.get(k)]
    told = [c for p in ps for c in p.get("complaints", []) if c.get("text") and re.match(r"https?://\S+\.\S+", c.get("link", ""))]
    if len(told) < 3:
        out.append(f"{len(told)} complaints with a link. At least three: what buyers hate about today's products is what the new one has to solve")
    if len({same(p.get("principle")) for p in ps}) < 2:
        out.append("all products work the same way. Who solves this problem differently?")
    if len(d.get("searched", [])) < 3 or d["searched"] == EXAMPLE["searched"]:
        out.append("searched: name at least three searches, one of them in another field")
    return out


def ideas(d, least):
    out, all_ = [], d.get("ideas", [])
    if len(all_) < least:
        out.append(f"{len(all_)} ideas. At least {least}: the first ones are what everybody finds")
    for i in all_:
        out += [f"{i.get('id', '?')} {i.get('name', '')}: {k} is missing" for k in ("name", "from", "principle", "idea", "solves", "why") if not i.get(k)]
    if len({i.get("id") for i in all_}) < len(all_):
        out.append("two ideas have the same id")
    ways = {same(i.get("principle")) for i in all_}
    if len(ways) < max(4, least // 2):
        out.append(f"{len(ways)} principles in {len(all_)} ideas. Another size or look is no other idea")
    heads = {i.get("from") for i in all_} - {None, ""}
    if len(heads) < 3:
        out.append(f"the ideas come from {len(heads)} heads. At least three that did not see each other's ideas")
    kept = [i for i in all_ if i.get("keep")]
    if not 3 <= len(kept) <= 5:
        out.append(f"{len(kept)} ideas kept. Three to five go on")
    elif len({same(i.get("principle")) for i in kept}) < 3:
        out.append("the kept ideas share their principle. Keep at least three different ones")
    if not any("never done" in str(i.get("from")).lower() for i in all_):
        out.append("no idea from the head 'never done'. Somebody has to attack what all products take for granted")
    for m, asks in MAKERS.items():
        said = d.get("makers", {}).get(m)
        for k, q in asks.items():
            v = said.get(k, "") if isinstance(said, dict) else ""
            if blank(v, q) or words(v) < 5:
                out.append(f"makers.{m}.{k}: {q.lstrip('# ')}")
            elif q[0] == "#" and not re.search(r"\d", v):
                out.append(f"makers.{m}.{k}: no number in it")
    return out


def risk(d):
    out, by = [], {}
    for r in d.get("risks", []):
        by.setdefault(r.get("idea"), []).append(r)
    for i in [i for i in d.get("ideas", []) if i.get("keep")]:
        rs = by.get(i["id"], [])
        if not rs:
            out.append(f"{i['id']} {i['name']}: which question could kill it? Answer that one before anything else")
        for r in rs:
            if r.get("result") not in ("holds", "fails"):
                out.append(f"{i['id']}: '{r.get('question', '')}' is open. The smallest try that answers it: {r.get('try') or 'name it'}")
            elif not re.search(r"\d", r.get("answer", "")):
                out.append(f"{i['id']}: '{r.get('question', '')}' has an answer without a number")
            elif r["result"] == "fails":
                out.append(f"{i['id']} {i['name']} failed at '{r['question']}'. Change the idea and try again, or keep: false and take the next one")
    return out


def use(d):
    """The chosen concept played through once. Turns the wrong way, a third hand and a forgotten step show up here and nowhere else."""
    out, steps, old = [], d.get("use", []), EXAMPLE["use"][0]
    if len(steps) < 3:
        out.append(f"use: {len(steps)} steps. Play one real use through, from taking it out to putting it away")
    for n, s in enumerate(steps, 1):
        out += [f"use, step {n}: {k} is missing" for k in ("step", "hands", "way") if blank(s.get(k), old[k])]
        if not isinstance(s.get("seconds"), (int, float)) or s["seconds"] <= 0:
            out.append(f"use, step {n}: seconds is missing. Do it with your hands in the air and count")
    return out


def better(d, t, stage):
    """Open points, and the table of the best product against the design."""
    out, rows = [], []
    lead = next((x for x in t["targets"] if x["id"] == t.get("lead")), None)
    if not lead:
        return ["targets.json: lead is missing. Which target matters most to the person?"], rows
    for x in t["targets"]:
        mine = x.get("values", {}).get(stage, {}).get("value")
        up = x.get("min") is not None                                # with a range more is not better, then only the target counts
        theirs = [(p["values"][x["id"]][0], p["name"]) for p in d.get("market", []) if p.get("values", {}).get(x["id"])]
        best = (max if up else min)(theirs, default=None)
        if mine is None:
            out.append(f"{x['id']} {x['what']}: no value for {stage}")
            continue
        if (x.get("min") is not None and mine < x["min"]) or (x.get("max") is not None and mine > x["max"]):
            out.append(f"{x['id']} {x['what']}: {mine:g} {x['unit']} misses the target. Change the design, not the target")
        rows.append((x, mine, best, None if not best or None not in (x.get("min"), x.get("max")) else mine > best[0] if up else mine < best[0]))
        if x is lead:
            if not best:
                out.append(f"{x['id']} {x['what']} matters most, and no product has a value for it. Estimate it for the best one with the same calculation")
            elif rows[-1][3] is False:
                out.append(f"{x['id']} {x['what']} matters most: {mine:g} against {best[0]:g} {x['unit']} of {best[1]}. Another round, or tell the person honestly to buy that one")
    return out, rows


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    c = a.add_subparsers(dest="do", required=True)
    for n in ("new", "wish", "market", "risk", "use"):
        c.add_parser(n)
    c.add_parser("ideas").add_argument("--least", type=int, default=8)
    c.add_parser("better").add_argument("--stage", default="concept")
    a = a.parse_args()
    if a.do == "new":
        if FILE.exists():
            sys.exit(f"{FILE} exists already")
        FILE.write_text(json.dumps(EXAMPLE, ensure_ascii=False, indent=1), "utf-8")
        print(f"{FILE} written. First the wish, then the market, then ideas")
        return
    if not FILE.exists():
        sys.exit("No idea.json here. Begin with: idea.py new")
    d, rows = json.loads(FILE.read_text("utf-8")), []
    if a.do == "better":
        if not TARGETS.exists():
            sys.exit("No targets.json here")
        bad, rows = better(d, json.loads(TARGETS.read_text("utf-8")), a.stage)
    else:
        bad = {"wish": wish, "market": market, "risk": risk, "use": use}[a.do](d) if a.do != "ideas" else ideas(d, a.least)
    for x, mine, best, won in rows:
        print(f"INFO  {x['id']} {x['what']}: {mine:g} {x['unit']}" + (f", best product {best[0]:g} ({best[1]})" if best else ", no product value") + {True: ", better", False: ", worse", None: ""}[won])
    for b in bad:
        print("OPEN  " + b)
    print(f"{len(bad)} open" if bad else {"wish": "Wish understood", "market": f"{len(d['market'])} products", "ideas": f"{len(d['ideas'])} ideas, kept: " + ", ".join(i["name"] for i in d["ideas"] if i.get("keep")),
                                          "risk": "No open question can kill a kept idea any more", "use": f"{len(d.get('use', []))} steps, {sum(s.get('seconds') or 0 for s in d.get('use', [])):g} s", "better": "Every target met, and better than the best product where it matters most"}[a.do])
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
