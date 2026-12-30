# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0"]
# ///
"""uv run tests/test_assembly_check.py"""
import pathlib, sys
import numpy as np, pytest, trimesh
import manifold3d as m3

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/checking-assembly/scripts"))
from assembly_check import Assembly


def box(x0, x1, y0, y1, z0, z1):
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def rod(d, z0, z1, x=0, y=0):
    return m3.Manifold.cylinder(z1 - z0, d / 2, d / 2, 48).translate([x, y, z0])


def mesh(m):
    q = m.to_mesh()
    return trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False)


def check(parts, **plan):
    return Assembly({n: mesh(m) for n, m in parts.items()}, plan, px=.25).run()


CUP = box(0, 40, 0, 40, 0, 20) - box(2, 38, 2, 38, 2, 21)
BASE = CUP + box(2, 10, 2, 10, 1, 20) - rod(2.5, 8, 21, 6, 6)
LID = box(0, 40, 0, 40, 20, 22) - rod(3.4, 19, 23, 6, 6)
SCREW = rod(3, 10, 22, 6, 6) + rod(5.5, 22, 24, 6, 6)
PLAN = {"screws": {"screw": {"axis": [0, 0, 1], "into": ["base"]}}}


def test_screwed_box_is_fine():
    lines, opened, steps = check({"base": BASE, "lid": LID, "screw": SCREW}, **PLAN)
    assert not opened, lines
    assert steps["assembly"] == ["base", "lid", "screw"]


def test_loose_lid_needs_a_reason():
    parts = {"base": CUP, "lid": box(0, 40, 0, 40, 20, 22)}
    assert any("retention" in o for o in check(parts)[1])
    assert not check(parts, held_by={"lid": "gravity"})[1]


def test_screw_under_a_shelf_has_no_tool_access():
    base = BASE + box(0, 2, 0, 40, 0, 50) + box(0, 40, 0, 40, 50, 52)
    lid = LID - box(-1, 2.2, -1, 41, 19, 23)
    opened = check({"base": base, "lid": lid, "screw": SCREW}, **PLAN)[1]
    assert any(o.startswith("tool") for o in opened), opened


def test_shaft_in_two_blind_bores_is_trapped():
    housing = box(-10, 10, -10, 10, 0, 40) - box(-8, 11, -8, 8, 5, 35) - rod(5.2, 2, 38)
    opened = check({"housing": housing, "shaft": rod(5, 2.2, 37.8)})[1]
    assert any("shaft is trapped" in o or "housing is trapped" in o for o in opened), opened


def test_far_thin_wall_blocks():
    tunnel = box(0, 200, 0, 20, 0, 20) - box(-1, 199.5, 2, 18, 2, 18)      # 0.5 mm wall at the far end
    _, opened, steps = check({"tunnel": tunnel, "slider": box(1, 5, 2.2, 17.8, 2.2, 17.8)}, held_by={"slider": "friction"})
    assert not opened
    a = Assembly({"tunnel": mesh(tunnel), "slider": mesh(box(1, 5, 2.2, 17.8, 2.2, 17.8))}, {}, px=.5)
    ways = a.exits(["slider"], {"tunnel"})
    assert len(ways) == 1 and np.allclose(ways[0], [-1, 0, 0])


def test_snap_needs_planned_slack():
    pocket = box(0, 20, 0, 20, 0, 10) - box(2, 18, 2, 18, 2, 11) - box(1.4, 2.1, 6, 14, 5, 7)
    clip = box(2.2, 17.8, 2.2, 17.8, 2.1, 10) + box(1.6, 2.3, 7, 13, 5.2, 6.8)
    parts = {"pocket": pocket, "clip": clip}
    assert any("trapped" in o for o in check(parts)[1])
    assert not check(parts, slack={"clip": .7}, held_by={"clip": "snap"})[1]


def test_overlap_and_floating():
    opened = check({"a": box(0, 10, 0, 10, 0, 10), "b": box(9, 20, 0, 10, 0, 10), "c": box(50, 60, 0, 10, 0, 10)})[1]
    assert any("a and b share 100.0" in o for o in opened) and any(o.startswith("floating") and o.endswith(" c") for o in opened), opened


def test_group_goes_in_as_one_unit():
    housing = box(0, 40, 0, 40, 0, 30) - box(2, 38, 2, 38, 2, 31)
    ring = (rod(20, 5, 15) - rod(5.2, 4, 16)).translate([20, 20, 0])
    pin = (rod(5, 2.1, 25) + rod(12, 2.1, 4.9) + rod(12, 15.1, 18)).translate([20, 20, 0])     # collar on both sides of the ring
    opened = check({"housing": housing, "ring": ring, "pin": pin}, groups={"unit": ["ring", "pin"]})[1]
    assert any("trapped" in o for o in opened)          # the ring cannot get onto the pin
    split = {"housing": housing, "ring": ring, "pin": pin - box(0, 40, 0, 40, 15, 18.05), "cap": (rod(12, 15.1, 18) - rod(5.2, 15, 19)).translate([20, 20, 0])}
    split["pin"] = split["pin"] + (rod(5, 14, 19)).translate([20, 20, 0])
    _, opened, steps = check(split, groups={"unit": ["ring", "pin", "cap"]}, held_by={"unit": "lid", "cap": "glue"})
    assert not opened, opened
    assert steps["group unit"][-1] == "cap" and steps["assembly"] == ["housing", "unit"]


def test_each_fault_is_named_once():
    """Blocked screw and loose cap in one box: two causes, not a chain of follow-up errors."""
    base = BASE + box(0, 2, 0, 40, 0, 50) + box(0, 12, 0, 40, 50, 52)
    lid = LID - box(-1, 2.2, -1, 41, 19, 23) - rod(8, 19, 23, 32, 32)
    parts = {"base": base, "lid": lid, "screw": SCREW, "cap": rod(7.6, 20.5, 22, 32, 32) + rod(10, 22, 24, 32, 32)}
    opened = check(parts, **PLAN)[1]
    assert sum(o.startswith("tool") for o in opened) == 1 and any("retention: cap" in o for o in opened), opened
    assert not any("trapped" in o for o in opened), opened


def test_unknown_name_in_plan_stops():
    with pytest.raises(SystemExit):
        check({"a": CUP, "b": LID}, slack={"lit": 1})


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
