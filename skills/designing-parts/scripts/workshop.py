# /// script
# requires-python = ">=3.10"
# ///
"""What this person has: machines, materials at hand, prices, measured gaps, wishes. Kept over all projects, so nobody asks twice and no table beats a measurement.

  uv run workshop.py show [--process fdm]
  uv run workshop.py new [--here]                      example file to fill in, in ~/.makeable, or with --here in the current folder
  uv run workshop.py measured "round joint 30 mm, PETG" "0.25 mm total: slides, no play" --by "printer A"

The nearest workshop.json counts: current folder, then its parents, then ~/.makeable. It is private: never put it into anything that gets published."""
import argparse, datetime, json, pathlib, sys

HOME = pathlib.Path.home() / ".makeable" / "workshop.json"
EXAMPLE = {"currency": "EUR", "machines": [{"name": "printer A", "process": "fdm", "size": "256 x 256 x 256 mm", "per_hour": 0.05, "notes": "0.4 mm nozzle. per_hour = power and wear only, about 0.1 kWh an hour"}],
           "materials": [{"name": "birch plywood 18", "process": "wood", "size": "2500 x 1250 x 17.6 mm", "at_hand": "1 sheet"}, {"name": "PETG black", "process": "fdm", "price_kg": 20, "at_hand": "1 kg"}], "measured": [], "wishes": ["quality before print time"]}


def find(start=None):
    here = pathlib.Path(start or ".").resolve()
    return next((p for p in (*(d / "workshop.json" for d in (here, *here.parents)), HOME) if p.exists()), None)


def load(start=None):
    p = find(start)
    return json.loads(p.read_text("utf-8")) if p else {}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="do", required=True)
    s.add_parser("show").add_argument("--process")
    s.add_parser("new").add_argument("--here", action="store_true")
    m = s.add_parser("measured")
    m.add_argument("what"), m.add_argument("value"), m.add_argument("--by", default="")
    a = a.parse_args()
    if a.do == "new":
        p = pathlib.Path("workshop.json") if a.here else HOME
        if p.exists():
            sys.exit(f"{p} exists already")
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(EXAMPLE, indent=1, ensure_ascii=False), "utf-8")
        print(f"{p} written with example values. Replace every one of them")
        return
    p = find()
    if not p:
        text = "No workshop.json yet. Ask for machine and material once. If the person wants it kept: workshop.py new (home folder, for all projects) or new --here"
        if a.do == "show":
            print(text)
            return
        sys.exit(text)
    d = json.loads(p.read_text("utf-8"))
    if a.do == "measured":
        d.setdefault("measured", []).append({"date": datetime.date.today().isoformat(), "what": a.what, "value": a.value, "by": a.by})
        p.write_text(json.dumps(d, indent=1, ensure_ascii=False), "utf-8")
        print(f"kept in {p}")
        return
    print(p)
    for k in ("machines", "materials", "measured", "wishes"):
        rows = [r for r in d.get(k, []) if not isinstance(r, dict) or not a.process or r.get("process", a.process) == a.process]
        print(f"{k}: " + ("" if rows else "none"))
        for r in rows:
            print("  " + (r if isinstance(r, str) else ", ".join(f"{x} {v}" if x not in ("name", "what", "date") else str(v) for x, v in r.items() if v not in ("", None))))


if __name__ == "__main__":
    main()
