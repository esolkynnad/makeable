# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "trimesh", "networkx", "scipy", "pillow>=10.1", "cadquery-ocp-novtk>=7.8"]
# ///
"""uv run tests/test_page.py"""
import base64, copy, gzip, json, pathlib, re, sys
import numpy as np, pytest, trimesh
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/documenting-designs/scripts"))
import page


@pytest.fixture
def case(tmp_path):
    (tmp_path / "parts").mkdir()
    trimesh.creation.box((40, 40, 10)).export(tmp_path / "parts/body.stl")
    trimesh.creation.cylinder(8, 30).apply_translation((0, 0, 20)).export(tmp_path / "parts/rotor.stl")
    Image.new("RGB", (60, 60), "white").save(tmp_path / "picture.png")
    goals = copy.deepcopy(page.targets.EXAMPLE)
    for x, v in zip(goals["targets"], (55, 8, 90, 140)):
        x["values"]["final"] = {"value": v, "how": "calculated"}
    (tmp_path / "targets.json").write_text(json.dumps(goals))
    (tmp_path / "exploded.json").write_text(json.dumps({"parts": [], "moves": {"body": [0, 0, 0], "rotor": [0, 0, 60]}}))
    text = {"title": "Short", "text": "Two words"}
    d = {**page.EXAMPLE, "title": "Fan </script>", "parts": "parts/*.stl", "tagline": "Wind by hand", "next": "Print it", "open": ["Nobody tried it"], "skins": [], "details": [{**page.EXAMPLE["details"][0], **text}], **{k: {**page.EXAMPLE[k], **text} for k in ("use", "apart")}}
    return lambda **change: page.write({**d, **change}, tmp_path)


def test_page_stands_alone(case):
    html, bad, info = case()
    assert not bad and not re.search(r"(src|href)=.?https?:|url\(.?https?:|@import", html)
    assert "Fan &lt;/script&gt;" in html and "55<small>N" in html
    data = json.loads(re.search(r'id="data">(.*?)</script>', html, re.S)[1])
    assert [p["skin"] for p in data["parts"]] == ["body", "accent"] and data["parts"][1]["move"] == [0, 0, 60]


def test_mesh_survives_packing(case):
    html, _, info = case()
    raw = gzip.decompress(base64.b64decode(re.search(r'id="mesh">(.*?)</script>', html)[1]))
    p = np.frombuffer(raw, "<u2", info["verts"] * 3).reshape(-1, 3) * info["step"] + info["lo"]
    t = np.frombuffer(raw, "<u4", info["tris"] * 3, info["index"]).reshape(-1, 3)
    n = np.frombuffer(raw, "i1", info["verts"] * 3, info["normals"]).reshape(-1, 3) / 127
    assert np.allclose(p.min(0), (-20, -20, -5), atol=.01) and np.allclose(p.max(0), (20, 20, 35), atol=.01)
    first = t[:12]                                                                   # the box: normals point away from its middle
    assert (np.einsum("ij,ij->i", p[first].mean(1), n[first].mean(1)) > 0).all()


def test_normals_of_a_step_point_outwards(tmp_path):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    w = STEPControl_Writer()
    w.Transfer(BRepPrimAPI_MakeSphere(10).Shape(), STEPControl_AsIs), w.Write(str(tmp_path / "ball.step"))
    p, n, t = page.mesh(tmp_path / "ball.step")
    assert np.allclose(p / 10, n, atol=.02) and len(t) > 100


@pytest.mark.parametrize("change, said", [({"tagline": page.EXAMPLE["tagline"]}, "tagline is missing"), ({"paint": [["body", "body"]]}, "no surface"), ({"turn": [{"parts": ["gear"], "axis": [0, 0, 1], "at": [0, 0, 0], "speed": 1}]}, "no part gear"),
    ({"labels": {"wheel": "Wheel"}}, "no part wheel"), ({"poster": "none.png"}, "poster is missing"), ({"use": {"title": "x", "text": "word " * 50, "from": [1, 0, 0]}}, "At most 40"), ({"exploded": "none.json"}, "ways of the parts")])
def test_what_is_missing(case, change, said):
    assert any(said in b for b in case(**change)[1])


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
