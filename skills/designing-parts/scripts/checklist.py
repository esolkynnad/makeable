# /// script
# requires-python = ">=3.10"
# ///
"""The checklist of one part or assembly. As long as the job is, no longer: a quick test has 3 points, something for yourself 21 to 43, a product 42 and more.

  uv run checklist.py start --process fdm --rate function=1 new=1 use=2 fit=1 looks=1 [--parts 3] [--goal improve|study] [--trial] [--pieces 20] [--for others] [--danger] [--tools] [--level product] [--model part.step | folder with all parts]
  uv run checklist.py next                                 the current stage only: what is open now, and whether the person has to be asked
  uv run checklist.py status [--report]                    everything, exit code 1 while something is open. --report prints a table for the person
  uv run checklist.py note ID "what was found, with numbers" [--file picture.png]
  uv run checklist.py run ID [--accept "reason"] -- command ...     runs a check and keeps its result. --accept names why its open lines may stay
  uv run checklist.py skip ID "why it does not apply"
  uv run checklist.py add ID "text" [--model-bound]        a point of your own
  uv run checklist.py process wood,sheet                   the process is decided now: adds its points
  uv run checklist.py parts 2                              it became an assembly: adds order and assembly check
  uv run checklist.py model parts                          where the finished model is: STEP or STL files, or a folder of them
  uv run checklist.py wait "what the person has to answer" stop here and ask. Without it the session is sent back to the open points (gate.py)
  uv run checklist.py restore                              brings back a list of this session that was removed
  uv run checklist.py level product                        the project has grown up: adds what is missing, keeps what is done
  uv run checklist.py rate function=2 new=1 use=2 fit=2 looks=2     it is harder or easier than it looked
  uv run checklist.py goal new                             the study said yes: go on with the real design

Levels: try (does it work at all?), own (one for me), product (for others, or a small batch), series (tools are bought, many pieces). start finds the level from the facts, by a fixed rule. --level only if the person named one.
Goals: new (design it), improve (an existing part gets better in one number), study (can it work, and which way? Ends with a recommendation, builds nothing).
Two questions, two answers. Who gets it, how many, can it injure? That is the level: requirements, cost, guide. How hard is it? Five ratings (--rate), 0 to 3 simple, 4 to 6 medium, 7 to 10 hard: comparison, overview, product pictures.
--parts = different parts you design, bought ones do not count. More than one adds the assembly check, nothing else. --trial = only to try something, or a small adapter to given sizes. --danger = a failure could injure someone. --tools = moulds or dies are bought.
Processes: fdm, sheet, wood, mill, mould, cast, metal have points of their own. Any other name works too (sewing, concrete, laminate, welding): it gets the nine questions every process has to answer. Several with commas: wood,sheet,fdm. open as long as it is not decided. --visible = people see the part. The state is in checklist.json in the current folder.
The stages are done in order: a point of a later stage is refused while an earlier stage was never finished.
Points marked (--file) want a picture or document: note ID "..." --file x.png. Points marked * belong to the model: they open again when the STEP or STL file gets another content."""
import argparse, hashlib, json, os, pathlib, re, subprocess, sys, time

STATE = pathlib.Path("checklist.json")
LEVELS = ["try", "own", "product", "series"]
NEED, CONCEPT, DESIGN, BUILD, REFINE, MAKE, FINISH, AFTER = STAGES = ["Need", "Concept", "Design", "Build", "Refine", "Make", "Finish", "After making"]
many, seen = lambda o: o["parts"] > 1, lambda o: o["visible"]
many_seen = lambda o: many(o) and seen(o)
goal = lambda o: o.get("goal", "new")
better = lambda o: goal(o) == "improve"
RATE = {"function": ("holds or covers", "one thing moves, seals, locks or snaps", "several effects work together: gears and air, spring and latch, heat and flow"),
        "new": ("known solution, sizes given", "known solution, adapted", "nobody involved knows yet whether it works"),
        "use": ("nobody touches it in use", "touched or moved for a moment", "held, worn or worked by hand for longer"),
        "fit": ("nothing has to fit closely", "one fit", "running parts or a chain of fits"),
        "looks": ("hidden", "people see it", "has to look like something you buy")}
DIFFICULTY = ((7, "hard"), (4, "medium"), (0, "simple"))         # house rule: sum of the five ratings


def difficulty(o):
    """simple, medium or hard, from the five ratings. The number of parts says nothing: a gear pair with two parts is harder than a shelf with twelve."""
    r = o.get("rate")
    if not r:
        return "medium" if LEVELS.index(o["level"]) >= LEVELS.index("product") else "simple"
    word = next(w for least, w in DIFFICULTY if sum(r.values()) >= least)
    return "medium" if word == "simple" and r["new"] == 2 else word


