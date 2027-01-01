---
name: designing-parts
description: Use before creating or changing any physical part, assembly, mechanism, enclosure, bracket, holder, fixture or product, before the first line of CAD code and before opening a CAD tool. Also when someone says "design", "model", "build me a", "make it fit", or hands over a sketch, photo or broken part to replace.
hooks:
  PreToolUse:
    - matcher: "Bash|PowerShell|Write"
      hooks:
        - type: command
          shell: bash
          timeout: 60
          command: 'e=$(cat); case "$e" in *build123d*|*cadquery*) ;; *) exit 0 ;; esac; r="${CLAUDE_PLUGIN_ROOT}"; [ -d "$r/skills" ] && r="$r/skills/designing-parts"; printf %s "$e" | uv run --no-project -q "$r/scripts/gate.py"'
  Stop:
    - hooks:
        - type: command
          shell: bash
          timeout: 60
          command: 'grep -qs . "${MAKEABLE_HOME:-$HOME/.makeable}/open/$CLAUDE_CODE_SESSION_ID"-* || exit 0; r="${CLAUDE_PLUGIN_ROOT}"; [ -d "$r/skills" ] && r="$r/skills/designing-parts"; exec uv run --no-project -q "$r/scripts/gate.py"'
---

# Designing parts

Most bad designs are not wrong in the maths. They hold the load and cannot be assembled, gripped, made or liked. This process
settles function and use on a rough model, gets a yes, gives visible parts a design of their own, and only then builds the real part from nothing.

## How much process? Choose the level first

Say in one sentence, in the person's own language and words, how much process you take and why ("one piece for you: short concepts, your yes, then the clean build"). Ask only if you cannot tell. The person can change it at any time, and nothing done is lost.

The level follows from facts, by a fixed rule in `checklist.py start`. Give it the facts, the first line that fits counts:

| Fact | Level |
|---|---|
| moulds or dies are bought, or 100 pieces and more | series |
| a failure could injure someone, other people use it, or more than 5 pieces | product |
| only to try something, or a small adapter to given sizes | try |
| everything else | own |

| What is the job? | `--goal` | What it ends with |
|---|---|---|
| design something | `new` | the part |
| make an existing part better: lighter, stiffer, cheaper, quicker to make | `improve` | the changed part with before and after. Its idea and look stay |
| can it work at all, and which way? | `study` | a recommendation with numbers: works, works if, does not work. Nothing gets built |

**How hard is it?** A second question with its own answer. The level says who gets the thing and how much paper it needs. The difficulty says how much thinking, proof and presentation it needs. Rate five things from 0 to 2:

| `--rate` | 0 | 1 | 2 |
|---|---|---|---|
| `function` | holds or covers | one thing moves, seals, locks or snaps | several effects work together: gears and air, spring and latch |
| `new` | known solution, sizes given | known solution, adapted | nobody involved knows yet whether it works |
| `use` | nobody touches it in use | touched for a moment | held, worn or worked by hand for longer |
| `fit` | nothing has to fit closely | one fit | running parts or a chain of fits |
| `looks` | hidden | people see it | has to look like something you buy |

| Sum | | What the person gets besides the part |
|---|---|---|
| 0 to 3 | simple | a few sentences, a picture, the proof |
| 4 to 6, or `new` = 2 | medium | also the **idea phase** of `makeable:finding-solutions` (best products, many ideas from separate agents, best sizes, three judges), a yes to the targets, concepts compared in numbers, the result as a product page (`page.py` of `makeable:documenting-designs`), or as an overview if nobody will ever see the part |
| 7 to 10 | hard | also more ideas, product pictures in photo quality, and the finished model goes before the judges again |

The number of parts is not in there. A gear pair with two parts is harder than a shelf with twelve. Say the sum and the two ratings that count most. It turns out harder on the way: `checklist.py rate` again. An improvement or a study always ends with an overview.

| Level | When | What happens |
|---|---|---|
| **try** | "I just want to test ...", a trial piece, an idea, an adapter to given sizes | Aim, limits of the process, make it, look at the result. No concept card, no documents. Start with the build |
| **own** | One piece for the person | Two or three rough concepts in a small table, a yes, a design stage if people will see it, clean build, the checks. Decisions in the answer, no files |
| **product** | For other people, a small batch, several modules, or money is spent on it | Requirements, principles compared, refining, making gone through, aids, guide in pictures, cost. `makeable:documenting-designs` |
| **series** | Tools are bought, many pieces | Also tolerance chains, inspection plan, pilot pieces |

