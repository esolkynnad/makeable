# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["cad[build123d]==0.11.31", "shapely", "pypdfium2"]
# ///
"""Workshop drawing of one part as PDF and DXF, for a shop that mills, turns, bends, casts or moulds it. Views, overall sizes, holes and sections come from the STEP file, so no number is typed twice.

  uv run drawing.py new [mill|turn|sheet|mould|cast|print|weld]        writes a drawing.json to fill in
  uv run drawing.py drawing.json [--out drawing.pdf]                   also drawing.dxf and a picture of each page

drawing.json: {"part": "part.step", "title": "HOLDER", "number": "H-001", "material": "EN AW-6082 T6", "process": "mill", "finish": "bead blasted, anodised 10 um", "revision": "A", "status": "DRAFT",
  "tolerance": "ISO 2768-m", "sheet": "A3", "scale": 1, "datum": [0, 0, 0],
  "sizes": [{"view": "front", "from": [0, 0, 0], "to": [0, 0, 60], "tol": 0.1, "why": "seat of the bearing"}, {"view": "top", "from": [...], "to": [...], "fit": "H7", "why": "..."}],
  "holes": {"4.2": {"thread": "M5"}, "10": {"fit": "H7"}, "5": {"note": "FOR M5 SCREW"}}, "shafts": {"20": {"fit": "h6"}},           by diameter in the model
  "cuts": [{"name": "A", "view": "front", "at": [0, 12, 0]}], "flat": "flat.step", "bends": "bend.json", "remarks": ["BREAK EDGES 0.3"], "loose": "why no size needs a tolerance"}

view = top, front, right, left, back, bottom. tol = 0.1 or [0.05, 0.02] for +0.05/-0.02. A cut goes through "at", parallel to its view, what lies nearer to the eye is taken away. First angle, as in Europe.
bends = the file of simulate_bending.py, its lines, angles, radii and order go onto the flat pattern.
It checks: every hole and every turned diameter has size and place, bend lines are on the flat pattern, each size ends on the part, sizes that matter carry a tolerance with a reason, material and tolerance standard are named. OK and OPEN lines, exit code 1
while something is open. Not covered: form and position tolerances (add them as a remark and tell the shop), weld symbols. **Draft until a person has read it.** Drawn with cad.eng_drawing of text-to-cad (MIT)."""
import argparse, collections, hashlib, json, math, pathlib, sys

GENERAL = {"mill": "ISO 2768-m", "turn": "ISO 2768-m", "sheet": "ISO 2768-m", "weld": "ISO 13920-B", "mould": "ISO 20457 TG6", "cast": "ISO 8062-3 DCTG 10", "print": "+/-0.3"}
AXIS = {"top": (0, 0, 1), "bottom": (0, 0, -1), "front": (0, -1, 0), "back": (0, 1, 0), "right": (1, 0, 0), "left": (-1, 0, 0)}
SCALES = (5, 2, 1, 1 / 2, 1 / 5, 1 / 10, 1 / 20, 1 / 50)
opened = 0


