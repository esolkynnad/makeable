# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "matplotlib"]
# ///
"""uv run tests/test_simulate_milling.py"""
import json, pathlib, sys
import numpy as np, pytest, trimesh

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-for-process/scripts"))
import simulate_milling as sim
from voxels import Grid

at = trimesh.transformations.translation_matrix
box = lambda a, b: trimesh.creation.box(np.subtract(b, a), at(np.add(a, b) / 2))


@pytest.fixture
def mill(tmp_path, monkeypatch, capsys):
    def run(part, setups, blank=(-2, -2, 0, 62, 42, 32), voxel=1):
        part.export(tmp_path / "part.stl")
        (tmp_path / "mill.json").write_text(json.dumps({"part": "part.stl", "blank": list(blank), "voxel": voxel, "setups": setups}))
        sim.opened = 0
        monkeypatch.setattr(sys, "argv", ["simulate_milling.py", str(tmp_path / "mill.json"), "--picture", str(tmp_path / "m.png")])
        with pytest.raises(SystemExit) as e:
            sim.main()
        return e.value.code, capsys.readouterr().out
    return run


STEP = trimesh.boolean.union([box((0, 0, 0), (60, 40, 10)), box((0, 0, 9), (20, 40, 30))])
TOP = {"name": "top", "from": [0, 0, 1], "tools": [{"d": 10, "reach": 40, "holder": 30}]}


def test_cubes_have_the_right_volume():
    g = Grid([0, 0, 0], [60, 40, 30], .5, 1)
    assert g.fill(STEP).sum() * .125 == pytest.approx(STEP.volume, rel=.01)


def test_step_from_the_top(mill):
    code, out = mill(STEP, [TOP])
    assert code == 0 and "all material outside the part is gone" in out, out


def test_undercut_needs_a_second_side(mill):
    part = trimesh.boolean.difference([STEP, box((-1, 10, 14), (10, 30, 22))])
    code, out = mill(part, [TOP])
    assert code == 1 and "mm3 stay" in out, out
    code, out = mill(part, [TOP, {"from": [-1, 0, 0], "tools": [{"d": 4, "reach": 25, "holder": 25}]}])
    assert code == 0, out


def test_short_tool_is_stopped_by_its_holder(mill):
    code, out = mill(STEP, [{**TOP, "tools": [{"d": 6, "reach": 8, "holder": 40}]}])
    assert code == 1 and "the holder keeps it" in out and "mm3 stay" in out, out


def test_clamp_in_the_way_and_clamp_in_the_air(mill):
    code, out = mill(STEP, [{**TOP, "clamps": [[50, -10, 0, 62, 50, 32]]}])
    assert code == 1 and "clamp touches" in out and "mm3 stay" in out, out
    assert "does not touch" in mill(STEP, [{**TOP, "clamps": [[100, 0, 0, 110, 40, 10]]}])[1]


def test_screw_hole_with_countersink(mill):
    hole = trimesh.creation.cylinder(2.25, 60, transform=at([30.2, 20.3, 0]))
    cone = trimesh.creation.cone(5, 5, transform=at([30.2, 20.3, 10]) @ np.diag([1, 1, -1, 1]))
    plate, places = trimesh.boolean.difference([box((0, 0, 0), (60, 40, 10)), hole, cone]), [[30.2, 20.3, 0]]
    drill, sink = ({"d": d, "reach": 40, "holder": 20, "type": t, "at": places} for d, t in ((4.5, "drill"), (10, "countersink")))
    run = lambda *tools: mill(plate, [{"from": [0, 0, 1], "tools": tools}], blank=(0, 0, 0, 60, 40, 10), voxel=.5)
    code, out = run(drill, sink)
    assert code == 0, out
    code, out = run(drill)
    assert code == 1 and "mm3 stay" in out, out


def test_island_comes_loose(mill):
    ring = trimesh.boolean.difference([box((0, 0, 0), (60, 40, 30)), box((10, 8, -1), (50, 32, 31))])
    island = {**TOP, "tools": [{"d": 4, "reach": 60, "holder": 4, "type": "drill", "at": [[x, y, 0] for x in np.arange(12.2, 48, .5) for y in (10.2, 29.8)] + [[x, y, 0] for y in np.arange(10.2, 30, .5) for x in (12.2, 47.8)]}]}
    code, out = mill(ring, [island], blank=(0, 0, 0, 60, 40, 30), voxel=.5)
    assert code == 1 and "come loose" in out, out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
