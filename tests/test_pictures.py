# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "pillow", "manifold3d>=3.0"]
# ///
"""uv run tests/test_pictures.py"""
import pathlib, sys
import numpy as np, pytest, trimesh
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/choosing-concepts/scripts"))
import pictures


def test_same_scale_side_by_side(tmp_path, monkeypatch, capsys):
    for n, s in (("a", 100), ("b", 50)):
        trimesh.creation.box((s, s, s)).export(tmp_path / f"{n}.stl")
    monkeypatch.setattr(sys, "argv", ["pictures.py", f"A Large={tmp_path / 'a.stl'}", f"B Small={tmp_path / 'b.stl'}", "--out", str(tmp_path / "c.png")])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    pictures.main()
    assert "A Large: 100 x 100 x 100 mm, 1 part(s), 1000 cm3" in capsys.readouterr().out
    front = np.asarray(Image.open(tmp_path / "c.png"))[610 + 10:610 + 320]
    coloured = (front[..., 0].astype(int) - front[..., 2] > 40).any(0)
    wide = [coloured[k * 520 + 10:(k + 1) * 520 - 10].sum() for k in (0, 1)]
    assert wide[0] / wide[1] == pytest.approx(2, rel=.05)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
