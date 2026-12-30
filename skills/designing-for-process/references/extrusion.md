# Extrusion: aluminium and plastic profiles

**Think:** a hot material is pushed through a hole in a steel plate, and the hole is the cross-section. Everything along the length is free, everything across it costs a cut. A slot in the profile is a
thin steel tongue in the die, a closed chamber is a steel core held by bridges.

| Point | Starting value | Origin |
|---|---|---|
| Thinnest wall, 6060 and 6063, open section | about 1.0 mm at 55 mm circumscribing circle, 1.9 at 100, 2.8 at 200 | [S1], read from a graph |
| Thinnest wall, hollow section | about 1.5 mm at 50 mm circle, 2.2 at 100, 3.5 at 200 | [S1], read from a graph |
| Harder alloys such as 6005A, 6061, 6082 | the values above times 1.25 | [S1] |
| Below 1.2 mm | small special presses only | [S1] |
| Neighbouring walls | thickness ratio below 2 to 1, transition with a radius | [S1] |
| Slot, tongue ratio = enclosed area / gap² | up to 3. Lower if the gap is below 3 mm, a little higher in 6060 | [S1] |
| Corners | radius 0.5 to 1 mm, no knife edges | [S1], [S2] |
| Circumscribing circle | below about 200 mm is clearly cheaper, large presses go up to about 375 mm or more | [S3], [S1] |
| Screw channel, bore / opening | No. 6: 3.2 / 2.0 mm, No. 8: 3.7 / 2.3, No. 10: 4.3 / 2.8, No. 14: 5.6 / 3.3 | [S1] |
| Plastic wall tolerance | plus or minus 0.25 mm up to 2 mm wall, 0.38 at 3.2 to 5 mm | [S4] |

## What decides

1. **Constant section?** If more than a few places along the length differ, compare with sheet metal or milling. Every hole, notch and mitre is a later step.
2. **Look for a stock profile first.** An own die pays from some hundred kilograms or a few hundred metres [P]. Ask for the minimum run.
3. **Open, half open or closed:** cost rises in this order. Close a chamber only for torsion, a sealed duct or a clean outside. Two open profiles that snap together can replace one hollow.
4. **Put material far from the neutral axis:** flanges and corner bulbs outside, thin webs inside. The section is free, so use it. Check torsion separately: an open section is weak in it.
5. **Draw the die in your head.** Each deep slot is a cantilever of steel. Widen the opening, reduce the enclosed area, make it symmetrical.
6. **Build in what saves later work:** screw channels, nut slots, hinges, snap edges, a V groove as a drill guide, stops for the next part.
7. **Screw channel:** open, not a closed tube. An opening leaves the die strong and costs little pull-out strength [S1]. The screw runs along the profile, the end face must be cut square.
8. **Measure across metal, not across gaps.** Dimensions over an opening vary more [S1]. Put fits where they can be milled, with a flat to clamp on.
9. **Welding softens** 6000 alloys in T6 near the seam [P]. Prefer screws, corner cleats, glue or crimping, or count with the soft value.
10. **Plastic:** even walls matter more, because thick places cool last and bend the profile. No hollow inside a hollow [S4]. It creeps and expands several times more than metal: long parts need a sliding fixing.

**Supplier gets:** DXF of the section with wall, radii and circumscribing circle, visible faces, alloy and temper or plastic grade, cut length with tolerance, drawing of the machining, surface, quantity in
metres. Tolerance standards for aluminium: EN 755-9, precision profiles EN 12020-2.

[S1] https://aluminium.org.au/wp-content/uploads/2024/01/Aluminium-Extrusion-Manual-Dec23.pdf (sections read directly)
[S2] https://www.shapesbyhydro.com/en/industries/extrusion-quick-guide-for-designing-with-aluminium/ · [S3] https://aec.org/key-design-considerations
[S4] https://lakelandplastics.com/plastic-extrusion-design-guide-for-engineers/ · https://cooperstandard.com/node/618 (search summaries)
