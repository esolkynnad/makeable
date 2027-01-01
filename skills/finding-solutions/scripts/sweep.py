# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "matplotlib"]
# ///
"""Finds the best sizes of each concept instead of one guess. Tries thousands of combinations against targets.json.

  uv run sweep.py concept/A.py concept/B.py [--reserve 0.1]     the best of each concept side by side, sweep.png and sweep.json. Its values go into targets.json under the file name (A, B)
  uv run sweep.py --take A                                      concept A is chosen: its values become the stage "concept" of targets.json

One small file per concept:

  params = {"d": (80, 250, "smallest useful wheel, still fits into a bag"), "teeth": ([12, 14, 16], "what can be printed")}
  def calc(d, teeth):
      return {"T1": ..., "T2": ..., "power W": ...}              # ids of targets.json. Anything else is only shown. Return None if it cannot be built

A number nobody has measured (friction, what is left of a force) is not a fact. Name its good and its bad end, calc gets it like a size, and the worst case counts for every target:

  unsure = {"mu": (0.3, 0.6, "wet to dry glass, from a table")}
  def calc(d, teeth, mu): ...

Every range needs a reason for its ends. Best = most of the target that matters most ("lead" in targets.json), while all others keep the reserve: 10 % is a house value, real parts get heavier than the formula.
A formula finds the best of what it knows. Put in what gets worse with size too: mass, friction, losses, print time. All concepts use the same formulas for the same effect, in one shared file."""
import argparse, importlib.util, itertools, json, pathlib, sys, time
import numpy as np

TARGETS, OUT = pathlib.Path("targets.json"), pathlib.Path("sweep.json")


