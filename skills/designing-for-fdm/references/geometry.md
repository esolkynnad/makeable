# Geometry, strength, screws and mechanisms for FDM

Origin of each value: **[S]** source found, mostly read as an excerpt. **[T]** textbook knowledge, not looked up again. **[H]** house value from our own prints.
Check [T] and [H] values against a standard or data sheet before a part becomes safety relevant.

## 1. Feature sizes, 0.4 mm nozzle

| Feature | Value | |
|---|---|---|
| Wall, loaded | 2.4 mm, 1.6 mm if calculated | [S] at least 1.5, better 2 |
| Wall, unloaded | 1.6 mm, dividers 0.8 mm | [S] limit 0.8 |
| Overhang | up to 45° without support | [S] |
| Bridge | clean up to 5 mm, 10 to 20 mm sag | [S] |
| Pin | from 2 mm, below that use metal | [S] |
| Hole | from 2 mm, drill precise holes to size | [S] [H] |
| Horizontal hole | teardrop or flat roof | [S] |
| Text | stroke from 0.8 mm, engraved rather than raised | [S] |
| Bed edge | 45° chamfer, 0.5 to 1 mm | [S] [H] |

## 2. Clean modelling [H]

1. Build outlines as offsets of one centre line, then all radii are concentric.
2. Slopes and rounds are real faces, never stacks of thin slices.
3. Bodies that are fused overlap by at least 0.15 mm. Tangential contact gives knife edges and open meshes.
4. Do not let three edges end in one point. Move them apart by 1 to 2 mm.
5. Round the outer edges of the smaller part first, attach it, then round the whole joint line in one go.
6. A planned fillet that fails is a design problem. Change order, radius or shape. Never drop it silently.
7. Free wall ends keep the full thickness. The rim only gets a chamfer of 0.4 to 0.8 mm.
8. Where a part sits in a filleted corner, its own edge needs a chamfer.

## 3. Strength

- Across the layers is the weakest direction. [S]
- Walls before infill: 1 to 3 walls about +51 %, infill 40 to 100 % about +60 % tensile strength in PLA. [S]
- Loaded parts: 4 walls, 40 to 50 % infill. Unloaded: 2 walls, 10 %. [H]
- Inner corner radius at least 0.5 x wall. Below 0.4 the notch stress rises steeply. [S]
- Safety: 3 sustained, 2 normal, 1.5 worst case. [H]
- **Creep:** plastic yields under sustained load far below its softening point. Avoid parts that stay tensioned, or make them re-tensionable. [S]

## 4. Temperature in permanent use, approximate [S]

| Material | Max °C | Use [T] |
|---|---|---|
| PLA | 50 | samples, indoors, stiff, brittle |
| PETG | 70 | standard for functional parts |
| ABS, ASA | 90 | warm places, ASA also outdoors |
| TPU | 60 | seals, damping |
| PA | 80 and more | wear, snap-fits, absorbs water |
| PC | 120 | high load and heat |

Keep 15 to 20 °C distance under load. Carbon-fibre filament is stiffer, not stronger, and weaker between the layers.

## 5. Screws and threads

| | M3 | M4 | M5 | M6 | M8 |
|---|---|---|---|---|---|
| Clearance hole, ISO 273 medium [T] | 3.4 | 4.5 | 5.5 | 6.6 | 9.0 |

Add 0.2 mm in print, holes come out small. [H]

| Thread in plastic | When | Rules |
|---|---|---|
| Heat-set insert | standard, opened often | boss 2 to 3 x outer diameter, hole depth = length + 2 threads, hole diameter from the maker [S] |
| Nut in a pocket | high load | the screw pulls through the part in compression [T] |
| Thread-forming screw | opened rarely | boss 2 x d, hole 0.83 to 0.90 x d [S] |
| Printed thread | from M6, low load | print upright, layer up to 0.2 mm [S] |

- Thread engagement: steel 1 x d, aluminium 2 x d, plastic 2 to 2.5 x d. [T]
- Large washer on plastic. Avoid countersunk heads, they split the part. [T]
- Melt the insert in from the side opposite the screw head, then the screw pulls it into the part. [H]
- Tightening torques for steel never apply to threads in plastic.

## 6. Snap hooks

- Taper the arm towards the tip and round the root. [S]
- Opened often: only 60 % of the strain allowed once. [S]
- A root radius of 1.5 mm instead of a sharp edge halved the stress on a 2 mm hook in our own FEM.
- The hook is relaxed when closed, and bends only at the edge, not along the whole way. [H]
- Insertion ramp about 30°, release ramp about 45°. The release ramp also absorbs tolerance. [H]
- Print hooks lying down if possible. Otherwise calculate with the strength across the layers. [H]

## 7. Bearings, shafts, gears

- One bearing fixed, the other may slide. Rotating ring tight, standing ring loose. [T]
- Bearing seat with crush ribs or a slot, shoulder only against the matching ring. [T]
- Shafts are metal, the printed part is the hub. [H]
- Torque through shape: flat, hex, key. Not through clamping alone. [T]
- Gears: module from 1, better 1.5 to 2, printed flat, backlash 0.1 to 0.2 mm. [S]

## 8. Print time and material [H]

Order that saves most: less height and volume, hollow areas open to the back or bottom, thinner wall as an even number of lines, thinner dividers, less infill last.
A three-part holder went from 565 g to 281 g this way. Slice before and after: below 5 % it is not worth it.
Never save at screws, hooks, bearings, the foot width against tipping and the edge a finger touches.

## Open gaps

Allowed sustained stress of printed plastics, pull-out force of heat-set inserts, living hinges.

## Sources

- Hubs FDM guide: https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/
- FFF features: https://louisville.edu/amist/amist-print-farm/design-rules-for-fff-3d-printing-cheat-sheet
- Walls and infill: https://mdpi-res.com/d_attachment/polymers/polymers-17-01797/article_deploy/polymers-17-01797.pdf
- Inserts: https://www.spirol.com/resources/white-papers/how-to-design-the-proper-hole-for-heat-ultrasonic-inserts/
- Thread-forming screws: https://www.ejot.de/medias/sys_master/Industry_Flyer/Industry_Flyer/h59/hd9/9331657768990/EJOT-DELTA-PT-Flyer-08.23-de.pdf
- Snap-fits, Bayer: https://fab.cba.mit.edu/classes/S62.12/people/vernelle.noel/Plastic_Snap_fit_design.pdf
- Radii and ribs: https://en.wikipedia.org/wiki/Design_of_plastic_components
- Creep of PLA: https://arxiv.org/abs/2302.11240v2
- Temperatures: https://skynett81.github.io/3dprintforge/en/kb/filaments/comparison
- Fixed and floating bearings: https://medias-at.schaeffler.com/en/knowledge-center/plain-bearings/design-of-bearing-arrangements
- Threads: https://blog.snapmaker.com/blog/3d-printing-threads/
- Gears: https://www.sovol3d.com/blogs/news/3d-printing-gears-that-actually-work-backlash-orientation-and-material-tips
