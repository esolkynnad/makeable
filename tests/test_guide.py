# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "pillow>=10.1"]
# ///
"""uv run tests/test_guide.py"""
import json, pathlib, sys
import pytest, trimesh

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/documenting-designs/scripts"))
import guide

at = trimesh.transformations.translation_matrix


@pytest.fixture
def make(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(guide, "FINE", 1)
    box = lambda size, place: trimesh.creation.box(size, at(place))
    trimesh.boolean.difference([box((40, 40, 20), (0, 0, 10)), box((30, 30, 20), (0, 0, 14))]).export(tmp_path / "cup.stl")
    box((20, 20, 5), (0, 0, 7)).export(tmp_path / "block.stl")
    box((40, 40, 3), (0, 0, 21.5)).export(tmp_path / "lid.stl")

    def run(steps):
        (tmp_path / "guide.json").write_text(json.dumps({"title": "T", "parts": {n: n + ".stl" for n in ("cup", "block", "lid")}, "steps": steps}))
        monkeypatch.setattr(sys, "argv", ["guide.py", str(tmp_path / "guide.json"), "--out", str(tmp_path / "G.html"), "--sheet", str(tmp_path / "g.png")])
        with pytest.raises(SystemExit) as e:
            guide.main()
        return e.value.code, capsys.readouterr().out
    run.dir = tmp_path
    return run


down = [0, 0, 1]


def test_good_order(make):
    code, out = make([{"add": ["cup"], "text": "a"}, {"add": ["block"], "from": down}, {"add": ["lid"], "from": down}])
    assert code == 0, out
    text = (make.dir / "G.html").read_text("utf-8")
    assert text.count("class='step'") == 3 and "http" not in text and (make.dir / "g.png").stat().st_size > 5000


def test_wrong_order_and_forgotten_part(make):
    code, out = make([{"add": ["cup"]}, {"add": ["lid"], "from": down}, {"add": ["block"], "from": down}])
    assert code == 1 and "OPEN  step 3: block runs into lid" in out, out
    code, out = make([{"add": ["cup"]}, {"add": ["block"], "from": [1, 0, 0]}])
    assert "block runs into cup" in out and "never used: lid" in out, out


def test_hidden_part_is_reported(make):
    steps = [{"add": ["cup"]}, {"add": ["block"], "from": down, "distance": 1, "view": [0, -1, 0.05]}, {"add": ["lid"], "from": down}]
    code, out = make(steps)
    assert code == 1 and "step 2: hidden behind other parts: block" in out, out


def test_new_part_is_coloured_and_the_view_is_not_mirrored():
    left, right = trimesh.creation.box((10, 10, 10), at((-20, 0, 0))), trimesh.creation.box((10, 10, 10), at((20, 0, 0)))
    img = guide.draw({"l": left, "r": right}, ["r"], [0, -1, 0], [0, 0, 1], size=(200, 100))
    grey, new = img.getpixel((40, 50)), img.getpixel((160, 50))
    assert abs(grey[0] - grey[2]) < 5 and new[0] - new[2] > 60


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