def say(good, text):
    global opened
    opened += not good
    print(("OK    " if good else "OPEN  ") + text)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def holes_of(solid):
    """Round holes with their axis, diameter and ends. Faces of one hole that the kernel split are joined, bores on one axis belong together."""
    from build123d import GeomType
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.TopAbs import TopAbs_REVERSED
    parts, radii, cones = collections.defaultdict(list), collections.Counter(), collections.defaultdict(list)
    for f in solid.faces():
        if f.geom_type not in (GeomType.CYLINDER, GeomType.CONE):
            continue
        s = BRepAdaptor_Surface(f.wrapped)
        round_ = f.geom_type == GeomType.CYLINDER
        c, turn = s.Cylinder() if round_ else s.Cone(), s.LastUParameter() - s.FirstUParameter()
        d, p, r = c.Axis().Direction(), c.Axis().Location(), c.Radius() if round_ else 0
        d = (d.X(), d.Y(), d.Z())
        if (big := max(d, key=abs)) < 0:
            d = tuple(-x for x in d)
        p = (p.X(), p.Y(), p.Z())
        foot = tuple(round(a - dot(p, d) * b, 2) + 0. for a, b in zip(p, d))
        ends = [dot((v.X, v.Y, v.Z), d) for v in f.vertices()] or [dot(tuple(q), d) for q in (f.bounding_box().min, f.bounding_box().max)]
        inside = f.wrapped.Orientation() == TopAbs_REVERSED
        if not round_:
            if inside:
                for v in f.vertices():
                    q = (v.X, v.Y, v.Z)
                    cones[(tuple(round(x, 3) + 0. for x in d), foot)].append((round(math.dist([a - dot(q, d) * b for a, b in zip(q, d)], foot), 3), dot(q, d), round(math.degrees(2 * abs(c.SemiAngle())), 1)))
            continue
        parts[(tuple(round(x, 3) + 0. for x in d), foot, round(r, 3), inside)].append((turn, min(ends), max(ends)))
    bores, shafts = collections.defaultdict(list), []
    for (d, foot, r, inside), pieces in parts.items():
        if inside and sum(t for t, *_ in pieces) > math.radians(300):
            bores[(d, foot)].append((r, min(a for _, a, _ in pieces), max(b for *_, b in pieces)))
        elif not inside and sum(t for t, *_ in pieces) > math.radians(300):
            shafts.append(dict(axis=d, foot=foot, r=r, lo=min(a for _, a, _ in pieces), hi=max(b for *_, b in pieces)))
        else:
            radii[r] += len(pieces)
    out = []
    for (d, foot), steps in bores.items():
        steps.sort()
        r, lo, hi = steps[0]
        far = max(hi, *(s[2] for s in steps)) if len(steps) > 1 else hi
        near = min(lo, *(s[1] for s in steps)) if len(steps) > 1 else lo
        at = lambda h, foot=foot, d=d: tuple(f + h * x for f, x in zip(foot, d))
        sunk = max(cones.get((d, foot), []), default=None)
        if sunk and sunk[0] > r:
            near, far = min(near, sunk[1]), max(far, sunk[1])
        else:
            sunk = None
        free = [not solid.is_inside(at(h)) for h in (near - .05, far + .05)]
        out.append(dict(axis=d, foot=foot, r=r, lo=lo, hi=hi, near=near, far=far, thru=all(free), open=free, steps=steps[1:], sunk=sunk, at=at))
    return out, shafts, radii


def hatch(faces, gap=3.0):
    """45 degree lines inside the cut faces, in sheet mm."""
    from shapely.affinity import rotate
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    lines = []
    for f in faces:
        poly = rotate(Polygon(f[0], f[1:]).buffer(0), -45, origin=(0, 0))
        x0, y0, x1, y1 = poly.bounds
        y = math.ceil(y0 / gap) * gap
        while y < y1:
            got = rotate(poly.intersection(LineString([(x0 - 1, y), (x1 + 1, y)])), 45, origin=(0, 0))
            lines += [list(g.coords) for g in getattr(got, "geoms", [got]) if g.geom_type == "LineString"]
            y += gap
    return lines


def cut_solid(solid, view, at):
    from build123d import Box, Plane, Pos, Vector
    n, box = AXIS[view], solid.bounding_box()
    big = 4 * box.diagonal
    c = [q if a == 0 else p for a, p, q in zip(n, at, box.center())]
    kept = solid - Pos(*[p + a * big / 2 for p, a in zip(c, n)]) * Box(big, big, big)
    faces = [f for f in kept.faces() if f.is_planar and abs(dot(tuple(f.normal_at()), n) - 1) < 1e-6 and abs(dot(tuple(f.center()), n) - dot(at, n)) < 1e-4]
    return kept, faces


def onto(view, scale):
    """model point -> place on the paper, the way the library puts the view there"""
    from cad.eng_drawing import _edges_bounds, _Projection
    p, s = _Projection(view.shape, view.name), view.scale or scale
    b = _edges_bounds(list(p.visible) + (list(p.hidden) if view.hidden else []))
    return lambda q: (view.at[0] + (p.point(q)[0] - (b[0] + b[1]) / 2) * s, view.at[1] + (p.point(q)[1] - (b[2] + b[3]) / 2) * s)


def write(doc, text, at, height=2.5, align="BOTTOM_LEFT"):
    from ezdxf.enums import TextEntityAlignment
    doc.modelspace().add_text(text, dxfattribs={"height": height, "layer": "NOTES"}).set_placement(at, align=getattr(TextEntityAlignment, align))


