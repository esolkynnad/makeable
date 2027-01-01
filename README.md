# makeable

A Claude Code plugin that gives Claude a design process for physical parts. Coding agents have process skills such as
[Superpowers](https://github.com/obra/superpowers). makeable does the same job for things you print, bend, mill, mould, cast, screw together and pick up.

> **Draft, version 0.1. Not a substitute for a qualified engineer.** Do not use the results unchecked where a failure can injure someone.

## Why

Claude can already draw a gearbox. In a 2026 benchmark with 20 machine design tasks, 91 % of the designs by Claude Opus 5.5 passed the strength checks, but only 37 % could be
assembled, and 4 of 100 passed every check. A checklist of design rules raised the pass rate for design rules from 42 % to 73 %
([paper](https://arxiv.org/html/2612.26367)). What is missing is a process and a measurement, not more formulas.

## Before and after

[![A hand-cranked fan without and with makeable](examples/hand-fan/fan.jpg)](examples/hand-fan/README.md)

Same task, same model, one run each. With makeable: about 220 g lighter, three times the air flow, half the stress in the gears. Without: a faster jet, a slightly easier crank and less than half the cost.
[The whole comparison](examples/hand-fan/README.md) shows both, also what makeable did badly. Nothing has been printed.

## Skills

| Skill | Does |
|---|---|
| `designing-parts` | Draws the forces first, compares principles, attacks its own design with 21 questions every engineer knows, shows a concept card and stops until you agree. What people see gets a design stage of its own: two or three directions as photo-like pictures, and you choose. Then builds the real part from nothing, refines it and records its decisions |
| `finding-solutions` | The idea phase for harder jobs. Finds the wish behind the words, searches the best products and what buyers hate about them, lets three to five agents look for ideas apart from each other, answers the question that could kill an idea first, asks how SpaceX, Tesla, DJI and Apple would think about it, calculates the best sizes of every concept, and has the result judged by three agents who did not design it |
| `designing-for-process` | Chooses the manufacturing process with the shape. Rules for 15 groups of processes from sheet metal to composites and wood with a hand-held saw, nine questions for every other one, with measured checks and simulations of bending, milling, demoulding and freezing |
| `choosing-concepts` | Finds different principles, sorts out what is not feasible, weighs the rest and says how sure the result is |
| `choosing-materials` | From function to property to material, with values for common metals, plastics and rubbers |
| `calculating-parts` | Loads, what may fail, how much reserve. Shows bending, stress and tipping of the real model as a picture, one column per round of improvement, with a ring at the place that gives way first. Beams, screws and sections in one command each, and when full FEA is worth it |
| `checking-assembly` | Finds an order in which every part goes in. Reports trapped parts, screws without tool access, overlaps, parts nothing holds or that lift too far, and parts a rotor drags along |
| `designing-for-fdm` | Walls, gaps, snap-fits, screws, strength and material for filament printing |
| `verifying-designs` | Mesh, overhang, tipping, uneven walls, kinks and slivers, measured before you see the part |
| `documenting-designs` | An overview on two to four pages with a cover, targets, comparison, exploded view and what is open. Requirements with proof, part sheets, parts list, cost per quantity, assembly time, aids and templates, an assembly guide in pictures. A size picture for prints, a workshop drawing for parts a shop makes |
| `building-in-teams` | For assemblies with several modules: one contract with fixed interfaces, one builder per module, a different agent as checker |

The plugin also brings four agents. `idea-scout` looks for ideas from one direction and does not see those of the others. `design-judge` judges as user, engineer or product designer, from the task and the pictures only. `module-builder` builds one module to the contract. `module-checker` measures work that somebody else built and changes nothing.

## Install

```
/plugin marketplace add esolkynnad/makeable
/plugin install makeable@makeable
```

Studio pictures take about two seconds each with [Sculta](https://github.com/wrong-nebula/sculta) (a few MB, GPL-3.0 in version 0.5.1, not part of this plugin, needs Node.js):
`npm install --ignore-scripts --prefix ~/.local/share/sculta sculta-3d@0.5.1`. Pictures with real light and printed layers need [Blender](https://www.blender.org) (free, 1 GB). Without both the plugin draws lines. The check scripts run with [uv](https://docs.astral.sh/uv/), which fetches the Python packages on first use. For modelling, the
[text-to-cad](https://github.com/earthtojake/text-to-cad) plugin fits well, but plain build123d or CadQuery works too.

## The checklist

```
uv run skills/designing-parts/scripts/checklist.py start --process mould --rate function=1 new=1 use=1 fit=1 looks=2 --pieces 50
uv run skills/designing-parts/scripts/checklist.py next
```

Two questions decide how much process there is. Who gets it: a trial, one piece for yourself, something other people use, or a series. And how hard is it: five ratings for function, novelty, use by hand, fits and looks. Harder jobs begin with the idea phase: the best products one can buy, many ideas, best sizes, three judges. The goal is to beat the best product on the target that matters most, or to say honestly that you should buy it. They get concepts compared in numbers, product pictures and an interactive product page: the real model in 3D that turns, comes apart while you scroll and names each part you touch. The number of parts does not count. `--goal improve` makes an existing part better and ends with before and after, `--goal study` ends with a recommendation and builds nothing.
First come the targets, like a test that is written before the code: what the thing is made for in numbers, how it is held and used, how big it may get. You hear which numbers are only assumed and say which one matters most. Then they are frozen, and every concept and the finished model is measured against them.

No process is out of reach: `--process` takes any name and several at once, such as `wood,sheet,sewing`. Something big such as a van conversion is first planned as a whole, with shared budgets for mass, room and money, then each job in it gets its own list.

The list is as long as the job: `try` for a quick test has 3 points, `own` for something of yours 21 to 43, `product` 42 and more, `series` a few on top. `next` shows only the current stage, so you
are led through one step at a time. The state is kept in `checklist.json`. A check counts only with a result, a picture or a reason. When the model changes, all points that depend on it open
again. In Claude Code two hooks make the list binding: the file of a new finished model is refused while no list covers its folder or while need, concept or design are open, and the session is sent back when it wants to stop with open points.
They start with the skill `designing-parts`. Open points count only for lists of the running session, noted in `~/.makeable/open` for 30 days. So a last small beauty change cannot slip past the checks. Without a list, only a model file that exists already may be repaired. `DECISIONS.md` holds what was chosen, what nearly won, and what could still be better.

## What you have

`workshop.py` keeps machines, materials, prices, measured gaps and wishes over all projects in `~/.makeable/workshop.json`, so you are asked once. The file stays on your computer.

## The assembly check

```
uv run skills/checking-assembly/scripts/assembly_check.py base.step lid.step screw.step --plan plan.json
```

A part that moves in a straight line hits another part exactly if, on some line parallel to the path, the other part ends behind the start of the moving one. Two depth maps
per direction answer that for the whole path, so thin walls are never stepped over. Taking parts out never blocks others, so removing them one by one finds an order if one exists.

It covers straight insertion along 26 directions plus your own, and two straight moves, such as a nut that goes into the housing and then sideways into its slot. It also measures what is claimed: how far a part travels until the part that is said to hold it stops it, and whether something keeps a part beside a turning one from
turning along, and how deep. It does not cover turning while inserting, parts located twice, room for the hand, or strength.

## The process check

```
uv run skills/designing-for-process/scripts/process_check.py mould part.step --pull 0,0,1 --draft 1
uv run skills/designing-for-process/scripts/process_check.py mill part.step --setups 0,0,1 0,0,-1 --tool 6
uv run skills/designing-for-process/scripts/process_check.py sheet part.step
```

`mould` finds undercuts, missing draft and thick places. `mill` finds faces and corners that the cutter does not reach from the given sides. `sheet` checks one thickness and the bend radii and
gives the flat length of each bend. 
Five simulations go through the making itself:

- `simulate_bending.py` folds the flat pattern bend by bend between punch, die and ram, and finds an order that works.
- `simulate_milling.py` cuts the part out of its block with tools, holder and clamps, and shows what stays.
- `simulate_moulding.py open` moves mould halves, slides and part apart. `freeze` finds thick places that are cut off from the gate.

- `simulate_printing.py` builds the part layer by layer, finds what starts in the air, and compares six orientations.

They are geometry, not physics: no forces on thin walls, no flow, no spring-back. The shop has the last word.

## Documents

`dossier.py` writes requirements, part sheets, cost and assembly times from one file and names what is missing. `guide.py` draws an assembly guide as line art from the STEP files, and checks that each part
really goes in from the side the picture shows.

`size_card.py` shows width, depth and height of a print beside a can or a bank card. `drawing.py` makes a workshop drawing (PDF and DXF, first angle) from the STEP file: views, cuts, holes, threads, turned
diameters, flat pattern with bend lines. It is drawn with `cad.eng_drawing` of [text-to-cad](https://github.com/earthtojake/text-to-cad) (MIT). It asks for a reason for every tolerance. It draws no form and
position tolerances and no weld symbols, and it stays a draft until a person has read it.

## Where the numbers come from

Every table names its origin: a source with link, common practice or a house value. House values come from a small number of prints on few machines. Your own measurement wins.

## Tests

```
uv run tests/test_assembly_check.py
uv run tests/test_contract_check.py
uv run tests/test_process_check.py
uv run tests/test_checklist.py
uv run tests/test_gate.py
uv run tests/test_targets.py
uv run tests/test_concepts.py
uv run tests/test_idea.py
uv run tests/test_sweep.py
uv run tests/test_review.py
uv run tests/test_page.py
uv run tests/test_simulate_bending.py
uv run tests/test_simulate_milling.py
uv run tests/test_simulate_moulding.py
uv run tests/test_simulate_printing.py
uv run tests/test_calc.py
uv run tests/test_proof.py
uv run tests/test_pictures.py
uv run tests/test_studio.py
uv run tests/test_quick.py
uv run tests/test_workshop.py
uv run tests/test_dossier.py
uv run tests/test_guide.py
uv run tests/test_explode.py
uv run tests/test_overview.py
uv run tests/test_size_card.py
uv run tests/test_drawing.py
claude plugin eval . --allow-tools Bash Write Edit --scaffold
```

The eval suite needs a sandbox for shell tools, so it runs on Linux and macOS, not on Windows.

## License

MIT
