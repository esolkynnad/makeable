# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_checklist.py"""
import json, os, pathlib, sys, time
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-parts/scripts"))
import checklist

STEP = "ISO-10303-21;\nHEADER;\nFILE_NAME('part','{}');\nENDSEC;\nDATA;\n{}\nENDSEC;\n"


@pytest.fixture
def do(tmp_path, monkeypatch, capsys):
    (tmp_path / "work").mkdir()
    monkeypatch.chdir(tmp_path / "work")
    monkeypatch.setenv("MAKEABLE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "me")

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["checklist.py", *args])
        try:
            checklist.main()
            code = 0
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            if isinstance(e.code, str):
                print(e.code)
        return code, capsys.readouterr().out
    run.dir = tmp_path / "work"
    return run


def model(do, content, stamp="10:00"):
    (do.dir / "part.step").write_text(STEP.format(stamp, content))


def items(do):
    return json.loads((do.dir / "checklist.json").read_text("utf-8"))["items"]


def before(do, name):
    """Skips all points of the stages before the one of this point, for a yes also those of its own stage."""
    stage = next(i["stage"] for i in items(do) if i["id"] == name)
    for i in items(do):
        if checklist.STAGES.index(i["stage"]) < checklist.STAGES.index(stage) + name.endswith("yes") and i["id"] != name:
            do("skip", i["id"], "not needed in this test")


def finish(do):
    model(do, "#1=BOX;")
    time.sleep(.05)
    (do.dir / "p.png").write_text("x")
    (do.dir / "DECISIONS.md").write_text("x")
    for i in items(do):
        if i["needs"] == "run":
            code, out = do("run", i["id"], "--", sys.executable, "-c", "print('Nothing open')")
        else:
            (do.dir / "p.png").write_text("x")
            code, out = do("note", i["id"], "checked with 12 numbers", *(["--file", "p.png"] if i["needs"] == "file" else []))
        assert code == 0, out


def test_whole_way(do):
    assert do("start", "--level", "product", "--process", "mould", "--visible")[0] == 0
    assert do("status")[0] == 1
    finish(do)
    code, out = do("status")
    assert code == 0 and "Nothing open" in out, out


def test_changed_model_opens_checks_again(do):
    do("start", "--level", "product", "--process", "fdm")
    finish(do)
    model(do, "#1=BOX;", "11:30")
    assert do("status")[0] == 0, "only the time in the header is new"
    model(do, "#1=SPHERE;")
    code, out = do("status")
    assert code == 1 and "AGAIN process-check*" in out and "OK    weak-place" in out, out


def test_failed_check_stays_open_until_reason(do):
    do("start", "--level", "product", "--process", "sheet")
    model(do, "#1=BOX;")
    before(do, "process-check")
    fail = ["--", sys.executable, "-c", "print('OPEN  draft: 12 mm2'); raise SystemExit(1)"]
    assert "OPEN process-check" in do("run", "process-check", *fail)[1]
    assert "OK process-check" in do("run", "process-check", "--accept", "12 mm2 lie on the hidden cut edge", *fail)[1]
    assert "accepted: 12 mm2" in do("status", "--report")[1]


def test_empty_words_and_missing_proof_are_refused(do):
    do("start", "--level", "product", "--process", "mill")
    assert "is a point of the stage Concept. First: wish" in do("note", "weak-place", "3 N down, no moment")[1]
    before(do, "picture")
    assert do("note", "weak-place", "done")[0] != 0
    assert do("skip", "weak-place", "no")[0] != 0
    assert "belongs to the model" in do("note", "strength", "safety is 3.1 now")[1]
    model(do, "#1=BOX;")
    assert "needs a measurement" in do("note", "mesh-edges", "looked at all edges")[1]
    assert "needs --file" in do("note", "picture", "looks clean from everywhere")[1]
    (do.dir / "old.png").write_text("x")
    os.utime(do.dir / "old.png", (1, 1))
    assert "older than the model" in do("note", "picture", "looks clean from everywhere", "--file", "old.png")[1]


def test_points_follow_the_job(do):
    do("start", "--level", "own", "--process", "cast")
    assert "assembly*" not in do("status")[1]
    do("start", "--level", "own", "--process", "cast", "--parts", "3", "--force")
    out = do("status")[1]
    assert "assembly*" in out and "allowance*" in out and "evaluation" not in out and "dossier" not in out
    assert do("start", "--level", "own", "--process", "cast")[0] != 0


