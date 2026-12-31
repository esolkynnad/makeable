# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# ///
"""uv run tests/test_dossier.py"""
import copy, pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/documenting-designs/scripts"))
import dossier


@pytest.fixture
def d(tmp_path):
    d = copy.deepcopy(dossier.EXAMPLE)
    d["requirements"][0] |= {"result": "11 MPa of 80", "ok": True}
    (tmp_path / "part.step").write_text("x")
    d["folder"] = tmp_path
    return d


def test_complete_example_has_no_faults(d):
    assert dossier.faults(d, d["folder"]) == []


def test_faults_are_named(d):
    d["requirements"][0] |= {"ok": None}
    d["parts"][0].pop("material")
    d["parts"][0]["files"] = ["gone.step"]
    d["assembly"][1]["parts"] = ["P1", "P9"]
    text = "\n".join(dossier.faults(d, d["folder"]))
    for t in ("R1: no result yet", "material missing", "gone.step does not exist", "P9, which is not", "P2 is never assembled"):
        assert t in text, text


def test_cost_by_hand(d):
    c = dossier.cost(d, 50)
    assert c["material"] == pytest.approx(.09 * 6)
    assert c["setup"] == pytest.approx(5 / 60 * 45 / 50)
    assert c["machine"] == pytest.approx(.5 / 60 * 90)
    assert c["bought"] == pytest.approx(.10) and c["finishing"] == 3 and c["tooling"] == pytest.approx(1 / 50)
    assert c["assembling"] == 0                                     # both steps are done by the user
    for s in d["assembly"]:
        s.pop("who")
    assert dossier.cost(d, 50)["assembling"] == pytest.approx((3 + 30 + 9 + 24) / 3600 * 45)


def test_own_machine_costs_material_and_power(d):
    d["parts"][0] |= {"raw_mass_g": 30, "price_kg": 22, "finish_each": 0, "making": [{"do": "print", "rate": "fdm", "setup_min": 5, "run_min": 54, "hand_min": 2}]}
    d |= {"own_machines": {"fdm": .05}, "aids": []}
    assert sum(dossier.cost(d, 1).values()) == pytest.approx(.66 + .045 + .10)
    text = dossier.write(d, d["folder"])[0]
    assert "30 g x 22 EUR/kg" in text and "about 7 minutes of your own work" in text and "Not included: packaging" in text


def test_tools_are_a_block_of_their_own(d):
    d["parts"][0]["tooling"] = 5000
    c = dossier.cost(d, 1000)
    assert c["tooling"] == pytest.approx(5 + 1 / 1000)
    assert "Tools, shared by the quantity" in dossier.write(d, d["folder"])[0]


def test_german_document(d):
    d["language"] = "de"
    text, prices, time = dossier.write(d, d["folder"])
    assert "## 1. Pflichtenheft" in text and "Montagezeit für ein Stück: 1.1 min" in text and "Annahme, kein Angebot" in text and "Werkzeugkosten" in text
    assert prices[0] > prices[1] > prices[2]


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
