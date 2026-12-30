# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "rtree", "manifold3d>=3.0"]
# ///
"""uv run tests/test_simulate_moulding.py"""
import pathlib, sys
import numpy as np, pytest, trimesh

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-for-process/scripts"))
import simulate_moulding as sim

at = trimesh.transformations.translation_matrix
box = lambda a, b: trimesh.creation.box(np.subtract(b, a), at(np.add(a, b) / 2))
minus, plus = trimesh.boolean.difference, trimesh.boolean.union


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def go(*args, **parts):
        for n, m in parts.items():
            m.export(f"{n}.stl")
        sim.opened = 0
        monkeypatch.setattr(sys, "argv", ["simulate_moulding.py", *args])
        with pytest.raises(SystemExit) as e:
            sim.main()
        return e.value.code, capsys.readouterr().out
    return go


CUP = minus([box((0, 0, 0), (40, 30, 20)), box((2, 2, 2), (38, 28, 21))])             # open to the top
BLOCK = box((-10, -10, -10), (50, 40, 30))
CORE = plus([box((-10, -10, 20), (50, 40, 30)), box((2, 2, 2), (38, 28, 21))])
OPEN = ["open", "part.stl", "--half", "cavity.stl:0,0,-1", "--half", "core.stl:0,0,1", "--eject", "0,0,-1"]


def test_cup_comes_out(run):
    code, out = run(*OPEN, part=CUP, core=CORE, cavity=minus([box((-10, -10, -10), (50, 40, 20)), box((0, 0, 0), (40, 30, 21))]))
    assert code == 0 and "touches the part on 100 %" in out, out


def test_side_hole_tears(run):
    pin = box((-1, 10, 8), (3, 20, 14))
    cup = minus([CUP, pin])
    cavity = plus([minus([box((-10, -10, -10), (50, 40, 20)), box((0, 0, 0), (40, 30, 21))]), box((-1, 10, 8), (2, 20, 14))])
    code, out = run(*OPEN, part=cup, core=CORE, cavity=cavity)
    assert code == 1 and "half cavity leaves along 0,0,-1 and tears at part" in out, out
    slide = box((-10, 10, 8), (2, 20, 14))
    code, out = run(*OPEN, "--slide", "slide.stl:-1,0,0", part=cup, core=CORE, slide=slide, cavity=minus([box((-10, -10, -10), (50, 40, 20)), box((0, 0, 0), (40, 30, 21)), slide]))
    assert "slide slide leaves along -1,0,0: free" in out and "tears" not in out, out


def test_gap_and_overlap(run):
    code, out = run(*OPEN, part=CUP, core=CORE, cavity=minus([box((-10, -10, -10), (50, 40, 20)), box((-1, 0, 0), (40, 29, 21))]))
    assert "OPEN  part and half cavity overlap" in out and "OPEN  tool touches" in out, out


def test_flat_parting_makes_its_own_halves(run):
    bar = plus([box((0, 0, 0), (40, 30, 10)), box((10, 10, -10), (30, 20, 1))])
    code, out = run("open", "part.stl", "--parting", "0,0,1@0", "--eject", "0,0,1", part=bar)
    assert code == 0, out
    code, out = run("open", "part.stl", "--parting", "0,0,1@0", "--eject", "0,0,1", part=minus([bar, box((-1, 10, 4), (8, 20, 7))]))
    assert code == 1 and "tears at part" in out, out


def test_lump_far_from_the_gate(run):
    plate, lump = box((0, 0, 0), (60, 30, 2)), box((45, 10, 0), (55, 20, 10))
    part = plus([plate, lump])
    code, out = run("freeze", "part.stl", "--gate", "2,15,0", part=part)
    assert code == 1 and "is cut off by" in out, out
    code, out = run("freeze", "part.stl", "--gate", "50,15,10", part=part)
    assert code == 0 and "cooling about" in out, out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
