# Appearance: parts people see

Applies to everything that stands in the open or is held. Not to test pieces, jigs and hidden parts. Strength, fit, assembly and safety go first. Numbers are starting values from
design practice, not measured limits.

## Before modelling

1. **Form idea in one sentence**, for example "a flat pebble floating above the table". Without it, do not start.
2. **Surroundings:** what stands next to it, from where do people look at it? That is the visible side.
3. **Technology goes inside:** plan screws, cables, ribs and joints on the back or bottom from the start.

Parts that carry something get their form from `form-from-force.md`. The rules here come on top.

## Rules

1. One calm basic form instead of boxes stuck together.
2. Treat each edge by its job, see the edge plan. At most three chosen radii per part.
3. Radii run parallel: outer = inner + wall.
4. Corners from about 15 mm radius start softly: superellipse or spline instead of an arc.
5. Joints are intentional: the same width all round, on an edge or a colour change, or fully hidden.
6. No visible screws. The part still comes apart.
7. Openings, buttons and displays share axes, spacing and margins.
8. Leave things out. One main colour, at most one accent, best where people operate it.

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

Form idea recognisable? Outline calm when blurred? A screw, rib or accidental joint visible? Do openings line up? What can go?
