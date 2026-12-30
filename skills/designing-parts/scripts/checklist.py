# /// script
# requires-python = ">=3.10"
# ///
"""The checklist of one part or assembly. It says what is open, and opens a check again when the model has changed since.

  uv run checklist.py start --process fdm --visible [--parts 3] [--direct] [--model part.step]
  uv run checklist.py status [--report]                    exit code 1 while something is open. --report prints a table for the person
  uv run checklist.py note ID "what was found, with numbers" [--file picture.png]
  uv run checklist.py run ID [--accept "reason"] -- command ...     runs a check and keeps its result. --accept names why its open lines may stay
  uv run checklist.py skip ID "why it does not apply"
  uv run checklist.py add ID "text" [--model-bound]        a point of your own

Processes: fdm, sheet, mill, mould, cast, metal, other. The state is in checklist.json in the current folder.
Points marked * belong to the model: they open again when the STEP or STL file gets another content."""
import argparse, hashlib, json, pathlib, re, subprocess, sys, time

STATE = pathlib.Path("checklist.json")
# id, text, bound to the model, needs: "" text, "run" a command, "file" a picture or document. Condition: function of the options
CONCEPT, BUILD, REFINE, FINISH = "Concept", "Build", "Refine", "Finish"
POINTS = [
    (CONCEPT, "use", "Steps of use written down, with what can fall, tip or jam", 0, "", None),
    (CONCEPT, "requirements", "Mating sizes, loads with worst case, temperature, surroundings, quantity. Assumptions with number", 0, "", None),
    (CONCEPT, "flows", "Force, motion and hand drawn before any shape", 0, "", None),
    (CONCEPT, "options", "Two or three really different principles compared", 0, "", lambda o: not o["direct"]),
    (CONCEPT, "process", "Process chosen with reason, its file read, its rules named that shape this part", 0, "", None),
    (CONCEPT, "material", "Material with condition and value used, neighbours checked", 0, "", None),
    (CONCEPT, "attack", "Own design attacked with all questions of principles.md, what changed", 0, "", None),
    (CONCEPT, "calculation", "Load, deflection, tipping calculated on the concept", 0, "", None),
    (CONCEPT, "order", "Rough assembly order, joints and tool access", 0, "", lambda o: o["parts"] > 1),
    (CONCEPT, "yes", "The person said yes to the concept, in which words. Or: not approved, because nobody could answer", 0, "", lambda o: not o["direct"]),
    (BUILD, "plans", "Plans for walls, edges, grip, fits and making at the top of the file", 0, "", None),
    (BUILD, "clean-build", "Built from nothing, not on the bodies of the concept", 0, "", lambda o: not o["direct"]),
    (REFINE, "freeze", "What refining must not change: interfaces, load path, making, results, in numbers", 0, "", None),
    (REFINE, "ends", "Close-ups of every end, transition and corner looked at, faults fixed at their cause", 1, "file", None),
    (REFINE, "one-idea", "Outline from side, front and below. What was left out", 1, "", lambda o: o["visible"]),
    (REFINE, "making-again", "Process check after the last change is no worse than before", 1, "run", None),
    (FINISH, "mesh-edges", "accept.py or check_edges.py: mesh, walls, kinks, slivers, radii", 1, "run", None),
    (FINISH, "strength", "Stress, deflection and safety on the finished model, notch and sustained load included", 1, "", None),
    (FINISH, "fits", "Each fit with its gap, worst case, stop in every direction", 1, "", None),
    (FINISH, "assembly", "assembly_check.py on all parts", 1, "run", lambda o: o["parts"] > 1),
    (FINISH, "hand", "Fingers, screwdriver and the thing itself reach their place, tried with bodies", 1, "", None),
    (FINISH, "picture", "Picture with several views, one in use, looked at", 1, "file", None),
    (FINISH, "delivery", "Everything the maker needs, as listed in the process file", 1, "", None),
    (FINISH, "decisions", "DECISIONS.md: decisions with reason, way to the shape, improvements, not checked", 0, "file", None),
]
PROCESS = {
    "fdm": [("orientation", "Print orientation, visible side, load along the layers"), ("supports", "No supports, or where and why they come off"), ("holes", "Holes, screws and first layer: bridges, drop shape, elephant foot")],
    "sheet": [("flat", "Flat pattern does not overlap, area and length agree with the part"), ("bends", "Bend order, each bend clears punch, die and ram, shortest flange"),
              ("near-bends", "Holes far enough from bends, relief cuts where a bend ends in an edge"), ("sharp", "Sharp edges at hand and contents made safe")],
    "mill": [("blank", "Stock size named, share that is removed"), ("setups", "Each setup: clamping faces, datum, direction, cutters with reach"), ("corners", "Inner corners fit the cutter, outer edges as chamfer or with reason")],
    "mould": [("parting", "Pull direction and parting line, no slides or why"), ("gate", "Gate, weld lines away from load, ejectors on the hidden side"), ("thick", "Ribs at 50 to 60 % of the wall, no thick places"), ("creep", "Sustained load with the long-term modulus")],
    "cast": [("parting", "Pull direction, parting line, cores"), ("solidify", "Largest circle in each junction, from thin to thick towards the feeder"), ("allowance", "Blank model, machined faces with allowance"),
             ("locating", "Rough locating points 3-2-1, setups, order")],
    "metal": [("orientation", "Orientation, supports and how they come off"), ("powder", "Powder gets out, channels round or drop-shaped"), ("allowance", "Machined faces with allowance and clamping"), ("why-printed", "What only this process can do here")],
    "other": [("nine", "The nine questions of designing-for-process answered with sources"), ("limits", "Table of limits for this process, each one checked on the model")],
}


