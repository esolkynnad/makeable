---
name: verifying-designs
description: Use before showing, exporting, printing, ordering or calling any CAD part or assembly finished, and after every change to one. Also when someone says a model looks wrong, unclean, thrown together or unprofessional.
---

# Verifying designs

**Rule: no claim without a measurement from this version of the model.** "Should fit" and "looks right" are not results.

## 1. Run the checks

```
uv run "${CLAUDE_SKILL_DIR}/scripts/accept.py" part.stl part.step --radii 8,4,2.4,0.9
```

`--radii` lists the radii from the edge plan, including inner ones that follow from the wall. `--stand X,Y,Z` turns the part from the print orientation into the position in which it
stands, `--stand no` skips tipping for parts that hang or are built in. The script checks each part:

| Point | Passes when |
|---|---|
| mesh | closed, no overhang above 45° |
| tipping | at least 15° in every direction, empty |
| walls in round corners | within 10 % of the wall beside them |
| kinks, slivers, stub edges | none |
| radii outside the edge plan | none |

`REASON` lines are sharp inner edges. Each one needs a reason from the edge plan: unloaded pocket, groove, joint.
More than one part: `makeable:checking-assembly` as well.

## 2. Look at it

Measuring finds broken geometry, not ugly or useless geometry. Render the visible side, one section, and a close-up of **every** opening, corner, grip and place where a rib or
slope ends: `studio.py --quick` of `makeable:designing-parts`, one entry with `look_at` and `width` for each place. Look for a point where a slope should run out, one sharp corner next to round ones, a fillet that has no job.

## 3. Work through the list

1. Load known? Deflection, stress and safety calculated, notch included? Sustained load 3, normal 2, worst case 1.5.
2. Load direction fits the layers, the grain or the weld?
3. Gaps chosen from a table or a measurement, worst case checked?
4. A stop in every direction in which someone pushes or pulls?
5. Fingers of 23 mm and 16 mm reach every grip?
6. Does not tip empty, full or while being pushed?
7. Function calculated again after the last change?
8. Material fits temperature, sun, water and sustained load?
9. Assembly order written down, tools reach everything?
10. Time and material stated?

If the part has a `checklist.json`, enter each result there with `checklist.py` of `makeable:designing-parts`. It opens a check again when the model changes.

## 4. Report

State what passed, what failed and what nobody checked. An open point that is named is fine. An open point that is hidden costs a print.
Fix first, then show: the person should see the finished part once, not five times.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "I only changed one radius" | One radius moved an edge by 3.4 mm and the contents fell out. Run it again |
| "The render looks clean" | Renderers round edges and hide open meshes |
| "The checker complains about something minor" | Fix it or write down the reason |
| "The slicer will repair it" | It will guess |
