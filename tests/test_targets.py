# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_targets.py"""
import copy, json, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-parts/scripts"))
import targets

GOOD = {**copy.deepcopy(targets.EXAMPLE), "in_use": "The left hand holds the handle upright, the right hand turns the crank, air goes to the face"}


@pytest.fixture
def do(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def run(*args, data=None):
        if data:
            targets.FILE.write_text(json.dumps(data), "utf-8")
        monkeypatch.setattr(sys, "argv", ["targets.py", *args])
        try:
            code = targets.main() or 0
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            if isinstance(e.code, str):
                print(e.code)
        return code, capsys.readouterr().out
    return run


def test_red_before_green(do):
    assert do("check", data=GOOD)[0] == 0
    code, out = do("check", "--stage", "final")
    assert code == 1 and "T1" in out and "no value" in out
    do("set", "T1", "final", "48", "calc"), do("set", "T2", "final", "9", "calc"), do("set", "T3", "final", "120", "scales"), do("set", "T4", "final", "140", "bounding box")
    code, out = do("check", "--stage", "final")
    assert code == 1 and "48 N, wanted at least 50 N" in out and "T2" not in out
    do("set", "T1", "final", "55", "calc")
    assert do("check", "--stage", "final")[0] == 0 and "| 55 |" in do("table")[1]


def test_targets_do_not_follow_the_design(do):
    do("check", data=GOOD)
    d = json.loads(targets.FILE.read_text("utf-8"))
    d["targets"][0]["min"] = 40
    assert "was [50, None] and is [40, None]" in do("check", data=d)[1]
    d["changed"] = [{"id": "T1", "why": "the coat is lighter"}]
    code, out = do("check", data=d)
    assert code == 0 and "the coat is lighter" in out


def test_results_wait_for_the_targets(do):
    assert "before results" in do("set", "T1", "concept", "3", "x", data=GOOD)[1]


@pytest.mark.parametrize("change, said", [
    (lambda d: d.update(in_use=""), "who holds it how"),
    (lambda d: d["targets"].pop(3), "no target for the size"),
    (lambda d: d["targets"][1].update(group="making"), "no target for handling"),
    (lambda d: d["targets"][0].update(group="life"), "no target for the function"),
    (lambda d: d["targets"][0].update(min=None), "no number"),
    (lambda d: d["targets"][0].update(source=""), "source is missing"),
    (lambda d: d["targets"][0].update(unit="m3/h"), "without speed or pressure"),
])
def test_what_is_missing(do, change, said):
    d = copy.deepcopy(GOOD)
    change(d)
    code, out = do("check", data=d)
    assert code == 1 and said in out, out


def test_nobody_touches_it(do):
    d = copy.deepcopy(GOOD)
    d.update(in_use="", no_hands="sits inside the wall")
    d["targets"][1]["group"] = "life"
    assert do("check", data=d)[0] == 0


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))


def test_assumed_targets_are_shown(do):
    assert "ASSUMED, show the person" in (out := do("check", data=GOOD)[1]) and "T4 Longest side" in out and "T1" not in out.split("ASSUMED")[1]
