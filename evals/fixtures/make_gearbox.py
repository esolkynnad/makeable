# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["build123d"]
# ///
"""Gearbox with three planted faults: the input shaft cannot get in, one lid screw has no tool access, nothing holds the bearing cover."""
import pathlib
from build123d import *

out = pathlib.Path(__file__).parent / "gearbox"
X = lambda d, x0, x1, y, z: Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(d / 2, x1 - x0)
Z = lambda d, z0, z1, x, y: Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)
box = lambda x0, x1, y0, y1, z0, z1: Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
corners = [(5, 5), (75, 5), (5, 65), (75, 65)]

housing = box(0, 80, 0, 70, 0, 50) - box(6, 74, 6, 64, 4, 51)
for x, y in corners:
    housing += box(x - 5, x + 5, y - 5, y + 5, 4, 50)
    housing -= Z(2.5, 38, 51, x, y)
housing -= X(8.4, 2, 7, 22, 26) + X(8.4, 73, 81, 22, 26)                    # input: blind on the left, through on the right
housing -= X(8.4, 2, 7, 46, 26) + X(34, 69, 81, 46, 26)                     # output: the gear fits through the right bore
shaft_in = X(8, 2.3, 95, 22, 26) + X(14, 20, 34, 22, 26)                    # pinion in one piece with the shaft
shaft_out = X(8, 2.3, 95, 46, 26) + X(33, 21, 33, 46, 26)
cover = X(33.6, 74, 80, 46, 26) + X(33.6, 80, 83, 46, 26) - X(8.4, 73, 84, 46, 26)
lid = box(0, 80, 0, 70, 50, 54)
for x, y in corners:
    lid -= Z(3.6, 49, 55, x, y)
lid += box(66, 80, 54, 58, 54, 66) + box(66, 80, 54, 70, 66, 69)            # cable shelf above the rear right screw
parts = {"housing": housing, "shaft_in": shaft_in, "shaft_out": shaft_out, "bearing_cover": cover, "lid": lid}
for i, (x, y) in enumerate(corners, 1):
    parts[f"screw_{i}"] = Z(3, 42, 54, x, y) + Z(5.7, 54, 55.7, x, y)
out.mkdir(exist_ok=True)
for name, p in parts.items():
    export_step(p, str(out / f"{name}.step"))