def notes(doc, lines, w):
    """Notes stand above the title block. Says so when a view or a size runs into them."""
    from ezdxf import bbox
    x, top = w - 188, 54 + 5 * len(lines)
    clash = [e for e in doc.modelspace() if e.dxf.layer not in ("SHEET", "TITLE") and (b := bbox.extents([e])).has_data and b.extmax.x > x and b.extmin.y < top and b.extmax.y > 52]
    for k, t in enumerate(lines):
        write(doc, ("NOTES:  " if k == 0 else "              ") + f"{k + 1}. {t}", (x, top - 5 * k - 4))
    say(not clash, "notes stand free" if not clash else "notes run into the drawing. Take a larger sheet or a smaller scale")


def cut_mark(doc, view, scale, c, lo, hi):
    """Chain line with arrows and letters in a view that sees the cut from its edge."""
    n = AXIS[c["view"]]
    i = max(range(3), key=lambda k: abs(n[k]))
    along = 0 if i in (1, 2) else 2
    p, q = [(a + b) / 2 for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)]
    p[i] = q[i] = c["at"][i]
    p[along], q[along] = lo[along], hi[along]
    f, space = onto(view, scale), doc.modelspace()
    a, b = f(p), f(q)
    eye = [x - 1 * y for x, y in zip(p, n)]
    look = [x - y for x, y in zip(f(eye), a)]
    look = [x / math.hypot(*look) for x in look]
    run = [(y - x) / math.dist(a, b) for x, y in zip(a, b)]
    a, b = [x - 3 * y for x, y in zip(a, run)], [x + 3 * y for x, y in zip(b, run)]
    space.add_line(a, b, dxfattribs={"layer": "CENTER"})
    for e in (a, b):
        tip = [x + 7 * y for x, y in zip(e, look)]
        space.add_line(e, tip, dxfattribs={"layer": "VISIBLE"})
        space.add_solid([tip, *[[t - 2.5 * l + s * .6 * u for t, l, u in zip(tip, look, run)] for s in (-1, 1)]], dxfattribs={"layer": "DIM"})
        write(doc, c["name"], [t + 3 * l for t, l in zip(tip, look)], 3.5, "MIDDLE_CENTER")


