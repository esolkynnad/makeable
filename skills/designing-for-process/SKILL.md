---
name: designing-for-process
description: Use when a part will be sawn from wood or panels, bent, laser cut, milled, turned, injection moulded, cast, forged, welded, glued or printed in metal, when nobody has said how a part will be made, when someone asks which manufacturing process fits, wants the same part for another process or quantity, or asks about draft, flat pattern, tool access, blanks, tooling or machining allowance.
---

# Designing for a process

The process is part of the concept, not a step after it. So is the material: `makeable:choosing-materials`. The same job leads to a different shape in sheet metal, in a mould and under a cutter. **A shape carried over from another process is a
fault, even if it can be made.**

## 1. Know the process before the shape

**Given by the person: take it** and go to section 2. Only a material class given: propose one process of that class in one sentence. Open: compare as follows.

Ask what is not known: **how many, by when, which material and load, which machines or suppliers**. Then compare two or three, with the reason.

| Process | Strong when | You pay with |
|---|---|---|
| Filament printing | 1 to about 100, free shape, today | weak between layers, slow, visible layers |
| Sheet metal, cut and bent | 1 to 10,000, stiff and thin, flat stock | one thickness, straight bends |
| Milling, turning | 1 to 1,000, exact, strong, real material | every removed gram and every setup costs time |
| Injection moulding | from about 1,000, details for free | expensive mould, thin even walls, draft, late changes hurt |
| Casting, then machining | large or thick shapes, 10 to 100,000 depending on the method | rough skin, draft, stock to remove, pattern or die |
| Metal printing | few, complex, inner channels, expensive material | supports, rework, cost per hour |
| Extrusion | long parts with one section, functions built into it | die, minimum run, every cut and hole is extra |
| Punching, deep drawing, forging | from about 10,000, very cheap per piece, forging for high load | expensive tools, large radii, thinning or draft and flash |
| Powder and resin printing | 1 to about 100, free shape without a mould, powder tough, resin fine | cost per volume, powder or resin must get out, resin ages |
| Vacuum forming, blow and rotational moulding | large thin shells and hollow bodies | only one exact side, uneven wall, trimming |
| Fibre laminate, sandwich | stiffest for its weight, few to hundreds | hand work, mould, point loads need inserts |
| Silicone mould and PU resin | about 20 to 500 with a moulded look | a mould lasts about 10 to 50 pieces, the resin only imitates the plastic |
| Wood and panels, by hand saw, in a shop, router or laser | furniture and large things, 1 to hundreds, today | swelling, weak edges, joints needed |

Quantities are orders of magnitude [P]. A quote decides. Combinations are normal: cast and milled, bent and riveted, printed and with metal inserts.

## 2. Nine questions for every process, also for one not listed here

1. **Where does the shape come from?** Removing, forming, filling, adding or joining. What is free, and what costs per piece?
2. **What does it start from?** Bar, plate, sheet, blank, powder. Which size exists, how much becomes waste?
3. **From where does the tool come?** Direction, reach, radius, setups. Can it get there and out again?
4. **How is it held?** Clamping faces, reference faces, supports, ejectors. Where may they leave marks?
5. **Which walls and radii** does it want, at least and at most? Where does it need even thickness?
6. **How does it move afterwards?** Spring-back, shrinkage, warping, internal stress. In which direction, how much?
7. **What accuracy comes for free**, and which faces need a second step? Only those get one, with allowance and a reference face.
8. **What does the first piece cost, what does the hundredth?** Tooling, setup, changes.
9. **What does the supplier need?** STEP, flat pattern, drawing with tolerances, material, surface, blank model.

**There is no list of allowed processes.** Sewing, concrete, glass, rope, welding, laminating, clay: if it is not in the table below, answer these nine from a good source first and write the numbers down like a table here.

## 3. Read the file for the process