def fingerprint(files):
    """Content of the models. STEP files carry the time in their header, so only the data part counts."""
    h = hashlib.sha256()
    for f in files:
        p = pathlib.Path(f)
        data = p.read_bytes() if p.exists() else b""
        if p.suffix.lower() in (".step", ".stp"):
            data = data[max(data.find(b"DATA;"), 0):]
        h.update(p.name.encode() + b"\0" + data)
    return h.hexdigest()[:16]


def load():
    if not STATE.exists():
        sys.exit("No checklist.json here. Begin with: checklist.py start --process fdm")
    return json.loads(STATE.read_text("utf-8"))


def save(s):
    STATE.write_text(json.dumps(s, indent=1, ensure_ascii=False), "utf-8")


def state_of(s, i, now):
    d = s["done"].get(i["id"])
    if not d:
        return "OPEN", ""
    if d["how"] == "skip":
        return "SKIP", d["text"]
    if i["model"] and d["model"] != now:
        return "AGAIN", "the model has changed since: " + d["text"]
    if d["how"] == "run" and d["code"] and not d.get("accept"):
        return "OPEN", d["text"]
    if d.get("file") and not pathlib.Path(d["file"]).exists():
        return "OPEN", f"{d['file']} is missing"
    return "OK", d["text"] + (f" (accepted: {d['accept']})" if d.get("accept") else "")


def status(s, report):
    now = fingerprint(s["models"])
    missing = [m for m in s["models"] if not pathlib.Path(m).exists()]
    rows = [(i, *state_of(s, i, now)) for i in s["items"]]
    if report:
        print("| | Point | Result |\n|---|---|---|")
    stage = None
    for i, st, text in rows:
        if report:
            print(f"| {st} | {i['text']} | {text.replace('|', '/')} |")
            continue
        if i["stage"] != stage:
            stage = i["stage"]
            print(stage)
        print(f"  {st:5} {i['id']}{'*' if i['model'] else ''}: {i['text']}" + (f"\n          {text[:200]}" if text else ""))
    left = [i["id"] for i, st, _ in rows if st in ("OPEN", "AGAIN")]
    skipped = [i["id"] for i, st, _ in rows if st == "SKIP"]
    if missing:
        print(f"Model not there yet: {', '.join(missing)}")
    print(f"\n{len(rows) - len(left)} of {len(rows)} done. " + (f"Open: {', '.join(left)}" if left else "Nothing open.") + (f" Skipped, tell the person: {', '.join(skipped)}" if skipped else ""))
    return bool(left or missing)


def item(s, name):
    for i in s["items"]:
        if i["id"] == name:
            return i
    sys.exit(f"No point {name}. There are: {', '.join(i['id'] for i in s['items'])}")


