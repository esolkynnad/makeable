# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0"]
# ///
"""uv run tests/test_simulate_printing.py"""
import pathlib, sys
import numpy as np, pytest, trimesh

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-for-process/scripts"))
import simulate_printing as sim

at = trimesh.transformations.translation_matrix
box = lambda a, b: trimesh.creation.box(np.subtract(b, a), at(np.add(a, b) / 2))
plus = trimesh.boolean.union
UP, DOWN = np.array([0, 0, 1.]), np.array([0, 0, -1.])


def test_hook_that_hangs_down_starts_in_the_air():
    hook = plus([box((0, 0, 0), (10, 10, 30)), box((0, 0, 25), (30, 10, 30)), box((25, 0, 15), (30, 10, 30))])
    r = sim.build(hook, UP, .4, 45)
    assert len(r["islands"]) == 1 and r["islands"][0][0] == pytest.approx([27.5, 5, 15], abs=.6)
    r = sim.build(hook, DOWN, .4, 45)
    assert not r["islands"] and r["steep"] == 0 and r["bed"] == pytest.approx(300, rel=.05)


def cone(angle):
    r = 5 + 20 * np.tan(np.radians(angle))
    return trimesh.creation.revolve([[0, 0], [5, 0], [r, 20], [0, 20]], sections=64)


def test_overhang_limit():
    assert sim.build(cone(40), UP, .4, 45)["steep"] < 2
    assert sim.build(cone(70), UP, .4, 45)["steep"] > 50


def test_tall_and_narrow(tmp_path, monkeypatch, capsys):
    box((0, 0, 0), (20, 5, 60)).export(tmp_path / "p.stl")
    monkeypatch.setattr(sys, "argv", ["simulate_printing.py", str(tmp_path / "p.stl"), "--layer", ".4"])
    with pytest.raises(SystemExit) as e:
        sim.main()
    assert e.value.code == 1 and "tipping" in capsys.readouterr().out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
