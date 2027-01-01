# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_gate.py"""
import json, os, pathlib, re, shutil, subprocess, sys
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
    do("start", "--level", "own", "--process", "fdm", "--visible")
    assert "stage Need is open (aim, targets, requirements)" in write(do, "design.py")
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
    assert write(do, "design.py", session="other") is None, "somebody else's list is a list"
    assert "No checklist covers" in write(do, "../elsewhere/design.py")


TOOL = "import build123d as bd\nfrom cad import model\n\n@model\ndef part():\n    return bd.Box(1, 2, 3)\n"


def test_no_list_no_finished_model(do):
    for text in (CAD, TOOL, TOOL.replace("from cad import model", "from cad import (\n    model)"), "import cadquery as cq\nb.val().exportStep('a.step')\n"):
        reason = write(do, "src/hopper.py", text)
        assert f'cd "{(do.dir / "src").resolve().as_posix()}" && uv run' in reason and "checklist.py\" start --process NAME --rate function=?" in reason, reason
        assert "--trial" in reason and "--parts N" in reason
    for rough in ("src/konzept.py", "konzept_klein.py", "entwurf-1/box.py", "Entwürfe/a.py", "richtungen/a.py", "concept/a.py"):
        assert write(do, rough, TOOL) is None, rough
    assert write(do, "richtungspfeil.py", TOOL), "a part that only sounds like it"
    for text in ("print(1)", "from build123d import import_step\nprint(import_step('a.step').volume)", "import cad.eng_drawing\nfrom build123d import import_step"):
        assert write(do, "tool.py", text) is None
    before_start = do("start", "--level", "try", "--process", "fdm")
    assert "stage Need is open (aim)" in write(do, "src/hopper.py", TOOL), before_start
    do("note", "aim", "clip holds 20 closings"), do("note", "process", "printed, 0.4 nozzle here")
    assert write(do, "src/hopper.py", TOOL) is None


def test_existing_model_and_foreign_list_are_free(do):
    (do.dir / "a/src").mkdir(parents=True)
    (do.dir / "a/src/lid.py").write_text(TOOL)
    assert write(do, "a/src/lid.py", TOOL) is None, "a repair needs no list"
    assert write(do, "a/src/new.py", TOOL)
    (do.dir / "a/checklist.json").write_text("{}")
    assert write(do, "a/src/new.py", TOOL) is None and write(do, "b/new.py", TOOL)


def test_target_of_a_command(do):
    (do.dir / "my parts").mkdir()
    (do.dir / "my parts/lid.py").write_text(TOOL)
    full = (do.dir / "my parts").as_posix()
    bash = re.sub(r"^([A-Z]):", lambda m: "/" + m[1].lower(), full)
    for known in (f"cat > 'my parts/lid.py' <<'EOF'\n{TOOL}EOF", f"cd \"{bash}\" && cat > lid.py <<'EOF'\n{TOOL}EOF", f"@'\n{TOOL}'@ | Set-Content -Path \"{full}/lid.py\"", f"echo x | tee \"{bash}/lid.py\" <<'EOF'\n{TOOL}EOF"):
        assert shell(do, known) is None, known
        assert shell(do, known.replace("lid.py", "hopper.py")), known
    assert shell(do, f"cat > \"$D/lid.py\" <<'EOF'\n{TOOL}EOF"), "nobody knows where that is"
    assert shell(do, f"python - <<'EOF'\n{CAD}EOF"), "built without a file"
    assert shell(do, "python - <<'EOF'\nfrom build123d import *\nexport_stl(import_step('a.step'), 'a.stl')\nEOF") is None, "only converted"


@pytest.mark.skipif(not shutil.which("bash") or "system32" in shutil.which("bash").lower(), reason="needs bash")
def test_hook_command_of_the_skill(do, tmp_path):
    """The line in SKILL.md as the shell runs it: uv starts only for CAD text, gets the whole event, and the folder may have spaces."""
    here = pathlib.Path(gate.__file__).parents[1]
    command = re.search(r"command: '(e=.*)'", (here / "SKILL.md").read_text("utf-8"))[1]
    root = tmp_path / "plug in"
    shutil.copytree(here / "scripts", root / "skills/designing-parts/scripts")
    fake = tmp_path / "bin/uv"
    fake.parent.mkdir()
    fake.write_bytes(b'#!/bin/sh\ncat > "$SEEN"\necho "$@"\n')
    fake.chmod(0o755)

    def hook(event, path):
        env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(root), "PATH": path, "SEEN": str(tmp_path / "seen")}
        r = subprocess.run([shutil.which("bash"), "-c", command], input=json.dumps(event).encode(), capture_output=True, env=env)
        assert r.returncode == 0, r.stderr
        return r.stdout.decode("utf-8")
    event = lambda text: {"hook_event_name": "PreToolUse", "session_id": "me", "cwd": str(do.dir), "tool_input": {"file_path": str(do.dir / "a.py"), "content": text}}
    faked = str(fake.parent) + os.pathsep + os.environ["PATH"]
    assert hook(event("print('hello')"), faked) == "" and not (tmp_path / "seen").exists(), "no CAD, no uv"
    big = event(TOOL + "# 100 % 'quoted' \\n \"text\" ü\n" * 5000)
    assert "plug in" in hook(big, faked) and json.loads((tmp_path / "seen").read_text("utf-8")) == big
    if shutil.which("uv"):
        assert "No checklist covers" in json.loads(hook(event(TOOL), os.environ["PATH"]))["hookSpecificOutput"]["permissionDecisionReason"]
        (do.dir / "checklist.json").write_text("{}")
        assert hook(event(TOOL), os.environ["PATH"]) == ""


def test_open_points_send_back_until_nothing_moves(do):
    assert stop(do) == {}
    do("start", "--level", "own", "--process", "fdm")
    answer = stop(do)
    assert answer["decision"] == "block" and "- aim:" in answer["reason"] and "mesh-edges" not in answer["reason"], answer
    assert "aim, targets, requirements" in stop(do, again=True)["systemMessage"], "nothing done since: nobody is held forever"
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
