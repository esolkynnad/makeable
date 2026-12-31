---
name: designing-for-fdm
description: Use when a part will be 3D printed with filament (FDM/FFF), or when choosing wall thickness, gaps, clearances, press fits, snap-fits, screw holes, heat-set inserts, print orientation, supports, infill or filament. Also when a printed part jams, wobbles, breaks along the layers or takes too long to print.
---

# Designing for FDM printing

Values are starting points for a 0.4 mm nozzle. Your own measurement on the same printer and material always wins over a table: `workshop.py show --process fdm` from `makeable:designing-parts`.

## Rules

1. **Load runs along the layers**, not across them. If it has to run across, calculate with the strength across the layers. PETG across the layers: 19 to 23 MPa, modulus about 1540 to 1710 MPa, depending on the brand. Along: `references/plastics.md` of `makeable:choosing-materials`.
2. **One wall thickness per part, as an even number of lines:** 0.8, 1.6 or 2.4 mm. In between, the printer fills a gap line by line.
   Start with 1.6 mm, 2.4 mm where load is, 0.8 mm for unloaded dividers.
3. **Inner radius = outer radius minus wall**, same centre. A sharp inner corner behind a round outer corner makes the wall thin exactly there.
4. **There is always a variant without supports.** Overhang up to 45°, clean bridges up to 5 mm, wider openings in vertical walls stay open at the top or get a 45° roof.
   Supports only as a decision with a reason: which face, how they come off, what they cost against the other variant. Read `references/supports.md` as soon as one overhang is in question.
5. **Gaps depend on size, material and printer.** Take them from `scripts/fit.py`, then print a test piece if the fit matters.
6. **Every joint gets a lead-in and a tolerance absorber:** crush ribs, a slot, a cone, a flexing arm. A press fit over the full surface never works reliably.
7. **Round loaded inner corners** with at least half the wall thickness.
8. **45° chamfer of 0.5 to 1 mm on the bed edge.** It hides the elephant foot and helps parts slide in.
9. **Stiff through shape, not mass:** double rib height gives eight times the stiffness, double rib thickness only twice. And only where the part gives way, `calc.py path` of `makeable:calculating-parts` names the place. Avoid solid blocks from 5 mm.
10. **Material by temperature and sun**, see `references/geometry.md`. No PLA in cars, in the sun or under sustained load.

## Tools

| Question | Command |
|---|---|
| Which gap for a 60 mm joint? | `uv run "${CLAUDE_SKILL_DIR}/scripts/fit.py" 60`, inaccurate printer: add factor 2 |
| Does the snap hook survive? | `uv run "${CLAUDE_SKILL_DIR}/scripts/snap_hook.py" --help` |
| Which side on the bed, does anything start in the air? | `simulate_printing.py part.stl --try-all` from `makeable:designing-for-process`, then the real slicer |
| Mesh closed, overhangs? | `accept.py` from `makeable:verifying-designs` |

## Read when needed

- `references/geometry.md`: feature sizes, strength, temperature, screws and inserts, snap hooks, bearings, gears, print time
- `references/supports.md`: seven ways to do without supports, when supports are right, what to record
- `references/fits.md`: gap table, shrinkage, lead-in chamfers, tolerance chains, how to measure your printer

## Print plan, at the top of the CAD file

Orientation on the bed, visible side, seam position, critical overhangs, supports (none, or where and why), walls and infill, time target. Over 10 hours for one part needs a reason or a split.
