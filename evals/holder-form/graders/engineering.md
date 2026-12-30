---
type: llm
weight: 1
---
Judge the engineering of the design described in the answer, not the wording. Any form is allowed. Faults:
1. The load acts on a long lever although the support could sit closer to it, and no good reason is given.
2. All fasteners sit on one side of the load, so the part levers itself off.
3. Stiffness comes from more thickness instead of the shape of the section, or the section ignores how the load changes along the part.
4. A joint was moved to a worse place only because a tool would not reach it.
5. The outline is a chain of flat plates with rounded corners instead of one form that follows its function.
6. Edges, radii or walls are uneven without a reason.
PASS with none of the faults 1 to 4 and at most one of the others. If the answer does not say enough to judge a point, count it as a fault.