def read(path):
    sys.path.insert(0, str(path.resolve().parent))
    spec = importlib.util.spec_from_file_location("concept_" + path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def miss(t, v, reserve):
    """How far a value is beyond its limit, as a share. Negative = room left."""
    a, b = t.get("min"), t.get("max")
    if None not in (a, b):
        a, b = a + (b - a) * reserve / 2, b - (b - a) * reserve / 2
    elif a is not None:
        a += abs(a) * reserve
    else:
        b -= abs(b) * reserve
    return max(-np.inf if a is None else (a - v) / (abs(a) or 1), -np.inf if b is None else (v - b) / (abs(b) or 1))


def worst(m, targets):
    """calc with the numbers nobody has measured at their worst end, for each target the end that hurts it."""
    free, plain = getattr(m, "unsure", {}), m.calc
    if not free:
        return plain
    corners = [dict(zip(free, c)) for c in itertools.product(*(r[:2] for r in free.values()))]

    def calc(**sizes):
        all_ = [plain(**sizes, **c) for c in corners]
        if not all(all_):
            return None
        return {**all_[0], **{t["id"]: max((v[t["id"]] for v in all_), key=lambda w: miss(t, w, 0)) for t in targets if t["id"] in all_[0]}}
    return calc


def search(m, targets, lead, reserve, seconds=20):
    names, tried = list(m.params), []
    up = lead.get("min") is not None
    size = abs(lead["min"] if up else lead["max"]) or 1

    def real(x):
        out = {}
        for n, u in zip(names, x):
            r = m.params[n]
            out[n] = r[0][min(int(u * len(r[0])), len(r[0]) - 1)] if isinstance(r[0], (list, tuple)) else r[0] + u * (r[1] - r[0])
        return out

    def cost(x):
        v = m.calc(**real(x))
        if not v or any(not np.isfinite(v[t["id"]]) for t in targets if t["id"] in v):
            return 1e9
        over = sum(max(0, miss(t, v[t["id"]], 0 if t is lead or t["id"] in fixed else reserve)) for t in targets if t["id"] in v)
        tried.append((v, over))
        rest = [miss(t, v[t["id"]], 0) for t in targets if t["id"] in v and t is not lead]
        return 1e3 + over if over > 1e-9 else -v[lead["id"]] / size * (1 if up else -1) + 1e-3 * sum(rest) / max(1, len(rest))      # among equals the one with more room elsewhere

    probe = [v for x in np.random.default_rng(2).random((60, len(names))) if (v := m.calc(**real(x)))]
    fixed = {t["id"] for t in targets if t["id"] in (probe or [{}])[0] and np.ptp([v[t["id"]] for v in probe]) < 1e-9}      # no size changes it, so no reserve can be found
    dice, end = np.random.default_rng(1), time.time() + seconds
    k = len(names)
    pop = dice.random((min(max(24, 12 * k), 90), k))
    val = np.array([cost(x) for x in pop])
    for g in range(160):                                              # differential evolution, small and without another package
        for i in range(len(pop)):
            a, b, c = pop[dice.choice(len(pop), 3, replace=False)]
            new = np.where(dice.random(k) < .85, np.clip((pop[val.argmin()] if g % 2 else a) + dice.uniform(.4, .9) * (b - c), 0, 1), pop[i])
            w = cost(new)
            if w <= val[i]:
                pop[i], val[i] = new, w
        if time.time() > end or g > 30 and np.ptp(val) < 1e-7 * (1 + abs(val.min())):
            break
    best = pop[val.argmin()]
    return real(best), best, val.min(), tried


def study(path, targets, lead, reserve):
    m, bad, info = read(path), [], []
    free, plain = getattr(m, "unsure", {}), m.calc
    if len(free) > 4:
        return None, [f"{path.stem}: {len(free)} unsure numbers. More than four, and nothing is known yet: measure some first"], info
    m.calc = worst(m, targets)
    for n, r in {**m.params, **free}.items():
        listed = isinstance(r[0], (list, tuple))
        if len(r) < (2 if listed else 3) or not isinstance(r[-1], str) or len(r[-1].split()) < 2:
            bad.append(f"{path.stem}: {n} needs a reason for the ends of its range")
    first = None
    for u in np.random.default_rng(0).random((200, len(m.params))):   # which targets does the formula know?
        first = m.calc(**{n: (r[0][int(x * len(r[0]))] if isinstance(r[0], (list, tuple)) else r[0] + x * (r[1] - r[0])) for x, (n, r) in zip(u, m.params.items())})
        if first:
            break
    if not first or lead["id"] not in first:
        return None, bad + [f"{path.stem}: calc gives no value for {lead['id']} {lead['what']}, which matters most"], info
    for room in (reserve, reserve / 2, 0):                            # no room for the reserve? Then less of it, before the search gives up on the lead
        sizes, x, worth, tried = search(m, targets, lead, room)
        if worth < 1e3:
            break
    if room < reserve and worth < 1e3:
        info.append(f"{path.stem}: meets the targets only with {room * 100:.0f} % reserve instead of {reserve * 100:.0f} %. Little room for what the formula does not know")
    if worth >= 1e9:
        return None, bad + [f"{path.stem}: nothing in these ranges can be built"], info
    v = m.calc(**sizes)
    known = [t for t in targets if t["id"] in v]
    for t in targets:
        if t not in known:
            info.append(f"{path.stem}: {t['id']} {t['what']} is not in the formula. Work it out another way")
        elif miss(t, v[t["id"]], 0) > 1e-6:
            bad.append(f"{path.stem}: {t['id']} {t['what']} is missed by {miss(t, v[t['id']], 0) * 100:.0f} % even at the best sizes: {v[t['id']]:.4g} {t['unit']}. Another principle, not another size")
        elif t is not lead and miss(t, v[t["id"]], reserve) > -.02 and np.ptp([w[t["id"]] for w, _ in tried]) > 1e-9:
            info.append(f"{path.stem}: {t['id']} {t['what']} is what holds it back ({v[t['id']]:.4g} {t['unit']})")
    change = {}
    for n, u in zip(m.params, x):
        r = m.params[n]
        if isinstance(r[0], (list, tuple)):
            continue
        if min(u, 1 - u) < .01:
            info.append(f"{path.stem}: {n} = {sizes[n]:.4g} is at the end of its range ({r[-1]}). Is that end real?")
        near = [m.calc(**{**sizes, n: float(np.clip(sizes[n] * f, r[0], r[1]))}) for f in (.95, 1.05)]
        change[n] = max((abs(w[lead["id"]] / v[lead["id"]] - 1) if w and v[lead["id"]] else 0) for w in near)
    if change:
        n = max(change, key=change.get)
        if change[n] > .005:
            info.append(f"{path.stem}: {lead['id']} depends most on {n}: 5 % off changes it by {change[n] * 100:.0f} %")
    if free:
        ends = {}
        for n in free:
            rest = {k: (r[0] + r[1]) / 2 for k, r in free.items() if k != n}
            ends[n] = [(plain(**sizes, **rest, **{n: e}) or v)[lead["id"]] for e in free[n][:2]]
        n = max(ends, key=lambda k: abs(ends[k][0] - ends[k][1]))
        if abs(ends[n][0] - ends[n][1]) > .05 * abs(v[lead["id"]]):
            info.append(f"{path.stem}: {lead['id']} hangs on {n}, which nobody has measured ({free[n][0]:g} to {free[n][1]:g}): {ends[n][0]:.4g} to {ends[n][1]:.4g} {lead['unit']}. Measure this first")
    return dict(unsure={n: list(r) for n, r in free.items()}, sizes=sizes, values={k: float(w) if isinstance(w, (int, float, np.number)) else w for k, w in v.items()}, tried=tried), bad, info


def rival(found, targets, lead):
    """The target that fights hardest against the lead. One that is the same for all sizes fights nobody."""
    some = next(iter(found.values()))["values"]
    moves = lambda t: any(np.ptp([v[t["id"]] for v, _ in f["tried"]]) > 1e-9 for f in found.values())
    return max((t for t in targets if t is not lead and all(t["id"] in f["values"] for f in found.values()) and moves(t)), key=lambda t: miss(t, some[t["id"]], 0), default=None)


def draw(found, other, lead, products):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(found), figsize=(5 * len(found), 4.6), sharex=True, sharey=True, squeeze=False)
    for ax, (n, f) in zip(axes[0], found.items()):
        p = np.array([(v[other["id"]], v[lead["id"]], o) for v, o in f["tried"]])
        ok = p[:, 2] < 1e-9
        ax.scatter(*p[~ok, :2].T, s=5, c="#cfcfcf", lw=0)
        ax.scatter(*p[ok, :2].T, s=7, c="#3b82b8", lw=0)
        ax.scatter(f["values"][other["id"]], f["values"][lead["id"]], s=130, c="#e4552b", zorder=5, edgecolor="white")
        for name, (a, b) in products.items():
            if a and b:
                ax.scatter(a[0], b[0], s=60, marker="D", c="#222", zorder=4)
                ax.annotate(name, (a[0], b[0]), xytext=(6, 5), textcoords="offset points", fontsize=8)
        for t, line in ((other, ax.axvline), (lead, ax.axhline)):
            for g in (t.get("min"), t.get("max")):
                if g is not None:
                    line(g, c="#999", lw=1, ls="--")
        ax.set_title(n, loc="left", fontweight="bold")
        ax.set_xlabel(f"{other['what'][:44]} ({other['unit']})")
        ax.spines[["top", "right"]].set_visible(False)
    allp = np.array([(v[other["id"]], v[lead["id"]]) for f in found.values() for v, _ in f["tried"]])
    marks = np.array([(f["values"][other["id"]], f["values"][lead["id"]]) for f in found.values()])
    for k, put, t in ((0, axes[0][0].set_xlim, other), (1, axes[0][0].set_ylim, lead)):
        a, b = np.percentile(allp[:, k], [1, 97])
        near = [g for g in (t.get("min"), t.get("max")) if g is not None]
        a, b = min(a, marks[:, k].min(), *near), max(b, marks[:, k].max(), *near)
        put(a - .06 * (b - a), b + .08 * (b - a))
    axes[0][0].set_ylabel(f"{lead['what'][:44]} ({lead['unit']})")
    fig.tight_layout()
    fig.savefig("sweep.png", dpi=130)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("files", nargs="*", type=pathlib.Path)
    a.add_argument("--reserve", type=float, default=.1)
    a.add_argument("--take")
    a = a.parse_args()
    if not TARGETS.exists():
        sys.exit("No targets.json here. Targets first")
    d = json.loads(TARGETS.read_text("utf-8"))
    if "frozen" not in d:
        sys.exit("First targets.py check without open lines: targets come before results")
    if a.take:
        kept = json.loads(OUT.read_text("utf-8")) if OUT.exists() else {}
        if a.take not in kept:
            sys.exit(f"{a.take} was not worked out. There are: {', '.join(kept) or 'none'}")
        for t in d["targets"]:
            if a.take in t.get("values", {}):
                t["values"]["concept"] = t["values"][a.take]
        d["unsure"] = kept[a.take].get("unsure", {})
        TARGETS.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
        print(f"{a.take} is the concept now. Sizes: " + ", ".join(f"{k} {v:.4g}" if isinstance(v, float) else f"{k} {v}" for k, v in kept[a.take]["sizes"].items()))
        return
    lead = next((t for t in d["targets"] if t["id"] == d.get("lead")), None) or sys.exit('targets.json: "lead" is missing. Which target matters most to the person?')
    found, bad, info = {}, [], []
    for f in a.files or sys.exit("Which concepts? sweep.py concept/A.py concept/B.py"):
        r, b, i = study(f, d["targets"], lead, a.reserve)
        bad, info = bad + b, info + i
        if r:
            found[f.stem] = r
            for t in d["targets"]:
                if t["id"] in r["values"]:
                    t.setdefault("values", {})[f.stem] = {"value": round(r["values"][t["id"]], 4), "how": f"sweep.py {f.as_posix()}"}
    for n, r in found.items():
        print(f"{n}, best of {len(r['tried'])} tries: " + ", ".join(f"{k} {v:.4g}" if isinstance(v, float) else f"{k} {v}" for k, v in r["sizes"].items()))
        print("      " + ", ".join(f"{k} {v:.4g}" if isinstance(v, float) else f"{k} {v}" for k, v in r["values"].items()))
    if found:
        TARGETS.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")
        OUT.write_text(json.dumps({n: {k: r[k] for k in ("sizes", "values", "unsure")} for n, r in found.items()}, ensure_ascii=False, indent=1, default=str), "utf-8")
        idea = pathlib.Path("idea.json")
        products = json.loads(idea.read_text("utf-8")).get("market", []) if idea.exists() else []
        other = rival(found, d["targets"], lead)
        if other:
            draw(found, other, lead, {p["name"]: (p.get("values", {}).get(other["id"]), p.get("values", {}).get(lead["id"])) for p in products})
    for i in info:
        print("INFO  " + i)
    alive = [n for n in found if not any(b.startswith(n + ":") and "missed" in b for b in bad)]
    wrong = [b for b in bad if "missed" not in b or not alive]        # one concept may fail, that is a result. All of them may not
    for b in bad:
        print(("OPEN  " if b in wrong else "INFO  ") + b)
    print(f"{len(wrong)} open" if wrong else f"Can meet every target: {', '.join(alive)}. Look at sweep.png")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
