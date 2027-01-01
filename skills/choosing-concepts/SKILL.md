---
name: choosing-concepts
description: Use when several ways to solve a design task are possible and one has to be chosen, when someone asks which solution, principle, process or variant is better, whether something is feasible at all, or wants a concept comparison, feasibility check, utility analysis, Pugh matrix or decision matrix. Also before detailed work starts on the first idea.
---

# Choosing concepts

The largest mistakes are made here, and they are the cheapest to correct here. A perfect detail does not save a wrong principle. So first find several ways, throw out what cannot work, weigh the rest, and look how
sure the result is. **Rough on purpose:** sketches, blocks and one-line calculations. Whoever details a concept has already decided.

| Level | How much |
|---|---|
| try | none. Build it, that is the test |
| own | two or three concepts in one picture, feasibility and four or five criteria in a small table in the answer. Ten minutes. From five parts of your own on, or for a feasibility study: `concepts.json` with the script |
| product, series | three to six concepts, `concepts.json` with the script, `CONCEPTS.md`, rough models of the best two or three |

**What is already decided stays out of the comparison.** If the person named the process, material or principle, all concepts keep it and differ in what is still open: where the force goes, how it stands or is fixed, number of parts, motion.
Compare processes only if the person has not decided, or the given one fails a must.

## 1. Find really different ways

From medium difficulty on the concepts come from `makeable:finding-solutions`: kept ideas, each already at its best sizes (`sweep.py`). Then go on with 2. Otherwise:

1. **Name the functions** without the solution: "holds 350 g within reach", not "hook with two screws".
2. **Two or three ways for each function**, side by side in a table. Different means another way of the force, motion, energy, joint, material class or process, not another size.
3. Combine them to three to six whole concepts. Among them: the simplest one, one that existing products use, one that drops a part or a function. If the process is open, also one for another process.
4. Each gets one sentence, a rough body and the main sizes. `uv run "${CLAUDE_SKILL_DIR}/scripts/pictures.py" "A Bow=a.step" "B Fold=b.step" --with thing.stl` draws all of them side by side at the same scale. Give all the same care, or the pet idea wins.

## 2. Feasible? Out, in or unknown

Musts only, they cannot be outweighed by points. Check each concept in minutes, **the point most likely to kill it first**:

| Question | Rough answer that is enough |
|---|---|
| Does it hold? | beam or lever by hand, worst load, factor 2 to spare |
| Does it move, hold tight, get warm enough? | force and travel balance, energy balance, one line each |
| Does it fit? | blocks at real size with contents, hand and tool |
| Can it be made? | limits of the process from `makeable:designing-for-process`, size of the machine, smallest wall. For a doubtful step the simulation on a block model |
| Can it be put together? | order and side of each part, tool access |
| Is it in the range of money and time? | mass x price, minutes x rate, tools shared by the quantity. Factor 2 is fine |
| Is it allowed and safe? | who gets hurt if it fails, standard, patent known by chance |

Each answer: **yes, no or unknown, with a number and how you know it.** No: out, with the reason on record. Unknown is honest: name the smallest try that answers it, and do that try before the choice if the leader depends on it.
If everything is out, a must is wrong or a principle is missing. Ask the person which must may be softened.

## 3. Weigh the rest

1. **Four to eight criteria from at least three groups,** that differ between the concepts and do not overlap: function (how well it does its job, efficiency, stiffness, life), handling (grip, effort, looks, cleaning), making (cost at the real quantity, mass,
   steps, tools, supply), risk (unknowns, dependence on one shop), later (repair, change, recycling).
2. **Weights with the person, before any score.** (Level own: name the two criteria that count most for you, show them with the table, and let the person object.) Compare two at a time: which matters more? Your proposal, their yes. Weights chosen after the scores only justify a wish.
3. **Say what 0, 2 and 4 mean** for each criterion, with numbers where possible. Then two people give the same score.
4. **The same calculation for every concept.** Name the one or two numbers the choice hangs on (force, air flow, stiffness, mass, time) and work them out for each concept that is still in, with the same method, the same input and the same care.
   A number only for the favourite is no comparison. No formula at hand? A rough estimate for all of them, marked as such, beats an exact one for one.
5. **Score row by row,** all concepts on one criterion, not one concept from top to bottom. Each score with its reason. Half know the number? Then write "estimate".

```
uv run "${CLAUDE_SKILL_DIR}/scripts/concepts.py" new
uv run "${CLAUDE_SKILL_DIR}/scripts/concepts.py" write
```

## 4. How sure is it?

- **Clear:** the leader stays ahead in most trials with other weights and scores. Go on with it.
- **Thin:** the sum decides nothing. Look at the tipping points: which criterion or unknown would turn it? Answer that one with a try or a question, not with more decimals.
- **A 0 or 1 on an important criterion** stays a problem, also for the winner. Solve it now or say it aloud.
- **Take over:** what does a loser do better, and can the leader have it? The mix is a new concept: check it again.
- **One property is never the reason.** "Heavier" throws nobody out: perhaps that concept is more efficient, lies better in the hand, or was not refined yet. Only a failed must throws out, everything else goes into the sum. Each reason needs the numbers of both, further apart than the estimate is unsure.
- **Compare what the principles can reach, not the first drafts.** Walls, infill, lever lengths and ratios are the same kind and the same care for all. What can each still gain? Write it down as `potential`. If a loser would win after one obvious step, take that step and score again.
- **The table surprises you?** Then a criterion is missing or a weight is wrong. Find out which, do not bend scores.

## 5. The person decides

Show in one view: pictures side by side, out and why, scores, your recommendation in one sentence with the strongest argument against it, what is still unknown. They may choose another one, that is a reason to write down, not
to discuss away. Decision and runner-up go into `DECISIONS.md` with "decide again if". Then the chosen concept gets its card in `makeable:designing-parts`.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "The solution is obvious" | Then two others are found in five minutes, and it wins honestly |
| "Three concepts: small, medium, large" | One principle in three sizes |
| "It fails a must, but has the most points" | Out. Musts have no points |
| "71 against 69 percent, so A" | That is a tie |
| "I calculated the one I like, it works" | And the others? Then the pet idea wins, not the best one |
| "C is heavier, so C is out" | One number of five, on a draft nobody made light. What does C do better? |
| "Everything gets a 3" | The anchors are missing, or the criterion decides nothing |