If a failure could injure someone (lifting, brakes, pressure, vehicles, climbing, the part itself touches mains voltage), say clearly that a qualified engineer has to check the result, and continue only as a draft, at level product or above.
A small change to a finished part: ask whether it is already made. A retrofit part beats a remake.

**Time belongs to the level** (experience, not measured): try a few minutes, own up to about an hour until the file for making is ready, product half a day. If a stage takes twice as long as it should, stop: say what holds it up, what you would leave out, and let the person choose.

## What does the person have?

Look first: `uv run "${CLAUDE_SKILL_DIR}/scripts/workshop.py" show`. It holds machines, materials, prices, measured gaps and wishes over all projects. Nothing there? Ask once for machine and material, and offer to keep the answer for all projects (`new`, then fill it in).
Project files that already say it count as well. A measured gap beats every table. Something has to fit onto an existing thing, or you got a photo, a sketch or a broken part: `references/measuring.md`.

## Which direction? Most people know it already

| The person says | Do |
|---|---|
| **a process** ("3D print it", "from sheet metal") | It is settled. No comparison of processes. Compare two or three shapes or principles **inside** this process |
| **only a material class** ("plastic", "metal") | Propose one process of this class from quantity, load and machines at hand, in one sentence with the reason. Go on unless they object |
| **"I do not know yet"** | Only now compare processes: `makeable:choosing-concepts` |
| **several** ("cupboard from wood with printed clips") | All are settled. Decide per part, each part follows the rules of its own process, and the joints between them get the most care: different swelling, heat, hardness |
| **tools** ("I have a jigsaw and a circular saw") | That is the process. Design what these tools do well, and name the one cheap aid or cut from a shop that would help most |
| nothing about it | Ask once, with your recommendation from what it is for. A cabinet is not a print because a printer is there. Or not decided yet? If their machines and quantity leave one answer, assume it and say so |

A given direction is a decision, not a suggestion. Object only if it fails a must (does not hold, too hot, far too expensive at this quantity): **once, before the concept, with a number** and the nearest way that works. Then the person decides.
**Improvements stay in the direction too.** Too soft or falls over, and it is a print? Then the answer is a print: stiffen the place that gives way first (rim, rib or thicker edge across the loaded bend), change the section, make the foot wider, longer or heavier in the same material.
A steel plate, a screw rod or another process is an idea, not the next version. Mention it in one sentence, and show it only as a marked comparison on the same shape, so the person sees what it would really bring.
Quantity or use changes later: say in one sentence if the direction no longer fits.

**Bigger than one thing?** A van conversion, a kitchen, a workshop: read `references/big-projects.md` first. The whole gets a plan with shared budgets, then every job in it runs through this process alone.

**The first message** holds one question with your recommendation: the direction if it is open, otherwise the one size or use that changes the part most. Add in the same message what the person has at hand (machine, material) and the exact model of the thing it has to fit,
so you can look up its sizes. Everything else becomes an assumption in the concept.
Direction still open: stop and wait for the answer. Direction known: do not wait, work out the concept with assumptions and send it together with the question, that saves a round.

## Lead the person through, one stage after the other

**First command after the level is chosen, before the first model: `start`.** It shows the first stage only. Do its points, note each result, and the next stage appears. No CAD code for the finished part before need, concept and design are done: rough models for them go into the folders `concept/` and `directions/`.
In Claude Code two hooks hold you to this: they refuse a new finished model without a list or while an earlier stage is open, and they send you back when you want to stop with open points. Do the open points then, do not look for a way around them.
Something the person has to answer first: `checklist.py wait "the question"`, ask, stop. The list stays in the folder until nothing is open, it is the evidence of the work.

```
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" start --process fdm --rate function=2 new=1 use=2 fit=2 looks=2 --parts 3
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" next
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" note flows "50 N down on top, moment 0 at the tip, 1.8 Nm at the upper bend, 3.6 Nm from the lower bend into the foot"
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" run process-check -- uv run .../process_check.py mould part.step
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" process fdm        when it was open at the start
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" model parts        where the finished STEP files are, a folder or file names
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" level product
```