def template(process):
    return {"part": "part.step", "title": "PART", "number": "001", "material": "", "process": process, "finish": "", "revision": "A", "status": "DRAFT", "tolerance": GENERAL[process], "sheet": "A3",
            "sizes": [], "holes": {}, "cuts": [], "remarks": ["BREAK SHARP EDGES 0.2 TO 0.5"] if process in ("mill", "turn", "sheet") else []}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("job")
    a.add_argument("process", nargs="?", default="mill", choices=list(GENERAL))
    a.add_argument("--out", type=pathlib.Path)
    a = a.parse_args()
    if a.job == "new":
        if pathlib.Path("drawing.json").exists():
            sys.exit("drawing.json exists already")
        pathlib.Path("drawing.json").write_text(json.dumps(template(a.process), indent=1), "utf-8")
        return print("drawing.json written. Fill in material and the sizes that matter, then: drawing.py drawing.json")
    job = pathlib.Path(a.job)
    d, here = json.loads(job.read_text("utf-8")), job.resolve().parent
    out = a.out or job.with_suffix(".pdf")
    from build123d import Vector, Vertex, import_step
    import cad.eng_drawing as library
    from cad.eng_drawing import Sheet, _render_sheet, _write_pdf
    import ezdxf.addons.drawing.matplotlib as paint
    outline = paint.to_matplotlib_path                         # it guesses which loops of a letter are holes, and the diameter sign came out half black. Letters know it themselves
    paint.to_matplotlib_path = lambda paths, detect_holes=False: outline(paths, detect_holes=False)
    signs = library.hole_callout_text                          # the common fonts lack the signs for depth, counterbore and countersink
    if signs.__module__ == library.__name__:
        library.hole_callout_text = lambda *x, **k: signs(*x, **k).replace("\u2335", "CSK").replace("\u2334", "CBORE").replace("\u21a7", "DEPTH ").replace("%%c", "\u00d8")
    file = here / d["part"]
    solids = import_step(str(file)).solids()
    if len(solids) != 1:
        sys.exit(f"{file.name} holds {len(solids)} solids. One drawing shows one part")
    solid = solids[0]
    box = solid.bounding_box()
    lo, hi, size = tuple(box.min), tuple(box.max), tuple(box.size)
    process = d.get("process", "mill")
    say(bool(d.get("material")), f"material: {d.get('material') or 'missing. Grade with condition, such as EN AW-6082 T6'}")
    tolerance = d.get("tolerance") or GENERAL[process]
    print(f"INFO  general tolerance {tolerance}, agree it with the shop")
    holes, shafts, radii = holes_of(solid)
    remarks = [f"GENERAL TOLERANCE {tolerance}", *([f"FINISH: {d['finish'].upper()}"] if d.get("finish") else []), *d.get("remarks", [])]
    if radii:
        listed = ", ".join(f"R{r:g}" for r in sorted(radii))
        remarks.append("RADII NOT DIMENSIONED: " + (listed if len(radii) < 9 else "SEE 3D MODEL"))
    free = sum(f.area for f in solid.faces() if f.geom_type.name in ("BSPLINE", "BEZIER", "OFFSET", "EXTRUSION", "REVOLUTION", "OTHER")) / solid.area
    remarks.append(f"3D MODEL {file.name.upper()} ({hashlib.sha256(file.read_bytes()).hexdigest()[:8]})" + (" GOVERNS FREE-FORM FACES" if free > .02 else " GOVERNS SIZES NOT SHOWN"))

    remarks = [n.upper() if not n.startswith("GENERAL") else n for n in remarks]
    paper, wanted = d.get("sheet", "A3"), d.get("scale")
    common = dict(size=paper, part_number=str(d.get("number", "")), material=d.get("material") or "NOT SET", revision=d.get("revision", "A"), author=d.get("author", ""), projection="FIRST ANGLE")
    w, h = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}[paper]
    datum = d.get("datum") or lo

    rows, holes_due = collections.defaultdict(list), []                    # the views get their places when it is known how many rows of sizes they need
    kind = {"cut " + c["name"]: c["view"] for c in d.get("cuts", [])}
    shown = ["front", "top", "left", *kind]

    def paper_at(view, q):
        return {"front": (q[0], q[2]), "back": (-q[0], q[2]), "top": (q[0], q[1]), "bottom": (q[0], -q[1]), "left": (-q[1], q[2]), "right": (q[1], q[2])}[kind.get(view, view)]

    def reach(view, side, p, q):
        """from the points to the edge of the view, upwards for h, to the left for v"""
        corner_ = paper_at(view, (lo[0], hi[1], hi[2]))
        return corner_[1] - max(paper_at(view, p)[1], paper_at(view, q)[1]) if side == "h" else min(paper_at(view, p)[0], paper_at(view, q)[0]) - corner_[0]

    def size_in(view, p, q, **more):
        """Left to right on the paper, otherwise the library turns the arrows and the number round."""
        p, q = sorted((p, q), key=lambda x: paper_at(view, x))
        side = more.get("orientation") or ("h" if abs(paper_at(view, q)[0] - paper_at(view, p)[0]) > abs(paper_at(view, q)[1] - paper_at(view, p)[1]) else "v")
        more = {k: v for k, v in more.items() if v is not None}
        rows[(view, side)].append((abs(paper_at(view, q)[side == "v"] - paper_at(view, p)[side == "v"]), tuple(p), tuple(q), {**more, "orientation": side}))
    used, spans = set(), collections.defaultdict(set)
    side_of = lambda axis: next((n for n in ("top", "front", "left") if abs(abs(dot(axis, AXIS[n])) - 1) < 1e-3), None)
    groups = collections.defaultdict(list)
    for x in holes:
        x["view"] = side_of(x["axis"])
        groups[(x["view"], round(2 * x["r"], 2), x["thru"], round(x["hi"] - x["lo"], 2), tuple((round(2 * r, 2), round(b - a_, 2)) for r, a_, b in x["steps"]), x["sunk"] and (round(2 * x["sunk"][0], 2), x["sunk"][2]))].append(x)
    for (view, dia, thru, deep, steps, sunk), found in groups.items():
        look = next((v for k, v in d.get("holes", {}).items() if abs(float(k) - dia) < .06), {})
        used |= {k for k in d.get("holes", {}) if abs(float(k) - dia) < .06}
        if not view:
            say(False, f"{len(found)} hole(s) of {dia:g} mm run at a slant. Give them a cut and a size of their own")
            continue
        n = AXIS[view]
        first = max(found, key=lambda x: (x["foot"][2], x["foot"][0] + x["foot"][1]))
        top = first["at"](first["far"] if dot(first["axis"], n) > 0 else first["near"])
        big = steps[-1] if steps else None
        wide = first["sunk"][1] if sunk else (first["steps"][-1][1] + first["steps"][-1][2]) / 2 if big else None
        behind = wide is not None and (wide - (first["near"] + first["far"]) / 2) * dot(first["axis"], n) < 0
        words = " ".join(x for x in (look.get("note"), "FROM THE FAR SIDE" if behind else None) if x) or None
        holes_due.append((view, (top, dia), dict(thru=thru, depth=None if thru else deep, count=len(found) if len(found) > 1 else None, thread=look.get("thread"), fit=look.get("fit"),
                          tol=look.get("tol"), cbore=big, csk=sunk, label=words, angle=45)))
        for x in found:
            for i in range(3):
                if abs(n[i]) < .5:
                    spans[(view, i)].add((round(x["foot"][i], 2), tuple(x["at"](x["far"]))))
        print(f"INFO  {len(found)} x {dia:g} mm " + ("through" if thru else f"{deep:g} deep") + (f", thread {look['thread']}" if "thread" in look else "") + (f", countersunk {sunk[0]:g} x {sunk[1]:g} degrees" if sunk else "") + (f", counterbored {big[0]:g} x {big[1]:g}" if big else "") + f", in view {view}")
    for k in set(d.get("holes", {})) - used:
        say(False, f"holes: there is no hole of {k} mm in the model. There are: {sorted({round(2 * x['r'], 2) for x in holes})}")
    wanted_shafts, seen = dict(d.get("shafts", {})), set()
    for x in sorted(shafts, key=lambda x: x["r"]):
        i = next((k for k in range(3) if abs(x["axis"][k]) > .999), None)
        if i is None:
            say(False, f"round face of {2 * x['r']:g} mm runs at a slant. Give it a cut and a size of its own")
            continue
        view, across = ("left", 2) if i == 1 else ("front", 0 if i == 2 else 2)
        for v in (x["lo"], x["hi"]):
            q = [*x["foot"]]
            q[i], q[across] = v, q[across] + x["r"]
            spans[(view, i)].add((round(v, 2), tuple(q)))
        dia = round(2 * x["r"], 2)
        if (view, dia) in seen:
            continue
        seen.add((view, dia))
        key = next((k for k in wanted_shafts if abs(float(k) - dia) < .06), None)
        look = wanted_shafts.pop(key, {})
        p, q = [*x["foot"]], [*x["foot"]]
        p[i] = q[i] = (x["lo"] + x["hi"]) / 2
        p[across] -= x["r"]
        q[across] += x["r"]
        size_in(view, p, q, text="\u00d8<>", tol=look.get("tol"), fit=look.get("fit"))
        print(f"INFO  turned diameter {dia:g} mm, in view {view}")
    for k in wanted_shafts:
        say(False, f"shafts: there is no turned diameter of {k} mm in the model")
    own = d.get("sizes", [])
    for (view, i), places in sorted(spans.items()):
        level = {}
        for value, point in sorted(places):
            level.setdefault(value, point)
        given = sum(s["view"] == view and abs(s["to"][i] - s["from"][i]) > .01 for s in own)
        if len(level) > 5:
            say(given >= len(level) - 1, f"view {view}: {len(level)} different hole places in {'xyz'[i]}. Too many to place alone, put them into sizes ({given} given)")
            continue
        for value, point in level.items():
            if abs(value - datum[i]) < .01 or (abs(datum[i] - lo[i]) < .01 and abs(value - hi[i]) < .01):
                continue                                                                       # nothing to say, or the overall size says it
            start = [*point]
            start[i] = datum[i]
            if any(s["view"] == view and {round(s["from"][i], 1), round(s["to"][i], 1)} == {round(value, 1), round(datum[i], 1)} for s in own):
                continue
            size_in(view, start, point, orientation="v" if i == 2 or (view == "top" and i == 1) else "h")
    print(f"INFO  {len(holes)} hole(s) and {len(shafts)} turned face(s) found in the model")
    strict = 0
    for s in own:
        if s["view"] not in shown:
            say(False, f"size in view {s['view']}: this sheet shows {', '.join(shown)}")
            continue
        p, q = s["from"], s["to"]
        away = max(solid.distance_to(Vertex(*x)) for x in (p, q))
        axis = any(math.dist([u - dot(x, k["axis"]) * v for u, v in zip(x, k["axis"])], k["foot"]) < .02 for x in (p, q) for k in holes)
        name = s.get("why") or f"{p} to {q}"
        if away > .05 and not axis:
            say(False, f"size {name}: one end lies {away:.2f} mm beside the part")
        size_in(s["view"], p, q, tol=tuple(s["tol"]) if isinstance(s.get("tol"), list) else s.get("tol"), fit=s.get("fit"), orientation=s.get("orientation"), offset=s.get("offset"))
        if "tol" in s or "fit" in s:
            strict += 1
            say(bool(s.get("why")), f"size {name}: {math.dist(p, q):g} with {s.get('fit') or s.get('tol')}" + ("" if s.get("why") else ". Say why, every tight size costs money"))
    strict += sum("fit" in v or "tol" in v or "thread" in v for v in [*d.get("holes", {}).values(), *d.get("shafts", {}).values()])
    say(strict > 0 or bool(d.get("loose")), f"{strict} size(s) with their own tolerance" + ("" if strict else ": " + (d.get("loose") or "which ones matter for the function? If none, say why in loose")))
    round_ = {(next(k for k in range(3) if abs(x["axis"][k]) > .999), round(2 * x["r"], 2)) for x in shafts if max(map(abs, x["axis"])) > .999}
    said = lambda i: any(k != i and abs(dia - size[i]) < .01 for k, dia in round_)              # a turned diameter says this size already
    if not said(0):
        size_in("front", lo, (hi[0], lo[1], lo[2]), orientation="h")
    if not said(2):
        size_in("front", lo, (lo[0], lo[1], hi[2]), orientation="v")
    corners = [tuple(v) for v in (x.center() for x in solid.vertices())]
    ends = corners and [f(corners, key=lambda q: q[1]) for f in (min, max)]
    if not said(1):
        size_in("left", *(ends if ends and abs(ends[1][1] - ends[0][1] - size[1]) < .01 else (lo, (lo[0], hi[1], lo[2]))), orientation="h")
    known = [{round(lo[i], 1), round(hi[i], 1), round(datum[i], 1), *(round(x[k][i], 1) for x in own for k in ("from", "to"))} for i in range(3)]
    bare = [sorted({round(tuple(fc.center())[i], 1) for fc in solid.faces() if fc.is_planar and abs(abs(tuple(fc.normal_at())[i]) - 1) < 1e-4} - known[i]) for i in range(3)]
    if any(bare):
        print("INFO  flat faces without a size: " + ", ".join(f"{n} = {', '.join(f'{v:g}' for v in b)}" for n, b in zip("xyz", bare) if b) + ". Fine if the shop works from the 3D model, otherwise put them into sizes")

    row = lambda view, side: 12 * len(rows.get((view, side), []))
    left, over, middle = 22 + max(row("front", "v"), row("top", "v")), 22 + max(row("front", "h"), row("left", "h")), 24 + row("top", "h")
    gap = 26 + row("left", "v") + 45 * any(x[0] == "front" for x in holes_due)
    corner = (w - 195, 60 + 5 * len(remarks))        # what lies right of and below this corner belongs to the notes

    def places(s):
        """First angle: front top left, seen from above below it, seen from the left to the right of it."""
        W, D, H = (v * s for v in size)
        x0, y0 = 10 + left + W / 2, h - 10 - over - H / 2
        below, beside = y0 - H / 2 - middle - D / 2, x0 + W / 2 + gap + D / 2
        free = w - beside - D / 2 - 25
        ok = free > 55 and (beside + D / 2 + 5 < corner[0] or y0 - H / 2 - 12 > corner[1]) and below - D / 2 - 12 > (14 if x0 + W / 2 + 35 < corner[0] else corner[1])
        return ok, x0, y0, below, beside, free
    scale = wanted or next((s for s in SCALES if places(s)[0]), SCALES[-1])
    ok, x0, y0, below, beside, free = places(scale)
    say(ok, f"views fit on {paper} at scale {scale:g}")
    main_ = Sheet(scale=scale, title=d.get("title", "PART"), **common)
    views = {"front": main_.view(solid, "front", at=(x0, y0)), "top": main_.view(solid, "top", at=(x0, below)), "left": main_.view(solid, "left", at=(beside, y0))}
    pict = min(scale, .9 * max(free, 30) / ((size[0] + size[1]) * .707), .8 * (h - 20 - corner[1]) / ((size[0] + size[1]) * .408 + size[2] * .816))
    main_.view(solid, "iso", at=(w - 18 - max(free, 30) / 2, (h + corner[1]) / 2), hidden=False, centre_marks=False, scale=pict, label="NOT TO SCALE")
    sheets, extra = [main_], []

    for c in d.get("cuts", []):
        kept, faces = cut_solid(solid, c["view"], c["at"])
        say(bool(faces), f"cut {c['name']}-{c['name']} goes through the part")
        page = Sheet(scale=scale, title=f"{d.get('title', 'PART')}, SECTION {c['name']}-{c['name']}", **common)
        v = page.view(kept, c["view"], at=(w / 2, h / 2 + 25), label=f"{c['name']}-{c['name']}", hidden=False)
        views["cut " + c["name"]] = v
        sheets.append(page), extra.append((page, v, faces))
    bends, flat_page = [], None
    if process == "sheet":
        say(bool(d.get("flat")), "flat pattern" + ("" if d.get("flat") else " missing: the shop cuts from it, name it in flat"))
    if d.get("flat"):
        flat = import_step(str(here / d["flat"])).solids()[0]
        s = next((s for s in SCALES if flat.bounding_box().size.X * s < w - 130 and flat.bounding_box().size.Y * s < h - 130), SCALES[-1])
        page = Sheet(scale=s, title=f"{d.get('title', 'PART')}, FLAT PATTERN", **common)
        page.view(flat, "top", at=(w / 2, h / 2 + 25), label="FLAT PATTERN").overall()
        sheets.append(page)
        flat_page = page
        if d.get("bends"):
            bends = json.loads((here / d["bends"]).read_text("utf-8"))["bends"]
        say(bool(bends), f"{len(bends)} bend line(s) on the flat pattern" if bends else "bend lines missing on the flat pattern, name the file of simulate_bending.py in bends")

    for view, args, more in holes_due:
        views[view].hole(*args, **more)
    for (view, side), due in rows.items():
        for k, (_, p, q, more) in enumerate(sorted(due, key=lambda x: x[0]), 1):
            edge = 0 if view.startswith("cut") else reach(view, side, p, q) * scale
            views[view].dim(p, q, **{"offset": (1 if side == "h" else -1) * (edge + 12 * k), **more})

    warnings, docs = [], []
    for i, s in enumerate(sheets, 1):
        doc = _render_sheet(s, index=i, count=len(sheets), label=d.get("status", "DRAFT"), warnings=warnings)
        for page, v, faces in extra:
            if page is s:
                sheet_ = onto(v, s.scale)
                loops = [[[sheet_(tuple(e.position_at(t / 60))) for e in [w_] for t in range(61)] for w_ in (f.outer_wire(), *f.inner_wires())] for f in faces]
                for line in hatch(loops):
                    doc.modelspace().add_line(*line[:2], dxfattribs={"layer": "DIM"})
        if s is main_:
            for c in d.get("cuts", []):
                cut_mark(doc, views["top" if AXIS[c["view"]][1] else "front"], scale, c, lo, hi)
            notes(doc, remarks, w)
        if s is flat_page and bends:
            to = onto(s.views[0], s.scale)
            for k, b in enumerate(bends, 1):
                p, q = (to((*x, 0)) for x in b["line"])
                doc.modelspace().add_line(p, q, dxfattribs={"layer": "CENTER"})
                write(doc, str(k), (max(p, q)[0] + 2, max(p, q)[1]), 3.5, "MIDDLE_LEFT")
            notes(doc, ["CUT FROM " + str(d["flat"]).upper() + " OR ITS DXF, SCALE 1:1", *[f"BEND {k}: {b['angle']:g} DEGREES {b.get('side', 'up').upper()}, INSIDE RADIUS {b['radius']:g}" for k, b in enumerate(bends, 1)],
                        "BEND IN THIS ORDER. BENDING ALLOWANCE OF THE SHOP WINS"], w)
        docs.append(doc)
        doc.saveas(out.with_name(out.stem + (f"_{i}" if len(sheets) > 1 else "") + ".dxf"))
    _write_pdf(docs, sheets, out.resolve())
    for t in dict.fromkeys(warnings):
        say("overlaps" in t and "hidden" in t, "drawn: " + t)
    import pypdfium2
    pdf = pypdfium2.PdfDocument(str(out))
    for i in range(len(pdf)):
        pdf[i].render(scale=2).to_pil().save(out.with_name(f"{out.stem}_{i + 1}.png"))
    print(f"{out} written, {len(sheets)} page(s), {paper}, scale {scale:g}. Read every page: could a stranger make the part from it without asking?")
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
