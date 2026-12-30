# Plastics, rubber, laminates

**Guide values for a first design. The data sheet of the actual grade wins.** Density g/cm3, E and strength in MPa, elongation at break in %, temperature in degrees C.

**All values are short-term at room temperature.** A part in use sees less:

| Influence | Effect | Rule for a first design [P] |
|---|---|---|
| Time | It creeps and relaxes. Screws, clips and press fits lose force | long-term E = a third to a half of the short one, sustained stress at most a quarter of the strength. PMMA sheet: 72 to 80 short-term, 5 to 10 allowed [S3] |
| Temperature | E falls long before softening | take E at the highest service temperature. "Continuous" means ageing without real load |
| Moisture | PA swells and softens. Saturated: PA6 9.5 %, PA66 8.5 %, PA12 1.5 % water [S1] | PA6, PA66 in room air: about half the dry E. Fits in PA12, POM or PET instead |
| Layers | Printed parts are weak across the layers and hold less than moulded ones | PETG HF 34 along, 23 across [S5]. Use the lower value when load crosses layers |
| Glass fibre | Stiff and strong along the flow, weaker across, warps | halve the gain when the direction is not known |
| Notch | Sharp inner corners crack parts that calculate well | radius at least half the wall |

## 1. Common plastics, values

| Material | Density | E | Strength | Elongation | Continuous | Origin |
|---|---|---|---|---|---|---|
| PLA, printed | 1.24 | 2680 flat, 2160 across layers | 39, 35 | 12, 8 | 50, less under load P | [S4] |
| PETG HF, printed | 1.28 | 1810, 1540 | 34, 23 | 9, 5 | 60 to 70 P | [S5] |
| ASA, printed | 1.05 P | 2450, 2120 | 37, 31 | low | 80 to 90 P | [S6] |
| ABS, extruded | 1.04 | 1700 | 32 | 49 | 75 | [S1] |
| PC, extruded | 1.19 | 2200 | 69 | 90 | 120 | [S1] |
| PC/ABS, moulded | 1.15 | 2300 | 55 | 50 and more | 90 | [P] |
| PP | 0.91 | 1600 [S1] | 30 | 70 and more | 100 [S1] | [P] |
| PE-HD | 0.96 | 1000 [S1] | 25 | over 100 | 90 [S1] | [P] |
| PE-UHMW | 0.93 | 700 | 19 yield | over 50 P | 80 | [S2] |
| PMMA, cast and extruded | 1.19 | 3300 | 80, 72 | 5.5, 4.5 | 80, 70 | [S3] |
| PVC-U | 1.40 | 3000 | 55 | 20 to 50 | 60 | [P] |
| PS, HIPS | 1.05 | 3200, 1800 | 45, 22 | 2, 40 | 70 | [P] |

## 2. Engineering plastics, values

Extruded stock, machined test pieces, natural grades. Strength is the yield value.

| Material | Density | E | Strength | Elongation | Continuous | Origin |
|---|---|---|---|---|---|---|
| POM-C | 1.41 | 2800 | 67 | 32 | 100 | [S1] |
| PA6 | 1.14 | 3300 | 78 | 130 | 100 | [S1] |
| PA66 | 1.15 | 3500 | 84 | 70 | 100 | [S1] |
| PA12 | 1.02 | 1800 | 54 | 200 | 110 | [S1] |
| PA12, powder bed printed | 1.0 | 1650 | 48 | 15 to 20 | 80 to 100 | [P] |
| PA66-GF30, extruded | 1.34 | 5500 | 91 | 14 | 110 | [S1] |
| PA6-GF30, moulded, dry | 1.36 | 9500 | 175 | 3 | 110 | [P] |
| PA6-GF30, moulded, conditioned | 1.36 | 6000 | 110 | 5 | 110 | [P] |
| PBT, moulded | 1.31 | 2500 | 55 | 50 and more | 110 | [P] |
| PET | 1.39 | 3300 | 91 | 14 | 110 | [S1] |
| PPS | 1.36 | 4100 | 100 | 4 | 230 | [S1] |
| PEEK | 1.31 | 4200 | 116 | 15 | 260 | [S1] |
| PTFE | 2.15 [S1] | 700 [S1] | 20 to 25 | over 200 | 260 [S1] | [P] |

