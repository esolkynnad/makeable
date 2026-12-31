# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "shapely", "scikit-fem>=10", "gmsh>=4.12", "pillow>=10.1"]
# ///
"""uv run tests/test_proof.py          compares with the formulas every textbook has"""
import json, math, pathlib, sys
import numpy as np, pytest, trimesh

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/calculating-parts/scripts"))
import proof


@pytest.fixture(scope="module")
def beam(tmp_path_factory):
    import gmsh
    f = tmp_path_factory.mktemp("b") / "beam.step"
    gmsh.initialize(interruptible=False)
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.occ.addBox(0, 0, 0, 100, 20, 5)
    gmsh.model.occ.synchronize()
    gmsh.write(str(f))
    gmsh.finalize()
    return f


def test_cantilever_bends_like_the_formula(beam):
    p, t = proof.tets(beam, 5)
    faces, r = proof.bend(p, t, 2000, .3, [[-1, -1, -1], [0, 21, 6]], {"end": {"force": [0, 0, -10], "at": [[99.99, -1, -1], [101, 21, 6]]}})
    I = 20 * 5 ** 3 / 12
    assert -r["end"]["u"][:, 2].min() == pytest.approx(10 * 100 ** 3 / (3 * 2000 * I), rel=.04)
    middle = abs(p[0] - 50) < 4
    assert r["end"]["stress"][middle].max() == pytest.approx(10 * 50 * 2.5 / I, rel=.12)


def test_energy_adds_up_and_the_root_is_the_weak_place(beam):
    p, t = proof.tets(beam, 5)
    _, r = proof.bend(p, t, 2000, .3, [[-1, -1, -1], [0, 21, 6]], {"end": {"force": [0, 0, -10], "at": [[99.99, -1, -1], [101, 21, 6]]}})
    w = r["end"]["where"]                                                      # a stretch of length a at the root makes 1 - (1 - a/L)^3 of the give
    a = 2 * w["radius"]
    assert w["at"][0] < 20 and w["share"] == pytest.approx(1 - (1 - a / 100) ** 3, abs=.1) and w["share"] > 1.7 * w["mass"]


def test_block_tips_where_geometry_says():
    b = trimesh.creation.box((40, 80, 100))
    t = proof.tipping([(b, 500)], b.bounds[1][2])
    side, front = proof.worst(t, 0), proof.worst(t, 1)
    assert side["angle"] == pytest.approx(math.degrees(math.atan(20 / 50))) and front["angle"] == pytest.approx(math.degrees(math.atan(40 / 50)))
    assert side["push"] == pytest.approx(.5 * 9.81 * 20 / 100)


def test_picture_and_exit_code(beam, tmp_path, monkeypatch, capsys):
    job = {"material": {"E": 2000, "limit": 30, "density": 1.2}, "rounds": {"1": {"part": str(beam)}}, "fixed": [[-1, -1, -1], [0, 21, 6]], "bend_max": .1,
           "loads": {"in use": {"force": [0, 0, -1], "at": [[99.99, -1, -1], [101, 21, 6]]}}}
    (tmp_path / "p.json").write_text(json.dumps(job), "utf-8")
    monkeypatch.setattr(sys, "argv", ["proof.py", str(tmp_path / "p.json"), "--out", str(tmp_path / "p.png")])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    with pytest.raises(SystemExit) as e:
        proof.main()
    assert e.value.code and "WEAK  1: in use: moves" in capsys.readouterr().out and (tmp_path / "p.png").exists()



def test_comparison_round_does_not_count(beam, tmp_path, monkeypatch, capsys):
    soft, stiff = {"part": str(beam)}, {"part": str(beam), "compare": True}
    job = {"material": {"E": 2000, "limit": 30, "density": 1.2}, "fixed": [[-1, -1, -1], [0, 21, 6]], "loads": {"in use": {"force": [0, 0, -1], "at": [[99.99, -1, -1], [101, 21, 6]]}}}
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    for limit, bad in ((.1, True), (50, False)):
        (tmp_path / "p.json").write_text(json.dumps({**job, "bend_max": limit, "rounds": {"1": soft, "steel": stiff}}), "utf-8")
        monkeypatch.setattr(sys, "argv", ["proof.py", str(tmp_path / "p.json"), "--out", str(tmp_path / "p.png")])
        try:
            proof.main()
            code = 0
        except SystemExit as e:
            code = e.code
        assert bool(code) == bad


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
