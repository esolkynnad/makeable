# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_gate.py"""
import json, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-parts/scripts"))
import checklist, gate
from test_checklist import before, do, finish, items, model

CAD = "from build123d import *\nb = Box(1, 2, 3)\nexport_step(b, 'part.step')\n"


def write(do, path, content=CAD, session="me"):
    answer = gate.before_writing({"session_id": session, "cwd": str(do.dir), "tool_input": {"file_path": str(do.dir / path), "content": content}})
    return answer and answer["hookSpecificOutput"]["permissionDecisionReason"]


def shell(do, command):
    return gate.before_writing({"session_id": "me", "cwd": str(do.dir), "tool_input": {"command": command}})


def stop(do, again=False, session="me", **more):
    return gate.before_stopping({"session_id": session, "cwd": str(do.dir), "stop_hook_active": again, **more}) or {}


def test_finished_model_waits_for_concept_and_design(do):
    assert write(do, "design.py") is None, "no list, no gate"
    do("start", "--level", "own", "--process", "fdm", "--visible")
    assert "stage Need is open (aim, requirements)" in write(do, "design.py")
    assert shell(do, f"cat > design.py <<'EOF'\n{CAD}EOF") and shell(do, f'python -c "{CAD}"')
    before(do, "design-yes")
    assert "stage Design is open (design-yes)" in write(do, "src/design.py")
    do("note", "design-yes", "not approved, nobody could answer")
    assert write(do, "design.py") is None and shell(do, CAD) is None


def test_rough_models_and_other_code_are_free(do):
    do("start", "--level", "own", "--process", "fdm", "--visible")
    assert write(do, "concept/a.py") is None and write(do, "concepts.py") is None and write(do, "directions/shell.py") is None
    assert shell(do, f"mkdir -p concept && cat > concept/a.py <<'EOF'\n{CAD}EOF") is None
    assert write(do, "loads.py", "print(3 * 4)") is None and write(do, "look.py", "from build123d import import_step") is None
    assert write(do, "design.py", session="other") is None and write(do, "../elsewhere/design.py") is None


def test_open_points_send_back_until_nothing_moves(do):
    assert stop(do) == {}
    do("start", "--level", "own", "--process", "fdm")
    answer = stop(do)
    assert answer["decision"] == "block" and "- aim:" in answer["reason"] and "mesh-edges" not in answer["reason"], answer
    assert "aim, requirements" in stop(do, again=True)["systemMessage"], "nothing done since: nobody is held forever"
    assert "decision" not in stop(do), "a question in between gets a plain answer"
    do("note", "aim", "fan blows out a candle")
    assert stop(do)["decision"] == "block"
    assert stop(do, session="other") == {}


def test_waiting_for_the_person(do):
    do("start", "--level", "own", "--process", "fdm")
    do("wait", "Which phone shall it hold?")
    assert stop(do) == {}
    do("note", "aim", "holds the phone from the answer")
    assert stop(do)["decision"] == "block", "the next command ends the waiting"
    before(do, "yes")
    assert stop(do) == {}, "the yes is a question to the person"
    do("note", "yes", "said: take the second one")
    assert stop(do)["decision"] == "block"
    assert stop(do, background_tasks=[{"id": "1", "status": "running"}]) == {}


def test_removed_list_comes_back(do):
    do("start", "--level", "try", "--process", "fdm")
    do("note", "aim", "clip holds 20 closings")
    (do.dir / "checklist.json").unlink()
    assert "checklist.py restore" in stop(do)["reason"]
    assert do("restore")[0] == 0 and "OK    aim" in do("status")[1]


def test_finished_until_the_model_changes(do):
    do("start", "--level", "own", "--process", "fdm", "--visible")
    finish(do)
    assert stop(do) == {}
    model(do, "#1=OTHER;")
    assert "- supports:" in stop(do)["reason"], "a changed model opens the list again"
    assert write(do, "design.py") is None, "the concept stays approved"


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