`--process`: fdm, sheet, wood, mill, mould, cast and metal have points of their own. **Any other name works too** (sewing, concrete, laminate): it gets the nine questions of `makeable:designing-for-process`. Mixed jobs name all of them, `wood,sheet,fdm`. `open` while the direction is not decided. `--parts` = different parts you design. 2 or more make an assembly and add the assembly check, nothing else, later with `checklist.py parts 2`. `process_check.py` belongs to `makeable:designing-for-process`.
Start the list in the folder of the part. It is a working file: at level own it is the only one, and the person need not read it.

1. **Write each note when you do the step, not all at the end.** `proof` is refused when `weak-place` came later.
   **Work on the stage that `next` shows and on no other.** Need, concept, design (only what people see), build, refine, make, finish, and after making the result.
2. **At the end of each stage** tell the person in a few lines: where we are ("stage 2, concept"), what is settled, what comes next.
3. **Questions are welcome at any stage, one topic at a time,** with your recommendation and what each answer changes. Ask when the answer changes the part. Otherwise assume, write it down and go on.
   Points marked ASK always need the person.
4. A finding that overturns an earlier stage: say so and go back there. Do not patch it in the current one.
5. Nothing is finished while `status` shows an open line. `skip` needs a reason, and the person gets to see it. A changed model opens its checks again.
6. Decisions go into `DECISIONS.md` while you make them, from level product on: `references/decisions.md`.
7. When a trial worked and the person wants to go on with it, propose the next level.

## The right solution first

A well-made wrong thing is the most expensive result. From medium difficulty on, and for every study, load `makeable:finding-solutions` now and follow it. It fills the points wish, market, ideas, risk, optimum, review and better. Its order with the rest:
wish, market, targets, yes to the targets, ideas, dangerous question, best sizes, comparison, rough model, proof, judges, yes of the person. Simple jobs skip it: two or three concepts and a look at what exists are enough.
It costs time and agents. Say so in the first message in one sentence. The person may shorten it, then `skip` with their words.

## Targets first, then the design

Like a test that is written before the code. Most targets are obvious once you ask: what is it made for, and how would the person notice that it is bad at it?

1. **Function in numbers, at the place where it counts.** A fan: air flow and speed at the face, not at the blade. A lamp: light on the table. A hook: load and give at the tip. Quantities come in pairs: flow and speed, force and travel, torque and turns.
2. **Use in numbers:** how it is held, reached and moved, with which force, for how long, where the result has to arrive. Work through "How is it used?" in `references/ergonomics.md`. Only a part nobody touches skips it.
3. **What it may cost:** size, mass, effort, time, money. And safety, if something can go wrong. Is the person the motor? Then benefit against effort comes first, see "When the person is the motor" in `references/ergonomics.md`.
4. **Where does the number come from?** The words of the person ("a clear breeze" is a speed you can look up), a good product that exists, a standard, a measurement. Aim at least at the good product, not at what comes easily.
5. **Ask which target matters most,** and show which numbers you only assumed. A limit from a standard is what a body can bear, not what it likes. Do this before the concepts, in three or four plain sentences.
6. `targets.py new`, fill in, `check`. `"lead"` names the target that matters most. From then on they are frozen: all concepts are measured against them, then the finished model. A missed target means another round of design. A target moves only with a reason that the person gets to see.

```
uv run "${CLAUDE_SKILL_DIR}/scripts/targets.py" new
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" run targets -- uv run "${CLAUDE_SKILL_DIR}/scripts/targets.py" check
uv run "${CLAUDE_SKILL_DIR}/scripts/targets.py" set T1 concept 2.3 "where the value comes from"
uv run "${CLAUDE_SKILL_DIR}/scripts/checklist.py" run targets-met -- uv run "${CLAUDE_SKILL_DIR}/scripts/targets.py" check --stage final
```

## Concept

Goal: the person can decide in two minutes whether function, use and basic form are right. At level own the card is six lines and one picture with all concepts side by side.

1. **Write the use as steps**: fill, store, take out, empty, clean. For each step: what does the hand do, what can fall, tip or jam?
2. **Collect the requirements** that change the design: mating dimensions, load, temperature, environment, quantity, process and machine, material at hand. Ask only for what
   you cannot measure, look up or safely assume. State every assumption with its number.
3. **Draw the flows before any shape**: force, motion, the hand, whatever goes through the part. For the force: how large is the moment at each corner and end, and **which place gives way first**? Read `references/principles.md` now, every time, also if it looks familiar:
   answering its questions for this part is the step, not knowing them.
