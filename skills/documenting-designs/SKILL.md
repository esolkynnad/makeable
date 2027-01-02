---
name: documenting-designs
description: Use when a design needs a short overview or summary of the result, an exploded view, requirements, a specification, a Pflichtenheft or Lastenheft, part sheets, a parts list or BOM, a cost breakdown, assembly time, jigs, templates or fixtures, or a picture guide for assembly or mounting, and before a product is handed to a maker, a colleague or a customer.
---

# Documenting designs

Documents are part of the design, not paper for afterwards. Writing the requirement down shows that nobody knows the load. Writing the guide shows that step 4 needs a third hand.

**Only as much as the job needs.** A trial or a simple piece for yourself gets none of this, except the guide if somebody else mounts it. Overview and exploded view come with five or more parts of your own, an improvement or a study, the rest from level `product` on, see `makeable:designing-parts`.

| Document | Grows in stage | Made with |
|---|---|---|
| **Product page**, interactive in 3D: how it is used, coming apart, numbers, why this way | finish, for everything people see | `page.json` |
| **Overview** on two to four pages: cover, targets, comparison, how it is built, what is open | finish, for a study after the concept | `overview.json` |
| **Exploded view** with numbers and parts list | finish, from five parts of your own | `explode.py` |
| Requirements, numbered, with value and way of proof | need, results at the end | `dossier.json` |
| Decisions, way to the shape, improvements | all | `DECISIONS.md`, see `references/decisions.md` of `makeable:designing-parts` |
| Parts list and part sheets | build, make | `dossier.json` |
| Aids and templates | make | `references/aids.md`, `dossier.json` |
| Assembly with times, cost per piece at several quantities | make | `dossier.json` |
| Guide in pictures | finish | `guide.json` |
| **Size picture**, for prints and everything you make yourself | with the concept, again at the end | `size_card.py` |
| **Workshop drawing** as PDF and DXF, for everything a shop makes: milled, turned, sheet, cast, moulded, welded | finish | `drawing.json` |

```
uv run "${CLAUDE_SKILL_DIR}/scripts/dossier.py" new
uv run "${CLAUDE_SKILL_DIR}/scripts/dossier.py" write
uv run "${CLAUDE_SKILL_DIR}/scripts/guide.py" guide.json --sheet guide.png
uv run "${CLAUDE_SKILL_DIR}/scripts/explode.py" parts/*.step --plan plan.json --names names.json --out exploded.png --json exploded.json
uv run "${CLAUDE_SKILL_DIR}/scripts/overview.py" new
uv run "${CLAUDE_SKILL_DIR}/scripts/overview.py" write
uv run "${CLAUDE_SKILL_DIR}/scripts/size_card.py" part.step --with thing.stl --language de
uv run "${CLAUDE_SKILL_DIR}/scripts/drawing.py" new mill
```

## Product page

For everything people will see. One file with the real model in 3D: it opens like the page of a product one wants to have, comes apart while scrolling, and every part can be turned and touched. It works offline and on a phone. Nobody has to know engineering to enjoy it.

```
uv run "${CLAUDE_SKILL_DIR}/scripts/explode.py" parts/*.step --plan plan.json
uv run "${CLAUDE_SKILL_DIR}/scripts/page.py" new
uv run "${CLAUDE_SKILL_DIR}/scripts/page.py" write
```

1. **One strong picture first:** the name, one short sentence, the product large on a full field of colour. Take the colour from the product. Light parts need a strong or dark ground, otherwise they vanish.
2. **Nothing is missing.** Every piece the text, the guide or the parts list names is a file in `parts/`, also soft and bought ones: strap, cord, belt, cable, seal. Model them in the position of use. If a hand goes under a strap, people look for the strap first.
3. **Say what it does for the person, not how it is built.** "Air passes. Fingers do not." beats "guard openings 5 mm". The number comes in the small line below. No technical drawing, no part numbers, no file names on the page.
4. **It moves if the thing moves.** Shafts and gears get their axis and their true ratio in `turn`.
5. **Coming apart is the high point:** names only for own parts, in everyday words, and one sentence for each about what it does.
6. **One or two close-ups** of what makes it better. Not a tour.
7. **Honest all the way:** a missed target stands there in large numbers, and so does what nobody has tried yet. A beautiful page about a bad product helps nobody.
8. **Why this way and not another** in two sentences, the others with what they do better. The full table opens on a click.
9. Look at it on a wide screen and at 390 pixels, scroll from top to bottom, pull the slider, touch a part. Does text cover the product? Does a part vanish in the ground? Change `from`, `width` or `ground`.

## Overview

For studies, improvements and hidden parts, and as a print for somebody who wants paper. For somebody with two minutes who was not there. It stands alone, without the chat.

