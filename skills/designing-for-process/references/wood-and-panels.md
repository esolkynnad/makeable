# Wood, plywood, MDF and acrylic sheet, by hand saw, in a shop, on a router or laser

**Think:** flat sheets become a body by slots and overlap. Solid wood is a bundle of straws that swells across and splits along. Plywood is crossed layers, MDF is pressed felt, acrylic is glass that
expands. The router leaves a round corner, the laser a narrow gap.

| Point | Starting value | Origin |
|---|---|---|
| Solid wood, from green to fully dry | across the grain about 8 % along the rings, 4 % across the rings, along the grain 0.1 to 0.2 % | [S1], [S2] |
| Movement in use | about 0.27 % of the width per 1 % moisture for a flat-sawn board | calculated from [S1] over 30 % moisture |
| Inner corner, router | cutter radius, 3 mm with a 6 mm cutter. Dogbone hole as large as the cutter | [S3] |
| Slot, router | measured sheet + 0.1 to 0.3 mm, test piece first | [P] |
| Laser gap | acrylic 0.07 mm at 1 mm to 0.2 at 8 mm. Plywood 0.12 to 0.25 | [S4], [S5] |
| Press fit, laser | overlap acrylic 0.025 to 0.05 mm, MDF 0.05 to 0.1 mm | [S6] |
| Hole and web, laser | at least the sheet thickness, sources go from 0.5 to 1.5 times | [S7], [S8] |
| Screw in MDF, face | 12 mm from the edge, 25 mm from the corner | [S9] |
| Screw in MDF, edge | 70 mm from the corner, pilot hole 85 to 95 % of the core diameter, 1 mm deeper than the screw | [S9] |
| Hole in acrylic | centre at least 1.5 hole diameters from the edge, better 2 | [S10] |
| Acrylic, heat | about 0.7 mm per metre and 10 °C | [S11], calculated |

## With a circular saw, a jigsaw and a drill

The accuracy comes from the guide, not from the saw. Design so that few cuts have to be exact, and so that errors end where nobody sees them.

| Point | Starting value | Origin |
|---|---|---|
| Saw cut | circular saw 1.6 to 2.8 mm, jigsaw about 1 to 1.5 mm. Measure yours in scrap | [P] |
| Along a rail or clamped batten | about 0.5 mm per cut, jigsaw free hand 1 to 2 mm | [P] |
| Panel cut by the shop | straight and square, often better than at home. Ask for all long cuts | [P] |
| Dowel | a third of the board, 6 mm for 18 mm. Up to half is given for solid wood | [S13], [S14] |
| Dowel hole in the face | 3 mm less deep than the board is thick | [S14] |
| Sag that the eye accepts | about 1/600 of the span (0.02 inch per foot), at most 1/240 | [S15], [S16] |
| Sag after years | count twice the calculated one for boards, three times for particle board and MDF. Sources disagree which of them creeps more | [P] |
| Cupboard that can tip | test it: all doors and drawers open and filled, a child of 27 kg pulling at the front. Anchor it to the wall all the same. The US rule begins at 27 inches (686 mm) of height | [S17] |

1. **Circular saw for straight cuts, jigsaw for curves and inside cuts only.** A design that needs a straight, visible jigsaw cut is wrong for these tools.
2. **Same size = same setting.** Both sides of a cupboard are cut together or against one stop. Equal matters more than exact.
3. **Hide the error.** A back in a rebate or set on behind, a front that overlaps or stands back by 2 to 3 mm, a shelf with air and edge strip. Never three edges flush in one corner.
4. **Tear-out** is on the side where the teeth come out: circular saw and jigsaw on top, table saw below. Visible side away from it, tape or a scrap board along the line.
5. **Square:** both diagonals equal before the glue sets. The back panel keeps it square for good.
6. **Order:** long cuts first, all equal widths with one setting, then lengths, then holes with a jig. `cut_list.py` shows it.
7. **Hold it.** Nothing is cut that one hand has to hold. Small parts stay on the strip until the last cut.

## What decides

1. **Measure the sheet.** 18 mm plywood is rarely 18.0. Make thickness a parameter that all slots follow.
2. **Grain along the load and along the length.** Never a narrow tongue with the grain across it, it snaps off. Mark the grain on every solid or veneered part.
3. **Let solid wood move across the grain.** Fix a wide board in the middle, guide it at the edges with slotted holes. Two boards glued with crossed grain over a large width crack or bow. Plywood and MDF hardly move in the plane.
4. **Load panels in their plane.** A shelf is weak flat and strong on edge: add a lip or a back panel. A thin back or a corner plate makes a frame stiff against racking. Wood creeps under constant load.
5. **Joints by slots that locate, glue or screws that hold.** Shoulders carry the load, not the screw. Edge glue on end grain or an MDF edge is weak: tongue, dowel or batten.
6. **Dogbones to the hidden side,** or round the tab instead of the slot. Laser cuts need none.
7. **Screws hold better in the face than in the edge** of plywood [S12] and split MDF edges. For parts that are opened often: barrel nuts, threaded inserts or through-bolts.
8. **Can the machine hold it?** Router: hold-down, tabs for small parts, one side per setup, cutter length above the depth. Laser: through cuts and engraving only, burnt edges, slight taper.
9. **Edges and moisture:** MDF edges drink and swell for good, seal them. Outdoors only suitable glue and wood, with covered end grain and a gap for drying.
10. **Acrylic cracks at notches and in stress.** Round inner corners, oversize holes with washers, no countersunk screws, no solvents on laser edges without annealing. Never laser PVC, it gives off corrosive toxic gas [P].

**Maker gets:** DXF at 1:1 with closed outlines, separate layers for through cut, pocket and engraving, sheet type and measured thickness, grain direction, cutter diameter or laser gap already included or not, visible side, edge treatment.

[S1] https://www.woodworkerssource.com/shop/move.html · [S2] https://issuu.com/nhla/docs/wood_handbook/84 · [S3] https://fablab.ruc.dk/more-elegant-cnc-dogbones · [S4] https://info.sculpteo.com/hubfs/Material%20comparisons/Laser%20cutting%20materials%20design%20guidelines.pdf
[S5] https://www.pololu.com/docs/0j24/all · [S6] https://medesign.seas.upenn.edu/index.php/Guides/LaserCuttingFits · [S7] https://sendcutsend.com/guidelines/density · [S8] https://proleantech.com/designing-for-laser-cutting/
[S9] https://mdf-info.eu/using-mdf/fixing/screwing (read) · [S10] https://www.acrylite.co/resources/knowledge-base/article/how-far-in-should-I-drill-a-hole-from-the-edge-of-acrylic-sheet
[S11] https://sg.misumi-ec.com/pdf/fa/2014/p2_963.pdf · [S12] https://repository.lsu.edu/agrnr_pubs/1423 · [S13] https://www.dictum.com/en/blog/tips-tricks/4-x-3-tips-for-dowelling-with-wooden-dowels · [S14] https://www.finewoodworking.com/project-guides/joinery/all-about-dowels-and-biscuits
[S15] https://woodbin.com/ref/shelf-sag-measurements/ · [S16] https://popularwoodworking.com/projects/aw-extra-3614-stronger-shelves · [S17] https://www.cpsc.gov/Business--Manufacturing/Business-Education/Business-Guidance/Clothing-Storage-Units
Read as search summaries except S9.
