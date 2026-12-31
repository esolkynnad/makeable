# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest", "numpy", "trimesh", "shapely>=2", "scipy", "networkx", "rtree", "mapbox_earcut"]
# ///
"""uv run tests/test_calc.py. Every value is known from a formula or done by hand."""
import math, pathlib, sys
import numpy as np, pytest, trimesh

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/calculating-parts/scripts"))
import calc


def test_beam():
    stress, bend = calc.beam(50, 60, 1700, 20 * 6 ** 3 / 12, 20 * 36 / 6)
    assert stress == pytest.approx(25) and bend == pytest.approx(50 * 60 ** 3 / (3 * 1700 * 360))
    assert calc.beam(100, 200, 2e5, 1000, 100, "both")[0] == pytest.approx(50)
    assert calc.beam(100, 200, 2e5, 1000, 100, "clamped")[1] == pytest.approx(calc.beam(100, 200, 2e5, 1000, 100, "both")[1] / 4)


def test_path_like_the_formulas_and_finds_the_weak_place():
    rows, give = calc.path((0, 0, -50), (0, 0, 0), [(0, 0, 0, 20, 6), (30, 0, 0, 20, 6), (60, 0, 0, 20, 6)], 1700)
    assert give == pytest.approx(50 * 60 ** 3 / (3 * 1700 * 360), rel=.001) and rows[1][3] == pytest.approx(7 / 8, abs=.002)
    # an L: the moment goes round the corner in full. d = F L2 H / EI + F L3 / 3EI
    _, give = calc.path((0, 0, -10), (0, 0, 100), [(0, 0, 100, 20, 6), (50, 0, 100, 20, 6), (50, 0, 0, 20, 6)], 1700)
    assert give == pytest.approx(10 * (50 ** 2 * 100 + 50 ** 3 / 3) / (1700 * 360), rel=.001)
    rows, _ = calc.path((0, 0, -10), (0, 0, 0), [(0, 0, 0, 20, 8), (40, 0, 0, 20, 8), (50, 0, 0, 20, 3), (90, 0, 0, 20, 8)], 1700)
    assert max(rows, key=lambda r: r[3] / r[4])[3] > .4
    x = np.linspace(-35, 35, 20001)                                            # shallow curve against the integral
    y = 8 * (x / 35) ** 2
    assert calc.shell(70, 4, 12)[0] == pytest.approx(280 * y.var() + 70 * 64 / 12, rel=.001)


def test_section_of_box_tube_and_two_bars():
    A, I, W, n = calc.section(trimesh.creation.box((20, 6, 50)), (0, 0, 3), (0, 0, 1))
    assert (A, n) == (pytest.approx(120), 1) and I == pytest.approx([360, 4000]) and W == pytest.approx([120, 400])
    A, I, W, _ = calc.section(trimesh.creation.annulus(8, 10, 50, sections=256), (0, 0, 3), (0, 0, 1))
    assert A == pytest.approx(math.pi * 36, rel=.002) and I[0] == pytest.approx(math.pi * (20 ** 4 - 16 ** 4) / 64, rel=.002)
    m = trimesh.util.concatenate([trimesh.creation.box((4, 4, 50), trimesh.transformations.translation_matrix((x, 0, 0))) for x in (-10, 10)])
    A, I, W, n = calc.section(m, (0, 0, 3), (0, 0, 1))
    assert n == 2 and I[1] == pytest.approx(2 * (4 ** 4 / 12 + 16 * 100))


def test_section_with_infill():
    A, I, W, n = calc.section(trimesh.creation.box((20, 10, 50)), (0, 0, 3), (0, 0, 1), 2, .15)
    assert n == 1 and A == pytest.approx(200 - .85 * 16 * 6) and I[0] == pytest.approx(20 * 1000 / 12 - .85 * 16 * 216 / 12)


def test_tip():
    (x, z, m), sides = calc.tip([(1, 0, 0), (1, 20, 100)], (-50, 50), 100)
    assert (x, z, m) == (10, 50, 2)
    assert sides[1][1] == pytest.approx(2 * 9.81 * 40) and sides[1][2] == pytest.approx(7.848) and sides[1][3] == pytest.approx(math.degrees(math.atan(.8)))
    assert calc.tip([(1, 80, 100)], (-50, 50), 100)[1][1][1] < 0


def test_screws_balance():
    f = calc.screws(50, 60, -10, [5, 30])
    assert f[0] * 15 + f[1] * 40 == pytest.approx(50 * 70) and f[1] / f[0] == pytest.approx(40 / 15)


def test_command_line(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", "calc.py beam --load 50 --length 60 --E 1700 --limit 30 --section 20,6".split())
    with pytest.raises(SystemExit) as e:
        calc.main()
    assert e.value.code == 1 and "Shorter lever 36 mm" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", "calc.py tip --mass 0.5@0,50 --feet -60,60 --push-at 100".split())
    with pytest.raises(SystemExit) as e:
        calc.main()
    assert e.value.code == 0


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:], "-q", "-p", "no:cacheprovider"]))
