---
name: calculating-parts
description: Use when a part has to hold, bend little, not tip over or stay screwed on, when someone asks how thick, how strong, how many screws, which safety factor or whether it will break, before a concept is approved and again on the finished model, and before starting FEA.
---

# Calculating parts

A number decides, not the feeling that it looks solid. **First by hand, then with a computer.** The hand calculation takes five minutes, shows which size matters, and tells you later whether the FEA is nonsense.

## 1. Which loads?

| Case | How to find it |
|---|---|
| **Every day** | weight of the thing x 9.81, motion, spring, pressure |
| **By mistake** | somebody leans, pulls, drops it. Small things at a desk 50 N from above, if fixed also sideways. What stands loose tips or slides first, so sideways ask `calc.py tip`, a handle 200 N, something a person can stand or sit on 1500 N [P] |
| **For years** | the everyday load again, but with creep (plastic) or a million repeats (metal) |
| **Making and mounting** | clamping, demoulding, a screw tightened too far. Often the largest of all |

Choose the worst point and direction, not the friendly one. Sideways is forgotten most often. Say every load with its number to the person, it is an assumption.

## 2. What may fail?

Go through all of them, one line each. Only then calculate the two or three that are close.

| Failure | Question | Tool |
|---|---|---|
| Breaks or bends for good | stress at the root, in the notch, across the layers | `calc.py section`, `calc.py beam` |
| Too soft | deflection at the tip. Holding is rarely the problem in plastic, bending is | `calc.py beam` |
| Tips or slides | empty, loaded, half loaded, pushed at the top | `calc.py tip` |
| Screw pulls out | levers make the pull larger than the load | `calc.py screws` |
| Buckles | thin and long under pressure: Euler, pi2 x E x I / length2, both ends hinged | by hand |
| Creeps | plastic under lasting load: use the long-term modulus, about a third to a half of the short one [P] | beam again |
| Tires | repeated load: far below the static limit, notches count fully | data of the material |
| Loosens, wears, gets hot | vibration, rubbing, motor or lamp nearby | by hand, `makeable:choosing-materials` |

```
uv run "${CLAUDE_SKILL_DIR}/scripts/calc.py" section part.stl --at 0,0,20 --normal 0,0,1
uv run "${CLAUDE_SKILL_DIR}/scripts/calc.py" beam --load 50 --length 60 --E 1700 --limit 45 --IW 360,120 --notch 1.5
uv run "${CLAUDE_SKILL_DIR}/scripts/calc.py" path --load 0,0,-50@0,0,206 --E 1810 --limit 34 0,20,206:70x4 0,40,200:70x4 0,72,30:70x4 0,65,6:70x4 0,30,2:70x4
uv run "${CLAUDE_SKILL_DIR}/scripts/calc.py" tip --mass 0.15@0,5 --mass 0.35@15,180 --feet -60,60 --push-at 200
uv run "${CLAUDE_SKILL_DIR}/scripts/calc.py" screws --pull 50@60 --edge -10 --screw 5 --screw 30
```

Limits and moduli: tables in `makeable:choosing-materials`, printed plastics too, with values along and across the layers. With infill the part is weaker and softer: `calc.py section ... --wall 1.6 --infill 0.15`.

## Where does it give way? Ask before you change anything

A part never bends evenly. The bending moment is force times distance to the load line, and it is different at every place. Where a large moment meets a weak section, a few centimetres make most of the give. Every engineer sees this place in the outline. Do it on purpose:

1. **Walk along the part from the load to the held end.** At each corner, change of section and end: arm, moment, section. `calc.py path` does it from five points, before there is a model.
   Two ways for the force (closed loop, frame, brace, held at both ends)? Then the formula does not know how they share. Take the roughest solid model and look for the ring of `proof.py` instead.
   A corner does not take a moment away. It goes round the corner in full and on into the foot or the plate, until the support takes it.
2. **Name the place** with the largest share of the give. Often it is a bend, a neck, a root or a cut-out, and often it holds little material.
3. **Stiffen there first, and only there.** It costs grams, not a new part. Curl the edges up, set a rib or gusset across the bend, make the section higher or its edges thicker. Let it run out softly on both sides, a sudden end is the next weak place.
4. **Look at strength too.** A high thin rim is stiff, but its edge carries the most stress, on the inside of a tight bend above all. Thicker edge instead of higher edge, and a larger radius.
5. **Then ask again.** The weak place moves. When the give is spread out, stop with local work: now only the whole section or the lever helps.

Worked example, a printed C-shaped stand, 4 mm shell, 350 g and 50 N on top, one change per round. In the first shape the ring at the lower bend held 12 % of the material and made 51 % of the give:

