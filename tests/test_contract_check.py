# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pytest", "cadquery-ocp-novtk>=7.8"]
# ///
"""uv run tests/test_contract_check.py   uses the gearbox from evals/fixtures"""
import copy, json, pathlib, sys
import pytest

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "skills/building-in-teams/scripts"))
import contract_check

GEARBOX = (ROOT / "evals/fixtures/gearbox").as_posix()
GOOD = {
    "modules": {"housing": {"files": ["housing.step"], "envelope": [0, 80, 0, 70, 0, 50]},
                "input": {"files": ["shaft_in.step"], "envelope": [2, 96, 14, 30, 18, 34]},
                "lid": {"files": ["lid.step", "screw_*.step"], "envelope": [0, 80, 0, 70, 42, 70]}},
    "interfaces": [{"name": "input left", "type": "round", "at": [4, 22, 26], "axis": [1, 0, 0],
                    "hole": {"module": "housing", "d": 8.4}, "pin": {"module": "input", "d": 8}},
                   {"name": "input right", "type": "round", "at": [77, 22, 26], "axis": [-1, 0, 0],
                    "hole": {"module": "housing", "d": 8.4}, "pin": {"module": "input", "d": 8}},
                   {"name": "lid seat", "type": "plane", "at": [40, 35, 50], "normal": [0, 0, 1], "below": "housing", "above": "lid"}]}


def run(contract, tmp_path, monkeypatch, capsys, *more):
    for f in pathlib.Path(GEARBOX).glob("*.step"):
        (tmp_path / f.name).write_bytes(f.read_bytes())
    (tmp_path / "contract.json").write_text(json.dumps(contract))
    monkeypatch.setattr(sys, "argv", ["contract_check.py", str(tmp_path / "contract.json"), *more])
    with pytest.raises(SystemExit) as e:
        contract_check.main()
    return e.value.code, capsys.readouterr().out


@pytest.fixture
def go(tmp_path, monkeypatch, capsys):
    return lambda change=None, *more: run(change(copy.deepcopy(GOOD)) if change else copy.deepcopy(GOOD), tmp_path, monkeypatch, capsys, *more)


def test_kept_contract(go):
    code, out = go()
    assert code == 0 and "OPEN" not in out and out.count("OK") == 9, out


def test_wrong_diameter_and_position(go):
    def change(c):
        c["interfaces"][0]["hole"]["d"] = 8.2
        c["interfaces"][1]["at"] = [77, 22.5, 26]
        return c
    code, out = go(change)
    assert code == 1 and "should be 8.2 mm, found on this axis: 8.40" in out and out.count("found on this axis: nothing") == 2, out


def test_point_outside_the_contact(go):
    def change(c):
        c["interfaces"][0]["at"] = [40, 22, 26]             # open space between the walls, only the shaft passes here
        return c
    code, out = go(change)
    assert code == 1 and "hole in housing should be 8.4 mm, found on this axis: nothing" in out, out


def test_part_leaves_its_envelope(go):
    def change(c):
        c["modules"]["input"]["envelope"][1] = 90
        return c
    code, out = go(change)
    assert code == 1 and "shaft_in leaves it at x 95.00, allowed 90" in out, out


def test_wrong_side_of_a_plane(go):
    def change(c):
        c["interfaces"][2]["normal"] = [0, 0, -1]
        return c
    assert go(change)[0] == 1


def test_missing_module_and_single_module(go):
    def change(c):
        c["modules"]["lid"]["files"] = ["nothing/*.step"]
        return c
    assert "no file matches" in go(change)[1]
    code, out = go(change, "--module", "input")
    assert code == 0 and "housing" not in out, out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
