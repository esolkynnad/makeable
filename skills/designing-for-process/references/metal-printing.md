# Metal printing, laser in a powder bed

**Think:** a weld of thousands of layers on a plate. Heat has to flow down, stress pulls the part up at its edges, and everything that carries fit is machined afterwards.

| Point | Starting value | Origin |
|---|---|---|
| Wall | from 0.4 to 0.5, robust from 1 mm. Research parts go down to 0.1 | [P], [S1] |
| Overhang without support | from 45 degrees to the plate, depends on material and machine | [P] |
| Horizontal hole without support | up to about 6 to 8 mm, larger ones as a drop or roof shape | [P] |
| Allowance on faces that fit | 0.5 to 1 mm | [P] |
| Powder outlet from a closed space | two openings of at least 3 to 5 mm | [P] |

## What decides

1. **Only worth it for what other processes cannot do:** inner channels, one part instead of ten, material exactly along the force. A block with holes belongs under a mill.
2. **Orientation is a design decision:** it fixes supports, surface, strength, height and price. Choose it before the shape and design the overhangs as slopes, arches and drops.
3. **Supports hold and cool.** They have to be cut off. Can a tool get there? Place them on faces that are machined anyway.
4. **No large flat sections in the layer plane, no sudden changes:** stress lifts the edges. Even walls, round transitions.
5. **After printing:** relieve stress on the plate, saw off, remove supports, machine the fits. Give clamping and reference faces, as for a casting.
6. **Fatigue:** the raw surface is rough like a notch. Loaded faces are machined or calculated with a clear reduction.

Standard: ISO/ASTM 52911-1. [S1] https://utw10945.utweb.utexas.edu/sites/default/files/2025/7%20Slit%20Accuracy%20of%20Thin%20Walls%20in%20Laser%20Powder%20Bed%20.pdf
Read as a search summary, not in full.