wide = lambda o: goal(o) != "new" or difficulty(o) != "simple"
hard_seen = lambda o: goal(o) != "study" and difficulty(o) == "hard" and seen(o)
fresh = lambda o: goal(o) == "study" or goal(o) == "new" and wide(o)      # the solution itself is looked for: wish, market, many ideas, best sizes, judges
hard_new = lambda o: goal(o) == "new" and difficulty(o) == "hard"
paged = lambda o: wide(o) and seen(o) and goal(o) == "new"      # somebody will look at it: it gets a product page, everything else the plain overview
by_hand = lambda o: (o.get("rate") or {}).get("use") == 2
wide_many = lambda o: wide(o) and many(o)
IN_IDEA = {"aim", "flows", "options", "feasible", "targets-concept"}       # the idea phase answers these with more evidence
NOT_BETTER = {"form-idea", "order", "directions", "every-part", "design-makeable", "design-yes", "clean-build", "as-designed"}       # an existing part keeps its idea and its look
ways = lambda o: o["process"].split(",")                         # a job may mix processes: wood,sheet,fdm. Any name is allowed
self_made, shop = lambda o: bool({"fdm", "wood", "open"} & {*ways(o)}), lambda o: bool({*ways(o)} - {"fdm", "open"})
measured = lambda o: bool({*ways(o)} & {*PROCESS} - {"other", "open"})
# stage, from which level, id, text, bound to the model, proof ("" words, "run" a command, "file" a picture or document), condition. Of two points with one id the first that fits counts
POINTS = [
    (NEED, "try", "aim", "What it shall do or show, and how we see that it works", 0, "", None),
    (NEED, "own", "wish", "idea.py wish of finding-solutions: the moment, what shall happen, what it is good for, without a solution in it. Does the named solution work against the wish? Then said once, with a number", 0, "run", fresh),
    (NEED, "own", "market", "idea.py market of finding-solutions: the best products with links, one that works another way, and what buyers complain about. Searched, not remembered. Their numbers are the source of the targets", 0, "run", fresh),
    (NEED, "own", "baseline", "The part as it is, measured with the same tools as later: the number that shall get better, mass, stress, stiffness, time, cost. Target, when to stop, and what must not change. What limits it today?", 0, "file", better),
    (NEED, "own", "targets", "Targets first, like a test before the code: targets.py check. What it is made for in numbers at the place where it counts, how it is held and used (ergonomics.md), what it may weigh or cost. Each with min or max and a source, an existing product for instance", 0, "run", None),
    (NEED, "own", "requirements", "Mating sizes measured, not guessed (measuring.md), loads with worst case, temperature, surroundings, quantity, machine and material at hand (workshop.py). Assumptions with number", 0, "", None),
    (NEED, "product", "spec", "Numbered requirements in dossier.json, each with value, priority and way of proof. ASK: the person agrees", 0, "", None),
    (NEED, "own", "targets-yes", "ASK: the targets in plain words, which ones are only assumed, and which one matters most to the person. That one leads the choice of the concept", 0, "", wide),
    (CONCEPT, "product", "use", "Steps of use written down, with what can fall, tip or jam", 0, "", None),
    (CONCEPT, "own", "ideas", "idea.py ideas of finding-solutions: three to five idea-scout agents, one of them `never done`, started together, none sees the ideas of the others. Joined, crossed, three to five different principles kept", 0, "run", fresh),
    (CONCEPT, "own", "risk", "idea.py risk of finding-solutions: the one fact that could kill each kept idea, answered by the smallest try, before anything gets a nice shape", 0, "run", fresh),
    (CONCEPT, "own", "optimum", "sweep.py of finding-solutions: the best sizes of every kept concept with the same formulas, checked once against a real product. What holds each one back? sweep.png looked at", 0, "run", fresh),
    (CONCEPT, "own", "flows", "Force, motion and hand drawn before any shape, principles.md applied", 0, "", None),
    (CONCEPT, "own", "weak-place", "BEFORE the first model of the favourite: force, motion and hand drawn, principles.md applied, moment at every corner and end, the place that gives way first with its share of the give (calc.py path, closed loops with a quick proof.py), and how the shape stiffens this place from the start. Skip only if nothing carries", 0, "", None),
    (CONCEPT, "own", "options", "Two or three different ways to get the number better (path of the force, section, material, making), each alone on the same calculation, in one table with what it costs elsewhere", 0, "file", better),
    (CONCEPT, "own", "options", "Two or three really different principles, all in the given process if there is one, each feasible or out with a number, weighed by four or more criteria from function, handling, making and risk. The numbers are calculated for EACH of them with the same method and input, in one table, and each gets the same chance to be refined: its potential counts, not its first draft. One weaker number never throws a concept out, only a failed must. See choosing-concepts", 0, "file", None),
    (CONCEPT, "own", "form-idea", "Form idea of each concept in one sentence, one of them not the shape everybody builds. All in one picture at the same scale (pictures.py), looked at", 0, "file", seen),
    (CONCEPT, "own", "feasible", "Every must of every concept answered yes, no or unknown. Unknown points the choice depends on are tried out", 0, "", wide),
    (CONCEPT, "product", "weights", "ASK: criteria and weights agreed before the scores", 0, "", None),
    (CONCEPT, "own", "hands-on", "ASK: how it is held and moved, tried by the person for a minute in the air or on a dummy from cardboard in real size, for each way that is still open. Until then a rating of handling is an opinion and is called one", 0, "", by_hand),
    (CONCEPT, "own", "evaluation", "concepts.py write without open lines, every must answered with a number, every concept at its best sizes, CONCEPTS.md shown, tipping points looked at, strengths of the others taken over where it goes", 0, "file", wide),
    (CONCEPT, "try", "process", "Process given by the person, or chosen with reason because it was open. Its limits looked up, its rules named that shape this part", 0, "", None),
    (CONCEPT, "product", "material", "Material with condition and value used, neighbours checked", 0, "", None),
    (CONCEPT, "product", "attack", "Own design attacked with all questions of principles.md, what changed", 0, "", None),
    (CONCEPT, "product", "calculation", "Load, deflection, tipping calculated on the concept", 0, "", None),
    (CONCEPT, "own", "proof", "Bending and tipping as a picture (proof.py of calculating-parts), improved in one or two rounds inside the chosen process, one change per round, all side by side. Other materials only as a marked comparison. Skip only if nothing carries and nothing stands loose", 0, "file", None),
    (CONCEPT, "own", "targets-concept", "targets.py check --stage concept: the chosen concept meets every target on paper. Missed? Change the concept, not the target", 0, "run", None),
    (CONCEPT, "own", "review", "review.py check of finding-solutions: three design-judge agents as user, engineer and product designer saw only brief and pictures. Every stop solved by changing the design, and they looked again", 0, "run", fresh),
    (CONCEPT, "own", "better", "idea.py better of finding-solutions: every target met, and better than the best product on the one that matters most. Not better? Another round, or say honestly: buy that one", 0, "run", fresh),
    (CONCEPT, "own", "order", "Rough assembly order, joints and tool access", 0, "", many),
    (CONCEPT, "own", "yes", "ASK: the person said yes to the concept, in which words. Or: not approved, because nobody could answer", 0, "", None),
    (DESIGN, "own", "directions", "Two or three design directions on the approved concept, different in character (the four of appearance.md), in one photo-like picture with the thing in use, seen from the front, back and side (studio.py), judged with the seven questions of appearance.md and with its signs of age: which year does it look like, successor or grandfather of what is sold today? Weakest view named, and what was changed there", 0, "file", seen),
    (DESIGN, "own", "every-part", "Every visible part of the assembly by name, each with its own form idea: hopper, insert, lid and holder too, none left as the function gave it", 0, "", many_seen),
    (DESIGN, "product", "design-makeable", "Each direction shown can be made without marks on the visible side and still holds, with numbers", 0, "", seen),
    (DESIGN, "own", "design-yes", "ASK: the person chose a design, in which words. Or: not approved, because nobody could answer", 0, "", seen),
    (BUILD, "product", "plans", "Plans for walls, edges, grip, fits and making at the top of the file", 0, "", None),
    (BUILD, "product", "clean-build", "Built from nothing, not on the bodies of the concept", 0, "", None),
    (REFINE, "own", "targets-met", "targets.py check --stage final: every target worked out again on the finished model. Missed? One more round now, before making", 1, "run", None),
    (REFINE, "product", "freeze", "What refining must not change: interfaces, load path, making, results, in numbers", 0, "", None),
    (REFINE, "own", "ends", "Each visible part alone and each joint open and closed as a close-up, all listed by name: the picture of the whole hides the one bad part. Faults fixed at their cause", 1, "file", many),
    (REFINE, "own", "ends", "Close-ups of every end, transition and corner looked at, faults fixed at their cause", 1, "file", None),
    (REFINE, "product", "one-idea", "Outline from side, front and below. What was left out", 1, "", seen),
    (MAKE, "own", "process-check", "Process check after the last change is no worse than before refining, for each process that has one", 1, "run", measured),
    (MAKE, "own", "process-check", "No script measures this process: every limit of the table checked on the model, and the hardest step tried on a test piece or gone through by hand, with its result", 1, "", None),
    (MAKE, "product", "simulated", "Making gone through step by step: bend sequence, tool paths, demoulding, or the real slicer", 1, "run", None),
    (MAKE, "product", "aids", "Templates, stops, clamps, glue and assembly jigs: which ones pay, designed or not needed because", 0, "", None),
    (MAKE, "series", "stack-up", "Tolerance chains of all functions, worst case and statistical", 1, "", None),
    (MAKE, "series", "inspection", "What is measured on which piece, with which gauge", 1, "", None),
    (FINISH, "try", "mesh-edges", "accept.py or check_edges.py: mesh, walls, kinks, slivers, radii", 1, "run", None),
    (FINISH, "own", "strength", "Stress, deflection, safety and tipping on the finished model, notch and sustained load included. proof.py again, the picture goes to the person", 1, "file", None),
    (FINISH, "own", "fits", "Each joint by name: gap, worst case, what stops it in all six directions and against turning, how many mm deep, and how far it moves until then. Measured with held_by and rotors of assembly_check.py, not claimed", 1, "", many),
    (FINISH, "own", "fits", "Each fit with its gap, worst case, stop in every direction", 1, "", None),
    (FINISH, "own", "assembly", "assembly_check.py on all parts", 1, "run", many),
    (FINISH, "product", "hand", "Fingers, screwdriver and the thing itself reach their place, tried with bodies", 1, "", None),
    (FINISH, "own", "picture", "Picture with several views, one in use, close-ups of the ends and corners (studio.py --quick), looked at", 1, "file", lambda o: not seen(o) or better(o)),
    (FINISH, "own", "as-designed", "Finished model in the same views as the chosen design, the weakest one, the back and one in use included (studio.py), differences named", 1, "file", seen),
    (FINISH, "own", "review-final", "review.py check --stage final of finding-solutions: the same three judges on pictures of the finished model", 1, "run", hard_new),
    (FINISH, "own", "size-picture", "How big is it: width, depth, height beside something known (size_card.py of documenting-designs), shown with the concept and at the end", 1, "file", self_made),
    (FINISH, "own", "drawing", "Workshop drawing (drawing.py of documenting-designs): material, tolerances with a reason, cuts, flat pattern. Every page read as a stranger. DRAFT until a person has read it", 1, "file", shop),
    (FINISH, "product", "guide", "Assembly and mounting guide in pictures, one step per picture", 1, "file", None),
    (FINISH, "own", "guide", "Order of assembly or mounting in short sentences", 1, "", many),
    (FINISH, "own", "gain", "Before and after in one table: the number that should get better, and every other number of the baseline. What got worse?", 1, "file", better),
    (FINISH, "own", "exploded", "Exploded view with numbers and parts list (explode.py of documenting-designs), looked at: every part visible, numbers readable, nothing hangs in front of a cover that is still closed. Every piece the guide or the parts list names is in it, also bought and soft ones: strap, cord, belt, cable, seal", 1, "file", wide_many),
    (FINISH, "own", "product-pictures", "Product pictures in photo quality (studio.py without --quick): the whole thing large, in use beside a hand or something known, one detail worth showing. Looked at like a buyer", 1, "file", hard_seen),
    (FINISH, "product", "delivery", "Everything the maker needs, as listed in the process file", 1, "", None),
    (FINISH, "product", "decisions", "DECISIONS.md: decisions with reason, way to the shape, improvements, not checked", 0, "file", None),
    (FINISH, "product", "dossier", "dossier.py: requirements proven, part sheets, cost, assembly time", 1, "run", None),
    (FINISH, "try", "overview", "overview.py of documenting-designs: verdict, comparison, what is unknown, next step, on two or three pages. Opened and looked at", 0, "run", lambda o: goal(o) == "study"),
    (FINISH, "own", "overview", "overview.py of documenting-designs: result, comparison, exploded view, what is open, as pages of their own. It is a file beside the answer, so a limit on the answer does not remove it. Opened and looked at", 1, "run", lambda o: wide(o) and not paged(o)),
    (FINISH, "own", "page", "Product page (page.py of documenting-designs): the real model in 3D that turns and comes apart, how it is used, one detail, the numbers, why this way and not another, what is open. A file beside the answer, a limit on the answer does not remove it. Scrolled through on a wide screen and on a phone", 1, "run", paged),
    (AFTER, "series", "pilot", "First pieces measured and used, changes before the series", 0, "", None),
    (AFTER, "try", "result", "ASK: does it do what it should, what fits, jams or feels wrong? Measured values kept", 0, "", None),
]
PROCESS = {
    "open": [],                                                 # not decided yet: the stages until then are the same
    "fdm": [("orientation", "Print orientation, visible side, load along the layers"), ("supports", "Variant without supports thought through. Chosen: none, or supports on purpose with reason, faces, removal, extra time and mass"), ("holes", "Holes, screws and first layer: bridges, drop shape, elephant foot")],
    "sheet": [("flat", "Flat pattern does not overlap, area and length agree with the part"), ("bends", "simulate_bending.py: order, each bend clears punch, die and ram, shortest flange"),
              ("near-bends", "Holes far enough from bends, relief cuts where a bend ends in an edge"), ("sharp", "Sharp edges at hand and contents made safe")],
    "wood": [("stock", "Real boards and sheets: thickness measured, grain marked, cut_list.py of designing-for-process without open lines"), ("moves", "Solid wood can swell across the grain, no load on narrow cross grain"),
             ("joints", "Each joint: what locates, what carries, what pulls it together. Hardest one tried in scrap of the same stock"), ("cuts", "Each cut and hole with the tool at hand: guide or fence, visible side without tear-out, order, how it is held"),
             ("stands", "Stays square, long-term sag of the longest shelf, does not tip with everything open and somebody pulling. Fixed to the wall if it could")],
    "mill": [("blank", "Stock size named, share that is removed"), ("setups", "Each setup: clamping faces, datum, direction, cutters with reach"), ("corners", "Inner corners fit the cutter, outer edges as chamfer or with reason")],
    "mould": [("parting", "Pull direction and parting line, no slides or why"), ("gate", "Gate, weld lines away from load, ejectors on the hidden side"), ("thick", "Ribs at 50 to 60 % of the wall, no thick places"), ("creep", "Sustained load with the long-term modulus")],
    "cast": [("parting", "Pull direction, parting line, cores"), ("solidify", "Largest circle in each junction, from thin to thick towards the feeder"), ("allowance", "Blank model, machined faces with allowance"),
             ("locating", "Rough locating points 3-2-1, setups, order")],
    "metal": [("orientation", "Orientation, supports and how they come off"), ("powder", "Powder gets out, channels round or drop-shaped"), ("allowance", "Machined faces with allowance and clamping"), ("why-printed", "What only this process can do here")],
    "other": [("nine", "The nine questions of designing-for-process answered with sources"), ("limits", "Table of limits for this process, each one checked on the model")],
}


