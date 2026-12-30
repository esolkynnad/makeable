# Fits and tolerances for FDM

## 1. Principle

- Each part has its own tolerance. The gap has to absorb both.
- Tolerance grows with size, but not in proportion: i = 0.45 · ∛D + 0.001 · D (µm, D in mm), ISO 286-1.
- Small sizes have a floor from nozzle and printer: about ±0.1 mm. FDM reaches roughly IT9 to IT14. The table uses **IT12**.

## 2. Gap table, total in diameter or width

Anchor: 60 mm with 0.5 loose and 0.3 snug, a house value. The rest is scaled with IT12.

| Size mm | Tolerance per part | Loose | really possible | Snug | really possible |
|---|---|---|---|---|---|
| 0–18 | ±0.10 | 0.35 | 0.15–0.55 | 0.20 | 0.00–0.40 |
| 18–30 | ±0.10 | 0.35 | 0.14–0.56 | 0.20 | -0.01–0.41 |
| 30–50 | ±0.12 | 0.40 | 0.15–0.65 | 0.25 | 0.00–0.50 |
| 50–80 | ±0.15 | 0.50 | 0.20–0.80 | 0.30 | 0.00–0.60 |
| 80–120 | ±0.17 | 0.60 | 0.25–0.95 | 0.35 | 0.00–0.70 |
| 120–180 | ±0.20 | 0.65 | 0.25–1.05 | 0.40 | 0.00–0.80 |
| 180–250 | ±0.23 | 0.75 | 0.29–1.21 | 0.45 | -0.01–0.91 |
| 250–315 | ±0.26 | 0.85 | 0.33–1.37 | 0.50 | -0.02–1.02 |
| 315–400 | ±0.28 | 0.95 | 0.38–1.52 | 0.55 | -0.02–1.12 |

- **Loose** has air even in the worst case. **Snug** varies from zero to twice the gap, so it never clamps reliably without an absorber.
- Other sizes and printers: `fit.py <size> [factor]`. The table holds for X and Y and for parts printed separately.
- Print-in-place joints need more.

**One inaccurate printer, measured by trial** (older Bowden machine, PLA): a ring in a groove jammed at 0.3 and was loose at 1.0. A gear on an 18 mm hub jammed at 0.4, was stiff at 0.8 and ran at
1.4. For such printers use factor 2, and 1.2 to 1.3 mm for rotating parts from 15 mm. Do not carry these values over to an accurate printer.

## 3. Shrinkage, linear

| PLA | PETG | ASA | ABS | PA12 | PC, TPU |
|---|---|---|---|---|---|
| 0.3–0.5 % | 0.2–1.0 % | 0.4–0.7 % | 0.7–1.6 % | 0.7–2.0 % | measure |

Sources vary widely. Compensate in the slicer per filament, not in CAD. It cancels out between two parts of the same material and counts fully against wood or metal.
Thermal expansion of long parts: about 0.07 mm per 100 mm and 10 K.

## 4. Absorbing tolerance

1. Crush ribs instead of a full-surface press fit
2. Flexing elements: snap arms, slotted sleeves
3. Cone or 45° seat: centres itself and closes the visible gap
4. Slot: one round hole as reference, the others slotted
5. One feature locates per direction, air everywhere else
6. Collar or shadow gap hides the rest
7. Short contact faces with relief between them
8. Tolerance chain: worst case = sum, usual case = root of the sum of squares

## 5. Lead-in

- Every joint has one, best on both parts. 15 to 30° to the joint axis for easy insertion, 45° where space is short.
- Width at least 1 mm per side, from 50 mm size 1.5 to 2 mm. On walls below 3 mm at most a third of the wall.
- The tip has to be smaller than the hole even in the worst case, plus the offset of the hand.
- Centre first, then clamp or snap. With several pins, make one longer.

## 6. Measure your printer

Print sizes 10, 30 and 60 mm, one hole and one pin each, three times. Measure X and Y. Note printer, material, nozzle, layer, size, hole, pin and the gap that felt right. Those values replace the table.

## Sources

- ISO 286-1: https://en.wikipedia.org/wiki/IT_Grade
- Gebre 2026, University of Trento, excerpt: https://iris.unitn.it/retrieve/aaecc8a0-0420-472b-9a40-4d43d7df5e0b/
- Shrinkage: https://www.3dsourced.com/guides/3d-print-shrinkage-pla-abs-petg/
- Hole compensation: https://wiki.bambulab.com/en/knowledge-sharing/3d-prints-shrinkage
