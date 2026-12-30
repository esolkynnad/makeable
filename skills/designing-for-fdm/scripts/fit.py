# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Gap calculator for FDM. uv run fit.py 60 [printer_factor]. Without a size it prints the table.
All values in mm, gaps are totals in diameter or width. Base: ISO 286-1, IT12, floor of +-0.1 mm per part."""
import math, sys

IT12 = [(3, .10), (6, .12), (10, .15), (18, .18), (30, .21), (50, .25), (80, .30), (120, .35), (180, .40), (250, .46), (315, .52), (400, .57)]


def fit(size, factor=1.0):
    if not 0 < size <= IT12[-1][0]:
        raise SystemExit(f"Size {size:g} mm is outside 0 to {IT12[-1][0]} mm")
    band = max(next(t for limit, t in IT12 if size <= limit), .20) * factor
    r = lambda x: round(round(x / .05) * .05, 2)
    loose, snug = r(band * 5 / 3), r(band)
    return {"tolerance per part +-": band / 2, "loose": loose, "loose min": loose - band, "loose max": loose + band,
            "snug": snug, "snug min": snug - band, "snug max": snug + band, "usual spread +-": band / math.sqrt(2)}


if __name__ == "__main__":
    a = [float(v) for v in sys.argv[1:]]
    if a:
        for k, v in fit(*a).items():
            print(f"{k:22}{v:.2f}")
    else:
        low = 0
        for high, _ in IT12:
            f = fit(high)
            print(f"{low:3}-{high:<4} loose {f['loose']:.2f} ({f['loose min']:.2f} to {f['loose max']:.2f})   snug {f['snug']:.2f} ({f['snug min']:.2f} to {f['snug max']:.2f})")
            low = high
