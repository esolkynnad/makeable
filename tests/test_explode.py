# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "pillow>=10.1"]
# ///
"""uv run tests/test_explode.py"""
import json, pathlib, sys
import numpy as np, pytest, trimesh

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/documenting-designs/scripts"))
import explode, guide

at = trimesh.transformations.translation_matrix
box = lambda size, place: trimesh.creation.box(size, at(place))


@pytest.fixture
def parts(tmp_path, monkeypatch):
    monkeypatch.setattr(guide, "FINE", 1)
    trimesh.boolean.difference([box((40, 40, 20), (0, 0, 10)), box((30, 30, 20), (0, 0, 14))]).export(tmp_path / "cup.stl")
    box((20, 20, 5), (0, 0, 6.5)).export(tmp_path / "block.stl")
    for i, x in enumerate((-10, 10), 1):
        box((4, 4, 6), (x / 2, 0, 12)).export(tmp_path / f"pin_{i}.stl")
    box((40, 40, 3), (0, 0, 21.5)).export(tmp_path / "lid.stl")
    return tmp_path


def test_parts_leave_along_their_way_and_keep_clear(parts):
    check = explode.Assembly(explode.load(sorted(parts.glob("*.stl"))), {})
    move, faults = explode.spread(check, 5)
    assert not faults and not move["cup"].any()
    z = {n: (check.parts[n].bounds + move[n])[:, 2] for n in check.names}
    assert np.allclose([m[:2] for m in move.values()], 0, atol=1e-6)
    assert z["block"][0] >= z["cup"][1] + 4.9 and z["pin_1"][0] >= z["block"][1] + 4.9 and z["lid"][0] >= z["pin_1"][1] + 4.9
    assert np.allclose(move["pin_1"], move["pin_2"]), "equal parts stay side by side"


def test_snapped_lid_comes_off_before_what_is_inside(tmp_path):
    trimesh.boolean.difference([box((40, 40, 20), (0, 0, 10)), box((30, 30, 15), (0, 0, 10.5)), box((26, 26, 9), (0, 0, 19))]).export(tmp_path / "cup.stl")
    box((24, 24, 5), (0, 0, 6)).export(tmp_path / "block.stl")
    box((29, 29, 3), (0, 0, 15)).export(tmp_path / "lid.stl")
    check = explode.Assembly(explode.load(sorted(tmp_path.glob("*.stl"))), {})
    move, faults = explode.spread(check, 5)
    z = {n: (check.parts[n].bounds + move[n])[:, 2] for n in check.names}
    assert faults, "a snapped part still has to be named"
    assert z["block"][0] >= z["cup"][1] and z["lid"][0] >= z["block"][1], (move, faults)


def test_names():
    assert [explode.stem(n) for n in ("nut_M3_12", "bolt_M8", "bearing_625", "bearing_625_2", "lid")] == ["nut_M3", "bolt_M8", "bearing_625", "bearing_625", "lid"]

    own = lambda n: not explode.re.search(explode.BOUGHT, n, explode.re.I)
    assert own("fan_pinion") and own("rodeo") and not own("fan_locknut_M5") and not own("body_screws")


def test_picture_and_list(parts, monkeypatch, capsys):
    (parts / "names.json").write_text('{"cup": "Box"}')
    monkeypatch.setattr(sys, "argv", ["explode.py", *map(str, sorted(parts.glob("*.stl"))), "--names", str(parts / "names.json"), "--out", str(parts / "e.png"), "--json", str(parts / "e.json")])
    with pytest.raises(SystemExit) as e:
        explode.main()
    out = capsys.readouterr().out
    d = {p["id"]: p for p in json.loads((parts / "e.json").read_text("utf-8"))["parts"]}
    assert e.value.code == 0, out
    assert d["pin"]["pieces"] == 2 and d["pin"]["bought"] and d["cup"]["name"] == "Box" and not d["lid"]["bought"] and (parts / "e.png").stat().st_size > 5000


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
