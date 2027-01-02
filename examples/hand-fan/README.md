# Example: one sentence, two fans

> I want a hand fan to crank for hot days, without a battery and without a motor.

![Both fans from the front](fan.jpg)

Left is what Claude builds from this sentence. Right is what Claude builds from the same sentence with makeable. Same model, Claude Opus 5.6 at medium effort. Same colours and same light in the pictures.

Claude alone builds the fan everybody knows: a handle, a round cage, a gearbox and a crank. With makeable, Claude first asked what makes a good hand fan, and then built a different one.

![Both fans from the back](back.jpg)

## What got better

| | Claude alone | With makeable |
|---|---|---|
| Mass in the hand | 390 g | **260 g** |
| Twist on the holding wrist, same breeze | 0.12 Nm | **0.04 Nm** |
| Room in the bag | 266 x 157 x 122 mm | **202 x 194 x 59 mm**, less than half |
| Width of the breeze | 14 cm | **16 cm** |
| Force at the knob, same breeze | 0.70 N | 0.65 N |
| Drive | four gears in a greased box | **one cord, no gears** |
| Holding it | closed fist around a handle | **open hand under a strap** |
| Concepts compared | none shown | **four, in numbers** |
| Targets set before the first shape | none shown | **eleven** |

Mass, size and effort of both fans come from the same formulas: [mass.py](check/mass.py), [effort.py](check/effort.py), [air.py](check/air.py). Same breeze means 2 m/s where the air leaves the fan. All values are calculated, not measured.

## Why it got better

**It set targets first.** At most 0.3 W at the crank, at least 2 m/s at the face, flat enough for a bag. [Eleven targets](with/targets.json), written down before the first shape.

**It did not take the first idea.** A cord drive, gears, a wind drum and two flapping fins ran through the same calculation. Only the cord drive met every must. [The comparison](with/concepts.json) shows by how much the others failed.

**It thought about the hand.** The crank sits right in front of the palm that holds the fan, not 13 cm above the fist. So cranking hardly twists the wrist.

**It folds.** The shell with the hand wheel swings behind the ring, the knob disappears in the wheel, and magnets keep it closed. Nobody asked for that. It follows from the target for the bag.

**It looks like a product.** Nobody typed "make it look premium". makeable showed two design directions as pictures and asked which one.

![Front, back with hand strap, folded](three-views.jpg)

## What you get at the end

- An [interactive 3D page](../../docs/crankwind.html) that takes the fan apart while you scroll. Download the file and open it in a browser, it works offline.
- An exploded view with every part, also the bought ones.
- A parts list, an assembly guide and sliced print files.
- A list of what nobody knows yet, with the smallest test for each point.

![Exploded view from the 3D page](exploded.jpg)

## How we compared

- One run each. Another run gives another fan.
- With makeable, a person answered the questions and picked the concept and the look. Without it, the same facts stood in the request. [The task](TASK.md) lists every word.
- Claude alone suggests a faster crank, 100 turns a minute. It then blows harder, 2.5 to 3.1 m/s instead of 1.6 to 2.0 m/s, and needs about three times the power.
- makeable missed two of its own targets and says so: 235 g by the slicer instead of 220 g, and 10.7 hours of printing instead of 10.
- Nothing has been built yet. The cord is the open question: whether it slips, and whether it stays tight.

## Files

`without/` holds the source and the original message, in German. `with/` holds the source, the targets and the concepts.

- `uv run --no-project --python 3.12 --with build123d python without/design.py`
- `uv run with/fan.py body cover guard rotor shell wheel small bought`
