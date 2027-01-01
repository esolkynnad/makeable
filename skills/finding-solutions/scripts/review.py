# /// script
# requires-python = ">=3.10"
# ///
"""Three judges who did not design it: the user, the engineer, the product designer. They see the task and the pictures, never the reasons of the designer.

  uv run review.py brief --show concept.png proof.png [--stage concept|final]   writes review/brief.md: wish, targets, steps of use, best product, files. Then start the three judges on it
  uv run review.py give verdict.json                        a judge hands in its verdict (the judge runs this itself)
  uv run review.py check [--stage concept|final]            exit code 1 while a judge is missing, a severe finding is open, or a judge would not want it
  uv run review.py list                                     all findings of all rounds

A verdict: {"role": "user", "want": 7, "best": "what is really good", "findings": [{"weight": "stop", "what": "...", "why": "number or step of use", "try": "a way out"}]}
weight: stop = do not go on like this, should = better with it, nice. want = 0 to 10: would you take it instead of the best product one can buy? 7 is enough (house rule).
Changed something? New pictures, a new brief, and every judge who had a stop or less than 7 looks again. After three rounds the person hears what is still open."""
import argparse, hashlib, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import idea

ROLES, WEIGHTS, ENOUGH, ROUNDS = ("user", "engineer", "designer"), ("stop", "should", "nice"), 7, 3
DIR = pathlib.Path("review")
STATE = DIR / "review.json"
read = lambda n: json.loads(pathlib.Path(n).read_text("utf-8")) if pathlib.Path(n).exists() else {}
mark = lambda files: hashlib.sha256(b"".join(pathlib.Path(f).read_bytes() for f in files)).hexdigest()[:12]


def load():
    """Rounds with their verdicts. Each verdict is a file of its own, so judges who hand in at the same time do not overwrite each other."""
    rounds = read(STATE) or []
    for n, r in enumerate(rounds, 1):
        r["verdicts"] = {k: read(DIR / f"{n}-{k}.json") for k in ROLES if (DIR / f"{n}-{k}.json").exists()}
    return rounds


def save(rounds):
    STATE.write_text(json.dumps([{k: r[k] for k in ("stage", "files")} for r in rounds], ensure_ascii=False, indent=1), "utf-8")


def brief(stage, show, rounds):
    w, t, products = read("idea.json").get("wish", {}), read("targets.json"), read("idea.json").get("market", [])
    lead = t.get("lead")
    o = [f"# Brief for the judges, {stage}, round {len(rounds) + 1}", "", "Somebody else designed this. Judge only what you see and what it has to do.", "", "## The wish", ""]
    o += [f"- {k}: {w[k]}" for k in ("said", "situation", "want", "today") if w.get(k)]
    o += ["", "## Targets", "", "| | Target | Wanted | Reached |", "|---|---|---|---|"]
    for x in t.get("targets", []):
        v = x.get("values", {}).get(stage, {})
        want = " to ".join(f"{g:g}" for g in (x.get("min"), x.get("max")) if g is not None) if None not in (x.get("min"), x.get("max")) else f"at least {x['min']:g}" if x.get("min") is not None else f"at most {x['max']:g}"
        o.append(f"| {x['id']}{' (matters most)' if x['id'] == lead else ''} | {x['what']} | {want} {x['unit']} | {v.get('value', 'not worked out')} |")
    if t.get("unsure") and stage == "concept":
        o += ["", "Nobody has measured these, the reached values count their worse end: " + "; ".join(f"{n} {r[0]:g} to {r[1]:g} ({r[2]})" for n, r in t["unsure"].items())]
    steps = read("idea.json").get("use", [])
    o += ["", f"## How it is used, {sum(s['seconds'] for s in steps):g} s", ""] + [f"{n}. {s['step']}. Hands: {s['hands']}. Way: {s['way']}. {s['seconds']:g} s" for n, s in enumerate(steps, 1)]
    o += ["", "## What one can buy today", ""] + [f"- {p['name']}, {p.get('price', '')}: {p.get('principle', '')}. Good: {p.get('good', '')}. Bad: " + "; ".join(c["text"] for c in p.get("complaints", [])) + f" ({p.get('link', '')})" for p in products]
    o += ["", "## Look at these files", ""] + [f"- {pathlib.Path(f).resolve().as_posix()}" for f in show]
    o += ["", "## Hand in", "", f"`uv run \"{pathlib.Path(__file__).resolve().as_posix()}\" give FILE.json` in the folder `{pathlib.Path.cwd().as_posix()}`"]
    return "\n".join(o) + "\n"