def test_a_quick_test_stays_short(do):
    out = do("start", "--level", "try", "--process", "fdm")[1]
    assert "aim" in out and "mesh-edges" not in out, "the start shows the first stage only"
    out = do("status")[1]
    assert "0 of 3 done. Open: aim, process, mesh-edges" in out and "LATER result" in out, out
    out = do("next")[1]
    assert "Need (1 of 4)" in out and "process" not in out, out


def test_growing_up_keeps_what_is_done(do):
    do("start", "--level", "try", "--process", "fdm")
    do("note", "aim", "clip holds 20 closings")
    do("add", "smell", "Does not smell when warm")
    do("rate", "function=0", "new=0", "use=0", "fit=0", "looks=0")
    code, out = do("level", "series")
    assert "OK    aim" in out and "stack-up*" in out and "dossier*" in out and "smell" in out, out


def test_any_process_and_several_at_once(do):
    assert do("start", "--level", "own", "--process", "wood,sheet,fdm", "--parts", "4", "--visible")[0] == 0
    ids = {i["id"] for i in items(do)}
    assert {"stock", "joints", "flat", "supports", "drawing", "size-picture", "process-check"} <= ids
    do("note", "aim", "bed for two that folds into 300 mm")
    out = do("process", "wood,sewing,concrete")[1]
    ids = {i["id"]: i for i in items(do)}
    assert {"nine", "concrete-nine", "limits", "concrete-limits"} <= {*ids} and ids["nine"]["text"].startswith("sewing: ") and "OK    aim" in out, out
    assert ids["process-check"]["needs"] == "run"
    do("process", "sewing")
    assert {i["id"]: i for i in items(do)}["process-check"]["needs"] == "", "no script measures a seam"
    assert do("process", "open,fdm")[0] != 0


def test_process_open_first_then_decided(do):
    do("start", "--level", "own", "--process", "open")
    out = do("status")[1]
    assert "supports" not in out and "process:" in out, out
    assert do("note", "process", "maybe printed or bent sheet")[0] != 0
    before(do, "flows")
    do("note", "flows", "3.5 N down, moment 0.2 Nm at the wall")
    assert "assembly" in do("parts", "2")[1]
    out = do("process", "fdm")[1]
    assert "supports" in out and "OK    flows" in out, out


def test_missing_yes_stays_visible(do):
    do("start", "--level", "own", "--process", "fdm")
    before(do, "yes")
    do("note", "yes", "not approved, nobody could answer")
    out = do("status")[1]
    assert "ASKED yes" in out and "NOT approved: concept" in out, out


def test_weak_place_comes_before_the_proof(do):
    do("start", "--level", "own", "--process", "fdm")
    before(do, "proof")
    (do.dir / "proof.png").write_text("x")
    os.utime(do.dir / "proof.png", (1, 1))
    proof = ["note", "proof", "2.1 mm, safety 2.4, 120 g", "--file", "proof.png"]
    assert "First the point weak-place" in do(*proof)[1]
    do("note", "weak-place", "lower bend makes 60 % of the give, edge thicker there")
    assert "older than the point" in do(*proof)[1]
    (do.dir / "proof.png").write_text("new")
    assert "OK proof" in do(*proof)[1]


def test_only_visible_parts_get_a_design_stage(do):
    do("start", "--level", "own", "--process", "fdm")
    assert "design-yes" not in do("status")[1]
    do("start", "--level", "own", "--process", "fdm", "--visible", "--force")
    out = do("status")[1]
    assert out.index("form-idea") < out.index("directions") < out.index("design-yes") < out.index("holes")


def test_an_assembly_is_looked_at_part_by_part(do):
    do("start", "--level", "own", "--process", "fdm", "--visible")
    out = do("status")[1]
    assert "every-part" not in out and "against turning" not in out and "Close-ups of every end" in out
    do("start", "--level", "own", "--process", "fdm", "--visible", "--parts", "3", "--force")
    out = do("status")[1]
    assert out.index("every-part") < out.index("design-yes") and "ends* (--file): Each visible part alone and each joint open and closed" in out and "Close-ups of every end" not in out
    assert "against turning" in out and out.count(" fits*") == 1 and out.count(" ends*") == 1, out
    do("start", "--level", "own", "--process", "fdm", "--parts", "3", "--force")
    assert "every-part" not in do("status")[1], "nobody sees it"