def model_files(names):
    """The files behind the names. A folder stands for all STEP and STL files in it."""
    out = []
    for p in map(pathlib.Path, names):
        out += sorted(f for f in p.iterdir() if f.suffix.lower() in (".step", ".stp", ".stl")) if p.is_dir() else [p]
    return out


def absent(names):
    return [n for n in names if not (files := model_files([n])) or not all(f.exists() for f in files)]


def fingerprint(names):
    """Content of the models. STEP files carry the time in their header, so only the data part counts."""
    h = hashlib.sha256()
    for p in model_files(names):
        data = p.read_bytes() if p.exists() else b""
        if p.suffix.lower() in (".step", ".stp"):
            data = data[max(data.find(b"DATA;"), 0):]
        h.update(p.name.encode() + b"\0" + data)
    return h.hexdigest()[:16]


def load():
    if not STATE.exists():
        sys.exit("No checklist.json here. Begin with: checklist.py start --process wood (or fdm, sheet, several with commas, open)")
    return json.loads(STATE.read_text("utf-8"))


def save(s):
    STATE.write_text(json.dumps(s, indent=1, ensure_ascii=False), "utf-8")
    remember(s)


def open_lists():
    """Folder with one note per list and session. gate.py reads it, so that nobody forgets a list, also when a finished model changes again."""
    return pathlib.Path(os.environ.get("MAKEABLE_HOME") or pathlib.Path.home() / ".makeable") / "open"


