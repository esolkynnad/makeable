# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest", "pillow>=10.1"]
# ///
"""uv run tests/test_overview.py"""
import copy, json, pathlib, sys
import pytest
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/documenting-designs/scripts"))
import overview


@pytest.fixture
def case(tmp_path):
    t = copy.deepcopy(overview.targets.EXAMPLE)
    for x, v in zip(t["targets"], (55, 8, 90, 140)):
        x["values"]["final"] = {"value": v, "how": "calculated"}
    c = copy.deepcopy(overview.concepts.EXAMPLE)
    b = c["concepts"][1]
    b.update(potential="thinner wall", risk="creep", scores={k: [s, "why"] for k, (s, _) in b["scores"].items()}, gate={m: {"ok": True, "value": "1", "how": "calculated"} for m in b["gate"]})
    Image.new("RGB", (300, 200), "white").save(tmp_path / "picture.png")
    d = {**overview.EXAMPLE, "verdict": "A hook that carries 55 N", "why": "It is stiffer, but heavier", "status": "Nothing made yet", "unknown": ["Creep, hang 2 kg for a week"], "next": "Print it", "use": "Hang the coat on it", "key": ["T1"], "chosen": "B", "better": {"A": "stronger"}, "concept_pictures": {}}

    def run(targets=t, concepts=c, **change):
        (tmp_path / "targets.json").write_text(json.dumps(targets)), (tmp_path / "concepts.json").write_text(json.dumps(concepts))
        return overview.write({**d, **change}, tmp_path)
    run.t, run.c = t, c
    return run


def test_complete(case):
    page, bad, n = case()
    assert not bad and n == 4 and "55 N" in page and "http" not in page and "data:image/jpeg" in page


def test_loser_gets_its_due(case):
    assert any("does better than the winner" in b for b in case(better={})[1])
    c = copy.deepcopy(case.c)
    del c["concepts"][1]["potential"]
    assert any("potential is missing" in b for b in case(concepts=c)[1])


def test_missed_target_is_said(case):
    t = copy.deepcopy(case.t)
    t["targets"][0]["values"]["final"]["value"] = 30
    page, bad, _ = case(targets=t)
    assert any("does not say so" in b for b in bad) and "class='num miss'>30 N" in page
    assert not case(targets=t, verdict="Carries 30 N, 20 N below its target")[1]


def test_sheet_is_no_hero(case, tmp_path):
    Image.new("RGB", (300, 1200), "white").save(tmp_path / "sheet.png")
    assert any("several views" in b for b in case(picture="sheet.png")[1])


def test_empty_example_is_open():
    page, bad, _ = overview.write(overview.EXAMPLE, pathlib.Path("nowhere"))
    assert len(bad) >= 6


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
