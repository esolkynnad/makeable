# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "scipy", "trimesh", "networkx", "pillow>=10.1", "manifold3d>=3.0"]
# ///
"""uv run tests/test_quick.py          the pictures are drawn if Sculta is there, otherwise those tests are skipped"""
import json, pathlib, sys
import numpy as np, pytest, trimesh
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-parts/scripts"))
import quick, studio

there = pytest.mark.skipif(not quick.find_sculta(), reason="Sculta is not installed")
EYES = [(1, -1.3, .5), (-1, 1.2, .2), (0, -1, 0), (1, 1, -.6), (.3, -.2, 1), (0, 0, 1)]


@pytest.mark.parametrize("look", EYES)
def test_turned_model_looks_like_a_camera_from_there(look):
    look = np.array(look, float) / np.linalg.norm(look)
    right = np.cross([0, 0, 1], look) if abs(look[2]) < .999 else np.array([1., 0, 0])
    right /= np.linalg.norm(right)
    p = np.random.default_rng(1).normal(size=(50, 3)) * 30
    want = np.c_[p @ right, p @ np.cross(look, right)]
    assert np.allclose(quick.screen(p @ quick.stance(look).T), want, atol=1e-6)


@pytest.mark.parametrize("look", EYES)
def test_near_side_stays_near(look):
    """Turned, never mirrored."""
    assert np.linalg.det(quick.stance(look)) > 0


def shot(tmp_path, monkeypatch, scene):
    (tmp_path / "scene.json").write_text(json.dumps(scene), "utf-8")
    monkeypatch.setattr(sys, "argv", ["studio.py", str(tmp_path / "scene.json"), "--quick", "--out", str(tmp_path / "o.png")])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
    studio.outside()
    return np.asarray(Image.open(tmp_path / "o.png")).astype(int)


def red(tile):
    y, x = np.where((tile[..., 0] - tile[..., 2] > 70) & (tile[..., 0] - tile[..., 1] > 70))
    return x.min(), x.max() + 1, y.min(), y.max() + 1


@there
def test_same_scale_colour_and_place(tmp_path, monkeypatch):
    trimesh.creation.box((100, 100, 100)).export(tmp_path / "a.stl")
    small = trimesh.creation.box((50, 50, 50))
    small.apply_translation((0, 0, -25))
    small.export(tmp_path / "b.stl")
    p = shot(tmp_path, monkeypatch, {"surfaces": {"red": {"color": "#c01010"}, "blue": {"color": "#1020c0"}}, "size": 400,
                                    "variants": {"A": [["a.stl", "red"]], "B": [["b.stl", "red"]], "C": [["a.stl", "blue"]]}, "views": {"front": {"from": [0, -1, 0]}, "slanted": {"from": [1, -1.3, .5]}}})
    head = 400 // 11
    a, b = (red(p[head:head + 400, k * 400 + 4:(k + 1) * 400]) for k in (0, 1))
    assert (a[1] - a[0]) / (b[1] - b[0]) == pytest.approx(2, rel=.03)
    assert a[3] - a[2] == pytest.approx(400 / 1.14, abs=4)
    assert abs(b[3] - a[3]) <= 3                                        # both stand on the same height
    c = p[head + 200, 1000]
    assert c[2] > c[0] + 60


@there
def test_close_up_shows_the_right_place(tmp_path, monkeypatch):
    trimesh.creation.box((200, 200, 200)).export(tmp_path / "a.stl")
    pin = trimesh.creation.box((4, 4, 4))
    pin.apply_translation((60, -102, 40))
    pin.export(tmp_path / "p.stl")
    p = shot(tmp_path, monkeypatch, {"surfaces": {"grey": {"color": "#707070"}, "red": {"color": "#c01010"}}, "size": 400, "variants": {"A": [["a.stl", "grey"], ["p.stl", "red"]]},
                                    "views": {"near": {"from": [0, -1, 0], "look_at": [60, -104, 40], "width": 16}}})
    x0, x1, y0, y1 = red(p[400 // 11:])
    assert x1 - x0 == pytest.approx(100, abs=5) and (x0 + x1) / 2 == pytest.approx(200, abs=4) and (y0 + y1) / 2 == pytest.approx(200, abs=4)


@there
def test_too_many_triangles_are_reduced(tmp_path, monkeypatch):
    m = trimesh.creation.icosphere(7, 30)
    assert len(m.faces) > quick.MOST and len(quick.lighter(m, "ball").faces) <= quick.MOST
    m.export(tmp_path / "a.stl")
    x0, x1, y0, y1 = red(shot(tmp_path, monkeypatch, {"variants": {"A": [["a.stl", {"color": "#c01010"}]]}, "views": {"v": {"from": [1, -1, .5]}}, "size": 300})[300 // 11:])
    assert x1 - x0 == pytest.approx(300 / 1.14, abs=5)


@there
def test_more_parts_than_files(tmp_path, monkeypatch):
    """An assembly has more parts than Sculta takes files. All of them have to be in the picture."""
    parts = []
    for i in range(quick.FILES + 8):
        m = trimesh.creation.box((4, 4, 4))
        m.apply_translation((i % 8 * 6, 0, i // 8 * 6))
        m.export(tmp_path / f"{i}.stl")
        parts.append([f"{i}.stl", "red" if i % 2 else "blue"])
    p = shot(tmp_path, monkeypatch, {"surfaces": {"red": {"color": "#c01010"}, "blue": {"color": "#1020c0"}}, "size": 400, "variants": {"A": parts}, "views": {"front": {"from": [0, -1, 0]}}})[400 // 11:].astype(int)
    assert ((p[..., 0] - p[..., 2]) > 70).sum() == pytest.approx(((p[..., 2] - p[..., 0]) > 70).sum(), rel=.1)
    assert ((p[..., 0] - p[..., 2]) > 70).sum() == pytest.approx(20 * (4 * 400 / 1.14 / 46) ** 2, rel=.15)


def test_files_are_shared_only_within_one_look():
    g = quick.packs(["a", "b"] * 30, list(range(1, 61)))
    assert len(g) == quick.FILES and sorted(sum(g, [])) == list(range(60)) and all(len({i % 2 for i in x}) == 1 for x in g)
    with pytest.raises(SystemExit):
        quick.packs(list(range(40)), [1] * 40)


def test_without_any_program_it_says_how_to_get_one(tmp_path, monkeypatch):
    monkeypatch.setattr(quick, "find_sculta", lambda: None)
    with pytest.raises(SystemExit) as stop:
        shot(tmp_path, monkeypatch, {"variants": {"A": []}})
    assert quick.INSTALL in str(stop.value) and "Ask the person" in str(stop.value)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
