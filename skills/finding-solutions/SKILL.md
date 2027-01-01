---
name: finding-solutions
description: Use when somebody has an idea or a problem and wants the best possible product or part for it, before concepts are compared and before any shape is drawn. Also when someone asks what already exists, wants new or better ideas, says a result is boring, obvious, too big or not better than what one can buy, or asks for the best sizes instead of a guess. Not for a small part with given sizes.
---

# Finding solutions

A part can be built without a fault and still be the wrong part. Checks later find what is badly made, not what is badly chosen. So the time goes here: know the wish, know the best product, search wide, answer the dangerous
question first, calculate the best sizes, and let others judge. **Aim: on the target that matters most, better than the best product one can buy, with every other target met, and three judges who did not design it want it.**

Needed from difficulty medium on and for every study. Everything lands in `idea.json`, each step has a command that says what is missing.

```
uv run "${CLAUDE_SKILL_DIR}/scripts/idea.py" new
uv run "${CLAUDE_SKILL_DIR}/scripts/idea.py" wish | market | ideas | risk | use | better
```

## 1. The wish behind the words

People name a solution ("a hand fan with a crank"). Find what it is for ("cool down on the train without a battery").

1. Write: the moment, what they want to happen, what it is good for, what they do today and what is bad about it. No solution in it.
2. Test the named solution against the wish with one rough calculation. Does it work against itself? Cranking heats the body, a stiff cover makes opening slow. Say that **now**, in one sentence with the number, and name the way that would work better.
3. One question, the one whose answer changes the most. Everything else is assumed and marked.
4. What the person insists on stays. It is their product.

## 2. The best that exists

Search the web. From memory is not searched. General words only, nothing about the person or their project.

1. At least three products: the best seller, the best rated, and one that solves the same problem **another way**. Look into another field too: who else has to cool, clamp, dose, damp or hide something?
2. Read what buyers complain about: one- to three-star reviews, forums, test reports. Each complaint with its link. They are the list of what the new one has to do better.
3. Their numbers (force, mass, size, time, price) are the source of your targets. Then `targets.py`, with `"lead"` = the target that matters most to the person. Put the numbers into `values` of each product.
4. **Is a bought one simply better and cheaper?** Say so. That is a good result too. Go on if the person wants something it does not give: own size, repair, looks, the joy of making.

## 3. Search wide

One head finds one family of ideas, and each idea pulls the next one towards it. So several heads search apart.

1. Start the agents `makeable:idea-scout` at the same time in one message: **three at medium (`never done`, `physics` and the one that fits best), all five at hard**. Each gets wish, targets, complaints, the given process and **one** way of looking. Not your own ideas, and not what the others look for:

| Head | Looks at it like this |
|---|---|
| `never done` | which belief do all products share? How far is the best one from what physics allows? Build it as if the belief were wrong |
| `physics` | what really happens: which effect does the work, what is lost where, which effect would need less? |
| `elsewhere` | who has solved this in nature, sport, medicine, kitchen, old machines? Carry it over |
| `leave out` | what if this part, this step or the whole device were not there? One part that does the work of three |
| `person` | body, habit, bag, place where it lies: how would it work without thinking? |

2. No agents here? Go through the heads one after the other, write each list down before you begin the next, and say so.
3. Collect all ideas, twelve at hard, eight at medium. Join what is the same. Then **cross them**: the strong point of one in the body of another is often the best idea of all. It gets its own line, `from` = `crossed`.
4. Keep three to five with different principles. Among them the boldest one that no law of nature forbids. Each that goes gets its reason.
5. **How would they build it?** Read `references/four-makers.md`, put the kept ideas through all four ways of thinking and write the answers into `makers`. Take over the thinking, never the look.

| Maker | Way of thinking | Has to answer |
|---|---|---|
| SpaceX | Solve it as nobody has solved it. Break the belief a whole industry shares, then delete, then simplify | belief, limit of physics, what breaks it |
| Tesla | Efficiency, and a shape that is its result. Few parts, little loss, one calm line | largest loss, what is left of it |
| DJI | What nobody thought an ordinary person could hold: the performance of the big ones, small, and a joy to fold, click and carry | leap in performance, feel in the hand |
| Apple | So simple that nobody explains it, and the hand comes first | one gesture, place for the hand, what is not there |

