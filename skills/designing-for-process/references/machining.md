# Milling and turning

**Think:** a block, a tool with a radius that comes straight from one side, and a vice. Good parts are finished in one or two setups.

| Point | Starting value | Origin |
|---|---|---|
| Inner corner radius, upright | at least a third of the pocket depth, a little larger than the cutter radius | [S1] |
| Pocket depth | up to 4 times its width, 3 to 4 times the cutter diameter | [S1], [S2] |
| Floor of a pocket | sharp, or radius 0.1 or 1 mm | [S1] |
| Thinnest wall | metal 0.8 mm, plastic 1.5 mm, high walls more | [S1] |
| Thread | 1.5 times the diameter is enough in steel, 2 in aluminium. Blind hole 3 pitches deeper than the thread | [P] |
| Tolerance without extra effort | plus or minus 0.1 mm. Bores for bearings and pins on purpose, for example H7 | [P] |
| Stock to remove | 1 to 2 mm per side of the raw block, saw cut more | [P] |

## What decides

1. **Does the cutter reach every face?** From which side? Count the setups. Undercuts need a T-slot cutter or five axes. `process_check.py mill` shows faces no setup reaches.
2. **Which block?** Choose a standard plate or bar just above the size. Turning the part by a few degrees or splitting it can halve the block. Name the block in the result.
3. **Clamping:** two parallel faces of at least 5 mm height for the vice, in each setup. The last setup needs them too. Soft jaws or tabs if the shape is curved.
4. **Reference faces first:** faces that must fit each other are cut in the same setup.
5. **Light by pockets, not by thin plates:** remove material in the middle of the section, leave flanges at the outside and webs where the force runs. All pockets with the same corner radius.
6. **Outside corners: chamfer.** It is one pass of a cutter. An outer rounding needs a form cutter or slow 3D passes. Curved outlines in the plane are cheap, curved surfaces are not.
7. **Sharp mating corner?** Relief hole in the corner of the pocket, not a smaller cutter.
8. **Holes:** drill perpendicular into a flat face, standard diameters, through holes where possible.
9. **Thin plates warp** when one side is removed from rolled material. Remove evenly on both sides or use stress-relieved plate.
10. **Turning** when it is round: cheap, exact, good surface. Groove at each shoulder, centre bore for long parts, length up to about 3 times the diameter without support [P].

**Supplier gets:** STEP, drawing with the few tight tolerances, threads, surface, material with condition such as EN AW-6082 T6, edges broken 0.2 to 0.5.

[S1] https://www.hubs.com/knowledge-base/how-design-parts-cnc-machining/ · https://xometry.com/resources/machining/10-tips-improve-cad-cnc-design
[S2] https://www.3ds.com/make/solutions/blog/cnc-milling-finishing-and-design-guidelines
Read as search summaries, not in full.
