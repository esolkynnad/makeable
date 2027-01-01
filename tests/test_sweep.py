# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest", "numpy", "matplotlib"]
# ///
"""uv run tests/test_sweep.py"""
import json, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/finding-solutions/scripts"))
import sweep

# stiffness b h^3 wants h, mass b h is limited: the best is the narrowest and highest section the mass allows
BEAM = 'params = {"b": (2, 20, "thinnest wall that prints"), "h": (5, 60, "fits under the shelf")}\ndef calc(b, h):\n    return {"T1": b * h**3 / 1000, "T2": b * h}\n'


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "targets.json").write_text(json.dumps({"lead": "T1", "frozen": {}, "targets": [{"id": "T1", "what": "stiff", "min": 50, "max": None, "unit": "N/mm"}, {"id": "T2", "what": "mass", "min": None, "max": 100, "unit": "g"}]}))

    def go(*args, **files):
        for n, text in files.items():
            (tmp_path / f"{n}.py").write_text(text)
        monkeypatch.setattr(sys, "argv", ["sweep.py", *args])
        try:
            sweep.main()
            code = 0
        except SystemExit as e:
            code = e.code
        return code, capsys.readouterr().out + (code if isinstance(code, str) else "")
    go.dir = tmp_path
    return go


def test_finds_the_known_optimum(run):
    code, out = run("A.py", A=BEAM)
    r = json.loads((run.dir / "sweep.json").read_text())["A"]
    assert not code and r["sizes"]["b"] == pytest.approx(2, rel=.01) and r["sizes"]["h"] == pytest.approx(45, rel=.01), out      # 100 g less 10 % reserve
    assert "T2 mass is what holds it back" in out and "b = 2 is at the end of its range (thinnest wall" in out and "depends most on h" in out
    assert (run.dir / "sweep.png").stat().st_size > 5000


def test_concepts_side_by_side_and_one_is_taken(run):
    weak = BEAM.replace("/ 1000", "/ 9000")
    code, out = run("A.py", "B.py", A=BEAM, B=weak)
    assert not code and "B: T1 stiff is missed" in out and "Can meet every target: A." in out, "one concept may fail, that is the result"
    assert not run("--take", "A")[0]
    t = json.loads((run.dir / "targets.json").read_text())["targets"]
    assert t[0]["values"]["concept"] == t[0]["values"]["A"] and "B" in t[0]["values"]
    assert run("B.py", B=weak)[0] == 1


def test_lists_unbuildable_and_missing_reasons(run):
    text = 'params = {"n": ([1, 2, 3, 4], "screws at hand"), "h": (5, 60)}\ndef calc(n, h):\n    return None if n == 4 else {"T1": n * h, "T2": 10 * n}\n'
    code, out = run("A.py", A=text)
    assert code == 1 and "h needs a reason" in out and "n 3" in out
    assert "nothing in these ranges" in run("A.py", A=text.replace("None if n == 4 else", "None if h > 0 else"))[1] or "calc gives no value" in run("A.py", A=text.replace("None if n == 4 else", "None if h > 0 else"))[1]


def test_a_target_without_room_does_not_stop_the_search(run):
    code, out = run("A.py", A=BEAM.replace('"T2": b * h}', '"T2": 99}'))
    assert not code and "h 60" in out, out                                  # mass is 99 of 100 whatever the size: still the stiffest beam
    code, out = run("A.py", A=BEAM.replace('"T2": b * h}', '"T2": 97 + b * h / 1000}'))
    assert not code and "h 60" in out and "only with 0 % reserve" in out, out


def test_a_number_nobody_measured_counts_with_its_worst_end(run):
    text = 'params = {"b": (2, 20, "thinnest wall that prints"), "h": (5, 60, "fits under the shelf")}\nunsure = {"e": (0.5, 1, "filament data differ"), "rho": (1, 2, "infill not chosen")}\ndef calc(b, h, e, rho):\n    return {"T1": e * b * h**3 / 100, "T2": b * h * rho}\n'
    code, out = run("A.py", A=text)
    r = json.loads((run.dir / "sweep.json").read_text())["A"]
    assert r["sizes"]["h"] == pytest.approx(22.5, rel=.02) and r["values"]["T2"] == pytest.approx(90, rel=.01), out      # heaviest infill
    assert r["values"]["T1"] == pytest.approx(.5 * 2 * 22.5**3 / 100, rel=.05), "softest filament"
    assert "hangs on e, which nobody has measured" in out and "Measure this first" in out
    run("--take", "A")
    assert "e" in json.loads((run.dir / "targets.json").read_text())["unsure"]
    assert "More than four" in run("A.py", A=text.replace('"rho"', '"x": (1, 2, "a b"), "y": (1, 2, "a b"), "z": (1, 2, "a b"), "rho"'))[1]


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
