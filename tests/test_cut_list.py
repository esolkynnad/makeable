# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest", "pillow>=10.1"]
# ///
"""uv run tests/test_cut_list.py"""
import copy, itertools, pathlib, random, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/designing-for-process/scripts"))
import cut_list as c


def sound(u, sheet, kerf, trim):
    for s in u:
        for _, x, y, a, b in s["parts"]:
            assert x >= trim - 1e-6 and y >= trim - 1e-6 and x + a <= sheet["length"] - trim + 1e-6 and y + b <= sheet["width"] - trim + 1e-6
        for (_, x, y, a, b), (_, X, Y, A, B) in itertools.combinations(s["parts"], 2):
            assert x + a + kerf <= X + 1e-6 or X + A + kerf <= x + 1e-6 or y + b + kerf <= Y + 1e-6 or Y + B + kerf <= y + 1e-6, "the saw needs its width"
        for x1, y1, x2, y2 in s["cuts"]:
            for _, x, y, a, b in s["parts"]:                    # the blade runs beside the line, never through a part
                lo, hi = (x1, y1), (x2 + (kerf if x1 == x2 else 0), y2 + (kerf if y1 == y2 else 0))
                assert min(hi[0], x + a) - max(lo[0], x) < 1e-6 or min(hi[1], y + b) - max(lo[1], y) < 1e-6, "cut through a part"


def test_random_jobs_are_sound():
    r = random.Random(1)
    sheet = {"length": 2500, "width": 1250}
    for _ in range(40):
        parts = [(f"p{i}", r.randint(80, 1800), r.randint(80, 900), False) for i in range(r.randint(1, 14))]
        u = c.plan(parts, sheet, 3, 10)
        sound(u, sheet, 3, 10)
        assert sorted(p[0] for s in u for p in s["parts"]) == sorted(p[0] for p in parts)


def test_exact_fit_and_kerf():
    sheet = {"length": 1000, "width": 500}
    assert len(c.plan([("a", 500, 500, False)] * 2, sheet, 0, 0)) == 1
    assert len(c.plan([("a", 500, 500, False)] * 2, sheet, 3, 0)) == 2, "the saw eats 3 mm"
    u = c.plan([("a", 1000, 500, False)], sheet, 3, 0)
    assert u[0]["cuts"] == []


def test_grain_stock_and_missing_sheet():
    d = copy.deepcopy(c.EXAMPLE)
    out, plans = c.check(d)
    assert out[0].startswith("OK") and len(plans["ply18"]) == 2, out
    d["sheets"][0]["count"] = 1
    assert c.check(d)[0][0].startswith("OPEN")
    d["parts"] = [{"name": "door", "sheet": "ply18", "length": 600, "width": 1600}, {"name": "x", "sheet": "mdf", "length": 1, "width": 1}]
    out = c.check(d)[0]
    assert "grain forbids" in out[0] and "no sheet mdf" in out[-1], out
    d["parts"][0]["turn"] = True
    assert not any("door" in o for o in c.check(d)[0])


def test_picture(tmp_path):
    c.picture(c.EXAMPLE, c.check(c.EXAMPLE)[1], tmp_path / "a.png")
    assert (tmp_path / "a.png").stat().st_size > 3000


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
