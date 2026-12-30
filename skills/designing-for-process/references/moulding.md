# Injection moulding

**Think:** two halves of steel that move apart along one line, and a thin even skin of plastic that freezes from outside to inside. Design the part and the mould opening together.

| Point | Starting value | Origin |
|---|---|---|
| Wall | ABS 1.1 to 3.6, PC 1.0 to 3.8, PA 0.8 to 2.9 mm. Even everywhere, change at most 25 % and over a slope | [S1], change [P] |
| Draft per side | 1 to 2 degrees, absolute minimum 0.5, textured 3 to 5 | [S2] |
| Rib thickness at its foot | 50 to 60 % of the wall, or a sink mark shows on the other side | [S2] |
| Rib height | up to 3 times the wall, distance at least 2 walls | [P] |
| Screw boss | wall up to 60 % of the part wall, joined to walls by ribs, height up to 2.5 times the hole | [S3] |
| Inner radius | 0.5 times the wall, outer = inner + wall | [P] |
| Shrinkage | ABS 0.4 to 0.7 %, PC 0.5 to 0.7 %, PP 1.0 to 2.5 % | [S1] |

## What decides

1. **Pull direction and parting line first.** Put the parting line on an edge of the shape, never across a visible face or a sealing face.
2. **No undercuts in the pull direction.** Order of answers: turn the part, open a window so both halves meet, use the elasticity of the plastic, split into two parts, and only then a slide or
   lifter in the mould.
3. **Hollow it out.** No thick places: core out from the hidden side, stiffen with ribs and a rim. Thick means sink marks, voids and long cycle time, which is money for every piece.
4. **Gate** at the thickest place, so the plastic flows from thick to thin, away from visible faces and loaded sections. Mark where the flows meet again: a weld line is weak and does not belong
   in the loaded section or beside a hole that carries.
5. **Ejectors** need flat places on the hidden side, best on ribs and bosses. The part must stay on that half: a little less draft there.
6. **Everything that costs a machining step elsewhere is free here:** clips, hinges, ribs, texture, lettering. Use it to save screws and parts.
7. **Glass fibre** makes it stiffer along the flow and warps it more. Sustained load: creep decides, calculate with the long-term modulus, roughly a third to a half of the short one [P].
8. **Steel-safe:** design uncertain fits so that the mould can still be corrected by removing steel. The first shots are test pieces.

**Mould concept in the result:** pull direction, parting line, gate, ejectors, slides, number of cavities, material and shrinkage. Mark the mould price as an estimate or leave it out.

[S1] https://www.fictiv.com/specifications/injection-molding · https://fathommfg.com/app/uploads/2025/12/Design-Guidelines-for-Injection-Molding.pdf
[S2] https://www.protolabs.com/en-gb/resources/guides-and-trend-reports/a-beginner-s-guide-to-injection-moulding/
[S3] https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf
Read as search summaries, not in full.