The same name covers very different sheets: PA6-GF30 moulded and PA66-GF30 extruded differ by nearly a factor of two.

## 3. Use

Glue: "special" means primer, plasma or a special adhesive. UV: "black" means only with carbon black or a stabiliser. All [P].

| Material | Machines | Glues | UV, media | Typical | Watch out |
|---|---|---|---|---|---|
| PLA | melts | good | poor outside, ages warm and wet | prototypes, jigs | creeps, no car, no sun |
| PETG | fair | fair | fair UV, good against water | functional prints | scratches, moderate stiffness |
| ABS | good | very good, solvent | poor UV | housings | solvents and fats under stress crack it |
| ASA | good | very good, solvent | very good UV | outdoor housings | same solvents as ABS |
| PC | good | good | yellows, hates alkali and solvents | guards, impact parts | stress cracks, notch sensitive |
| PC/ABS | good | good | poor UV | tough housings | solvents, hot wet climate |
| PP | fair | special | black, excellent chemically | hinges, tanks, clips | brittle below about 0, creeps |
| PE-HD | fair | special, weld it | black, excellent chemically | tanks, boards | soft, large expansion |
| PE-UHMW | good | special | black, excellent chemically | wear strips, slides | hard to hold tight tolerances |
| POM | excellent | special | black, not for strong acids or chlorine | gears, bushes, clips | glue fails, burns almost unseen with toxic gas |
| PA6, PA66 | good dry | fair | black, not for acids | gears, brackets, ties | size and stiffness change with moisture |
| PA12 | good | fair | black, good fuel resistance | lines, printed parts | costs more |
| PA-GF | good, wears tools | fair | black, not for acids | loaded brackets | warps, scrapes soft partners |
| PMMA | very good | very good | excellent UV | windows, light guides | brittle, cracks at screws and with alcohol |
| PVC-U | good | very good, solvent | good, very good acids | pipes, chemical parts | corrosive gas when burned or laser cut |
| PS, HIPS | fair | very good | poor | packaging, models | brittle, solvents |
| PBT | good | fair | black, hates hot water | connectors | warps with glass |
| PET | very good | fair | black, hates hot water and alkali | precise sliding parts | brittle at notches |
| PPS | good | fair | excellent media, poor UV | hot chemical and electrical parts | brittle |
| PEEK | good | fair | excellent media, poor UV | hot, loaded, sterile parts | price |
| PTFE | good | special, etched | excellent | seals, slides | cold flow, never as loaded structure |

## 4. Which process suits

| Material | Filament | Powder bed | Injection | Extruded stock to machine | Thermoforming |
|---|---|---|---|---|---|
| PLA | very good | no | rare | no | possible |
| PETG | very good | no | possible | sheet | very good |
| ABS | closed warm chamber | no | very good | yes | very good |
| ASA | closed chamber | no | very good | rare | as cover layer |
| PC, PC/ABS | hot closed chamber | rare | very good | yes | PC dried first |
| PP | hard, warps, sticks badly | yes | very good, thin hinges | yes | possible |
| PE-HD | hard | rare | very good | yes | possible |
| PE-UHMW | no | no | no, pressed and machined | very good | no |
| POM | hard, warps | rare | very good | very good | no |
| PA6, PA66 | dry filament, better with fibre | PA6 possible | very good | very good | rare |
| PA12 | good, dry | standard material | very good | yes | rare |
| PMMA | rare | rare | very good | very good | very good |
| PVC-U | no, corrosive gas | no | possible | very good | very good |
| PS, HIPS | HIPS good | rare | very good | sheet | very good |
| PBT, PET | special grades | PBT possible | very good | very good | PET-A, PETG |
| PPS, PEEK | high-temperature machine | special | hot mould | very good | no |
| PTFE | no | no | no, pressed and sintered | very good | no |
| TPU | good, slow | yes | very good | rare | film |

