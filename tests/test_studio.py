# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "pillow>=10.1", "manifold3d>=3.0"]
# ///
"""uv run tests/test_studio.py          draws a tiny picture if Blender is there, otherwise skips that test"""
import json, pathlib, sys
import numpy as np, pytest, trimesh
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-parts/scripts"))
import studio

SCENE = {"surfaces": {"red": {"color": "#c01010"}, "blue": {"color": "#1020c0", "kind": "satin plastic"}},
         "variants": {"A": [["box.stl", "red"]], "B": [["box.stl", "blue"]]}, "views": {"v": {"from": [1, -1.3, .5]}}, "size": 120, "samples": 4}


def test_unknown_surface_and_kind_are_named():
    assert studio.check(SCENE) == []
    bad = studio.check({"surfaces": {"a": {"kind": "velvet"}}, "variants": {"A": [["x.stl", "b"]]}})
    assert any("velvet" in b for b in bad) and any("surface b" in b for b in bad)


@pytest.mark.skipif(not studio.find_blender(), reason="Blender is not installed")
def test_each_variant_has_its_own_colour(tmp_path, monkeypatch):
    trimesh.creation.box((40, 40, 40)).export(tmp_path / "box.stl")
    (tmp_path / "scene.json").write_text(json.dumps(SCENE), "utf-8")
    monkeypatch.setattr(sys, "argv", ["studio.py", str(tmp_path / "scene.json"), "--out", str(tmp_path / "o.png")])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    studio.outside()
    p = np.asarray(Image.open(tmp_path / "o.png")).astype(int)
    left, right = p[75, 60], p[75, 180]
    assert left[0] > left[2] + 30 and right[2] > right[0] + 30
    (tmp_path / "scene.json").write_text(json.dumps({**SCENE, "variants": {"A": [["box.stl", "red"]]}}), "utf-8")
    studio.outside()
    assert Image.open(tmp_path / "o.png").size == (120, 120), "one picture alone has no title bar"


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
