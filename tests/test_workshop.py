# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_workshop.py"""
import json, pathlib, sys
import pytest

root = pathlib.Path(__file__).parents[1] / "skills"
sys.path[:0] = [str(root / "designing-parts/scripts"), str(root / "documenting-designs/scripts")]
import dossier, workshop


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(workshop, "HOME", tmp_path / "home" / "workshop.json")
    (tmp_path / "work" / "part").mkdir(parents=True)
    monkeypatch.chdir(tmp_path / "work")

    def go(*args):
        monkeypatch.setattr(sys, "argv", ["workshop.py", *args])
        monkeypatch.setattr(sys.stdout, "reconfigure", lambda **k: None, raising=False)
        workshop.main()
        return capsys.readouterr().out
    return go


def test_found_from_below_and_measurement_kept(run, tmp_path, monkeypatch):
    assert "No workshop.json yet" in run("show")
    with pytest.raises(SystemExit):
        run("measured", "a", "b")
    run("new", "--here")
    monkeypatch.chdir(tmp_path / "work" / "part")
    run("measured", "joint 30 mm", "0.25 total", "--by", "printer A")
    assert "joint 30 mm, value 0.25 total" in run("show")
    assert "printer A, process" not in run("show", "--process", "mill")


def test_prices_reach_the_cost(run):
    run("new", "--here")
    d = json.loads(json.dumps(dossier.EXAMPLE)) | {"own_machines": "workshop"}
    d["parts"][0]["making"] = [{"do": "print", "rate": "fdm", "run_min": 60, "hand_min": 5}]
    c = dossier.cost(d, 1)
    assert c["machine"] == pytest.approx(.05) and c["work"] == 0


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