def faults(v):
    out = []
    if v.get("role") not in ROLES:
        out.append(f"role is one of {', '.join(ROLES)}")
    if not isinstance(v.get("want"), (int, float)) or not 0 <= v["want"] <= 10:
        out.append("want is a number from 0 to 10")
    if not v.get("best"):
        out.append("best is missing: what must not get lost in the next round?")
    fs = v.get("findings", [])
    if len(fs) < 2:
        out.append("fewer than two findings. Nothing is that good. Look at the next step of use, the next joint, the next edge")
    for f in fs:
        if f.get("weight") not in WEIGHTS:
            out.append(f"weight is one of {', '.join(WEIGHTS)}: {f.get('what', '')}")
        out += [f"{k} is missing: {f.get('what', '')}" for k in ("what", "why") if not f.get(k)]
    if isinstance(v.get("want"), (int, float)) and v["want"] < ENOUGH and not any(f.get("weight") == "stop" for f in fs):
        out.append(f"want is below {ENOUGH}, so one finding is a stop: what keeps you from wanting it?")
    return out


def check(rounds, stage):
    """Open points. The last verdict of each judge counts."""
    mine = [r for r in rounds if r["stage"] == stage]
    if not mine:
        return [f"no brief for {stage}. review.py brief --show pictures"]
    out = []
    for role in ROLES:
        n, v = next(((i, r["verdicts"][role]) for i, r in reversed(list(enumerate(mine, 1))) if role in r["verdicts"]), (0, None))
        if not v:
            out.append(f"{role}: has not looked at it")
            continue
        out += [f"{role}, round {n}: {f['what'].rstrip('.')}. {f['why']}" + (f" Way out: {f['try']}" if f.get("try") else "") for f in v["findings"] if f["weight"] == "stop"]
    last = mine[-1]
    if not last["verdicts"]:
        out.append("nobody has looked at the newest pictures")
    if any(not pathlib.Path(f).exists() or mark([f]) != m for f, m in last["files"].items()):
        out.append("the pictures changed after the last brief. Write a new brief and let the judges look again")
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    c = a.add_subparsers(dest="do", required=True)
    p = c.add_parser("brief")
    p.add_argument("--show", nargs="+", required=True), p.add_argument("--stage", choices=("concept", "final"), default="concept")
    c.add_parser("give").add_argument("file", type=pathlib.Path)
    c.add_parser("check").add_argument("--stage", choices=("concept", "final"), default="concept")
    c.add_parser("list")
    a = a.parse_args()
    rounds = load()
    if a.do == "brief":
        gone = [f for f in a.show if not pathlib.Path(f).exists()]
        if gone:
            sys.exit(f"Not there: {', '.join(gone)}")
        bad = idea.use(read("idea.json"))
        if bad:
            sys.exit("Play the use through first:\n" + "\n".join("- " + b for b in bad))
        mine = [r for r in rounds if r["stage"] == a.stage]
        again = [r for r in ROLES if (v := next((x["verdicts"][r] for x in reversed(mine) if r in x["verdicts"]), None)) is None or any(f["weight"] == "stop" for f in v["findings"])]
        DIR.mkdir(exist_ok=True)
        (DIR / "brief.md").write_text(brief(a.stage, a.show, mine), "utf-8")
        if mine and not mine[-1]["verdicts"]:
            rounds.remove(mine.pop())
        rounds.append({"stage": a.stage, "files": {f: mark([f]) for f in a.show}, "verdicts": {}})
        save(rounds)
        print(f"{DIR / 'brief.md'} written, round {len(mine) + 1}. Start at the same time, one design-judge each: {', '.join(again or ROLES)}")
        return
    if a.do == "give":
        v = json.loads(a.file.read_text("utf-8"))
        bad = faults(v) if rounds else ["there is no brief yet"]
        if bad:
            sys.exit("Not taken:\n" + "\n".join("- " + b for b in bad))
        (DIR / f"{len(rounds)}-{v['role']}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), "utf-8")
        print(f"Taken: {v['role']}, want {v['want']:g}, {sum(f['weight'] == 'stop' for f in v['findings'])} stops")
        return
    if a.do == "list":
        for n, r in enumerate(rounds, 1):
            for role, v in r["verdicts"].items():
                print(f"Round {n}, {r['stage']}, {role}: want {v['want']:g}. Good: {v['best']}")
                for f in v["findings"]:
                    print(f"  {f['weight']:6} {f['what'].rstrip('.')}. {f['why']}")
        return
    bad = check(rounds, a.stage)
    for b in bad:
        print("OPEN  " + b)
    n = sum(r["stage"] == a.stage for r in rounds)
    if bad and n >= ROUNDS:
        print(f"{n} rounds are enough. Show the person what is open and let them decide")
    print(f"{len(bad)} open" if bad else f"All three judges want it, after {n} rounds. Findings marked should: review.py list")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