| Round | Mass | Gives | Safety |
|---|---|---|---|
| 1 first shape | 136 g | 4.0 mm | 1.5 |
| 2 larger radius at the lower bend | 132 g | 4.2 mm | 1.6 |
| 3 edge thicker **at the lower bend only** | 148 g | 1.4 mm | 2.6 |
| 4 the same edge along the whole back | 171 g | 0.8 mm | 2.0 |

16 g at the right place brought 84 % of what 39 g everywhere brought. A radius alone brings no stiffness. A high thin rim around the first, tight bend gave 1.7 mm, but the safety fell to 1.1: point 4.
The hand calculation finds the place, not the exact size: here it said 1.6 mm instead of 4. A wide thin shell can flatten under load, and the formula does not know that. The size comes from `proof.py`.

## Show it, then improve it

Numbers in a text convince nobody and hide what is wrong. For every part that carries something or stands loose, make the proof as a picture:

```
uv run "${CLAUDE_SKILL_DIR}/scripts/proof.py" proof.json --out proof.png
```

It bends the real STEP model, colours it by how close it is to its limit, and shows centre of gravity, tipping angle and the push that throws it over, sideways and front to back, with the thing and empty. A ring marks the place that gives most under the first load. The WHERE lines name it for every load: sideways it is often another place than downwards. The format is in the head of the script.

1. **First round:** the model with the weak place already stiffened, that was decided before. A first round that is red at the very place everybody expects shows the step was skipped. Read the picture as a sceptic: where is the ring, where is it red, where is material that does nothing (blue and thick), which way does it fall?
2. **One or two rounds of improvement,** each with **exactly one** named change and its reason, otherwise nobody knows what helped. **The first change goes to the ring.** In this order: change support or lever, stiffen the weak place, change the whole section (curve, fold, rib), move weight down or out, and thicker walls last. Bending and tipping are two tasks: a wider foot does not make the bend stiffer. Every round is a new column next to the old ones.
   - **Stay in the process and the material that were chosen.** A rim or rib has to cross the weak place completely and run out behind it. One that stops before the bend helps nothing. One along the whole part is mostly mass and print time. Against tipping: foot wider and longer, then heavier in the same material.
   - **Foreign material is a comparison, not a round.** What would a steel plate bring? Take the shape of the last round, change only that, and mark it `"compare": true`. It stands grey beside the others and does not count. Plastic with a small foot against steel with a large one compares nothing.
   - Name what got worse too: mass, print time, a lower tipping force.
3. **Stop** when all limits are met, or when the next change costs more than it brings. A limit you cannot meet stays visible as WEAK, with one sentence why it is acceptable or what it would take.
4. **The person gets the picture** with two or three sentences: what was weak, what you changed, what is still assumed. After a change of the look the proof runs again.

Things that stand loose fall over far more often than they break. Angle alone is not enough: a light stand can pass 15° and still fall at the touch of a cable. That is why the push counts too.

## 3. How much reserve?

| Case | Safety against yield, first design [P] |
|---|---|
| ductile metal, load known | 1.5 |
| ductile metal, load guessed | 2 to 3 |
| plastic, moulded or milled | 2, against creep strength for lasting load |
| printed, load along the layers | 2 to 3 |
| printed, load across the layers | 4, or turn the part |
| brittle: cast iron, acrylic, glass, ceramic | 4 or more against breaking, and no notches |
| a person can get hurt | not decided here. A standard and a qualified engineer |

Notch: a sharp inner corner about 2 to 3 times the stress, radius of half the wall about 1.5, radius as large as the wall about 1.2 [P].

## 4. If it does not hold

In this order, because it works in this order: **shorter lever** (stress falls in proportion, deflection with the third power), **move the support or screw to the load**, **higher section where it gives way** (stiffness with the third power, `calc.py path` names the place), then wider, then better material, then thicker everywhere.
In the same material class a stronger grade does not make it stiffer.

## 5. FEA, when?

When the shape is branched, a corner is critical, plates bend in two directions, or the hand calculation comes out near the limit. Use the FEA skill of text-to-cad if it is there.
Then: supports as they really are (a screw is not a glued face), two mesh sizes, sum of the reactions equals the load, result within a factor 2 of the hand calculation. Otherwise find out why before believing either.
A peak in a sharp corner grows with a finer mesh: that is the model, not the part. Round the corner or read the stress one wall away.

## 6. Say it

Load, place, formula or tool, material value with source, result with safety, **what is not calculated**. "19 MPa of 45, safety 2.4, sideways not checked" is an answer. "Strong enough" is not.
A real load test beats all of this. Propose it: twice the everyday load, one day, measure the bend.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "It gives 4 mm, so I make the shell thicker" | Where do the 4 mm come from? Usually from one place |
| "The part is solid, that holds" | Which load, which lever, which MPa? |
| "FEA shows blue, so it is fine" | Blue compared with what? Check the scale and the supports |
| "Safety 11, great" | Too much material, or a forgotten load |
| "Yield of PETG is 50 MPa" | In the layer, new, at 20 degrees, for a short time |
