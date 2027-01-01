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


def slotted():
    """A wall with a screw hole along x and a slot for the nut, open only to the inside of the housing, like the nut pockets of a split housing."""
    wall = box(0, 20, 0, 12, 0, 20) + box(0, 20, 0, 40, -2, 0) + box(0, 20, 0, 40, 20, 22) + box(-2, 0, 0, 40, -2, 22)
    return wall - box(8, 11, 3, 13, 7, 13) - rod(3.4, -5, 30).rotate([0, 90, 0]).translate([0, 6, 10])


def test_nut_goes_into_its_slot_in_two_moves():
    nut = box(8.2, 10.8, 3.3, 8.7, 7.2, 12.8) - rod(3, 0, 20).rotate([0, 90, 0]).translate([0, 6, 10])
    screw = rod(3, 2, 20).rotate([0, 90, 0]).translate([0, 6, 10]) + rod(6, 20, 22).rotate([0, 90, 0]).translate([0, 6, 10])
    plan = {"screws": {"screw": {"axis": [1, 0, 0], "into": ["nut"]}}}
    lines, opened, steps = check({"wall": slotted(), "nut": nut, "screw": screw}, **plan)
    assert not opened, lines
    assert steps["assembly"] == ["wall", "nut", "screw"] and any("2. nut, push along" in x for x in lines), lines
    lid = box(0, 20, 12, 40, 0, 20)                                         # fills the inside: the slot is still there, the way is not
    assert any("nut is trapped" in o for o in check({"wall": slotted() + lid, "nut": nut, "screw": screw}, **plan)[1])
    assert any("nut" in o for o in check({"wall": slotted(), "nut": nut})[1]), "without its screw it falls out the way it came"
    lean = lambda m: m.rotate([22, 0, 0])                                       # the slot points where nobody steps to
    assert not check({"wall": lean(slotted()), "nut": lean(nut), "screw": lean(screw)}, **plan)[1]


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
    for plan in ({"slack": {"lit": 1}}, {"held_by": {"b": {"by": "crank"}}}, {"rotors": {"cone": {"axis": [0, 0, 1]}}}, {"rotors": {"a": {"axis": [0, 0, 1], "with": ["crank"]}}}):
        with pytest.raises(SystemExit):
            check({"a": CUP, "b": LID}, **plan)


def tower(foot=3, lift=7):
    """The case behind these checks: a cone turns in a frame, a hopper stands beside it with its foot in a pocket, a crank arm sits above."""
    frame = box(-60, 60, -60, 60, 0, 20) - box(30, 45, -8, 8, 20 - foot, 21) - rod(12, 5, 21)
    cone = rod(11.6, 5, 60) + rod(57, 21, 24)
    hopper = box(30.2, 44.8, -7.8, 7.8, 20 - foot, 40) + box(26, 45, -7.8, 7.8, 30, 40)
    crank = box(-6, 50, -5, 5, 40 + lift, 45 + lift) - rod(11.8, 0, 100)
    return {"frame": frame, "cone": cone, "hopper": hopper, "crank_1": crank}


HELD = {"hopper": "Crank above it, gravity", "cone": "gravity", "crank_1": "gravity, sits on the cone"}
ROTORS = {"cone": {"axis": [0, 0, 1], "with": ["crank_1"]}}


def test_named_stop_is_measured():
    lines, opened, _ = check(tower(), held_by=HELD)
    assert [o for o in opened if "retention" in o] == ["retention: hopper: crank_1 stops it only after 7.0 mm (+Z)"], opened
    assert any("INFO" in x and "crank_1 is itself held only by gravity" in x for x in lines), lines
    assert not check(tower(lift=.8), held_by=HELD)[1]
    opened = check(tower(lift=.8), held_by={**HELD, "hopper": {"by": "crank", "max_lift": .5}})[1]
    assert opened == ["retention: hopper: crank_1 stops it only after 0.8 mm (+Z)"], opened
    assert not check(tower(), held_by={**HELD, "hopper": {"by": "crank", "max_lift": 7.5}})[1]


def test_named_part_that_stops_nothing():
    parts = {**tower(), "crank_1": tower()["crank_1"].rotate([0, 0, 180])}      # the arm points the other way
    assert any("crank_1 does not stop it along +Z" in o for o in check(parts, held_by=HELD)[1])
    assert any("frame does not stop it along +Z" in o for o in check(parts, held_by={**HELD, "hopper": "stands in the frame"})[1])


def test_words_without_a_measurable_stop_still_count():
    parts = {k: v for k, v in tower().items() if k != "crank_1"}
    for why in ("gravity, 60 g", "glued into the frame", "in den Rahmen geklebt", "gravity, stands in the frame"):
        lines, opened, _ = check(parts, held_by={"hopper": why, "cone": "gravity"})
        assert not opened and any(f"held by {why}" in x for x in lines), lines
    assert any("hopper: its seat is 3.0 mm deep on the way out +Z" in x for x in lines), lines


def test_glued_part_with_a_gap_beside_it():
    parts = {"frame": CUP, "block": box(5, 30, 5, 30, 2, 40)}
    assert not check(parts, held_by={"block": "glued to the frame"})[1] and not check(parts, held_by={"block": "gravity, stands in the frame"})[1]


def test_snap_lip_above_its_own_pocket():
    """Floor and lip belong to one part and lie over the same pixel: the lift up to the lip counts, not the floor."""
    pocket = box(0, 20, 0, 20, 0, 14) - box(2, 18, 2, 18, 2, 15) + box(1.5, 2.8, 2, 18, 9, 11)
    clip = lambda top: box(2.2, 17.8, 2.2, 17.8, 2, 4) + box(2.2, 3.5, 2.2, 17.8, 4, top)
    plan = dict(slack={"clip": .7}, held_by={"clip": "snap in the pocket"})
    assert not check({"pocket": pocket, "clip": clip(8.7)}, **plan)[1]
    assert "pocket stops it only after 3.0 mm (+Z)" in check({"pocket": pocket, "clip": clip(6)}, **plan)[1][0]


def test_part_beside_a_rotor_is_dragged_along():
    turning = lambda parts, **more: [o for o in check(parts, held_by={**HELD, **more}, rotors=ROTORS)[1] if o.startswith("turning")]
    assert "hopper beside cone: frame stops it after" in turning(tower())[0] and "engaged 3.0 mm along the axis, less than 5" in turning(tower())[0], turning(tower())
    assert not turning(tower(foot=8)) and not turning(tower(lift=.8)), "deep enough, or it cannot rise out of a short one"
    lines = check(tower(foot=8), held_by=HELD, rotors=ROTORS)[0]
    assert any(x.startswith("INFO  turning   hopper beside cone") and "engaged 8.0 mm" in x for x in lines), lines
    smooth = {**tower(foot=0)}
    assert "nothing stops it within 10 degrees either way" in turning(smooth)[0]
    assert not turning(smooth, hopper="glued to the frame")
    assert not check(smooth, held_by=HELD, rotors={"cone": {"axis": [0, 0, 1], "with": ["crank_1", "hopper"]}})[1][1:], "it may turn along"


def test_rotor_on_another_axis():
    lay = lambda parts: {n: m.rotate([0, 90, 0]).translate([5, 6, 7]) for n, m in parts.items()}
    opened = check(lay(tower()), held_by={**HELD, "hopper": "glued"}, rotors={"cone": {"axis": [1, 0, 0], "at": [5, 6, 7], "with": ["crank_1"]}})[1]
    assert any("frame stops it after" in o and "engaged 3.0 mm" in o for o in opened), opened


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
