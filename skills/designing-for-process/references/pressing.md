# Pressing: punching, deep drawing, forging

**Think:** a press closes a tool in one stroke. Punching tears the sheet apart, drawing pulls a flat blank over an edge into a cup, forging squeezes a hot lump until it fills a hollow. The piece is cheap, the
tool is dear.

| Point | Starting value (t = sheet thickness) | Origin |
|---|---|---|
| Punched round hole | from 1 t, ductile material better 1.2 t, stainless 2 t | [S1] |
| Web between holes, hole to edge | 2 t, below 1 t it bulges | [S1] |
| Hole to bend | 1.5 to 2.5 t plus bend radius, sources differ, use the larger. Bent on a press brake: see `sheet-metal.md` | [S1] |
| Punched edge | only about 10 to 30 % of the thickness is smooth, the rest is torn, with a burr on one side | [S2] |
| Draw ratio, blank diameter / punch diameter | up to 2 in the first draw, 1.8 to 2.3 is the limit | [S3], [S4] |
| Radius at the flange (die) / at the bottom (punch) | 5 to 10 t / 4 to 10 t | [S3] |
| Thinning at the bottom radius | 15 to 25 % | [S4] |
| Forging draft | steel 5 to 7 degrees, stainless 5 to 8, titanium 5 to 6, aluminium 0 to 2, brass 0 to 3 | [S5] |
| Forging radii, corner / fillet | rib 25 mm high: 3 / 6 mm, 50 mm: 5 / 10 mm | [S5], [S6] |
| Forging allowance per machined face, small part | 0.5 to 1.5 mm, large steel parts 3 to 6 | [S5] |

## What decides

Points 1 to 6: punching and drawing. Points 7 to 10: forging.

1. **Quantity first.** A progressive tool pays from some ten thousand pieces [P]. Below that, laser cut and bend.
2. **Design the strip, not only the part.** In a progressive die the parts hang on a carrier. Give them a place to connect, pilot holes, and an outline that nests with little waste.
3. **Say where the burr goes:** not to the hand, the cable or the sealing face. A smooth cut edge over the full thickness needs fine blanking, shaving or milling.
4. **Drawn shapes: round before oval before rectangle.** A cup with draw ratio 2 is about 0.75 diameters deep (calculated from equal area). Deeper means redraws and perhaps annealing.
   In a box, the corner radius limits the depth, not the length.
5. **The flange wrinkles, the bottom tears.** The blank holder presses against wrinkles, too much force tears. Leave a flange to hold and to trim. Calculate strength with the thinned wall.
6. **Holes after drawing** if position or roundness matters, and clear of the radii. Walls are not exactly vertical and spring back.
7. **Choose it for loaded parts in quantity.** The fibre follows the shape. Lay it along the highest tension, and do not cut through it by machining at the most loaded place.
8. **Parting line** in one flat plane where possible, around the largest outline. Flash leaves here and is trimmed, so no fit and no peak stress there. Dies shift sideways: allow for the offset.
9. **Low wide ribs, webs not too thin, no sharp edges.** Metal must flow into every corner. Holes are pierced or drilled later.
10. **Two models:** forged blank with draft, radii and allowance, and finished part. Clamping and reference faces lie in one die half, as for a casting.

**Supplier gets:** STEP of the part, blank model for forging, material and condition, rolling direction or fibre direction, burr side, allowed thinning, faces with tolerance, quantity per year and in total.

[S1] https://www.xometry.com/resources/industry-design-tips/stamping-design-tips/ · https://www.bokers.com/userfiles/downloads/Bokers_Stamping_Guide.pdf
[S2] https://www.thefabricator.com/thefabricator/article/bending/the-process-of-fineblanking
[S3] https://en.wikipedia.org/wiki/Rule-based_DFM_analysis_for_deep_drawing (read) · [S4] https://www.xometry.com/resources/sheet/deep-draw-stamping/
[S5] https://archive.nptel.ac.in/content/storage2/courses/107103012/module4/lec7.pdf (read) · [S6] https://www.efunda.com/processes/metal_processing/Forging.cfm (read). S1, S2 and S4 read as search summaries.
