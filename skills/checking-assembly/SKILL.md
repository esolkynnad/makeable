---
name: checking-assembly
description: Use when a design has two or more parts, before it is shown, exported, printed or called done, and whenever someone asks whether something can be assembled, taken apart, screwed together or serviced. Covers gearboxes, shafts and bearings, enclosures with lids, clamps, hinges, snap-fits and screwed joints.
---

# Checking assembly

A model shows parts in their final place. It does not show whether they can get there. Trapped parts, screws without tool access and parts that
nothing holds look perfect in every picture.

**Rule: an assembly is not done until a written order exists in which every part reaches its place, and every part has something that holds it.**

## 1. Measure

Export every part in its assembled position, one STEP or STL file per part, named after the part. Include screws, bearings and bought parts as simple bodies. Then:

```
uv run "${CLAUDE_SKILL_DIR}/scripts/assembly_check.py" base.step lid.step screw_1.step --plan plan.json
```

| Line | Meaning | Usual fix |
|---|---|---|
| `overlap` | two parts occupy the same space | wrong gap or position. A thread or press fit belongs in the plan |
| `floating` | a part touches nothing | forgotten bearing, spacer or support |
| `order ... trapped` | no way in, neither in one straight move nor in two | split the housing, open one side, make one shoulder a separate ring |
| `tool` | the driver hits a part that is already there | turn the screw round, add an access hole, change the order |
| `retention` | a finished part can still leave, or the part named in `held_by` stops it too late or not at all | add a stop, ring, screw or snap, bring the stop closer. Or give the reason under `held_by` |
| `turning` | a rotor drags the part beside it along: nothing stops it, or a stop so shallow that the part climbs out | deeper foot or pocket, a second stop, or something that holds it down. It may turn along: `with` |

`plan.json` holds only what geometry cannot show: screws and what they thread into, planned snap travel, flexible parts, pre-assembled groups, and what
holds a part. `--help` shows every key. A plan entry is a claim about the real object. Never add one only to silence a line.
`ignore` is for cables, foam and other soft things. A nut, screw or bearing is never ignored: a part left out is not checked, the last line names it, and so does your answer.
A nut belongs to the group its screw closes, otherwise it looks as if it had to go in afterwards.
A `held_by` entry is a claim, and the script measures it: "crank above it" is worth nothing if the hopper is out of its pocket before the crank stops it.
**Something turns in use?** Name it under `rotors`, with its axis. Every part within 2 mm of it is then turned as well, to see what stops it and how deep.

**Read the order, not only the OK.** If it starts with a shaft or a pin instead of the part that stands on the bench, something can only go in before the housing exists.
Either that is a sub-assembly, such as a rod with its cross pin or a tray with its inserts. Then name it under `groups` and run again. Or it is a design fault.
The script finds *an* order, not the one you wrote down. If you promise "module A, then module B", put each module under `groups`: only then a bearing that has to pass the
neighbour's gear shows up as trapped.

If `uv` is missing: `python -m pip install numpy scipy trimesh networkx manifold3d cadquery-ocp-novtk`, then run the script with `python`.

## 2. Check by hand what the script cannot see

1. **Located once.** For each part and direction, exactly one feature sets the position. Two shoulders, two dowels in round holes or a bearing pressed
   against both sides fight each other. Fix: one stays, the other gets clearance or a slot.
2. **Shafts:** one bearing is fixed in both directions, the other may slide. Rotating ring tight, standing ring loose.
3. **Torque path:** every gear, pulley and lever has a flat, key, spline or hex. Friction alone is not a joint.
4. **Hands:** 25 mm beside a small part held with two fingers, 45 mm around a part held in the fist.
5. **Wrong way round:** can a part go in rotated or flipped? Make it impossible or irrelevant.
6. **Lead-in:** every joint has a chamfer, and parts centre themselves before they clamp or snap.
7. **Turning or tilting while inserting** (bayonet, tilt and slide) and more than two moves are reported as trapped. In, then sideways into a slot, is found. Describe the path and check the tightest position.
   The script measures play only for parts whose `held_by` names another part. Check the others in every direction, and whether the part that stops a turning one is held itself.
8. **Taking apart:** wear parts come out without breaking anything.

## 3. Write it down

Give the person the order as numbered steps: part, direction, tool, what holds it. If a step needs three hands or a trick, change the design.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "The shaft just goes through" | Through what? Both shoulders are wider than the bore |
| "They can glue the housing around it" | Then it is two parts. Model it as two parts |
| "There is a hole for the screw" | Is there 80 mm for the driver above it? |
| "The gears mesh at the right distance" | Can the second one still slide in when the first one is there? |
| "The script says OK" | It did not check double location, hands or strength |