4. **Look at how existing products solve it** before choosing a form (medium and hard: done in the idea phase, the kept ideas are the concepts). Then write down the shape everybody would build (for a stand: post on a plate). It may stay as concept A, to measure the others against. At least one other concept has **another idea**:
   another path of the force, one continuous line instead of parts stuck together, one part that does two jobs, or a part left out.
   People will see it: read `references/appearance.md` now, and give every concept its form idea in one sentence. No sentence, no concept. Its edge plan comes in the build.
5. **Compare really different principles with `makeable:choosing-concepts`**: first feasible or not, then weighed by criteria the person agrees with, then how sure the result is. With a given process all of them use this process.
   Process and material shape each principle. Read before the shape is fixed: printed with filament `makeable:designing-for-fdm`, any other process `makeable:designing-for-process`, and `makeable:choosing-materials` if the material is not given.
6. **Rough model** with correct main dimensions, contents in place, and a finger or hand as a body where someone grips.
   The main curve and the silhouette are part of the concept, so they are real already. Edge fillets, chamfers and production files are not.
   Shell or solid is decided here too: anything thicker than 5 mm, with infill too, needs a reason, it costs hours and grams. All concepts in one picture at the same scale: `pictures.py` of `makeable:choosing-concepts`.
   Look at it as a stranger. Would you put it on your own desk? If not, change the idea, not the edges.
7. **Attack your own design** with all questions in `principles.md` and change it until a full pass changes nothing that matters. Note `weak-place` before you model the favourite. The place that gives way first gets its stiffness from the shape, now, not in a repair round: rim, rib, fold, thicker edge or higher section **there**. Only then calculate it.
8. **Calculate the function now** with `makeable:calculating-parts`: load, deflection, tipping, motion. Make the proof picture (`proof.py`), improve in one or two rounds, and show all rounds to the person. State what is not checked.
9. **For more than one part: rough assembly order.** Which part is the base, from which side does each part come, what holds it, where does the
   screwdriver go? Changing this later means starting over.
10. **Show the picture, the proof and the concept card** of your favourite, and stop. At level own: idea, why this one and the strongest argument against it, size and parts, material and process, calculated and not checked, effort. From product on the whole table.

| Concept card | |
|---|---|
| Idea | one sentence, and the form in one sentence |
| Why this concept | what else was compared, what was out and why, the strongest argument against it |
| Why this shape | the first shape, what was wrong with it by which principle, what it became |
| How you use it | the steps from point 1 |
| Size and parts | outer size, number of parts, what fits in |
| Assembly | order, joints, tools |
| Material and process | with reason, and what the process did to the shape |
| Calculated | results, and what is not checked |
| Effort | material and time, marked as an estimate |
| Still rough | edges, radii, walls and exact gaps come in the build |

<GATE>
No design stage and no build before the person says yes to the concept. "Looks nice, but could it ..." is a change request, not a yes: change it and show it again.
If nobody can answer (unattended run), write the card and your assumptions into the result, note `yes` as "not approved", and continue. The stages stay the same, only the answers are missing: compare, calculate, look at pictures and choose yourself. In a chat somebody can answer: stop there.
</GATE>

## Design: only for parts people see

The concept is settled: principle, size, how it is used. Now it gets the look of a product somebody would pay for. This is a stage of its own, because people judge function on a rough body and looks on a picture. Hidden parts, jigs and trials skip it. In an assembly each visible part goes through it by name and later gets its own close-up: one nice picture of the whole hides the one bad part.

1. **Freeze** what the design must not touch: interfaces, load path, use, limits of the process.
2. Read "What makes it look premium" in `references/appearance.md`. Write down where it stands, what stands next to it, and which lines, radii and colours the thing it belongs to already has.
3. **Two or three design directions on the same concept.** They differ in character, not in the size of a radius: take two or three of the **four characters** in `references/appearance.md` (bold and bare, lean and flowing, dense and precise, calm and obvious). Each gets a name, one sentence, surface and colour, how the joints run, and the one detail people remember.
   Model the visible faces properly: outline, joints, colour breaks, base. Hidden inside may stay rough.