1. **The cover sells the result honestly.** One large picture of the thing, in photo quality if the job was hard (`studio.py` without `--quick`), the verdict in one sentence with what was missed, and two or three numbers. First the one that matters most to the person. A study says: works, works if, or does not work.
2. **How it is used** in two or three sentences, with a picture of it in use or beside something known.
3. **Targets against results,** from `targets.json`. Calculated is not measured: say which.
4. **The comparison is fair.** All criteria for all concepts, what each loser does better, what would turn the choice. Nobody lost because of one weaker number.
5. **Exploded view:** every part visible, numbers readable, the long axis across the page. Look at it, try another `--view` if parts hide each other.
6. **What is not known,** with the smallest try that answers it, and one next step.

It is a file beside the answer. A limit on the length of the answer does not remove it, it makes it more useful.

Write it in the language of the person, in plain words. Open it in a browser and look at every page before it goes out.

## Requirements

1. One sentence, one requirement, one number. "Strong" becomes "carries 50 N at the tip, bends less than 5 mm".
2. **must** (without it the thing fails), **should**, **wish**. If everything is a must, ask which one may go first.
3. Say where it comes from: the person, a standard, your assumption. **Show the assumptions to the person first**, they are where it goes wrong.
4. Fix the way of proof now: calculation, measurement, test, picture. What cannot be proven gets rewritten.
5. Do not write solutions into requirements. "Two screws" is a solution, "comes off without damage" is a requirement.
6. At the end each one gets its result. A must that is not met is said in the first line of the answer.

## Part sheets

One per made part, so a stranger can make and check it: material with condition, raw size, process steps, the few sizes that matter with tolerance, surface, neighbours, what to measure, files.

## Size picture or drawing?

A printer reads the model, nobody reads a drawing of a print. The person only wants to know **how big it is**: width, depth, height, beside a can or a bank card and with the thing it is for. Up to three more sizes that matter in use, such as free height.

A shop needs a drawing, because the model does not say what matters:

1. The script takes overall sizes, holes, threads and turned diameters from the model. You add what the model cannot know: **thread, fit, tolerance, finish, material with condition**.
2. **A tolerance needs a reason** from the function: something fits, seats, seals or runs. No reason, no tolerance, the general tolerance does it. Do not invent one because the drawing looks empty.
3. Fits come from the mating part and `makeable:checking-assembly`, not from habit. Too tight costs money, see what the process holds in `makeable:designing-for-process`.
4. A cut where hidden lines tell nobody anything. Sheet metal always with flat pattern, bend lines and order.
5. **Read every page as a stranger.** Could you make it without asking? The drawing stays DRAFT until a person has read it. Form and position tolerances and weld symbols are not drawn, tell that to the shop.

## Cost and time

- **Three blocks, never mixed:** material (raw, bought) · making (machine, hand work, finishing, assembly, set-up shared by the order) · tools, paid once and shared by the quantity. Say the tool sum as a whole too, that is the money somebody risks.
- **Every line shows its calculation:** 30 g x 14 EUR/kg = 0.42. A sum nobody can follow is worth nothing. At least three quantities. **The interesting line is the largest one: say what would lower it.**
- **For yourself on your own machine** (`"own_machines": "workshop"`, or `{"fdm": 0.05}`): material and power are money, your own time is named in minutes. With a workshop rate the same printed hook costs ten times as much, and nobody believes the number.
- Steps the user does at home (`"who": "user"`) are time, not cost.
- Not included, and the document says so: packaging, freight, development, sales, profit, tax. From level series on, ask whether somebody takes care of them.
- Rates and times are assumptions until there is an offer or a stopwatch. The document marks them. Never present the sum as a price.
- Compare processes only with the same quantities, the same rates and the same quality.

## Guide in pictures

1. Build it from the parts in mounted position. One action per picture, the new part coloured, an arrow from the side it comes from, count and tool in the corner.
2. Text is a help, not a must: at most 25 words, in the language of the person who mounts it. The picture alone has to be enough.
3. Turn the view so that the place of action is visible. If the thing is worked on upside down, draw it upside down.
4. Show what is easily done wrong as its own `warn`, or better change the part so it cannot happen.
5. The script checks that each part really passes from the shown side. **Look at every picture yourself**, then let someone follow it who has not seen the thing.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "I will write the requirements after the design" | Then they describe what you built, not what was needed |
| "The cost is about 5 euros" | Which quantity, which rate, what is included? |
| "The person will see how it goes together" | You have looked at it for an hour, they have not |
| "Plus minus 0.05 everywhere, to be safe" | Then the shop charges for every face, and nobody sees which one matters |
| "Everything needs a jig" | First let the part find its place by itself |
