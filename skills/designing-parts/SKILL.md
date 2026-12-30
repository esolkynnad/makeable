---
name: designing-parts
description: Use before creating or changing any physical part, assembly, mechanism, enclosure, bracket, holder, fixture or product, before the first line of CAD code and before opening a CAD tool. Also when someone says "design", "model", "build me a", "make it fit", or hands over a sketch, photo or broken part to replace.
---

# Designing parts

Most bad designs are not wrong in the maths. They hold the load and cannot be assembled, gripped, printed or liked. This process
settles function and use on a rough model, gets a yes, and only then builds the real part from nothing.

## Pick the path first

| Situation | Path |
|---|---|
| Someone sees it, touches it, or it has more than one part | Stage 1, approval, stage 2 |
| One part with one job, up to about 60 mm: adapter, spacer, replacement to given dimensions, test piece | Stage 2 directly. Say so in one sentence |
| Small change to a finished part | Ask whether it is already made. A retrofit part beats a remake. Then stage 2 for that change |
| A failure could injure someone: lifting, brakes, pressure, vehicles, climbing, mains voltage | Say clearly that a qualified engineer has to check the result. Continue only as a draft |

## Stage 1: concept

Goal: the person can decide in two minutes whether function, use and basic form are right.

1. **Write the use as steps**: fill, store, take out, empty, clean. For each step: what does the hand do, what can fall, tip or jam?
2. **Collect the requirements** that change the design: mating dimensions, load, temperature, environment, quantity, process and machine, material at hand. Ask only for what
   you cannot measure, look up or safely assume. State every assumption with its number.
3. **Look at how existing products solve it** before choosing a form.
4. **Compare two or three really different principles**, not the same box with other corners. Recommend one.
   Anything that carries, holds, hangs or clamps: read `references/form-from-force.md` first. Get rid of the lever before you calculate it.
5. **Rough model** with correct main dimensions, contents in place, and a finger or hand as a body where someone grips.
   The main curve and the silhouette are part of the concept, so they are real already. Edge fillets, chamfers and production files are not.
6. **Calculate the function now**: load, deflection, tipping, motion. State what is not checked.
7. **For more than one part: rough assembly order.** Which part is the base, from which side does each part come, what holds it, where does the
   screwdriver go? Changing this later means starting over.
8. **Show the concept card** and stop.

| Concept card | |
|---|---|
| Idea | one sentence, and the form in one sentence |
| Path of the force | where the load acts, where it is held, longest lever, pull on the most loaded fastener |
| How you use it | the steps from point 1 |
| Size and parts | outer size, number of parts, what fits in |
| Assembly | order, joints, tools |
| Material and process | with reason |
| Calculated | results, and what is not checked |
| Effort | material and time, marked as an estimate |
| Still rough | edges, radii, walls and exact gaps come in stage 2 |

<GATE>
No stage 2 before the person says yes to the concept. "Looks nice, but could it ..." is a change request, not a yes: change it and show it again.
If nobody can answer (unattended run), write the card and your assumptions into the result, mark it "not approved", and continue.
</GATE>

## Stage 2: build from nothing

1. **Start a new file.** Take the numbers from the concept, not its bodies or code. Sharp concept geometry with fillets added afterwards is the most common
   source of uneven walls and broken transitions.
2. **Write the plans at the top of the file before the first body:**

| Plan | Fixes |
|---|---|
| Walls | one thickness per part, inner radius = outer radius minus wall |
| Edges | every edge: round, chamfered or sharp, each with a reason |
| Grip | every place a hand touches, with its size, see `references/ergonomics.md` |
| Fits | every joint: which gap, what centres it, what stops it, what holds it |
| Making | process, orientation, visible side, supports, time target |

3. **Build it parametric.** Every dimension is a named variable. If the `cad` skill of the text-to-cad plugin is installed, use it for modelling
   and viewing. Otherwise write build123d or CadQuery and export STEP and STL.
4. **Printed parts:** follow `makeable:designing-for-fdm`. Visible parts: read `references/appearance.md` before the form is fixed.
5. **Calculate the function again on the finished model.** Radii and walls move edges.
6. **More than one part:** run `makeable:checking-assembly`. Three or more modules that can be built separately: `makeable:building-in-teams`.
7. **Before showing anything:** run `makeable:verifying-designs`.
8. **Uncertain fit:** a small test piece with several sizes first, then the real part.
9. **After it is made, ask** what fits, what jams and how it feels. Write measured values into the project so the next part starts from them.

A new wish about function during stage 2 goes back to the concept. A wish about edges or looks goes straight into the build.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "The request is clear, I can model it right away" | You know the shape they named, not how they use it |
| "I will polish the concept a bit so it looks better" | Polish hides open questions and gets thrown away |
| "I will just add the fillets to the concept model" | That is how a 2.4 mm wall becomes 1.7 mm in the corner |
| "The calculation passes, so the long arm is fine" | A strong crowbar is still a crowbar. Move the support to the load |
| "It holds the load, so it works" | Assembly fails far more often than strength |
| "They can work out the assembly order" | If you cannot write it down, it probably does not exist |
| "The picture looks right" | Pictures hide trapped parts, open meshes and gaps. Measure |
