# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "cad[build123d]==0.11.31", "shapely", "pypdfium2"]
# ///
"""uv run tests/test_drawing.py          every number on the paper has to come from the model"""
import json, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/documenting-designs/scripts"))
import drawing


def words(doc_file):
    """all text on the paper, the drawn dimension numbers too"""
    import ezdxf
    doc = ezdxf.readfile(doc_file)
    out = []
    for e in doc.modelspace():
        for x in (e.virtual_entities() if e.dxftype() == "DIMENSION" else [e]):
            if x.dxftype() in ("TEXT", "MTEXT"):
                out.append(x.plain_text() if x.dxftype() == "MTEXT" else x.dxf.text)
    return out


def run(folder, shape, capsys, **job):
    from build123d import export_step
    export_step(shape, str(folder / "p.step"))
    (folder / "d.json").write_text(json.dumps({"part": "p.step", "material": "S235", "process": "mill", "loose": "test", **job}), "utf-8")
    drawing.opened = 0
    sys.argv = ["drawing.py", str(folder / "d.json")]
    with pytest.raises(SystemExit) as end:
        drawing.main()
    page = folder / "d.dxf" if (folder / "d.dxf").exists() else folder / "d_1.dxf"
    return end.value.code, capsys.readouterr().out, words(page)


def test_plate_shows_size_and_place_of_every_hole(tmp_path, capsys):
    from build123d import Box, Cone, Cylinder, Pos
    plate = Pos(40, 25, 5) * Box(80, 50, 10) - Pos(12, 10, 5) * Cylinder(2.1, 10) - Pos(68, 10, 5) * Cylinder(2.1, 10)
    plate -= Pos(40, 35, 7) * Cylinder(5, 6) + Pos(20, 38, 5) * Cylinder(2.75, 10) + Pos(20, 38, 8.75) * Cone(2.75, 5.25, 2.5)
    code, out, text = run(tmp_path, plate, capsys, holes={"4.2": {"thread": "M5"}, "10": {"fit": "H7"}}, cuts=[{"name": "A", "view": "front", "at": [0, 35, 0]}])
    assert code == 0, out
    page = " | ".join(text)
    assert "2× M5 THRU" in page and "H7" in page and "DEPTH 6" in page and "CSK" in page and "10.5" in page
    for size in ("80", "50", "10", "12", "68", "40", "20", "35", "38"):
        assert size in text, f"{size} missing: {page}"
    assert text.count("A") == 2


def test_wrong_hole_missing_reason_and_material_stay_open(tmp_path, capsys):
    from build123d import Box, Cylinder, Pos
    code, out, _ = run(tmp_path, Box(40, 40, 8) - Pos(5, 5) * Cylinder(3, 8), capsys, material="", holes={"8": {"fit": "H7"}},
                       sizes=[{"view": "front", "from": [-20, -20, -4], "to": [20, -20, -4], "tol": .1}, {"view": "front", "from": [-20, -20, -4], "to": [30, -20, -4]}])
    assert code == 1
    assert "no hole of 8 mm" in out and "material: missing" in out and "Say why" in out and "10.00 mm beside the part" in out


def test_turned_part_gets_diameters_and_lengths(tmp_path, capsys):
    from build123d import Cylinder, Pos
    pin = Pos(0, 0, 10) * Cylinder(10, 20) + Pos(0, 0, 35) * Cylinder(6, 30)
    code, out, text = run(tmp_path, pin, capsys, process="turn", shafts={"12": {"fit": "h6"}}, datum=[-10, -10, 0])
    assert code == 0, out
    page = " | ".join(text)
    assert "12 h6" in page and "50" in text and any(t.endswith("20") and t != "20" for t in text) and text.count("20") == 1, page


def test_sheet_needs_its_flat_pattern(tmp_path, capsys):
    from build123d import Box
    code, out, _ = run(tmp_path, Box(60, 40, 2), capsys, process="sheet")
    assert code == 1 and "flat pattern missing" in out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "--tb=short", *sys.argv[1:]]))
