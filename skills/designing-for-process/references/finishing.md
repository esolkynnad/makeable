# Finishing: what comes after the shape

**Think:** each later step adds or removes a skin, heats the part, or hangs it in a bath. It changes size, edges, threads and strength. Draw the part as it must be **before** the step, and write down the size
after it.

| Step | Size per surface | Watch | Origin |
|---|---|---|---|
| Grinding | leave 0.1 to 0.3 mm, more after hardening of long parts | needs a run-out groove at each shoulder | [P] |
| Wire EDM | inner radius = half the wire plus the spark gap, about 0.13 mm with 0.25 mm wire | only straight through cuts, needs a start hole | [S1] |
| Sinking EDM | electrode smaller by the spark gap | melted skin, 20 to 70 µm in one titanium study, fatigue about 30 % lower in another | [S2] |
| Case hardening | 0.1 to 1.5 mm deep, distorts, leave stock to grind | quenched from high heat | depth [S3] |
| Nitriding | 0.1 to 0.75 mm deep, about 495 to 565 °C, little distortion | grows a little, hard skin is thin, grind almost nothing | [S3] |
| Anodising, normal | film 5 to 25 µm, about a third of it grows outward | threads and fine fits get tight | film [P], growth [S4] |
| Hard anodising | film about 50 µm, half of it grows outward | edge radius 0.8 mm for 25 µm, 1.5 for 50, 2.3 for 75. Not on threads | [S5] |
| Zinc or nickel plating | 5 to 25 µm, thick at edges, thin in recesses. Chemical nickel is even | strong steel can become brittle | [P] |
| Hot-dip galvanising | mean at least 70 µm above 3 to 6 mm steel, 85 µm above that | bath at about 450 °C [P], bores and threads fill | [S6] |
| Powder coating | 60 to 120 µm | 175 to 205 °C for 10 to 20 minutes, thin in inner corners | [S7] |
| Wet paint | 30 to 100 µm | runs at sharp edges | [P] |

## What must be planned in the design

1. **Order of work.** Rough, stress relieve, finish, harden, grind, coat. Welding before coating. Write it on the drawing.
2. **State sizes before and after.** A bore loses twice the growth per surface. A 60° thread changes its pitch diameter by four times the growth per surface (geometry). Decide: allow for it, mask it, or cut it afterwards.
3. **Mask or recut:** threads, bearing seats, sealing and earthing faces. Coating insulates: plan a bare contact face.
4. **Edges need a radius,** for coating and for hardening. Coatings pull away from sharp edges or build up there. A chamfer is not enough for hard anodising [S5].
5. **Even sections for heat.** Thin beside thick, sharp inner corners, keyways and holes near an edge crack or bend in the quench. Oil or gas quench is milder than water. Hardening depth depends on steel and size.
6. **Drain and vent for every bath.** Closed hollows can explode in molten zinc. Vent at the highest and drain at the lowest point, from 10 mm, about 25 % of the diagonal of a hollow section. Overlaps above 100 cm² need a vent too [S8].
7. **Hanging point.** Each hung part gets a bare mark. Give it a hole or a hidden face, and check the weight.
8. **Strength changes.** Hard skins resist wear and pressure, but anodising, plating and EDM lower fatigue strength. Shot peening or removing the skin helps. Oven heat can soften hardened aluminium and glue.
9. **Brittle by hydrogen:** electroplated steel above about 390 HV is critical, the bolt standard ISO 4042 has its own rules from 360 HV [S9]. Use a coating without acid and current, or bake at once.
10. **Colour and look:** alloy, weld and casting skin show through anodising. Visible parts come from one batch, with an agreed sample.

**Supplier gets:** drawing with sizes before and after, material and condition, coating with standard, thickness and colour, masked faces, hanging points, visible faces, hardness with depth and place of test.

[S1] https://es.scribd.com/document/182064077/Complete-EDM-Handbook-5-pdf · [S2] https://www.czasopisma.pan.pl//Content/113612/PDF/AMM-2019-4-43-Xaviar.pdf · https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12072793/
[S3] https://www.totalmateria.com/articles/gas-nitriding · https://www.xometry.com/resources/materials/nitriding/ · [S4] https://www.anodizing.org/anodized-aluminum-faq/
[S5] https://www.nasa.gov/wp-content/uploads/2023/03/prc-5006-current.pdf (read) · [S6] https://www.wedge-galv.co.uk/wp-content/uploads/2024/10/4b-HDG-to-EN-1461-2024.pdf
[S7] https://yijinsolution.com/surface-finish/powder-coat-thickness/ (read) · [S8] https://gaa.com.au/venting-draining-guide/ (read) · [S9] https://webstore.ansi.org/preview-pages/ISO/preview_ISO+4042-2022.pdf (contents page only)
S1 to S4 and S6 read as search summaries.