def words(text, least=3):
    if len(re.findall(r"\w+", text)) < least:
        sys.exit("Say what was found or why, in at least three words. 'done' is not a result.")
    return text


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    c = a.add_subparsers(dest="do", required=True)
    p = c.add_parser("start")
    p.add_argument("--process", choices=PROCESS, required=True)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--visible", action="store_true")
    p.add_argument("--direct", action="store_true")
    p.add_argument("--model", nargs="+", default=["part.step"])
    p.add_argument("--force", action="store_true", help="throw an existing list away")
    p = c.add_parser("status")
    p.add_argument("--report", action="store_true")
    p = c.add_parser("note")
    p.add_argument("id"), p.add_argument("text"), p.add_argument("--file")
    p = c.add_parser("skip")
    p.add_argument("id"), p.add_argument("text")
    p = c.add_parser("add")
    p.add_argument("id"), p.add_argument("text"), p.add_argument("--model-bound", action="store_true")
    p = c.add_parser("run")
    p.add_argument("id"), p.add_argument("--accept", default="")
    argv, command = sys.argv[1:], []
    if argv[:1] == ["run"] and "--" in argv:
        argv, command = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    a = a.parse_args(argv)

    if a.do == "start":
        if STATE.exists() and not a.force:
            sys.exit("checklist.json exists already. Go on with it, or --force to throw it away.")
        o = vars(a)
        own = [(CONCEPT if n in ("why-printed", "nine") else BUILD, n, t, n not in ("why-printed", "nine"), "", None) for n, t in PROCESS[a.process]]
        points = [q for q in POINTS if q[5] is None or q[5](o)]
        points = [q for q in points if q[0] == CONCEPT] + [q for q in own if q[0] == CONCEPT] + [q for q in points if q[0] == BUILD] + [q for q in own if q[0] == BUILD] + [q for q in points if q[0] in (REFINE, FINISH)]
        s = {"process": a.process, "models": a.model, "done": {}, "items": [dict(stage=g, id=n, text=t, model=bool(m), needs=k) for g, n, t, m, k, _ in points]}
        save(s)
        status(s, False)
        return
    s = load()
    if a.do == "status":
        sys.exit(status(s, a.report))
    if a.do == "add":
        if any(i["id"] == a.id for i in s["items"]):
            sys.exit(f"{a.id} exists already")
        s["items"].append(dict(stage=FINISH, id=a.id, text=a.text, model=a.model_bound, needs=""))
        save(s)
        return
    i, now = item(s, a.id), fingerprint(s["models"])
    if a.do != "skip" and i["model"] and any(not pathlib.Path(m).exists() for m in s["models"]):
        sys.exit(f"{a.id} belongs to the model, and {', '.join(s['models'])} is not complete yet")
    entry = {"how": a.do, "model": now, "when": time.strftime("%Y-%m-%d %H:%M")}
    if a.do == "skip":
        entry["text"] = words(a.text)
    elif a.do == "note":
        if i["needs"] == "run":
            sys.exit(f"{a.id} needs a measurement: checklist.py run {a.id} -- command")
        entry["text"] = words(a.text)
        if i["needs"] == "file" and not a.file:
            sys.exit(f"{a.id} needs --file with the picture or document you looked at")
        if a.file:
            f = pathlib.Path(a.file)
            if not f.exists():
                sys.exit(f"{a.file} does not exist")
            newest = max((pathlib.Path(m).stat().st_mtime for m in s["models"] if pathlib.Path(m).exists()), default=0)
            if i["model"] and f.stat().st_mtime < newest:
                sys.exit(f"{a.file} is older than the model. Make it again and look at it")
            entry["file"] = a.file
    else:
        if not command:
            sys.exit("What shall run? checklist.py run ID -- command ...")
        r = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = (r.stdout + r.stderr).strip()
        print(out)
        lines = out.splitlines()
        bad = [x.strip() for x in lines if re.match(r"\s*(OPEN|FAIL|ERROR)", x)]
        entry |= {"code": r.returncode, "text": "; ".join(bad) if r.returncode and bad else (lines[-1].strip() if lines else "no output"), "command": " ".join(command)}
        if r.returncode and a.accept:
            entry["accept"] = words(a.accept)
        entry["model"] = fingerprint(s["models"])
    s["done"][a.id] = entry
    save(s)
    print(f"{state_of(s, i, entry['model'])[0]} {a.id}")


if __name__ == "__main__":
    main()