| Process | File | Check |
|---|---|---|
| Sheet metal | `references/sheet-metal.md` | `process_check.py sheet` |
| Milling, turning | `references/machining.md` | `process_check.py mill` |
| Injection moulding | `references/moulding.md` | `process_check.py mould` |
| Casting, blank and machining | `references/casting.md` | `mould` for the blank, `mill` for the machined faces |
| Metal printing | `references/metal-printing.md` | mesh and overhang check of `makeable:verifying-designs` |
| Filament printing | skill `makeable:designing-for-fdm` | `makeable:verifying-designs` |
| Powder and resin printing | `references/polymer-printing.md` | mesh check of `makeable:verifying-designs` |
| Extrusion | `references/extrusion.md` | `mill` for the machined faces |
| Punching, deep drawing, forging | `references/pressing.md` | punched and bent: `sheet`, forged blank: `mould`, drawn cup: none |
| Vacuum forming, blow and rotational moulding | `references/thermoforming.md` | `mould --draft 3` on the tool side |
| Fibre laminate, sandwich | `references/composites.md` | `mould --draft 2` |
| Silicone mould and PU resin | `references/small-series-casting.md` | `mould` if injection moulding follows |
| Wood and panels | `references/wood-and-panels.md` | `cut_list.py wood.json --picture cuts.png`, and a test joint |
| Heat treatment, grinding, coating | `references/finishing.md` | sizes before and after on the drawing |
| Screws, rivets, welds, glue | `references/joining.md` | `makeable:checking-assembly` |

```
uv run "${CLAUDE_SKILL_DIR}/scripts/process_check.py" mould part.step --pull 0,0,1 --draft 1
uv run "${CLAUDE_SKILL_DIR}/scripts/process_check.py" mill part.step --setups 0,0,1 0,0,-1 --tool 6
uv run "${CLAUDE_SKILL_DIR}/scripts/process_check.py" sheet part.step --k 0.42
```

**Several processes in one thing?** Read each file. Then look at every joint where two of them meet: swelling and heat (a long print or acrylic on wood needs a slotted hole), hardness (a screw pulls through the softer one), accuracy (the exact part takes up the error of the rough one), and who can be exchanged when it breaks.

## 4. Prove that it can be made

The check in section 3 looks at the finished shape. From level `product` on, also **go through the making step by step**, with the tools and in the order that are planned:

| Process | Simulation | Shows |
|---|---|---|
| Sheet metal | `simulate_bending.py bend.json --find-order --picture bend.png` | each bend with punch, die, ram and the bends before it, order, force, short flanges, holes near bends |
| Milling | `simulate_milling.py mill.json --picture mill.png` | chips per tool, what stays, holder and clamps in the way, pieces that come loose, rough time |
| Moulding, casting | `simulate_moulding.py open part.step --half ... --half ... --eject ...` | halves, slides and part move apart, the tool closes without gap |
| Moulding, casting | `simulate_moulding.py freeze part.step --gate X,Y,Z --material pp` | thick places cut off from gate or feeder, cooling time, clamping force |
| Filament, resin | `simulate_printing.py part.stl --try-all`, then with `--up` for the chosen side | places that start in the air, overhang, hold on the bed, tipping |
| Filament, powder, resin | the real slicer, for filament with and without supports if both are possible | time, mass, walls that vanish, warnings |
| Wood, panels | `cut_list.py wood.json --picture cuts.png` | every cut in order from edge to edge, sheets needed, waste, parts too small to hold |
| Cast blank | `open` and `freeze` for the blank, then `simulate_milling.py` with the blank as `blank` | both halves of the job |
| Others | calculate or sketch each step: what holds it, what moves, what comes out | |

All in `${CLAUDE_SKILL_DIR}/scripts/`, each explains its input with `--help`. A result is worth as much as its input: take tools, press data and clamps from the shop, mark assumed ones.
**A simulation that passes at the first try with invented tools proves little.** Try the step you fear most first. If a step fails, change the part before you ask for a special tool.

Then ask for each step which aid makes it safe, `references/aids.md` of `makeable:documenting-designs`.

## 5. Let the process shape the part

Do not start from an existing model. Go back to the flows and `principles.md` of `makeable:designing-parts`, and ask again how this process would carry the load:

| Stiffness comes from | In |
|---|---|
| folded edges, beads, closed bends | sheet metal |
| ribs and thin even walls | moulding, casting |
| pockets that leave webs and flanges | milling |
| curved shells, hollow sections, any path | printing |

Then state per process: the shape idea, what the process forced, what it gave for free, how it is made step by step, what the supplier gets, and what is not checked.

## Where the numbers come from

**[S]** a source named in the file. **[P]** common shop practice, starting value, not taken from a source here. The supplier's own table always wins. Ask for it before tooling is ordered.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "Any process can make this" | Then it uses the strengths of none |
| "I will add the draft at the end" | Draft changes walls, fits and the parting line. It belongs in the first sketch |
| "The bent part is the printed part with one thickness" | Bends are straight lines, and the flat blank must not overlap |
| "The cutter will leave a sharp inner corner" | It leaves its own radius |
| "All faces to 0.05" | Each tight face costs. Which two faces really need it? |
