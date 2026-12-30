# Without supports, or supports on purpose

Supports cost print time, material, a rough face, hand work, and sometimes the part. So **there is always a variant without supports.** It is drawn or at least thought through before supports are allowed. Then one of the two is chosen
with a reason. "The slicer adds them" is no decision.

## Ways to a part without supports, try them in this order

| # | Way | Watch out |
|---|---|---|
| 1 | **Turn it.** `simulate_printing.py part.stl --try-all` compares six sides, tilted ones by `--up` | load must still run along the layers, visible face not on the bed edge by chance |
| 2 | **Let the shape rise:** 45° chamfer instead of a flat underside, cone instead of a step, drop or roof on horizontal holes, ribs that grow out of the wall | a 45° chamfer below a visible edge is part of the look, draw it on purpose |
| 3 | **Bridge it:** both ends held, straight, short. For a hole in a ceiling a thin sacrificial layer, drilled out, or a bridge first in one direction and then in the other | the underside sags a little, no fit there |
| 4 | **Close or open it:** leave a window open to the top, let a pocket end in a roof, put the opening on the other side | |
| 5 | **Split it** at the plane where both halves lie flat, then joint, screw or glue | one more joint, its place out of the load and out of sight |
| 6 | **Build the support into the part:** thin rib with a gap of one layer, snap-off tab, a wall that has another use | draw it, so it comes off where you want |
| 7 | **Another process or principle** for this detail: bought pin, bent wire, insert | |

Every step may cost something: stiffness, look, one more part. **Say what.** If the shape without supports is worse in use, that is a good reason for supports.

## When supports are right

- The best load direction or the visible face needs an orientation that leaves an overhang, and ways 2 to 5 would hurt function or look.
- One piece for yourself, small support, easy to reach: ten minutes with pliers are cheaper than an hour of design.
- Soluble or non-sticking support material in a second nozzle: clean underside, fits possible, more time for each change.

Then decide and write down:

| Question | Answer needs |
|---|---|
| Where does it stand? | on the bed, not on the part. Never on the visible face, a fit or a sealing face |
| How does it come off? | from which side do fingers or pliers reach it, what breaks if you pull. Closed cavities: never |
| What does it cost? | slice both variants: minutes, grams, plus hand time |
| What does the face look like after? | rough, 0.2 to 0.3 mm off [P]. Allowance if something touches it |
| Does it suit the quantity? | from about ten pieces the hand work usually pays for the better shape [P] |

Record in `DECISIONS.md`: variant without supports (time, mass, what it gives up), variant with supports (time, mass, hand work, which face), choice and reason. In the answer to the person: one sentence.
Resin and metal printing nearly always need supports. There the question is on which faces, see `makeable:designing-for-process`.
