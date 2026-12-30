# Plastic printing in powder and resin

**Think, powder (SLS, MJF):** a warm cake of nylon powder in which layers are melted. The powder carries the part, so no supports, but all loose powder has to come out.
**Think, resin (SLA, DLP):** a bath of liquid that light hardens layer by layer while the part is pulled off a film. Supports hold it, and all liquid has to run out.

| Point | Powder | Resin | Origin |
|---|---|---|---|
| Thinnest wall | 0.5 to 0.8 mm, for load 2 mm or more | 0.6 mm held on two sides, 0.8 free | [S1], [S2], [S3] / [S4] |
| Smallest hole | 1.0 mm, more in thick walls | 0.5 mm, below that it closes | [S1] / [S4] |
| Gap, moving parts printed together | 0.5 to 0.7 mm, small faces 0.3 | 0.5 mm, below that it may fuse | [S2], [S3], [S1] / [S4] |
| Gap, parts assembled later | 0.2 to 0.4 mm | 0.1 to 0.2 mm | [S2], [S5] / [P] |
| Openings in a hollow part | at least two, 3.5 to 4 mm or larger | 3.5 mm, new machines allow less | [S1], [S2] / [S4] |
| Tolerance | plus or minus 0.3 mm, or 0.3 % if larger | plus or minus 0.2 mm, or 0.2 % if larger | [P] |
| Surface | grainy, porous, can be smoothed or dyed | smooth, marks where supports stood | [P] |

## What decides

1. **Powder for function, resin for detail.** PA 12 is tough and suits clips, hinges and housings in small series. Standard resin is smooth but brittle and ages in sunlight. Tough resins lie between.
2. **Powder: use the free shape.** Undercuts, channels and nested parts cost nothing. Volume and height in the build space cost. Hollow thick bodies, keep walls even.
3. **Can the powder get out?** Two openings at opposite ends, no dead ends, no long thin channels with bends. Moving joints need openings to blow the gap free. A chain in a long channel can pull powder out.
4. **Powder: large flat plates and long thin walls warp** as the cake cools. Break them up with ribs, a rim, a slight curve or a split. No sudden thick places.
5. **Powder: strength is similar in all directions, but weaker upright.** Put thin clips and pins flat in the build space, and tell the supplier the direction that matters.
6. **Resin: orientation comes first.** Tilt large flat faces so each layer pulls less on the film. Put supports on hidden faces. Fits and visible faces stay free of them.
7. **Resin: no suction cups.** A hollow opening towards the film traps resin and pressure and can tear the part. Put a vent near the film side and a drain at the lowest place.
8. **Post-curing changes the part.** It becomes stiffer and stronger and less tough: one rigid resin gained 116 % modulus in the first 15 minutes [S6]. Thin parts warp if lit from one side. Wash and dry them fully first.
9. **Threads:** brass inserts or through-bolts with nuts. Printed threads only from about M6 and for few cycles [P]. Do not press an insert into brittle resin, glue it.
10. **Sustained load and heat:** both creep. Take values from the data sheet for the cured or conditioned state, and reduce them for time and temperature.

**Supplier gets:** STEP or fine STL, material, orientation if it matters, visible faces, fits with tolerance, moving gaps marked, finish such as blasted, dyed or smoothed, post-cure instruction for resin.

[S1] https://formlabs.com/global/white-papers/fuse-series-sls-design-guide/ · [S2] https://www.amf.uzh.ch/dam/jcr:8554ce1b-61a7-44a4-b859-dca90f0ac462/Design-Guideline-SLS.pdf
[S3] https://www.hp.com/us-en/printers/3d-printers/learning-center/how-to-design-3d-print-model.html · [S4] https://formlabs.com/blog/formlabs-design-guide/ · https://formlabs.com/global/white-papers/form-4-design-guide/
[S5] https://www.materialise.com/ja/academy/industrial/design-am/pa12-mjf · [S6] https://formlabs.com/blog/how-to-post-cure-3d-prints/
Read as search summaries, not in full.