def remember(s):
    session = re.sub(r"[^\w-]", "", os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    if not session:
        return
    here = STATE.resolve()
    f = open_lists() / f"{session}-{hashlib.sha256(str(here).encode()).hexdigest()[:8]}"
    left = still_open(s)
    f.parent.mkdir(parents=True, exist_ok=True)
    for old in f.parent.glob("*-*"):
        if old.stat().st_mtime < time.time() - 30 * 86400:
            old.unlink(missing_ok=True)
    early = left and STAGES.index(left[0]["stage"]) < STAGES.index(BUILD)
    f.write_text(("early" if early else "late") + "\n" + json.dumps({"list": str(here), "state": s}, ensure_ascii=False), "utf-8")


def still_open(s):
    now = fingerprint(s["models"])
    return [i for i in s["items"] if state_of(s, i, now)[0] in ("OPEN", "AGAIN")]


def rating(words):
    """function=2 new=1 use=2 fit=2 looks=1"""
    r = dict(w.split("=", 1) for w in words if "=" in w)
    if set(r) != set(RATE) or any(v not in ("0", "1", "2") for v in r.values()):
        sys.exit("How hard is the job? Rate all five, for example --rate function=1 new=0 use=2 fit=1 looks=1\n" + "\n".join(f"  {k:9}" + "   ".join(f"{i} = {t}" for i, t in enumerate(ts)) for k, ts in RATE.items()))
    return {k: int(r[k]) for k in RATE}


def scope(o):
    """The level from the facts, and the fact that decided it. The first line that fits counts."""
    others = o["who"] == "others"
    for level, fits, why in (("series", o["tools"], "tools are bought"), ("series", o["pieces"] >= 100, f"{o['pieces']} pieces"), ("product", o["danger"], "a failure could injure someone"),
                             ("product", others, "other people use it"), ("product", o["pieces"] > 5, f"{o['pieces']} pieces"),
                             ("try", o["trial"] and not (o.get("rate") and difficulty({**o, "level": "own"}) == "hard") and goal(o) == "new", "only a trial")):
        if fits:
            return level, why
    return "own", "one piece for the person"


GETS = {"market": "market comparison", "review": "verdict of three independent judges", "targets": "targets with results", "evaluation": "comparison of the concepts", "directions": "design directions", "proof": "proof picture", "size-picture": "size picture", "drawing": "workshop drawing", "exploded": "exploded view",
        "guide": "assembly steps", "gain": "before and after", "dossier": "dossier with cost", "product-pictures": "product pictures", "overview": "overview with cover, targets, comparison and construction", "page": "interactive product page in 3D"}


def points(o):
    """The points for these options, stage by stage."""
    rank, found = LEVELS.index(o["level"]), {}
    own, names = [], set()
    for way in ways(o):
        for n, t in PROCESS.get(way, PROCESS["other"]):
            early = n in ("why-printed", "nine")
            n = f"{way}-{n}" if n in names else n                    # two processes may ask the same thing, each gets its answer
            names.add(n)
            own.append((CONCEPT if early else BUILD, "own", n, (f"{way}: " if len(ways(o)) > 1 or way not in PROCESS else "") + t, not early, "", None))
    for stage in STAGES:
        for g, level, n, t, bound, proof, when in POINTS + own:
            if goal(o) == "study" and (g not in (NEED, CONCEPT) and n != "overview" or n == "order") or better(o) and n in NOT_BETTER or fresh(o) and n in IN_IDEA:
                continue
            if g == stage and LEVELS.index(level) <= rank and n not in found and (when is None or when(o)):
                found[n] = dict(stage=g, id=n, text=t, model=bool(bound), needs=proof)
    return list(found.values())


def state_of(s, i, now):
    d = s["done"].get(i["id"])
    if not d:
        return ("LATER" if i["stage"] == AFTER else "OPEN"), ""
    if d["how"] == "skip":
        return "SKIP", d["text"]
    if i["model"] and d["model"] != now:
        return "AGAIN", "the model has changed since: " + d["text"]
    if d["how"] == "run" and d["code"] and not d.get("accept"):
        return "OPEN", d["text"]
    if d.get("file") and not pathlib.Path(d["file"]).exists():
        return "OPEN", f"{d['file']} is missing"
    if i["id"] in ("yes", "design-yes") and re.search(r"not approved|nobody", d["text"], re.I):
        return "ASKED", d["text"]
    if i["needs"] == "file" and not d.get("file"):
        return "OPEN", "this level wants a file: " + d["text"]
    return "OK", d["text"] + (f" (accepted: {d['accept']})" if d.get("accept") else "")


def status(s, report=False, only_next=False):
    now = fingerprint(s["models"])
    missing = absent(s["models"])
    rows = [(i, *state_of(s, i, now)) for i in s["items"]]
    stages = [g for g in STAGES if any(i["stage"] == g for i, *_ in rows)]
    left = [i for i, st, _ in rows if st in ("OPEN", "AGAIN")]
    current = left[0]["stage"] if left else AFTER
    if report:
        print("| | Point | Result |\n|---|---|---|")
        for i, st, text in rows:
            print(f"| {st} | {i['text']} | {text.replace('|', '/')} |")
    else:
        for g in [current] if only_next else stages:
            here = [r for r in rows if r[0]["stage"] == g]
            if here:
                print(f"{g} ({stages.index(g) + 1} of {len(stages)})")
            for i, st, text in here:
                print(f"  {st:5} {i['id']}{'*' if i['model'] else ''}{' (--file)' if i['needs'] == 'file' else ''}: {i['text']}" + (f"\n          {text[:200]}" if text else ""))
    if only_next:
        after = stages[stages.index(current) + 1:] if current in stages else []
        print(f"Next stage: {after[0]}" if after and left else "")
        return bool(left)
    skipped = [i["id"] for i, st, _ in rows if st == "SKIP"]
    counted = [r for r in rows if r[1] != "LATER"]
    waiting = " and ".join(i["stage"].lower() for i, st, _ in rows if st == "ASKED")
    if missing:
        print(f"Model not there yet: {', '.join(missing)}")
    print(f"\nLevel {s['level']}: {len(counted) - len(left)} of {len(counted)} done. " + (f"Open: {', '.join(i['id'] for i in left)}" if left else "Nothing open.")
          + (f" Skipped, tell the person: {', '.join(skipped)}" if skipped else "") + (f" NOT approved: {waiting}. Say so in the first lines" if waiting else ""))
    return bool(left or missing or waiting)


def in_order(s, i):
    """Later stages wait until each point of the earlier ones was done once. Points a changed model opened again do not hold up."""
    last = i["id"] in ("yes", "design-yes")                             # the answer is about everything else in its stage
    before = [k["id"] for k in s["items"] if STAGES.index(k["stage"]) < STAGES.index(i["stage"]) + last and k["id"] not in (i["id"], *s["done"])]
    if before and not i.get("own"):
        sys.exit(f"{i['id']} is a point of the stage {i['stage']}. First: {', '.join(before)}. See checklist.py next")


def item(s, name):
    for i in s["items"]:
        if i["id"] == name:
            return i
    sys.exit(f"No point {name}. There are: {', '.join(i['id'] for i in s['items'])}")


def words(text, least=3):
    if len(re.findall(r"\w+", text)) < least:
        sys.exit("Say what was found or why, in at least three words. 'done' is not a result.")
    return text


def several(text):
    """Names of processes, separated by commas. "open" only alone."""
    names = list(dict.fromkeys(n for n in re.split(r"[,+\s]+", text.lower()) if n))
    if not names or any(not re.fullmatch(r"[\w-]+", n) for n in names) or "open" in names and len(names) > 1:
        raise argparse.ArgumentTypeError("name the processes with commas, for instance wood,sheet,fdm, or open alone")
    return ",".join(names)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    c = a.add_subparsers(dest="do", required=True)
    p = c.add_parser("start")
    p.add_argument("--process", type=several, required=True)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--visible", action="store_true")
    p.add_argument("--rate", nargs="+", help="how hard the job is, five ratings from 0 to 2")
    p.add_argument("--level", choices=LEVELS, help="only if the person named it")
    p.add_argument("--goal", choices=["new", "improve", "study"], default="new")
    p.add_argument("--pieces", type=int, default=1)
    p.add_argument("--for", dest="who", choices=["me", "others"], default="me")
    for flag in ("--trial", "--danger", "--tools"):
        p.add_argument(flag, action="store_true")
    p.add_argument("--model", nargs="+", default=["part.step"])
    p.add_argument("--force", action="store_true", help="throw an existing list away")
    c.add_parser("next"), c.add_parser("restore")
    c.add_parser("wait").add_argument("text")
    c.add_parser("model").add_argument("model", nargs="+")
    p = c.add_parser("level")
    p.add_argument("level", choices=LEVELS)
    p = c.add_parser("goal")
    p.add_argument("goal", choices=["new", "improve", "study"])
    c.add_parser("rate").add_argument("rate", nargs="+")
    p = c.add_parser("process")
    p.add_argument("process", type=several)
    p = c.add_parser("parts")
    p.add_argument("parts", type=int)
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
        o = {k: getattr(a, k) for k in ("level", "process", "parts", "visible", "goal", "pieces", "who", "trial", "danger", "tools")}
        o["rate"] = rating(a.rate or []) if a.rate or not (a.level or a.trial) else None
        o["visible"] = o["visible"] or bool(o["rate"] and o["rate"]["looks"])
        rule, why = scope(o)
        o["level"] = o["level"] or rule
        s = {**o, "models": a.model, "done": {}, "items": points(o)}
        save(s)
        print(f"Level {o['level']}" + (f", because: {why}." if o["level"] == rule else f" as asked. The rule says {rule}, because: {why}. Less than that only if the person said so."))
        if o["rate"]:
            print(f"Difficulty {difficulty(o)}: {sum(o['rate'].values())} of 10, " + ", ".join(f"{k} {v}" for k, v in o["rate"].items()))
        gets = [t for n, t in GETS.items() if any(i["id"] == n for i in s["items"])]
        print(f"The person gets: {', '.join(gets)}\n" if gets else "The person gets: the file and what was found\n")
        status(s, only_next=True)
        print(f"{len(s['items'])} points in all, one stage after the other. After each stage: checklist.py next")
        return
    if a.do == "restore":
        for f in open_lists().glob("*"):
            kept = json.loads(f.read_text("utf-8").split("\n", 1)[1])
            if pathlib.Path(kept["list"]) == STATE.resolve() and not STATE.exists():
                save(kept["state"])
                print("The list is back")
                sys.exit(status(kept["state"], only_next=True) and 0)
        sys.exit("Nothing to bring back here")
    s = load()
    if s.pop("wait", None):
        save(s)
    if a.do == "status":
        sys.exit(status(s, a.report))
    if a.do == "next":
        status(s, only_next=True)
        return
    if a.do == "wait":
        s["wait"] = words(a.text)
        save(s)
        print("Ask the person now and stop. The next command on this list ends the waiting")
        return
    if a.do == "model":
        s["models"] = a.model
        save(s)
        print(f"Model: {', '.join(a.model)}" + (", not there yet" if absent(a.model) else ""))
        return
    if a.do in ("level", "process", "parts", "goal", "rate"):
        s[a.do] = rating(a.rate) if a.do == "rate" else getattr(a, a.do)
        if a.do == "rate":
            s["visible"] = s["visible"] or s["rate"]["looks"] > 0
            print(f"Difficulty {difficulty(s)}: {sum(s['rate'].values())} of 10")
        known = points(s)
        s["items"] = known + [i for i in s["items"] if i.get("own") and i["id"] not in {k["id"] for k in known}]
        save(s)
        status(s)
        return
    if a.do == "add":
        if any(i["id"] == a.id for i in s["items"]):
            sys.exit(f"{a.id} exists already")
        s["items"].append(dict(stage=FINISH, id=a.id, text=a.text, model=a.model_bound, needs="", own=True))
        save(s)
        return
    if a.id == "process" and s["process"] == "open":
        sys.exit("The process is still open. When it is decided: checklist.py process NAME, several with commas, then this note")
    if a.do == "skip" and a.id in ("overview", "page") and not a.text.startswith("PERSON:"):
        sys.exit(f"The {a.id} is a file beside the answer. A limit on the length of the answer does not remove it. If the person said they do not want it: skip {a.id} \"PERSON: their words\"")
    i, now = item(s, a.id), fingerprint(s["models"])
    if a.do != "skip" and i["model"] and absent(s["models"]):
        sys.exit(f"{a.id} belongs to the model, and {', '.join(s['models'])} is not complete yet. Is it somewhere else? checklist.py model FILES or folder")
    entry = {"how": a.do, "model": now, "when": time.strftime("%Y-%m-%d %H:%M"), "at": time.time()}
    if a.id == "proof" and a.do == "note" and any(k["id"] == "weak-place" for k in s["items"]):
        w = s["done"].get("weak-place")
        if not w:
            sys.exit("First the point weak-place: which place gives way first, and how does the shape stiffen it? Then the proof")
        if a.file and pathlib.Path(a.file).exists() and pathlib.Path(a.file).stat().st_mtime < w.get("at", 0) - 1:
            sys.exit(f"{a.file} is older than the point weak-place. That point shapes the part, it is not written down afterwards. Does the first column already carry the stiffening? If not, change it. Then make the picture again")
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
            newest = max((m.stat().st_mtime for m in model_files(s["models"]) if m.exists()), default=0)
            if i["model"] and f.stat().st_mtime < newest:
                sys.exit(f"{a.file} is older than the model. Make it again and look at it")
            entry["file"] = a.file
        in_order(s, i)
    else:
        if not command:
            sys.exit("What shall run? checklist.py run ID -- command ...")
        in_order(s, i)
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
    left = still_open(s)
    if left and STAGES.index(left[0]["stage"]) > STAGES.index(i["stage"]):
        print(f"\n{i['stage']} is done. Now:")
        status(s, only_next=True)


if __name__ == "__main__":
    main()
