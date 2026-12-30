# Fibre composites: laminates and sandwich panels

**Think:** you build the material while you build the part. Dry or wet cloth is laid on one tool side, layer by layer. It is strong only along the fibres, weak between the layers, and there is no
yielding before it breaks.

| Point | Starting value | Origin |
|---|---|---|
| Layup | symmetric to the middle and balanced (as many +45 as -45), or it curls and twists | [S1] |
| Each direction 0, 45, -45, 90 | at least about 10 % of the plies | [S1] |
| Same direction in a row | at most 3 to 4 plies | [S1], [S2] |
| Outer plies | plus and minus 45 degrees, against impact and splitting | [S1], [S2] |
| Thickness change | slope 1 to 20 along the load, 1 to 10 across it. At most 2 plies end at one place, outer plies run through | [S2], [S3] |
| Draft | 2 to 3 degrees, more is easier | [S4] |
| Inner radius | at least 3 mm and not below the laminate thickness, more for loaded corners | [P] |
| Bolt hole to edge | 3 diameters in the load direction, otherwise 2.5 | [S2] |
| Bolt distance | 4 diameters | [S2], summary |
| Countersink | at most 70 % of the laminate thickness | [S2] |
| Core edge | slope of 20 to 30 degrees down to solid laminate | [S2] |

## What decides

1. **Draw the load paths first, then the plies.** Tension and bending: fibres at 0. Shear and torsion: plus and minus 45. Use a quasi-isotropic layup only where the direction is unknown or bolts sit.
2. **One tool side is smooth and exact,** the other is rough and varies in thickness. Put fits and visible faces on the tool side. Two smooth sides need a closed mould.
3. **Can cloth lie there?** Fabric drapes over gentle double curves and wrinkles or bridges in tight ones. Soften the shape, cut darts, or split the part.
4. **Bent corners open under load** and split between the layers. Large radius, and a load that closes the corner rather than opening it.
5. **Stiff and light: sandwich.** Skins carry tension and compression, the core carries shear and keeps the distance. Check skin wrinkling, core shear and local crushing, not only bending.
6. **Never bring a point load into a core.** Replace the core there with a solid block, potting compound or a bonded insert through both skins [S5]. A screw tightened on foam crushes it.
7. **Close every edge:** taper to solid laminate, edge profile or filled rim. An open core drinks water and splits.
8. **Glue rather than bolt:** large area, shear, tapered ends, roughened and clean surface. If it must be bolted, thicken locally, large washers, no thread in the laminate.
9. **Carbon beside aluminium corrodes the aluminium** as soon as moisture joins them. Separate with a glass ply, a sealed film of glue or a plastic sleeve, and use titanium or suitable stainless fasteners [S6], fasteners [P].
10. **Heat and failure:** the resin sets the temperature limit, not the fibre. Count with strain limits and a higher safety factor, because damage inside is not visible. Trim edges are sharp and the dust is harmful.

**Maker gets:** tool-side surface as STEP, ply book with order, direction and outline of each ply, reference direction on the part, fibre, resin and cure, core with inserts, trim line, faces with tolerance.

[S1] https://www.polyu.edu.hk/aae/AAEVirtualLab/modules/composite-laminates/design.html (read, a teaching page)
[S2] https://abbottaerospace.com/?p=55173 (read, summary of MIL-HDBK-17F) · [S3] https://www.scribd.com/doc/183644959/Excellent-Book-Composites-pdf (search summary)
[S4] https://formlabs.com/global/support/Composite-part-manufacturing/ · https://easycomposites.co.uk/learning/CAD-techniques-for-composite-mould-design (search summaries)
[S5] https://www.cambridge.org/core/product/F17A4E995673EFA7F8556E45A69FF90C/core-reader (search summary) · [S6] https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8927304/ (search summary)