def test_later_stages_wait(do):
    do("start", "--level", "own", "--process", "fdm")
    model(do, "#1=BOX;")
    assert "is a point of the stage Finish" in do("run", "mesh-edges", "--", sys.executable, "-c", "raise SystemExit('must not run')")[1]
    do("note", "aim", "fan blows out a candle")
    do("run", "targets", "--", sys.executable, "-c", "print('3 targets')")
    assert "Concept (2 of" in do("note", "requirements", "240 mm high, one hand")[1], "the next stage appears by itself"
    assert "First: flows" in do("note", "yes", "not approved, nobody could answer")[1]


RATE = "--rate function={} new={} use={} fit={} looks={}".format
EASY, HARD = RATE(0, 0, 0, 0, 1).split(), RATE(2, 1, 2, 2, 2).split()


@pytest.mark.parametrize("facts, level", [("", "own"), ("--trial", "try"), ("--trial " + RATE(2, 2, 1, 2, 1), "own"), ("--pieces 6", "product"), ("--for others", "product"), ("--trial --danger", "product"), ("--pieces 100", "series"), ("--tools --danger", "series")])
def test_the_facts_decide_the_level(do, facts, level):
    assert f"Level {level}, because" in do("start", "--process", "fdm", *(facts if "--rate" in facts else facts + " " + RATE(0, 0, 0, 0, 1)).split())[1]


def test_asked_for_less_is_said(do):
    out = do("start", "--process", "fdm", "--level", "try", "--danger")[1]
    assert "Level try as asked. The rule says product" in out


def test_result_grows_with_the_job(do):
    ids = lambda *more: {i["id"] for i in items(do)} if do("start", "--process", "fdm", "--force", *(more if "--rate" in more else [*EASY, *more]))[0] == 0 else None
    small, wide, study, better = ids("--parts", "12"), ids("--parts", "2", *HARD), ids("--goal", "study"), ids("--goal", "improve")
    assert {"targets", "targets-met"} <= small and not {"overview", "page", "exploded", "evaluation"} & small
    assert {"page", "exploded", "evaluation", "wish", "market", "ideas", "risk", "optimum", "review", "better", "review-final", "targets-yes", "hands-on", "product-pictures", "directions"} <= wide, "two hard parts get more than twelve easy ones"
    assert not {"wish", "market", "ideas", "review"} & (small | better) and not {"aim", "options", "feasible", "picture"} & wide
    assert {"overview", "evaluation", "targets", "market", "review"} <= study and not {"mesh-edges", "ends", "directions", "orientation", "result"} & study
    assert {"baseline", "gain", "overview"} <= better and not {"form-idea", "directions", "baseline"} & better - {"baseline"}
    ids("--goal", "study")
    do("goal", "new")
    assert "mesh-edges" in {i["id"] for i in items(do)}, "the study said yes"


def test_models_in_a_folder(do):
    do("start", "--level", "try", "--process", "fdm", "--model", "parts")
    for i in ("aim", "process"):
        do("note", i, "clear and settled here")
    check = ["run", "mesh-edges", "--", sys.executable, "-c", "print('Nothing open')"]
    assert "not complete yet" in do(*check)[1]
    (do.dir / "parts").mkdir()
    (do.dir / "parts/a.step").write_text(STEP.format("1", "#1=BOX;"))
    assert do(*check)[0] == 0 and do("status")[0] == 0
    (do.dir / "parts/b.step").write_text(STEP.format("1", "#1=BOX;"))
    assert "AGAIN mesh-edges" in do("status")[1], "a new part opens the checks"


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))


def test_difficulty(do):
    code, out = do("start", "--process", "fdm")
    assert code and "0 = holds or covers" in out, "nobody starts without rating the job"
    assert do("start", "--process", "fdm", "--rate", "function=3")[0]
    assert "Difficulty hard: 9 of 10" in do("start", "--process", "fdm", *HARD)[1]
    assert "Difficulty medium: 3 of 10" in do("start", "--process", "fdm", "--force", *RATE(0, 2, 0, 0, 1).split())[1], "nobody knows yet whether it works"
    assert "page" in {i["id"] for i in items(do)}
    do("rate", *EASY[1:])
    assert "page" not in {i["id"] for i in items(do)}


def test_a_short_answer_does_not_remove_the_page(do):
    do("start", "--process", "fdm", *HARD)
    assert "does not remove it" in do("skip", "page", "the message may only have 25 lines")[1]
    assert do("skip", "page", "PERSON: no page please")[0] == 0
