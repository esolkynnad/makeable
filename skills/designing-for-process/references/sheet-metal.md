# Sheet metal: cut, bend, join

**Think:** one flat piece of one thickness that becomes stiff by folding. First the flat pattern, then the part.

| Point | Starting value (t = thickness) | Origin |
|---|---|---|
| Inner bend radius | 1 t. Soft steel and stainless down to about 0.5 to 1 t, soft aluminium 1 t, hard aluminium such as 6061-T6 or 6082-T6 from 3 t or it cracks | [P] |
| One radius for the whole part | no tool change | [P] |
| Shortest flange, outside | 4 t, below that the sheet falls into the die | [S1] |
| Edge of a hole to the bend | 3 t plus bend radius, otherwise it becomes oval | [S2] |
| Smallest hole | 1 t, hard materials 2 t | [S2] |
| Relief cut where a bend ends inside an edge | width 1 t, depth at least 1.5 t | [S1] |
| Neutral line, K | 0.25 to 0.5, often 0.40 to 0.45 for air bending | [S1], [P] |
| Bend angle | plus or minus 1 degree, distance across a bend plus or minus 0.2 to 0.5 mm, errors add up from bend to bend | [P] |

**Flat length** = straight parts + for each bend `angle in rad x (radius + K x t)`.

## What decides

1. **Does it unfold?** No overlap in the flat pattern, no closed ring from one piece.
2. **Does it fit into the press brake?** Go through the bends one by one: the part swings up and must not hit the punch, the ram or itself. Narrow deep U shapes and boxes with inward flanges are
   critical. Bend from the outside to the inside where possible. Write down the bend order.
3. **Bend across the rolling direction** when the radius is tight.
4. **Stiffness by folding:** edge flanges, beads, a cross-bend. A plain flat strip bent at right angles is the weakest thing you can make.
   A curved flange has to stretch or shrink: only shallow curves, notches, or a deep-drawing tool.
5. **Flat ends are cut, not bent.** The outline of the flat pattern is free: laser cutting gives any curve for the same price. Use that for taper and shape.
6. **Edges are sharp.** Break them all, hem the ones a hand touches.
7. **Threads** in thin sheet: press nut, rivet nut or an extruded hole. A tapped hole needs about one screw diameter of thread.
8. **Surface:** powder coating adds about 0.1 mm per side and needs a hanging point and a masked thread. Galvanised sheet: the cut edge is bare.

**Supplier gets:** DXF of the flat pattern with bend lines, STEP of the bent part, thickness, material, inner radius, bend directions, visible side.

[S1] https://www.pcbway.com/blog/Bending/Sheet_Metal_Bending_Design_Guidelines_cbefb6cf.html · https://protolabs.com/services/sheet-metal-fabrication/design-guidelines
[S2] https://www.thefabricator.com/article/bending/design-tips-for-sheet-metal-bend-relief-small-holes-hole-distortion-near-bends-and-minimum-flange-widths
Read as search summaries, not in full.
