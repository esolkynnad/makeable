# Refining a part that already works

The part carries, fits and can be made. Now it becomes clean. **Refining never pays with function or with making.** So first fix what must stay, then look, then change one thing at a time and measure again.

## 1. Freeze

Copy the model as `before.step`. Write the list with numbers, from the plans and the process file:

- **Interfaces:** hole positions, seats, clearances, outer limits
- **Load path:** the sections that carry, with their height and thickness
- **Making:** draft, bend radius, one thickness, cutter radius and setups, overhang and orientation, parting line, allowance, whatever this process needs
- **Results:** stress, deflection, mass, and the number of OPEN lines of each check

## 2. Look where faults hide

Render close-ups, not only the whole part. `studio.py scene.json --quick` draws them in one sheet, one view with `look_at` and `width` for each of these places:

| Place | Clean | Not clean |
|---|---|---|
| Ends of ribs, flanges, slots, grooves | fades out to nothing, turns around the corner and closes, or stops square with the same edge radius | runs into a point, an ear, a thin blade or a step |
| Three or more faces meet | one calm corner, the largest radius runs through | small patches, creases, a radius that dies in a corner |
| Change of direction | straight into curve without a visible kink, reflections run through | kink, flat spot, bulge |
| Parallel edges and gaps | same distance all along, or clearly different | almost parallel, almost equal |
| Family of radii | two or three sizes, each with a job | a new size at every place |
| Holes, screws | same distance to the edges around them, screw head sits in a calm face | hole in a transition, washer over an edge |
| Outline from the side, front and below | one idea, readable as a silhouette | dents, corners that belong to no function |

Then ask once more: which line, edge or feature can go without anybody missing it? Remove it.

## 3. Change

1. List the faults, largest visible effect first.
2. **Change the cause, not the edge.** An ugly end usually comes from the profile that ends there, a failing fillet from the bodies below it. Change the curve or the section, not the last fillet.
3. One change, then rebuild and measure: process check, edge check, wall, calculation.
4. Compare with the frozen list. **If a line of the process opens or a result gets worse than the limit, take the change back** and find another way. Never argue the rule away.
5. Stop when a look at all places finds nothing you would point out to a colleague. Usually two rounds, at most three. Then write the rest down as improvements.

| What makes it prettier | What it breaks easily |
|---|---|
| larger or softer rounding | printing: overhang at the bed. Milling: form cutter or 3D passes. Sheet: bends are straight. Moulding: rounding on the wrong side of the parting line is an undercut |
| ends that fade out | knife edges below the least wall: stop at the least wall and close with a radius |
| flowing curve instead of a straight | flat clamping and bed faces get lost, a bend line becomes curved |
| thinner edge | strength at the edge, filling, printing with whole lines |
| fewer visible screws | access and a place to pull it apart |

## 4. Before and after

Show the same views side by side and this table: fault, cause, change, check before, check after. Mass, stress and deflection belong in it too, even when they got a little worse.