4. **Pictures like photos,** the same view, light and thing in use for every direction: `uv run "${CLAUDE_SKILL_DIR}/scripts/studio.py" scene.json --quick`, about two seconds a picture. Look, improve, look again: that is what it is for. Once you are happy and Blender is there, leave out `--quick` for the picture the person decides on: real light, and printed layers are shown. Without Blender the quick picture is good enough to decide, then say in words that a print shows its layers. If Sculta is missing, the script says how to get it. Ask before you install it. The colour is one the person has or can buy. Always one view from the eye height of the user, one from behind, one close-up of the hardest place.
5. **Judge them yourself first** with the list at the end of that section, and with "Which year is it from?". What fails gets changed or thrown out. Never show three just to have three.
6. Check that each one can still be made, and run `proof.py` for the one you recommend: a slimmer look changes bending and tipping. A premium look that needs supports on the visible side is not finished.
7. **Show the picture, recommend one, say why, and stop for the yes.** At level own two directions are enough. Mixing is welcome ("the shell of A with the line of C"): show the mix again.

The chosen picture is the target of the build. At the end put the same view of the finished model next to it.

## Build from nothing

1. **Start a new file.** Take the numbers from the concept, not its bodies or code. Sharp concept geometry with fillets added afterwards is the most common
   source of uneven walls and broken transitions.
2. **Write the plans at the top of the file before the first body:**

| Plan | Fixes |
|---|---|
| Walls | one thickness per part, inner radius = outer radius minus wall |
| Edges | every edge: round, chamfered or sharp, each with a reason |
| Grip | every place a hand touches, with its size, see `references/ergonomics.md` |
| Fits | every joint: which gap, what centres it, what stops it, what holds it |
| Making | process, each step from the raw material to the finished part, orientation, visible side, supports or tooling, time target |

3. **Build it parametric.** Every dimension is a named variable. If the `cad` skill of the text-to-cad plugin is installed, use it for modelling
   and viewing. Otherwise write build123d or CadQuery and export STEP and STL.
4. **Follow the file of the process** in `makeable:designing-for-process`, printed parts `makeable:designing-for-fdm`, and run its check. Visible parts: the chosen design picture and the edge plan of `references/appearance.md` lead.
5. **Attack and calculate again on the finished model.** Radii, walls and ribs move edges, and new features break old principles. The final model becomes the last column of the proof picture.
6. **More than one part:** run `makeable:checking-assembly`. Three or more modules that can be built separately: `makeable:building-in-teams`.
7. **Refine it:** follow `references/refining.md`. Freeze function and making, look at every end and transition, change, measure again. Always for visible parts, one short round for others.
8. **Before showing anything:** run `makeable:verifying-designs` and `checklist.py status`. Put its last line into the answer, with every point you skipped.
9. **Uncertain fit:** a small test piece with several sizes first, then the real part.
10. **After it is made, ask** what fits, what jams and how it feels. Keep measured values with `workshop.py measured`, so the next part starts from them.

**Say in the answer:** the two or three decisions that shaped the part, each concept that lost with its reason and number, the best improvement still open, what is not checked.

A new wish about function during the build goes back to the concept. A wish about the look of the whole goes back to the design, one about a single edge straight into the build.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "The target was too strict, I lower it" | Then the design failed and nobody hears about it. Change the design, or say it |
| "The checks pass, so it is the best solution" | They check how it is built, not whether it is the right thing. Is it better than what one can buy? |
| "The request is clear, I can model it right away" | You know the shape they named, not how they use it |
| "I will polish the concept a bit so it looks better" | Polish hides open questions and gets thrown away. Looks have their own stage |
| "It is only a holder, it need not look good" | It stands in the open every day. People see it more often than they use it |
| "I will just add the fillets to the concept model" | That is how a 2.4 mm wall becomes 1.7 mm in the corner |
| "Only a bit of polish, the checks passed before" | They passed for another shape. Measure again |
| "The calculation passes, so the shape is fine" | The calculation says it holds, not that it is good. A bad principle with enough material passes too |
| "This shape is standard for that" | It came to mind first. Which principle does it break? |
| "The tool does not reach there, so I move the joint" | Solve the access. The joint stays where it carries best |
| "Then I make it thicker" | Last answer. First lever, support, then the section at the one place that gives way |
| "It holds the load, so it works" | Assembly fails far more often than strength |
| "They can work out the assembly order" | If you cannot write it down, it probably does not exist |
| "The picture looks right" | Pictures hide trapped parts, open meshes and gaps. Measure |
