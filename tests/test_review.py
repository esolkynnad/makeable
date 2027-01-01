# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_review.py"""
import json, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/finding-solutions/scripts"))
import review

USE = [{"step": s, "hands": "right turns, left holds", "way": "clockwise from above, opens", "seconds": 2} for s in ("take it out", "turn", "put it away")]


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.png").write_text("one")
    (tmp_path / "idea.json").write_text(json.dumps({"wish": {"said": "cool air"}, "market": [{"name": "Best", "complaints": [{"text": "loud"}]}], "use": USE}))
    (tmp_path / "targets.json").write_text(json.dumps({"lead": "T1", "targets": [{"id": "T1", "what": "air", "min": 2, "max": None, "unit": "m/s", "values": {"concept": {"value": 2.4, "how": "my secret reason"}}}]}))

    def go(*args):
        monkeypatch.setattr(sys, "argv", ["review.py", *args])
        try:
            review.main()
            code = 0
        except SystemExit as e:
            code = e.code
        return code, capsys.readouterr().out + (code if isinstance(code, str) else "")

    def give(role, want=8, weight="should", least=2):
        (tmp_path / "v.json").write_text(json.dumps({"role": role, "want": want, "best": "light", "findings": [{"weight": weight, "what": "knob too small", "why": "12 mm"}, {"weight": "nice", "what": "colour", "why": "dull"}][:least]}))
        return go("give", "v.json")
    go.give, go.dir = give, tmp_path
    return go


def test_until_nobody_stops_it(run):
    assert run("check")[0] == 1
    out = run("brief", "--show", "a.png")[1]
    assert "round 1" in out and "user, engineer, designer" in out
    text = (run.dir / "review/brief.md").read_text("utf-8")
    assert "cool air" in text and "2.4" in text and "loud" in text and "6 s" in text and "clockwise from above" in text and "secret" not in text, "no reasons of the designer"
    run.give("user"), run.give("designer")
    assert "engineer: has not looked" in run("check")[1]
    run.give("engineer", 4, "stop")
    assert "knob too small" in run("check")[1]
    (run.dir / "a.png").write_text("two")
    assert "pictures changed" in run("check")[1]
    assert "design-judge each: engineer" in run("brief", "--show", "a.png")[1]
    assert "nobody has looked at the newest" in run("check")[1]
    run.give("engineer")
    code, out = run("check")
    assert not code and "after 2 rounds" in out, out
    assert "no brief for final" in run("check", "--stage", "final")[1]


def test_kind_words_are_not_taken(run):
    run("brief", "--show", "a.png")
    assert "fewer than two findings" in run.give("user", least=1)[1]
    assert "one finding is a stop" in run.give("user", want=5)[1]
    assert "role is one of" in run.give("boss")[1]


def test_no_judge_before_the_use_is_played_through(run):
    for steps in ([], USE[:2], [{**USE[0], "way": ""}, *USE[1:]], [{**USE[0], "seconds": 0}, *USE[1:]]):
        (run.dir / "idea.json").write_text(json.dumps({"use": steps}))
        code, out = run("brief", "--show", "a.png")
        assert code and "Play the use through first" in out, out


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
