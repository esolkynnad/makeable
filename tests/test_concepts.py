# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_concepts.py"""
import copy, json, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/choosing-concepts/scripts"))
import concepts as c


def case(scores, gates=None):
    ks = [{"id": f"K{i}", "name": f"Kind {i}", "group": ("function", "handling", "making")[i - 1], "weight": w, "anchors": ["a", "b", "c"]} for i, w in enumerate((3, 2, 1), 1)]
    return {"title": "T", "musts": [{"id": "M1", "text": "Holds"}], "criteria": ks,
            "concepts": [{"id": n, "name": n * 2, "gate": {"M1": {"ok": (gates or {}).get(n, True), "value": "1", "how": "calculated", "test": "try"}}, "scores": {f"K{i}": [v, "why"] for i, v in enumerate(s, 1)}, "potential": "p", "risk": "r"} for n, s in scores.items()]}


def test_better_everywhere_wins_nearly_always():
    w, rank, wins, tips = c.evaluate(case({"A": (1, 1, 1), "B": (4, 4, 3)}))
    assert rank[0]["id"] == "B" and wins["B"] > .97 and not tips
    assert c.total(rank[0], w) == pytest.approx((3 * 4 + 2 * 4 + 3) / 24)


def test_equal_concepts_are_a_thin_lead_with_tipping_point():
    d = case({"A": (3, 2, 1), "B": (2, 3, 3)})
    _, rank, wins, tips = c.evaluate(d)
    assert .3 < wins["A"] < .7 and tips
    f, other, k = tips[0]
    d["criteria"][int(k[1]) - 1]["weight"] *= f * 1.02
    assert c.evaluate(d)[1][0]["id"] == other["id"]


def test_infeasible_is_out_however_good_it_is():
    d = case({"A": (4, 4, 4), "B": (2, 2, 2), "C": (1, 2, 1)}, {"A": False})
    assert [x["id"] for x in c.evaluate(d)[1]] == ["B", "C"] and "✗" in c.write(d)


def test_pairs_give_weights():
    d = case({"A": (1, 1, 1), "B": (2, 2, 2)})
    d["pairs"] = [["K1", "K2", 2], ["K1", "K3", 2], ["K2", "K3", 1]]
    w = c.weights(d)
    assert w["K1"] == pytest.approx(5 / 9) and w["K2"] == w["K3"]
    d["pairs"].pop()
    with pytest.raises(SystemExit):
        c.weights(d)


def test_missing_things_are_named():
    d = case({"A": (1, 1, 1), "B": (2, 2, 2)}, {"B": None})
    assert not c.faults(d)
    bad = copy.deepcopy(d)
    bad["concepts"][0]["scores"]["K1"] = [3, ""]
    bad["concepts"][1]["gate"]["M1"]["test"] = ""
    bad["criteria"][0]["anchors"] = []
    text = " ".join(c.faults(bad))
    bad["criteria"][2]["group"] = "function"
    del bad["concepts"][0]["potential"]
    text = " ".join(c.faults(bad))
    assert "from 2 groups" in text and "A: potential is missing" in text
    assert "without a reason" in text and "smallest try" in text and "what 0, 2 and 4 mean" in text


def test_command_line(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["concepts.py", "new"])
    c.main()
    monkeypatch.setattr(sys, "argv", ["concepts.py", "write"])
    with pytest.raises(SystemExit) as e:
        c.main()
    assert e.value.code == 1 and "OPEN" in capsys.readouterr().out
    d = case({"A": (1, 1, 1), "B": (4, 4, 3)})
    d["language"] = "de"
    pathlib.Path("concepts.json").write_text(json.dumps(d))
    with pytest.raises(SystemExit) as e:
        c.main()
    assert e.value.code == 0 and "liegt vorn" in pathlib.Path("CONCEPTS.md").read_text("utf-8")


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
