---
name: choosing-materials
description: Use when a physical part needs a material, when nobody has said what it is made of, when someone asks which steel, stainless, aluminium, brass, titanium, plastic, rubber or laminate fits, wants a part lighter, stiffer, stronger, tougher, heat resistant, food safe, weatherproof or cheaper, asks for density, Young's modulus, yield strength or service temperature, wants a replacement or an EN, DIN, AISI or ASTM equivalent, pairs two materials by sliding, screwing or gluing, or when a part rusts, creeps, cracks, wears, seizes or gets loose.
---

# Choosing materials

Material, process and shape are one decision. A material that cannot be made into the shape is no candidate, and a shape made for another material wastes this one. **Start from what the part must do,
not from what is familiar or lying around.** Stock on hand is a good reason only after the function is met.

**Short cut:** a filament print for indoors, light load, below 60 °C: PETG. PLA if nothing loads it for long and it stays cool. Soft or gripping: TPU. Outside in the sun: ASA. Say it in one sentence and go on, the rest of this skill is for everything else.

## 1. From function to property

Write down what the part must do and what would end its life. Each answer points to a property. Two or three of them decide, the rest are limits to meet.

| The part must | Look at | Common mistake |
|---|---|---|
| not deflect | Young's modulus, and first the shape | A stronger grade is not stiffer: all steels are near 210 GPa, all aluminium near 70 |
| not bend for good | yield strength Rp0.2 in the condition you buy | Using the tensile strength, or the value of another condition |
| survive shock, drop, cold | elongation, notch impact, lowest temperature | Highest strength chosen, brittle at the notch |
| survive many load cycles | fatigue strength, surface, notches, welds | Static value used. A weld takes away most of what a strong grade offers |
| hold load for months | creep, relaxation, long-term modulus | Short-term plastic value used |
| stand heat | continuous temperature under load | Melting point or short-term value used |
| slide or resist wear | pair, hardness, pressure times speed, lubrication | Only one side chosen |
| live outside, wet, in chemicals | corrosion in this medium, UV, crevices, what it touches | "Stainless" taken as "never rusts" |
| conduct or insulate | conductivity, tracking resistance, heat path | Carbon fibre taken as an insulator |
| touch food or skin | approval of this exact grade, smooth surface, cleaning | "PETG is food safe" said of a printed part with grooves |
| be cheap and quick to get | stock size, waste, machining time, minimum order | Price per kilogram compared instead of price per finished part |

## 2. Light parts: compare with an index, not with one value

For equal function the lightest material has the highest index. E = modulus, S = usable strength, r = density.

| Loaded as | Light and stiff | Light and strong |
|---|---|---|
| tie in tension | E / r | S / r |
| beam in bending, section free to grow both ways | E^(1/2) / r | S^(2/3) / r |
| plate or beam of fixed width, thickness free | E^(1/3) / r | S^(1/2) / r |

| Stiffness index, GPa and g/cm3 | Tie | Beam | Plate |
|---|---|---|---|
| Steel, 210, 7.85 | 26.8 | 1.8 | 0.76 |
| Titanium grade 5, 114, 4.45 | 25.6 | 2.4 | 1.1 |
| Aluminium, 70, 2.70 | 25.9 | 3.1 | 1.5 |
| PC, 2.2, 1.19 | 1.8 | 1.2 | 1.1 |

In pure tension the metals are equal. In bending the light one wins, **if the space for a thicker section is there**. When space is fixed, only E counts and steel wins. Ribs, flanges and closed
sections usually bring more than a change of material: see `principles.md` of `makeable:designing-parts`.

## 3. Procedure

1. **Limits first.** Temperature, medium, UV, food, electricity, size, quantity, process. Strike out what fails one. This leaves few.
2. **Rank the rest** by the index or property that decides. Compare two or three from different classes, for example sheet steel, aluminium and glass-filled plastic, each with its own shape and process.
3. **Check the pairs** in section 4: everything it touches, screws included.
4. **Take the ordinary one** when two are close: common grade, common size, known supplier.
5. **Calculate with the minimum for your condition and thickness**, then add the safety factor. A typical value is not a minimum.

Values: `references/metals.md`, `references/plastics.md`. How each process shapes the part: `makeable:designing-for-process` and `makeable:designing-for-fdm`.

## 4. Pairs that go wrong

| Pair | What happens | Answer |
|---|---|---|
| Noble and less noble metal, wet | Galvanic corrosion eats the less noble one, fast if it is the small one. Steel screws in a large stainless plate are bad, stainless screws in a large aluminium plate are milder [P] | insulate, coat the noble side too, keep water out, similar metals |
| Same soft metal on itself | Galling. Stainless on stainless threads seize [S1] | different grade or hardness, lubricant, coating, bush |
| Screw clamping plastic | Plastic creeps, preload is gone in weeks | metal sleeve or insert, large washer, shoulder screw, spring element |
| Metal and plastic fixed together | Plastic grows 3 to 10 times as much. POM on aluminium, 100 mm, 40 K: about 0.4 mm | one fixed point, slots for the rest, soft joint |
| Amorphous plastic with stress and solvent | PC, PMMA, ABS, PS crack from ketones, aromatics, esters [S2], many cleaners and threadlockers [P] | semi-crystalline plastic, low stress, no sharp corners, test with the real medium |
| Very hard steel, plated or pickled | Hydrogen embrittlement: breaks hours later without warning. Classes 10.9 and 12.9. The limit differs by source: 320 HV [S3], or 360 and 390 HV in the bolt standard, see `finishing.md` of `makeable:designing-for-process` | zinc flake or mechanical coating, class 8.8, baking only as a second line |

## 5. Ask when it is not known, and state it in the result

**Ask:** load and how long it acts, lowest and highest temperature, inside, outside or salt, media and cleaners, contact with food or skin, neighbours, quantity, process or machines at hand, what is in stock.

**State:** standard designation with number, **condition**, semi-finished form and size, surface, and the reason in one sentence. Not "aluminium" but `EN AW-6082 T651 (3.2315), plate 12 mm, EN 485-2, anodised`.
Not "nylon" but `PA66 natural, extruded rod 40 mm, conditioned`. Then the value used with its origin, the runner-up and why it lost, and what is not checked.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "Take a stronger steel, then it bends less" | Same modulus, same deflection. Change the shape |
| "The table says 50 MPa" | For which condition, thickness, temperature, direction and time? |
| "The equivalent grade is the same" | Equivalents are similar. Compare limits before replacing |
| "Aluminium 7075 is the best aluminium" | Strong, but not for fusion welding and weak against corrosion |
| "Same part, now in plastic" | A hundred times less stiff. It needs another shape |

[S1] https://assda.asn.au/publications/technical-faqs/galling-and-its-control
[S2] https://www.rablighting.com/downloads/resources/damaging_chemical_list/damaging-chemical-list.pdf (polycarbonate: ketones, esters, aromatics)
[S3] https://www.wuerth-industrie.com/web/en/wuerthindustrie/technikportal/technische_informationen___tools/oberflaechen/wasserstoffversproedung/wasserstoffversproedung.php
[S1] and [S2] read as search summaries. **[P]** general engineering knowledge, not taken from a source here. The indices are textbook forms (Ashby), their values calculated.
