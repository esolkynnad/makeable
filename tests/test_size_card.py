# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8", "pillow>=10.1"]
# ///
"""uv run tests/test_size_card.py"""
import pathlib, sys
import pytest, trimesh

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/documenting-designs/scripts"))
import size_card


def test_sizes_come_from_the_model(tmp_path, monkeypatch, capsys):
    trimesh.creation.box((120, 80, 30)).export(tmp_path / "a.stl")
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    monkeypatch.setattr(sys, "argv", ["size_card.py", str(tmp_path / "a.stl"), "--dim", "-60,-40,0 60,40,0 0,0,30 diagonal", "--out", str(tmp_path / "s.png")])
    size_card.main()
    out = capsys.readouterr().out
    assert "width 120.0, depth 80.0, height 30.0" in out and "diagonal: 144.2" in out and (tmp_path / "s.png").stat().st_size > 5000


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
