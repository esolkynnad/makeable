# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_idea.py"""
import copy, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/finding-solutions/scripts"))
import idea

link = "https://example.org/a"
product = lambda n, way, v: {"name": n, "link": link, "principle": way, "price": "20 EUR", "good": "quiet", "complaints": [{"text": "too heavy", "link": link}], "values": {"T1": [v, "data sheet"]}}
GOOD = {"wish": {"said": "a fan", "situation": "on the train", "want": "When it is hot on the train, I want to cool down quietly, so that I can read", "today": "a newspaper", "asked": "nobody could answer"},
        "market": [product("A", "axial fan", 2), product("B", "axial fan", 2.5), product("C", "wet cloth", 1)], "searched": ["hand fan", "cooling vest", "camel nose"],
        "ideas": [{"id": str(i), "name": f"N{i}", "from": ("scout physics", "scout never done", "crossed")[i % 3], "principle": f"way {i % 5}", "idea": "moves air", "solves": "too heavy", "keep": i < 3, "why": "light"} for i in range(8)],
        "makers": {m: {k: "idea 1 loses the cover, 3 parts less" for k in q} for m, q in idea.MAKERS.items()},
        "risks": [{"idea": str(i), "question": "enough air?", "try": "fan law", "answer": "2.1 m/s", "result": "holds"} for i in range(3)]}


@pytest.fixture
def d():
    return copy.deepcopy(GOOD)


def test_complete(d):
    assert idea.wish(d) == idea.market(d) == idea.ideas(d, 8) == idea.risk(d) == []


def test_example_is_open():
    e = idea.EXAMPLE
    assert idea.wish(e) and idea.market(e) and idea.ideas(e, 8) and idea.risk({**e, "risks": []})


def test_market_wants_links_complaints_and_another_way(d):
    d["market"][0]["link"] = "remembered"
    d["market"][1]["complaints"] = []
    d["market"][2]["principle"] = "axial fan"
    said = " ".join(idea.market(d))
    assert "no link" in said and "2 complaints" in said and "same way" in said


def test_one_head_or_one_principle_is_not_enough(d):
    for i in d["ideas"]:
        i["from"], i["principle"] = "me", "Gear, axial fan"
    d["ideas"][1]["principle"] = "axial fan gear"
    said = " ".join(idea.ideas(d, 12))
    assert "8 ideas. At least 12" in said and "1 principles" in said and "1 heads" in said and "share their principle" in said


def test_deadly_question(d):
    d["risks"][0]["result"] = "open"
    d["risks"][1]["answer"] = "should work"
    d["risks"][2]["result"] = "fails"
    assert [x in " ".join(idea.risk(d)) for x in ("is open", "without a number", "failed at")] == [True] * 3
    d["makers"]["Apple"]["hand"] = "make it nice"
    d["makers"]["Tesla"]["loss"] = "the gears lose quite a lot of it"
    said = [b for b in idea.ideas(d, 8) if "makers." in b]
    assert len(said) == 2 and "Tesla.loss: no number" in said[0] and "Apple.hand" in said[1], said
    d["ideas"][3]["keep"] = True
    assert any("which question could kill it" in x for x in idea.risk(d))


@pytest.mark.parametrize("mine, low, high, said", [(3, 2, None, ""), (2.2, 2, None, "against 2.5"), (1.5, 2, None, "misses the target"), (.9, None, 2, ""), (1.5, None, 2, "against 1"), (2.2, 2, 3, "")])
def test_better_than_the_best_product(d, mine, low, high, said):
    t = {"lead": "T1", "targets": [{"id": "T1", "what": "air", "unit": "m/s", "min": low, "max": high, "values": {"concept": {"value": mine}}}]}
    bad, rows = idea.better(d, t, "concept")
    assert said in " ".join(bad) and bool(bad) == bool(said), bad
    assert idea.better(d, {**t, "lead": None}, "concept")[0]


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
