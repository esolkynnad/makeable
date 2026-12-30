# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["pytest", "build123d", "cadquery-ocp-novtk>=7.8", "numpy", "scipy", "trimesh", "networkx", "rtree", "manifold3d>=3.0"]
# ///
"""uv run tests/test_process_check.py"""
import pathlib, sys
import pytest
from build123d import *

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-for-process/scripts"))
import process_check


@pytest.fixture
def check(tmp_path, monkeypatch, capsys):
    def run(process, part, *more):
        export_step(part, str(tmp_path / "part.step"))
        process_check.opened = 0
        monkeypatch.setattr(sys, "argv", ["process_check.py", process, str(tmp_path / "part.step"), *more])
        with pytest.raises(SystemExit) as e:
            process_check.main()
        return int(e.value.code), capsys.readouterr().out
    return run


def cup(taper):
    """Open box with 2 mm walls, both faces of each wall tapered."""
    outer = extrude(Rectangle(40, 30), 20, taper=-taper)
    inner = Pos(0, 0, 2) * extrude(Rectangle(36, 26), 18, taper=-taper)
    return outer - inner


def test_mould_good_cup(check):
    code, out = check("mould", cup(2), "--draft", "1")
    assert code == 0, out


def test_mould_straight_walls_need_draft(check):
    code, out = check("mould", cup(0), "--draft", "1")
    assert code == 1 and "OPEN  draft" in out and "undercuts: none" in out, out


def test_mould_side_hole_is_an_undercut(check):
    code, out = check("mould", cup(2) - Pos(0, 0, 11) * Rot(0, 90, 0) * Cylinder(3, 100), "--draft", "1")
    assert code == 1 and "OPEN  undercuts" in out, out


def test_mould_thick_lump(check):
    code, out = check("mould", cup(2) + Pos(0, 0, 7) * Box(16, 20, 10), "--draft", "0.1")
    assert "OPEN  even walls" in out, out


def pocket(radius):
    p = extrude(RectangleRounded(30, 20, radius), 12) if radius else Pos(0, 0, 6) * Box(30, 20, 12)
    return Pos(0, 0, 10) * Box(50, 40, 20) - Pos(0, 0, 8) * p


def test_mill_pocket_with_radius(check):
    code, out = check("mill", pocket(4), "--setups", "0,0,1", "0,0,-1", "--tool", "6")
    assert code == 0, out


def test_mill_sharp_corner_stays(check):
    code, out = check("mill", pocket(0), "--setups", "0,0,1", "0,0,-1", "--tool", "10")
    assert code == 1 and "is reached by no setup" in out, out


def test_mill_undercut_needs_another_side(check):
    slot = Pos(0, 0, 10) * Box(50, 40, 20) - Pos(20, 0, 10) * extrude(Plane.YZ * RectangleRounded(12, 8, 2.5), 15, both=True)
    assert check("mill", slot, "--setups", "0,0,1", "0,0,-1", "--tool", "4")[0] == 1
    code, out = check("mill", slot, "--setups", "0,0,1", "0,0,-1", "1,0,0", "--tool", "5")
    assert code == 0, out
    assert "OPEN  deepest reach" in check("mill", slot, "--setups", "0,0,1", "0,0,-1", "1,0,0", "--tool", "4")[1]


def angle(r_outer):
    s = Polyline((0, 0), (40, 0), (40, 2), (2, 2), (2, 30), (0, 30), close=True)
    part = extrude(make_face(s), 25)
    e = part.edges().filter_by(Axis.Z)
    part = fillet([x for x in e if (x.center() - Vector(2, 2, 12.5)).length < .1], 2)
    return fillet([x for x in part.edges().filter_by(Axis.Z) if (x.center() - Vector(0, 0, 12.5)).length < .1], r_outer)


def test_sheet_bend(check):
    code, out = check("sheet", angle(4), "--k", "0.42")
    assert code == 0 and "one thickness: 2.00" in out and "bend 90.0 degrees, inner radius 2.00" in out and "4.46 mm of flat length" in out, out


def test_sheet_wrong_outer_radius(check):
    code, out = check("sheet", angle(1))
    assert code == 1 and "bends: none found" in out, out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
