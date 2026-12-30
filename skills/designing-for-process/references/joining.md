# Joining: screw, rivet, weld, glue, clip

**The joint shapes the part.** A glued part with the geometry of a screwed part fails, because glue needs area and screws need edge distance.

| Joint | Shape it wants | Weak against |
|---|---|---|
| Screw | thick enough to clamp, edge distance 1.5 to 2 diameters, access for the tool | few high forces, loosening |
| Rivet | thin sheets, overlap, both sides reachable or blind rivet | cannot be opened without damage |
| Weld | equal thickness, same material, seam reachable, away from the highest stress | heat distorts, softens hardened aluminium |
| Glue | large overlap in shear, even gap | peel, cleavage, heat, creep, dirty surfaces |
| Clip, tab and slot | elastic arm with a stop, load not on the arm | wear, brittle material |
| Press fit | round, stiff, exact | thin walls, plastic creeps |

## Glue

- Turn peel into shear: overlap, tongue and groove, tube in tube, a wrapped edge. Peel and cleavage are the weak loads [S1].
- Most stress sits at the ends of the overlap. More width helps more than more length [S1]. Thin the ends of stiff parts.
- Gap 0.1 to 0.5 mm, set by small ribs or beads, not by hand pressure [S1].
- Overlap about 10 to 20 times the thickness for metal sheets [P]. Calculate with the data sheet, safety 3 or more for sustained load.
- Plan surface preparation, positioning while it hardens, and how to check it. A glued joint cannot be inspected from outside.

## Weld

- Seams where the force is small and in the direction of the force. No crossing seams, no lumps of seams in one corner.
- Tab and slot positions the parts without a jig. Weld symmetrically so it bends less. Machine fits after welding.

[S1] https://multimedia.3m.com/mws/media/79082O/joint-design-for-structural-adhesives-technical-bulletin.pdf · https://www.3m.com/3M/en_US/bonding-and-assembly-us/resources/science-of-adhesion/adhesive-joints-strength/
Read as search summaries, not in full.