The answers change the ideas or make a new one (`from` = the maker). Changed nothing at all? Then it was filled in, not thought through. Choose which of the four leads this product; the others check.

## 4. The dangerous question first

For each kept idea: **what single fact would kill it?** Answer this before anything gets a nice shape. Smallest try that gives a number: one line of physics, a quick simulation (`makeable:calculating-parts`), a rough body, a paper model the person holds for a minute.
It fails? Change the idea or take the next one, nothing is lost yet. Only a person can answer it? Ask now, with the exact try in two sentences.

## 5. The best sizes, not the first ones

A concept with guessed sizes says nothing about the concept. Write one small formula file per kept concept: which sizes are free, and what comes out. The script tries thousands of combinations and shows what each concept can reach at its best.

```
uv run "${CLAUDE_SKILL_DIR}/scripts/sweep.py" concept/A.py concept/B.py concept/C.py
uv run "${CLAUDE_SKILL_DIR}/scripts/sweep.py" --take B          after the choice
```

- Same effect, same formula for all concepts: put it into one shared file. Check it once against a product whose numbers you know. More than a third off: the formula is wrong, not the product.
- **Put in what fights back:** mass, friction, losses, heat, time to make it. Otherwise the best size is always the largest.
- **Every force has a counterforce.** What does the other hand, the table, the wall, the screw on the other side feel? That side gets the same limit and stands in the formula too. It is often the one that decides.
- **Put in the whole thing:** every loose part, in its real outer size, counts for mass and size.
- A number you have not measured or found is no number but a range: `unsure = {"mu": (0.3, 0.6, "wet to dry glass")}`. The worst end counts. What the script then names as "measure this first" is the next dangerous question of step 4.
- Read what it says: which target holds the concept back, which size decides, which range ends too early. The first one is where the next idea has to come from.
- A concept that misses a target at its best sizes is out, with a number. Then `makeable:choosing-concepts` compares the rest at their best.

## 6. Three judges who did not design it

**First play it through yourself.** Write one real use into `use` of `idea.json`, step by step, from taking it out to putting it away: what each hand does and what holds against it, which way each part moves **and what that movement does to the thing**, how many seconds. Check every turning direction on the model, start and end position, not in the head. The seconds of all steps are the value for a time target, not a feeling. More than one preparation before the thing works? People with full or wet hands will not do it: join the steps or change the principle. `brief` refuses without it.

You cannot judge your own work: you see what you meant. Show the chosen concept as a picture (`studio.py --quick`, in use, real proportions) and the proof.
A judge sees only what is shown, and a thing that is not shown counts as not solved. So show every state: in use, put away, set to its smallest and its largest, and a cut or close-up of the place where the effect happens.

```
uv run "${CLAUDE_SKILL_DIR}/scripts/review.py" brief --show concept/best.png proof.png
uv run "${CLAUDE_SKILL_DIR}/scripts/review.py" check
```

1. `brief` writes what the judges get: wish, targets, best product, files. **Never your reasons, doubts or hopes**, not in the prompt either. Start three `makeable:design-judge` at the same time, each with its role (`user`, `engineer`, `designer`) and the path of the brief. Nothing else.
2. They hand in themselves. A `stop` is solved by changing the design, not by explaining. You are sure it is wrong? Prove it with a number or picture and put that into the next brief.
3. Changed: new pictures, new brief. Judges who stopped it look again, after a change of principle all three. Three rounds at most, then the person decides with the open findings in front of them.
4. No agents here? Take the roles one after the other, from the brief only, and tell the person that nobody independent has looked.
5. Findings marked `should` go into the build. At hard the finished model goes before the judges once more: `--stage final`.

Last: `idea.py better`. Every target met, and better than the best product where it counts? Then show it to the person. Not better? One more round from step 3 with what held it back, or the honest sentence: buy that one.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "I know what exists" | You know what existed in your reading. Search |
| "They asked for a crank, so a crank" | They asked for cool air. Say once what works better, then it is their choice |
| "The first idea is good" | Everybody has it. That is why it is for sale already |
| "Eight ideas, all with gears" | One idea |
| "The scouts are expensive, I think of three ideas myself" | Then all three are yours |
| "How it is used is obvious" | Write the steps down. That is where the lid turns the wrong way |
| "The judge has not understood it" | Neither will the user |
| "It misses by a little" | After the build it misses by more |
| "It is good for something home-made" | Nobody compares it with home-made things |
