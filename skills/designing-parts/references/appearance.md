# Appearance: parts people see

Applies to everything that stands in the open or is held. Not to test pieces, jigs and hidden parts. Strength, fit, assembly and safety go first. Numbers are starting values from
design practice, not measured limits.

## Before modelling

1. **Form idea in one sentence**, for example "a flat pebble floating above the table". Without it, do not start.
2. **Surroundings:** what stands next to it, from where do people look at it? That is the visible side.
3. **Technology goes inside:** plan screws, cables, ribs and joints on the back or bottom from the start.

The basic form comes from the function, see `principles.md`. The rules here come on top.

## What makes it look premium

It is rarely more shape. It is fewer things, each one resolved. Work through this in the design stage:

| Source | What to do | What makes it look cheap |
|---|---|---|
| **Proportion** | Decide which part is large and calm and which is small. Make differences clear: 1 to 3, not 1 to 1.2 | everything about the same thickness, height equal to width by accident |
| **It belongs to the thing** | Take up its corner radius, its lines and its axis, keep the same distance all round. The thing is the star, the part its frame | its own radii and angles next to a well-made product |
| **One gesture** | One curve, fold or shell carries the look and can be drawn with one line | three ideas in one part |
| **Joints as lines** | Put them where a line would be drawn anyway, all round, one width. A colour break belongs there | a joint across a calm face, steps between parts |
| **It stands light** | Base set back 2 to 3 mm, so that a shadow line runs below. Edges look thin through a chamfer, the wall stays | a block that sits flat on the table |
| **Technology disappears** | Screws from below, cable through a channel at the back, feet let in | screw heads, ribs, cable out of the side |
| **Surface** | One matte main colour and one accent at most, where the hand goes or where a joint runs. A second material where it is touched: felt, cork, rubber, wood, metal | glossy filament, many colours, patterns to fill a face |
| **Touch** | Edge where the finger lands is soft, the movement has a clear end, nothing rattles, the weight sits low | sharp rim, wobbling, too light |
| **Precision** | Gaps equal, faces flush or clearly offset by 1 mm or more | almost flush, almost parallel |

Take one of these as far as it goes instead of all of them a little. Which one it is depends on the thing, so do not repeat the same black shell with a coloured line on every part.

**Four characters.** The design directions differ in the way of thinking behind them, not in a radius. Take two or three, never copy a product, a colour or a logo. More on each in `references/four-makers.md` of `makeable:finding-solutions`.

| Way of | Character | What does it in the shape |
|---|---|---|
| SpaceX | bold, bare, nothing to hide | the one thing nobody has dared is the largest thing one sees. No cover over it, no trim |
| Tesla | lean, one line from end to end | surfaces follow what flows through them, neighbours become one body, the height falls where nothing is needed |
| DJI | dense, tense, precise | parts nest, folded it is a form of its own, narrow even joints, mechanics worth seeing, small dark details where something works |
| Apple | calm, obvious, made for the hand | one body, one gesture, the grip is the shape itself. No screw, no arrow, no label |

**Which year is it from?** Cover the name and guess. A new thing that looks forty years old has one of these signs, and none of them comes from the function:

| Sign | Instead |
|---|---|
| Geometric basics put together: disc on a stick, box on a cylinder, a handle stuck on below | one outline in which head and handle are the same line |
| Each function has its own bump, and the bumps are equally loud | one large calm body, the rest lies inside or in its line |
| Bar grating over an opening | a field of openings that follows the flow or the outline, or openings only at the edge, in shadow |
| Cranks, knobs, screws and arrows stand on the visible face | let in, folded in, or part of the outline |
| Beige or light grey with an orange or brown accent, the same medium gloss everywhere | one decided colour or material, a second one only where the hand is |
| Thick everywhere, the same fillet on every edge | thin where it ends, full where it carries, the edge plan below |

Put your picture beside the three best-looking things of this kind and of its neighbourhood **that are sold today**, same size and same light. Does yours look like their successor or like their grandfather? The second means a new direction, not another colour.

**Judge before the person sees it.** Look at the picture small, then at the close-up:

1. Can the idea be named without explanation?
2. Does it look as if the same maker had built part and thing?
3. Would it stand in a good shop between bought products, or would people ask who made it at home?
4. What can go without being missed?
5. Is there one detail that invites the hand or the eye? One, not three.
6. Does it look the same when it is really made: layers, seam, orientation, tolerance of the joints?
7. Which view is the weakest? Go round the thing: front, back, both sides, above. That view gets the next change, not the best one.

## Rules

1. One calm basic form instead of boxes stuck together.
2. Treat each edge by its job, see the edge plan. At most three chosen radii per part.
3. Radii run parallel: outer = inner + wall.
4. Corners from about 15 mm radius start softly: superellipse or spline instead of an arc.
5. Joints are intentional: the same width all round, on an edge or a colour change, or fully hidden.
6. No visible screws. The part still comes apart.
7. Openings, buttons and displays share axes, spacing and margins.
8. Text sits in the middle of its band, with the same margin on both sides, at least half the letter height. Measure it on the letters, not on the baseline, and let the build stop when it gets less.
9. Every visible part of an assembly gets the design stage, also the insert, hopper or lid that looks like mere function. One shell of one wall instead of plates joined where they happen to meet.
10. No back side. A thing that is held, carried or walked around is seen from everywhere, and its user mostly sees the back. The part that holds the technology follows the same form idea and the same curves as the front.
    A flat plate with a chamfer all round is a box, however good the front is: give its faces a slight crown, let its outline grow out of its neighbour, or make it small and calm enough to step back.
11. Leave things out. One main colour, at most one accent, best where people operate it.

## Edge plan

| Job of the edge | Form |
|---|---|
| Hand, cable or fabric touches it | radius 0.8 to 2 |
| Corner in plan view that shapes the outline | large radius, equal on all parts of a group |
| Corner of a visible opening | radius 4 to 8, chamfer round the front |
| Slope or rib ending at a wall | runs out tangentially with radius from 4, no point |
| Edge between two flat visible faces | crisp, chamfer 0.4 to 0.8 |
| Something is inserted, bed edge | chamfer |
| Inner corner behind a round outer corner | outer radius minus wall |
| Inner corner under load | fillet from the calculation |
| Any other inner corner, back side, edge without a job | sharp |

Counter-check: leave the fillet out in your mind. If neither the hand, the strength nor the form idea misses it, it stays out. Rounding everything looks as careless as rounding nothing.

What stays is even: the same edge has the same radius or chamfer along its whole length, on both sides and at both ends.

## In print

- Fix the visible side first, then the orientation. Supports, seam and brims never go there.
- Vertical edges can have any radius. Flat round tops show steps: use a small radius, 45° or finer layers.
- Matte filament hides layers, glossy and dark filament shows them.

## Check

Form idea recognisable from every side? Outline calm when blurred? A screw, rib or accidental joint visible? Do openings line up? What can go?
