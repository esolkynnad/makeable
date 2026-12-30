# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_checklist.py"""
import os, pathlib, sys, time
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-parts/scripts"))
import checklist

STEP = "ISO-10303-21;\nHEADER;\nFILE_NAME('part','{}');\nENDSEC;\nDATA;\n{}\nENDSEC;\n"


@pytest.fixture
def do(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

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
    run.dir = tmp_path
    return run


def model(do, content, stamp="10:00"):
    (do.dir / "part.step").write_text(STEP.format(stamp, content))


def finish(do):
    model(do, "#1=BOX;")
    time.sleep(.05)
    (do.dir / "p.png").write_text("x")
    (do.dir / "DECISIONS.md").write_text("x")
    import json
    for i in json.loads((do.dir / "checklist.json").read_text("utf-8"))["items"]:
        if i["needs"] == "run":
            code, out = do("run", i["id"], "--", sys.executable, "-c", "print('Nothing open')")
        else:
            code, out = do("note", i["id"], "checked with 12 numbers", *(["--file", "p.png"] if i["needs"] == "file" else []))
        assert code == 0, out


def test_whole_way(do):
    assert do("start", "--process", "mould", "--visible")[0] == 0
    assert do("status")[0] == 1
    finish(do)
    code, out = do("status")
    assert code == 0 and "Nothing open" in out, out


def test_changed_model_opens_checks_again(do):
    do("start", "--process", "fdm")
    finish(do)
    model(do, "#1=BOX;", "11:30")
    assert do("status")[0] == 0, "only the time in the header is new"
    model(do, "#1=SPHERE;")
    code, out = do("status")
    assert code == 1 and "AGAIN making-again*" in out and "OK    flows" in out, out


def test_failed_check_stays_open_until_reason(do):
    do("start", "--process", "sheet")
    model(do, "#1=BOX;")
    fail = ["--", sys.executable, "-c", "print('OPEN  draft: 12 mm2'); raise SystemExit(1)"]
    assert "OPEN making-again" in do("run", "making-again", *fail)[1]
    assert "OK making-again" in do("run", "making-again", "--accept", "12 mm2 lie on the hidden cut edge", *fail)[1]
    assert "accepted: 12 mm2" in do("status", "--report")[1]


def test_empty_words_and_missing_proof_are_refused(do):
    do("start", "--process", "mill")
    assert do("note", "flows", "done")[0] != 0
    assert do("skip", "flows", "no")[0] != 0
    assert "belongs to the model" in do("note", "strength", "safety is 3.1 now")[1]
    model(do, "#1=BOX;")
    assert "needs a measurement" in do("note", "mesh-edges", "looked at all edges")[1]
    assert "needs --file" in do("note", "picture", "looks clean from everywhere")[1]
    (do.dir / "old.png").write_text("x")
    os.utime(do.dir / "old.png", (1, 1))
    assert "older than the model" in do("note", "picture", "looks clean from everywhere", "--file", "old.png")[1]


def test_points_follow_the_job(do):
    assert "assembly*" not in do("start", "--process", "cast", "--direct")[1]
    out = do("start", "--process", "cast", "--parts", "3", "--force")[1]
    assert "assembly*" in out and "allowance*" in out and "options" in out
    assert do("start", "--process", "cast")[0] != 0


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
