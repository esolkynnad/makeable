# Form from force: brackets, holders, hooks, arms, levers, stands

Form follows function, and it may look exciting. A part that shows how it carries its load looks right without decoration. A plate bent at right angles until it reaches the
load is the first idea of every beginner and of every language model. It is almost always the wrong one.

## Before choosing a shape

1. **Draw the load line**: the point where the load acts and its direction, first the normal load, then the worst pull a person can apply.
2. **Put the support on the load line.** The first question is not how thick the arm must be, but how to get rid of the lever.
   Move the fasteners to the load, or the load to the fasteners.
3. **Fasteners on both sides of the load line**, as far apart as the form allows. All of them on one side of the load is a design fault, even if the numbers pass:
   the part becomes a crowbar and the nearest screw carries a multiple of the load.
   `screw pull = load x lever / distance from the screw to the edge the part tips about`
4. **"The screwdriver does not reach there" is a task, not a reason to move the screw.** Options: access hole through the lower arm, ears beside the arm, a separate base plate the part
   slides or snaps onto, screws from the side.
5. **Draw the path from load to support as one curve.** Hook under a surface: an open C that starts above the load and swings round it. Shelf bracket: a triangle or a bow. Stand: legs that run
   towards the load. Every sharp turn is a place where force has to go round a corner.

## Shape the section

- **Depth follows the bending moment**: deepest where load times lever is largest, slim at the free end and where the moment is zero. That gives the taper that makes a part look alive.
- **Height beats thickness.** Stiffness grows with the third power of the height in the direction of bending. Two side ribs do more than a thicker plate:

| Section, 40 wide | Material | Stiffness | Strength |
|---|---|---|---|
| flat, 6 thick | 240 mm2 | 1 | 1 |
| 3 thick, two side ribs 3 wide and 12 high | 192 mm2 | 4.8 | 1.4 |

- Ribs run along the force and fade out into the surface. They do not end in the middle of a loaded area. Rib height at most about 4 times its thickness, or it buckles and looks thin.
- **Curves carry more on the inside.** With an inner radius of half the section depth the inner fibre sees about 1.5 times the stress of the straight formula. Keep the inner radius at least as
  large as the section is deep.
- Printed: the curve lies in the bed plane, so the layers follow the force. Ribs then need their underside at 45 degrees or stand on the bed.

## Make it look intended

1. **One main curve.** The outline is a single line with continuous curvature, drawn first as a spline or tangent arcs, not a chain of plates with rounded corners.
2. **Inner and outer line belong together**: parallel, or with a taper that changes evenly from one end to the other.
3. **One edge treatment all round.** The same chamfer or radius runs along the whole outline without stopping, changing width or colliding with the next. If it breaks somewhere, change
   the form there, not the edge.
4. **At most two radii families**: the big curve, the edge. Everything else follows from the wall.
5. **Ribs are lines of the design**: same thickness, same distance to the edge, same run-out at both ends.
6. Contact surfaces follow what they carry: a saddle for a headband, a groove for a cable, without corners that press.

## Test before you show it

| Question | Fault if |
|---|---|
| Where is the load line, where are the fasteners? | all fasteners on one side |
| Largest lever between load and support | longer than the thing you hold is deep |
| Pull on the most loaded screw | more than twice its share of the load |
| Section where the moment is largest | same as at the free end |
| Outline without its edges, as a black silhouette | looks like a bent strip, a box or a pipe clamp |
| Edge band followed once round the part | changes width, stops, or disappears |

If one line fails, change the principle. A thicker plate is not an answer.
