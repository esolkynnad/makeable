# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "numpy", "shapely>=2.0", "ezdxf", "matplotlib"]
# ///
"""uv run tests/test_simulate_bending.py"""
import json, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-for-process/scripts"))
import simulate_bending as sim


@pytest.fixture
def bend(tmp_path, monkeypatch, capsys):
    def run(job, *more):
        (tmp_path / "bend.json").write_text(json.dumps({"thickness": 2, "rm": 270, **job}))
        sim.opened = 0
        monkeypatch.setattr(sys, "argv", ["simulate_bending.py", str(tmp_path / "bend.json"), *more])
        with pytest.raises(SystemExit) as e:
            sim.main()
        return e.value.code, capsys.readouterr().out
    run.dir = tmp_path
    return run


def line(name, x, side="up", height=60, angle=90):
    return {"name": name, "line": [[x, 0], [x, height]], "angle": angle, "radius": 2, "side": side}


def strip(length, height=60):
    return [[0, 0], [length, 0], [length, height], [0, height]]


def test_one_bend_and_length(bend):
    code, out = bend({"outline": strip(80), "bends": [line("a", 40)]})
    assert code == 0 and "free with the straight punch" in out, out
    job = sim.Job({"thickness": 2, "k": .42, "outline": strip(80), "bends": [line("a", 40)]}, bend.dir)
    q = job.poses([job.bends[0].angle], 0)
    far = q[1] @ [80, 0, 0, 1]                          # flat 80 = 2 x 37.77 straight + 4.46 arc, so each leg is 37.77 + 3 to the corner of the middle plane
    assert far[0] == pytest.approx(37.77 + 3, abs=.02) and far[2] == pytest.approx(37.77 + 3, abs=.02)


def test_deep_channel_needs_gooseneck(bend):
    code, out = bend({"outline": strip(100), "bends": [line("left", 30), line("right", 70)]})
    assert "step 1, left, 90 degrees up: free with the straight punch" in out and "gooseneck" in out, out


def test_narrow_deep_channel_is_impossible(bend):
    code, out = bend({"outline": strip(180), "bends": [line("left", 80), line("right", 100)]}, "--find-order")
    assert code == 1 and "no order works" in out and "punch" in out, out


def test_order_is_found(bend):
    # tray with a returning lip: the lip has to be bent before its wall
    bends = [line("wall", 52), line("lip", 12)]
    assert bend({"outline": strip(120), "bends": bends})[0] == 1
    code, out = bend({"outline": strip(120), "bends": bends}, "--find-order", "--picture", str(bend.dir / "p.png"))
    assert code == 0 and "order that works: lip, wall" in out and (bend.dir / "p.png").stat().st_size > 5000, out


def test_short_flange_and_near_hole(bend):
    hole = [[45, 20], [50, 20], [50, 25], [45, 25]]
    code, out = bend({"outline": strip(80), "holes": [hole], "bends": [line("a", 72), ]})
    assert code == 1 and "OPEN          shortest sheet beside the line 8.0" in out, out
    code, out = bend({"outline": strip(80), "holes": [hole], "bends": [line("a", 40)]})
    assert "OPEN          nearest hole edge 5.0" in out, out


def test_flat_from_dxf(bend):
    import ezdxf
    doc = ezdxf.new()
    doc.modelspace().add_lwpolyline(strip(80), close=True)
    doc.modelspace().add_circle((15, 30), 3)
    doc.modelspace().add_line((40, 0), (40, 60), dxfattribs={"layer": "BEND"})
    doc.saveas(bend.dir / "flat.dxf")
    code, out = bend({"flat": "flat.dxf", "bends": [line("a", 40)]})
    assert code == 0 and "2 plates" in out and "nearest hole edge 22.0" in out, out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