For resin printing read the sheet of the exact resin: many are brittle and age in light.

## 5. Rubber and soft plastics

Choose by medium first, then temperature, then hardness. Values [P].

| Material | Density | Hardness, Shore A | Temperature | Good | Bad |
|---|---|---|---|---|---|
| TPU | 1.2 | 60 to 98 | -30 to 80 | wear, tear, oil | hot water, some grades UV |
| TPE-S (SEBS) | 0.9 to 1.2 | 20 to 90 | -40 to 80 | soft grips moulded onto PP | oil, heat, creeps |
| Silicone, VMQ | 1.1 to 1.3 | 20 to 80 | -50 to 200 | heat, cold, UV, food grades | tears easily, fuel, steam under pressure |
| EPDM | 1.1 to 1.3 | 40 to 90 | -40 to 120 | weather, ozone, water, steam | mineral oil, grease, fuel |
| NBR | 1.2 to 1.4 | 40 to 90 | -30 to 100 | mineral oil, grease, fuel | ozone, sun, weather |

Rubber is nearly incompressible: give it room to bulge. O-ring squeeze about 15 to 25 % static, groove from the seal maker's table.

## 6. Laminates

Values along the sheet. Across the thickness only the resin holds, so it is weak against peeling and splitting.

| Material | Density | E | Strength | Continuous | Origin |
|---|---|---|---|---|---|
| Glass epoxy, EP GC 202, FR-4 | 1.90 | 24000 bending | bending 540 typical, 340 minimum | 130 | [S7] [S8] |
| Carbon epoxy, balanced layers | 1.55 | 45000 to 60000 | tension 400 to 600 | 80 to 120, by resin | [P] |
| Carbon epoxy, one direction, along | 1.55 | 120000 to 140000 | tension 1500 and more | 80 to 120, by resin | [P] |
| Phenolic cotton, PF CC 201, Hgw 2082 | 1.35 to 1.40 | 7000 | bending 100 | 110 | [P] |

| Material | Machines | Typical | Watch out |
|---|---|---|---|
| Glass epoxy | carbide or diamond only | insulating plates, circuit boards | dust harms lungs, no bending |
| Carbon epoxy | diamond, or cut by water jet | light stiff plates, tubes | conducts and corrodes aluminium: insulate. Breaks without warning. Bolts need washers and edge distance |
| Phenolic cotton | very good | gears, slides, insulators | takes up water and swells |

## Sources

[S1] Ensinger, Engineering plastics, the manual, material standard values, https://www.ensingerplastics.com/en-us/-/media/ensinger/files/document-teaser-files/brochures/shapes/engineering-plastics-manual-english.ashx (guide values by the maker, not minimums)
[S2] https://www.ensingerplastics.com/en-sg/shapes/polyethylene-tecafine-pe-1000-natural (search summary)
[S3] PLEXIGLAS GS and XT, 211-1, https://www.voskunststoffen.nl/files/166151/datasheet%20plexiglas%20XT%20GS.pdf
[S4] https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf
[S5] PETG HF sheet, https://botland.com.pl/img/art/inne/25540_karta_produktu.pdf
[S6] https://polyalkemi.no/wp-content/uploads/2024/01/Bambu_ASA_Technical_Data_Sheet.pdf (search summary)
[S7] https://www.roechling.com/fileadmin/assets/Durostone%C2%AE%20EPF%20S3%20%E2%80%93%20Technisches%20Datenblatt%20(DE).pdf (typical values, search summary)
[S8] https://thegundcompany.com/wp-content/uploads/2024/03/NEMA-FR4-Glass-Epoxy-Laminate-by-The-Gund-Co.pdf (minimum and temperature, search summary)
[P] Common values from general knowledge, not checked here. "P" inside a sourced row marks a single such value, and a mark inside a [P] row marks a single sourced one.
