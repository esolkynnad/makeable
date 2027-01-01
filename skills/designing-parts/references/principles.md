# Principles: how an engineer looks at a design

Every engineer knows these from the first year, and so do you. They still get skipped, for one reason: a familiar shape comes to mind first, and the calculation afterwards only confirms
that it holds. So this is not a list to know. It is a step to carry out.

**A design is not good because it passes the calculation. It is good when none of these questions improves it any more.**

## How to use it

1. **Before any shape: draw the flows.** For force that means a line through the part with the moment at three to five places on it, not one number for the whole part. What goes in, through and out? Force and moment first, then motion, heat, fluid, cable, material, and the hand of the person. For each: where does it enter,
   where does it leave, what is the most direct way between the two? Write it down in a few lines, with numbers.
2. **Ask what the ideal would be** if access, process and cost did not matter. Then give up as little of it as possible. A restriction is a task to solve, not a reason to accept a worse principle.
3. **Make the first design. Then attack it.** Go through all questions below against that design. Each "yes, it could" is a change of the principle or the shape. More material is the last
   answer, never the first.
4. **Repeat** until one full pass changes nothing that matters. The first shape almost never survives. If yours did, you defended it instead of testing it.
5. **Record it in three lines:** the first shape, what was wrong with it by which principle, what it became.

If you can start agents, give this file, the requirements and pictures of the design to a fresh one and ask what an experienced engineer would criticise first. Do not tell it why you chose the shape.

## Force

| # | Question | Why |
|---|---|---|
| 1 | Can the support move to the load, or the load to the support? | Moment grows with the lever, deflection with its third power |
| 2 | Can bending become tension or compression? | Under tension all material works, in bending mostly the outer fibres. Torsion on open sections is worst |
| 3 | Can forces cancel inside the part or the group? | Symmetry, two-sided support and closed loops keep load away from fasteners and bearings |
| 4 | Are the holding points on both sides of the load and far apart? | Reaction = moment / distance. All on one side means the part levers itself off |
| 5 | Where does it give way first, and is it stiff there? | A large moment meets a weak section: bend, neck, root, cut-out. This place makes most of the give, so stiffen it first and only it. `calc.py path` of `makeable:calculating-parts` names it. Stiffness grows with the third power of the height, only linearly with the width: ribs, flanges, hollow and closed sections beat thickness |
| 6 | Does the section follow the moment along the part, around every corner and into the foot or the plate? | A corner passes the moment on in full. Constant section means either too weak at one end or wasted at the other |
| 7 | Does the force flow without sudden turns or jumps in section? | Stress piles up at notches, sharp loaded inner corners and where stiff meets soft |
| 8 | Does the load tighten the joint instead of opening it? | Hooks, wedges, gravity and shoulders hold better the harder one pulls. Screws and glue are weak against peeling |
| 9 | Is it strength, stiffness or stability that decides? | Each needs a different measure: material, height, or shorter free length |

What principle 5 is worth, 40 wide, bent over the flat side:

| Section | Material | Stiffness | Strength |
|---|---|---|---|
| flat, 6 thick | 240 mm2 | 1 | 1 |
| 3 thick, two ribs 3 wide, 12 high | 192 mm2 | 4.8 | 1.4 |

## Function

| # | Question | Why |
|---|---|---|
| 10 | Is every position fixed exactly once, and every force on exactly one path? | Fitted twice means it jams or nobody knows which surface carries |
| 11 | Does one feature do two jobs that fight each other? | Split them: one surface locates, another carries. The other way round, parts without a job of their own are merged |
| 12 | What can go? | Fewer parts, faces, different dimensions and tools. Simple means nothing left to remove, not crude |
| 13 | What happens at overload, misuse, wear or a wrong assembly? | It should show early, fail in the harmless direction, or not be possible |

## Making and use

| # | Question | Why |
|---|---|---|
| 14 | What does this process give for free, and what does it punish? | The shape belongs to the process. A milled shape that is printed wastes both. See `makeable:designing-for-process` |
| 15 | Is every wall as thick as its neighbours, inside and outside parallel? | Jumps in thickness make weak spots, sink marks, warping and extra time |
| 16 | Is access for tool, hand and part solved in the shape? | Access never justifies moving a joint to a place where it carries badly |
| 17 | Does it still work when each dimension is off by its tolerance? | Short dimension chains, one adjusting place, lead-ins, or something that gives way |
| 18 | Does the person understand and reach it without instructions? | See `ergonomics.md` |

## Form

| # | Question | Why |
|---|---|---|
| 19 | Does the outline show what the part does? | A shape that follows its flows looks right without decoration |
| 20 | Are equal things equal? | Same edge, same radius, same distance, all the way round and at both ends. Each difference needs a reason |
| 21 | Is there one clear idea, or parts stuck together? | See `appearance.md` |

## Other flows, same thinking

Heat: short way, large section, large surface at the end. Fluid: slow changes of section, few and wide turns, no dead corners. Motion: guide long against its width, drive close to the friction.
Vibration: stiffen or move mass away from the frequency. Electricity: short loops, separate power from signal. When a design depends on one of these, collect its basic rules first, from a
textbook or a good source, and treat them like the tables above.

**Loose goods** (screws, grain, balls, parts that slide, roll or get sorted): intuition fails here, so simulate the flow with rigid bodies, for example MuJoCo, before the concept is shown. Use the real shapes, at least ten random
mixes and different friction. Report how many go right, wrong **and** stay stuck. Three rules from a hand-cranked screw sorter: nubs that should carry the goods jam them, a shallow gap lets swinging parts through early, and a guide that pushes the heap towards the gap
blocks it. Simulation and model must share one file of dimensions. Look at every guide from above and in section: a collision check finds overlaps, never a gap the goods escape through.
A gap that sorts by the head must be wider than the thickest shank from its first stage on, also under the feed. Closed under the feed, everything stays lying there. So the feed gets a bin of its own for what is too small, and one set of gaps
covers about a factor of two in size. After the clean build, measure the sliding surfaces against the simulated model. If they moved by more than the print tolerance, simulate again.

## When principles fight

Safety, then function, then assembly and making, then use and looks, then cost. Say which principle lost and why. "It was easier to model" is not a reason.
