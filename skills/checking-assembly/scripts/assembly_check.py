# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "manifold3d>=3.0", "cadquery-ocp-novtk>=7.8"]
# ///
"""Can this assembly really be put together? Checks a set of parts in their assembled position.

  uv run assembly_check.py base.step lid.step screw_1.step ... [--plan plan.json] [--json out.json]
  uv run assembly_check.py assembly.step              one STEP file with several solids: one part per solid

It reports, each line starting with OK, OPEN or INFO:
  overlap    two parts occupy the same space
  floating   a part touches nothing
  order      an order in which every part can be pushed in, along one straight line or in two (a nut: into the housing, then sideways
             into its slot), or the parts that are trapped
  tool       a driver cannot reach a screw at the moment the screw goes in
  retention  the directions in which a finished part can still leave. Each needs a reason: screw, snap, glue, gravity.
             A reason that names a part is measured: how far does the part travel until that one stops it?
  turning    a part beside a rotor is dragged along. What stops it, after which angle, and how deep is it engaged?

Method: a part that moves along d without end hits another part exactly if, on some line parallel to d, the other part ends
behind the start of the moving part. Two depth maps per direction answer this for the whole path at once, so thin walls are
never stepped over. Removing a part never blocks another one, so taking parts out greedily finds an order if one exists.

plan.json, every key is optional, part names are the file names without ending:
{
  "screws":     {"screw_1": {"axis": [0, 0, 1], "into": ["base"], "tool_d": 6, "tool_len": 80}},
  "slack":      {"lid": 0.7},                       sideways overlap a snap-fit or press fit may spring past, in mm
  "ignore":     ["cable"],                          soft parts only, left out of every check and named in the last line
  "groups":     {"motor_unit": ["motor", "pinion"]}, built first, then inserted as one unit
  "held_by":    {"lid": "gravity, 60 g",            why a part that can still leave stays in place, in words
                 "hopper": {"by": "crank", "max_lift": 0.5}},   or the part that stops it and the travel allowed in mm, else 1
  "rotors":     {"cone": {"axis": [0, 0, 1], "at": [0, 0, 0], "with": ["crank"]}},   turns in use, "with" turns along
  "directions": [[1, 0, 2]]                         extra insertion directions besides the 26 standard ones
}
axis points out of the screw head, towards the hand. Without tool_d the head width is used, tool_len defaults to 80 mm.
In held_by a part counts as named by its full name or its first word: "crank above it" means crank_1 too.

Two moves are tried only where no straight way is left, with the convex hull of the part. So a hollow part may be reported as trapped although it fits, never the other way round.
Not covered: turning while inserting and more than two moves (reported as trapped), play of parts without a held_by that names a part, whether the part
that stops a turning one is held itself, how strong glue, friction or a magnet is, parts fitted twice (over-constrained), space for the hand, strength."""
import argparse, itertools, json, pathlib, re, sys
import numpy as np, trimesh, manifold3d
from scipy import ndimage

DEPTH_TOL = .05       # mm along the path: flat faces that only touch do not block
OVERLAP_MM3 = .5      # smaller common volumes are faceting noise
FLOAT_GAP = 1.0       # mm
MAX_LIFT = 1.0        # mm a part may travel until the part that is said to hold it stops it. Starting value
ROTOR_GAP = 2.0       # mm, a part this close to a rotor is dragged along, by friction or by what lies in between
MAX_TURN = 10         # degrees within which something has to stop a dragged part
TWO_MOVES = 60.0      # mm, longest first move on the way out in two moves
MIN_GRIP = 5.0        # mm a stop against turning reaches along the axis. Starting value from one case: a hopper foot 3 mm deep looked and felt too little
GRAVITY = re.compile("gravity|weight|schwerkraft|gewicht", re.I)
FASTENED = re.compile("glue|bond|weld|solder|press|clamp|friction|screw|bolt|thread|magnet|tape|rivet|kleb|leim|klemm|reib|schraub|gewinde", re.I)
SNAP = re.compile("snap|schnapp|rast", re.I)      # a snap has a shape, so its play can be measured


def load_step(path, deflection=.05):
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    to_face = getattr(TopoDS, "Face_s", None) or TopoDS.Face                # name differs between OCP 7 and 8
    triangulation = getattr(BRep_Tool, "Triangulation_s", None) or BRep_Tool.Triangulation
    r = STEPControl_Reader()
    if int(r.ReadFile(str(path))) != 1:
        sys.exit(f"Cannot read {path}")
    r.TransferRoots()
    found, ex = [], TopExp_Explorer(r.OneShape(), TopAbs_SOLID)
    while ex.More():
        solid = ex.Current()
        BRepMesh_IncrementalMesh(solid, deflection, False, .2)
        pts, tris, fx = [], [], TopExp_Explorer(solid, TopAbs_FACE)
        while fx.More():
            face, loc = fx.Current(), TopLoc_Location()
            t = triangulation(to_face(face), loc)
            if t is not None:
                base, trsf = len(pts), loc.Transformation()
                for i in range(1, t.NbNodes() + 1):
                    p = t.Node(i).Transformed(trsf)
                    pts.append((p.X(), p.Y(), p.Z()))
                for i in range(1, t.NbTriangles() + 1):
                    a, b, c = t.Triangle(i).Get()
                    tris.append((a, c, b) if face.Orientation() == TopAbs_REVERSED else (a, b, c))
                    tris[-1] = tuple(v - 1 + base for v in tris[-1])
            fx.Next()
        m = trimesh.Trimesh(pts, tris, process=False)
        m.merge_vertices(digits_vertex=5)
        found.append(m)
        ex.Next()
    return found


def load(files):
    parts = {}
    for f in map(pathlib.Path, files):
        meshes = load_step(f) if f.suffix.lower() in (".step", ".stp") else [trimesh.load(f, force="mesh")]
        for i, m in enumerate(meshes, 1):
            name = f.stem if len(meshes) == 1 else f"{f.stem}#{i}"
            if name in parts:
                sys.exit(f"Two parts are called {name}. Rename one file.")
            parts[name] = m
    return parts


def solid(m):
    s = manifold3d.Manifold(manifold3d.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    return s if s.status() == manifold3d.Error.NoError and s.volume() > 0 else None


def spans(first, last, size):
    """All whole numbers first..last inside 0..size-1, with the index of the row they come from."""
    first, last = np.maximum(first, 0).astype(int), np.minimum(last, size - 1).astype(int)
    n = np.maximum(last - first + 1, 0)
    row = np.repeat(np.arange(len(n)), n)
    return row, first[row] + np.arange(len(row)) - np.repeat(np.cumsum(n) - n, n)


def crossings(m, frame, origin, shape, px):
    """Every place where a line along the third axis of the frame through a pixel centre meets the surface: pixel, height, triangle."""
    v = m.vertices @ frame.T
    t = v[m.faces]
    uv, w = (t[:, :, :2] - origin) / px - .5, t[:, :, 2]
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    keep = np.abs(det) > 1e-9                       # faces parallel to the path show up through their neighbours
    uv, w, d1, d2, det, face = uv[keep], w[keep], d1[keep], d2[keep], det[keep], np.flatnonzero(keep)
    if not len(uv):
        return (np.zeros(0, int),) * 2 + (np.zeros(0), np.zeros(0, int))
    # one row per triangle and pixel column, then one row per pixel between the lower and upper edge of that column
    k, i = spans(np.ceil(uv[:, :, 0].min(1) - 1e-6), np.floor(uv[:, :, 0].max(1) + 1e-6), shape[0])
    low, high = np.full(len(k), np.inf), np.full(len(k), -np.inf)
    for p, q in ((0, 1), (1, 2), (2, 0)):
        (x0, y0), (x1, y1) = uv[k, p].T, uv[k, q].T
        steep = np.abs(x1 - x0) < 1e-9
        at = np.clip((i - x0) / np.where(steep, 1, x1 - x0), 0, 1)
        hit = (i >= np.minimum(x0, x1) - 1e-6) & (i <= np.maximum(x0, x1) + 1e-6)
        ya, yb = np.where(steep, y0, y0 + at * (y1 - y0)), np.where(steep, y1, y0 + at * (y1 - y0))
        low = np.where(hit, np.minimum(low, np.minimum(ya, yb)), low)
        high = np.where(hit, np.maximum(high, np.maximum(ya, yb)), high)
    ok = high >= low
    k, i, low, high = k[ok], i[ok], low[ok], high[ok]
    row, j = spans(np.ceil(low - 1e-6), np.floor(high + 1e-6), shape[1])
    k, i = k[row], i[row]
    q0, q1 = i - uv[k, 0, 0], j - uv[k, 0, 1]
    z = w[k, 0] + (q0 * d2[k, 1] - q1 * d2[k, 0]) / det[k] * (w[k, 1] - w[k, 0]) + (d1[k, 0] * q1 - d1[k, 1] * q0) / det[k] * (w[k, 2] - w[k, 0])
    return i, j, z, face[k]


def depth_maps(m, frame, origin, shape, px):
    """Per pixel the first entry and the last exit of the part along the third axis of the frame."""
    near, far = np.full(shape, np.inf), np.full(shape, -np.inf)
    i, j, z, _ = crossings(m, frame, origin, shape, px)
    np.minimum.at(near, (i, j), z)
    np.maximum.at(far, (i, j), z)
    return near, far


def width(mask, px):
    """Width in mm of the widest place in the blocked area."""
    if not mask.any():
        return 0.
    rows, cols = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    mask = mask[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    return (2 * ndimage.distance_transform_edt(np.pad(mask, 1)).max() - 1) * px


def frame_of(d):
    d = np.asarray(d, float) / np.linalg.norm(d)
    u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    return np.array([u, np.cross(d, u), d])


def label(d):
    d = np.asarray(d, float) / np.abs(d).max()
    return "".join(f"{'+' if v > 0 else '-'}{'' if abs(v) == 1 else f'{abs(v):.1f}'}{a}" for v, a in zip(d, "XYZ") if abs(v) > 1e-9)


def common(a, b):
    return (a ^ b).volume() if a is not None and b is not None else 0.


def grip(c, axis):
    """Length along the axis of the longest piece of a common volume."""
    turn = np.hstack([frame_of(axis), np.zeros((3, 1))])
    return max((b[5] - b[2] for b in (p.transform(turn).bounding_box() for p in c.decompose())), default=0.)


class Assembly:
    def __init__(self, parts, plan, px=None):
        self.parts = {n: m for n, m in parts.items() if n not in plan.get("ignore", [])}
        self.names, self.plan = list(self.parts), plan
        self.solids = {n: solid(m) for n, m in self.parts.items()}
        self.screws, self.groups, self.rotors, self.surfaces = plan.get("screws", {}), plan.get("groups", {}), plan.get("rotors", {}), {}
        named = {*self.screws, *plan.get("slack", {}), *plan.get("ignore", []), *plan.get("held_by", {}), *itertools.chain(*self.groups.values()), *self.rotors,
                 *itertools.chain(*(s.get("into", []) for s in self.screws.values())), *itertools.chain(*(r.get("with", []) for r in self.rotors.values()))} - set(self.groups)
        named |= {w["by"] for n, w in plan.get("held_by", {}).items() if isinstance(w, dict) and not self._named(w["by"], self.groups.get(n, [n]))}
        if unknown := named - set(parts):
            sys.exit(f"plan names unknown parts: {', '.join(sorted(unknown))}. Known: {', '.join(parts)}")
        b = np.array([m.bounds for m in self.parts.values()])
        self.size = float((b[:, 1].max(0) - b[:, 0].min(0)).max())
        self.px = px or float(np.clip(self.size / 400, .1, .5))
        self.dirs = [np.array(d, float) for d in sorted(itertools.product((-1, 0, 1), repeat=3), key=lambda d: (np.abs(d).sum(), [-abs(v) for v in d[::-1]], -np.array(d) @ [1, 2, 4])) if any(d)]
        self.dirs += [np.array(d, float) for d in plan.get("directions", [])]
        for s in self.screws.values():
            axis = np.asarray(s["axis"], float)
            if not any(np.allclose(np.cross(d, axis), 0) and d @ axis > 0 for d in self.dirs):
                self.dirs.append(axis)
        self.block, done = [], {}
        for d in self.dirs:                             # one pair of depth maps serves a direction and its opposite
            back = next((e for e in done if np.allclose(-np.array(e), d)), None)
            maps = {n: (-far, -near) for n, (near, far) in done.pop(back).items()} if back else self._maps(d)
            if not back:
                done[tuple(d)] = maps
            self.block.append(self._blocked_by(d, maps))
        self.tool = {s: self._tool_hits(s) for s in self.screws}

    def _grid(self, d):
        f = frame_of(d)
        c = np.vstack([m.vertices @ f.T for m in self.parts.values()])[:, :2]
        origin = c.min(0) - self.px
        return f, origin, tuple(np.ceil((c.max(0) - origin) / self.px).astype(int) + 1)

    def _maps(self, d):
        return {n: depth_maps(m, *self._grid(d), self.px) for n, m in self.parts.items()}

    def _blocked_by(self, d, maps):
        slack = self.plan.get("slack", {})
        out, window = {n: set() for n in self.names}, {}
        for n in self.names:                            # the part of the picture each part covers, so far-apart parts cost nothing
            seen = np.isfinite(maps[n][0])
            rows, cols = np.flatnonzero(seen.any(1)), np.flatnonzero(seen.any(0))
            window[n] = (rows[0], rows[-1] + 1, cols[0], cols[-1] + 1) if len(rows) else (0, 0, 0, 0)
        for a, b in itertools.permutations(self.names, 2):
            if b in self.screws.get(a, {}).get("into", []):       # the thread lets the screw out along its axis
                continue
            if a in self.screws.get(b, {}).get("into", []):       # and holds the part until the screw is out
                out[a].add(b)
                continue
            limit = max(slack.get(a, 0), slack.get(b, 0), .15)
            wa, wb = window[a], window[b]
            cut = slice(max(wa[0], wb[0]), min(wa[1], wb[1])), slice(max(wa[2], wb[2]), min(wa[3], wb[3]))
            if cut[0].start >= cut[0].stop or cut[1].start >= cut[1].stop:
                continue
            if width(maps[b][1][cut] > maps[a][0][cut] + DEPTH_TOL, self.px) > limit:
                out[a].add(b)
        return out

    def _tool_hits(self, s):
        p, m = self.screws[s], self.parts[s]
        f = frame_of(p["axis"])
        v = m.vertices @ f.T
        mid, top = (v[:, :2].max(0) + v[:, :2].min(0)) / 2, v[:, 2].max()
        d, h = p.get("tool_d", float(np.ptp(v[:, 0]))), p.get("tool_len", 80)
        c = manifold3d.Manifold.cylinder(h, d / 2, d / 2, 48).translate([*mid, top + .05])
        c = c.transform(np.hstack([f.T, np.zeros((3, 1))]))
        return {n for n in self.names if n != s and common(c, self.solids[n]) > OVERLAP_MM3}

    def travel(self, unit, others, axis, sign=1):
        """How far the unit moves along the axis (or against it) until it meets one of the others: mm and name, inf if nothing is in the way.
        Depth maps are not enough here: a snap lip lies above the same pixel as the floor of its pocket. So every surface counts, front against back."""
        if tuple(axis) not in self.surfaces:
            grid, found = self._grid(axis), {}
            for n, m in self.parts.items():
                i, j, z, face = crossings(m, *grid, self.px)
                look = m.face_normals[face] @ grid[0][2]
                found[n] = i * grid[2][1] + j, z, np.where(np.abs(look) > .02, np.sign(look), 0)      # walls along the path stop nothing
            self.surfaces[tuple(axis)] = found
        found, best = self.surfaces[tuple(axis)], (np.inf, None)
        pick = lambda n, side: (found[n][0][k := found[n][2] == side * sign], found[n][1][k] * sign)
        for a, b in itertools.product(unit, sorted(others)):
            (p, z), (q, w) = pick(a, 1), pick(b, -1)
            if not len(p) or not len(q):
                continue
            low = min(z.min(), w.min())
            line = 2 * (max(z.max(), w.max()) - low) + 10                      # pixel and height in one sortable number
            order = np.argsort(key := q * line + w - low)
            at = np.searchsorted(key[order], p * line + z - low - 2 * DEPTH_TOL)
            ok = at < len(q)
            ok[ok] = q[order][at[ok]] == p[ok]
            if ok.any() and (gap := max(float((w[order][at[ok]] - z[ok]).min()), 0.)) < best[0]:
                best = gap, b
        return best

    def _named(self, text, unit):
        """Parts a text speaks of, by full name or first word."""
        said = lambda w: len(w) > 2 and re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text, re.I)
        known = {**{n: [n] for n in self.names}, **self.groups}
        return sorted({p for n, ps in known.items() if not set(ps) & set(unit) and (n == text or said(n) or said(re.split("[_#-]", n)[0])) for p in ps})

    def claim(self, unit, why, ways):
        """What a held_by is worth: the objection, or nothing, and remarks."""
        text, limit = (why["by"], why.get("max_lift", MAX_LIFT)) if isinstance(why, dict) else (why, MAX_LIFT)
        named, rest = self._named(text, unit), set(self.names) - set(unit)
        loose, sides = bool(GRAVITY.search(text)), [(tuple(a), s) for s in (1, -1) for a in np.eye(3)[::-1]]
        side = lambda a, s: label(np.array(a) * s)
        any_way = {k: self.travel(unit, rest, *k)[0] for k in sides}
        free = [k for k in sides if any_way[k] == np.inf]
        notes = [f"{n} is itself held only by gravity" for n in named if GRAVITY.search(str(self.plan["held_by"].get(n, "")))]
        if loose and free:
            notes.append(self._seat(unit, rest, *free[0]))
        if not named:
            return "", notes
        stop = {k: self.travel(unit, named, *k) for k in sides}
        late = [k for k in sides if limit < stop[k][0] < np.inf and stop[k][0] <= any_way[k]
                and not (loose and stop[k[0], -k[1]][0] < np.inf)]              # play between two walls of its seat is no question of gravity
        touches = any(t <= limit for t, _ in stop.values())
        fixed = FASTENED.search(text)
        if late and not (touches and fixed):                                    # what is glued on does not move, whatever gap there is beside it
            return ", ".join(f"{stop[k][1]} stops it only after {stop[k][0]:.1f} mm ({side(*k)})" for k in late), notes
        if (ways and not touches or free and not loose) and not fixed and not SNAP.search(text):
            return f"{', '.join(named)} does not stop it along {side(*free[0]) if free else label(ways[0])}. What does: glue, screw, press fit, snap, magnet, gravity?", notes
        return "", notes

    def _seat(self, unit, rest, axis, sign):
        """How deep a loose part sits: the length along its way out that still blocks it sideways."""
        depth, open_to = [], []
        for a, s in itertools.product([a for a in np.eye(3) if tuple(a) != axis], (1, -1)):
            t, n = self.travel(unit, rest, tuple(a), s)
            if n is None:
                open_to.append(label(a * s))
            elif self.solids[n] is not None:                                    # 1 mm past the contact, as in turn
                depth += [max(grip(self.solids[p].translate(list(a * s * (t + 1))) ^ self.solids[n], axis) for p in unit if self.solids[p] is not None)]
        way = label(np.array(axis) * sign)
        return f"its seat is {min(depth):.1f} mm deep on the way out {way}" + (f", open towards {', '.join(open_to)}" if open_to else "") if depth else f"no seat, only its weight, way out {way}"

    def turn(self, unit, rest, axis, at, way):
        """Turns the unit until something stops it: degrees, mm on the arc, name of the stop, engagement along the axis in mm. None if nothing does."""
        axis, at = np.asarray(axis, float) / np.linalg.norm(axis), np.asarray(at, float)
        off = lambda p: float(np.linalg.norm(np.cross(np.asarray(p) - at, axis), axis=-1).max())
        turned = lambda p, deg: self.solids[p].transform(trimesh.transformations.rotation_matrix(np.radians(deg * way), axis, at)[:3])
        pairs = {(p, n): common(self.solids[p], self.solids[n]) for p in unit for n in rest if self.solids[p] is not None and self.solids[n] is not None}
        step = min(.5, np.degrees(.5 / max(off(self.parts[p].vertices) for p in unit)))              # half a mm at the rim, so no thin wall is stepped over
        for deg in np.arange(step, MAX_TURN + step, step):
            for (p, n), before in pairs.items():
                hit = turned(p, deg) ^ self.solids[n]
                if hit.volume() > before + OVERLAP_MM3:
                    box = max(hit.decompose(), key=lambda c: c.volume()).bounding_box()
                    r = off([(box[i] + box[i + 3]) / 2 for i in range(3)])
                    more = deg + np.degrees(1 / max(r, 1))                       # 1 mm further on the contact shows its full length
                    deep, by = max((grip(turned(q, more) ^ self.solids[m], axis), m) for q, m in pairs)
                    return deg, np.radians(deg) * r, by, deep
        return None

    def dragged(self, units):
        """Every part close to a rotor, turned both ways: (ok, text). The biggest part that stands still is the base."""
        many = lambda names: set(itertools.chain(*(self.groups.get(n, [n]) for n in names))) & set(self.names)
        moving = {r: many([r, *p.get("with", [])]) for r, p in self.rotors.items()}
        turning = set().union(*moving.values())
        still = {n: u for n, u in units.items() if not set(u) & turning} | {p: [p] for u in units.values() if set(u) & turning for p in u if p not in turning}
        base = max(still, key=lambda n: sum(self.parts[p].bounding_box.volume for p in still[n]), default=None)
        for r, p in self.rotors.items():
            for n, u in still.items():
                near = any(self.solids[a].min_gap(self.solids[b], ROTOR_GAP) < ROTOR_GAP for a in u for b in moving[r] if self.solids[a] is not None and self.solids[b] is not None)
                if n == base or n in self.screws or not near:
                    continue
                rest = set(self.names) - set(u)
                ways = [self.turn(u, rest - turning, p["axis"], p.get("at", [0, 0, 0]), w) for w in (1, -1)]
                why = self.plan.get("held_by", {}).get(n, "")
                if None in ways:
                    if isinstance(why, str) and FASTENED.search(why):
                        yield True, f"{n} beside {r}: no shape stops it, held by {why}"
                    else:
                        yield False, f"{n} beside {r}: nothing stops it within {MAX_TURN} degrees {'either way' if ways == [None, None] else 'one way'}. If it may turn along, list it under with"
                    continue
                deg, arc, by, deep = min(ways, key=lambda w: w[3])
                lift = max(self.travel(u, rest, tuple(p["axis"]), s)[0] for s in (1, -1))
                ok = deep >= MIN_GRIP or lift <= MAX_LIFT                       # held along the axis as well, a short stop cannot slip out
                yield ok, (f"{n} beside {r}: {by} stops it after {deg:.1f} degrees ({arc:.1f} mm), engaged {deep:.1f} mm along the axis"
                           + ("" if ok else f", less than {MIN_GRIP:.0f}, and it " + ("comes off freely" if lift == np.inf else f"can slip {lift:.1f} mm that way")))

    def exits(self, unit, rest):
        """Directions in which the unit leaves the other parts without touching them."""
        good = []
        for d, b in zip(self.dirs, self.block):
            if len(unit) == 1 and unit[0] in self.screws:
                axis = np.asarray(self.screws[unit[0]]["axis"], float)
                if not np.allclose(np.cross(d, axis), 0) or d @ axis < 0 or self.tool[unit[0]] & rest:
                    continue
            if not any(b[p] & rest for p in unit):
                good.append(d)
        return good

    def two_moves(self, unit, rest):
        """The way out in two straight moves: (direction, mm, direction), None if there is none. What the hull of the part sweeps over has to be free."""
        others = [self.solids[n] for n in rest if self.solids[n] is not None]
        if not others or any(self.solids[p] is None for p in unit):
            return None
        hulls = [self.solids[p].hull() for p in unit]
        boxes = [np.array(o.bounding_box()) for o in others]

        def free(start, way):
            for h in hulls:
                swept = manifold3d.Manifold.batch_hull([h.translate(list(start)), h.translate(list(start + way))])
                b = np.array(swept.bounding_box())
                if any((b[:3] < o[3:]).all() and (o[:3] < b[3:]).all() and common(swept, s) > OVERLAP_MM3 for s, o in zip(others, boxes)):
                    return False
            return True
        ways = [d / np.linalg.norm(d) for d in self.dirs]
        flats = {}
        for p in unit:                                  # a slot runs along the flats of the part in it, whatever its angle
            for n, a in zip(np.round(self.parts[p].face_normals, 3), self.parts[p].area_faces):
                flats[tuple(n)] = flats.get(tuple(n), 0) + a
        flats = [np.array(n) for n in sorted(flats, key=flats.get)[-10:]]
        ways += [s * c / np.linalg.norm(c) for a, b in itertools.combinations(flats, 2) if np.linalg.norm(c := np.cross(a, b)) > .1 for s in (1, -1)]
        for axis in [*np.eye(3), *(s["axis"] for s in self.screws.values())]:      # and any way round its screw in steps
            u, v, _ = frame_of(axis)
            ways += [np.cos(a) * u + np.sin(a) * v for a in np.radians(np.arange(0, 360, 15))]
        ways = [d for i, d in enumerate(ways) if not any(np.allclose(d, e, atol=.01) for e in ways[:i])]
        none, far = np.zeros(3), 2 * self.size
        for first in ways:
            if not free(none, first):
                continue
            low, high = 1., TWO_MOVES
            if free(none, first * high):
                low = high
            while high - low > .5:
                mid = (low + high) / 2
                low, high = (mid, high) if free(none, first * mid) else (low, mid)
            for t in np.unique(np.round(np.linspace(1, low, min(12, int(low) + 1)), 1)):
                for then in self.dirs:
                    then = then / np.linalg.norm(then)
                    if abs(then @ first) < .99 and free(first * t, then * 5) and free(first * t, then * far):
                        return first, float(t), then
        return None

    def order(self, units):
        """Takes units out one by one. Where nothing moves, it names one cause, lifts that part out anyway and goes on, so one fault is
        reported once and hides no other. Returns the build order as (name, ways out) and the faults. A way out in two moves is a tuple."""
        left, out, faults = dict(units), [], []
        size = lambda n: sum(self.parts[p].bounding_box.volume for p in left[n])
        base = max(left, key=size)
        while left:
            rest = {n: set(itertools.chain(*left.values())) - set(u) for n, u in left.items()}
            free = [(n, e) for n, u in left.items() if (e := self.exits(u, rest[n]))]
            if free:                                    # screws first, then small parts, the biggest part stays as the base
                n, e = min(free, key=lambda x: (x[0] == base, left[x[0]][0] not in self.screws, size(x[0])))
            elif found := next(((n, w) for n in sorted(left, key=size) if n != base and left[n][0] not in self.screws and (w := self.two_moves(left[n], rest[n]))), None):
                n, e = found
            else:
                e = []
                no_tool = [n for n, u in left.items() if u[0] in self.screws and self.tool[u[0]] & rest[n]]
                if no_tool:
                    n = no_tool[0]
                    faults.append(("tool", f"the driver for {n} hits {', '.join(sorted(self.tool[n] & rest[n]))}"))
                else:
                    tries = {n: min((set().union(*(b[q] for q in u)) & rest[n] for b in self.block), key=len) for n, u in left.items()}
                    n = min(tries, key=lambda n: (len(tries[n]), size(n)))
                    faults.append(("order", f"{n} is trapped, no straight way out. At least {', '.join(sorted(tries[n]))} is in the way"))
            out.append((n, e))
            del left[n]
        return out[::-1], faults

    def run(self):
        lines, opened = [], []

        def say(ok, kind, text):
            lines.append(f"{'OK   ' if ok else 'OPEN '} {kind:9} {text}")
            if not ok:
                opened.append(f"{kind}: {text}")
        bad = [n for n, s in self.solids.items() if s is None]
        say(not bad, "mesh", "all parts are closed solids" if not bad else f"not closed, overlap and tool results are missing for: {', '.join(bad)}")
        hits = []
        for a, b in itertools.combinations(self.names, 2):
            if b in self.screws.get(a, {}).get("into", []) or a in self.screws.get(b, {}).get("into", []):
                continue
            v = common(self.solids[a], self.solids[b])
            if v > OVERLAP_MM3:
                box = (self.solids[a] ^ self.solids[b]).bounding_box()
                limit = max(self.plan.get("slack", {}).get(n, 0) for n in (a, b))
                if limit and min(box[i + 3] - box[i] for i in range(3)) <= limit:
                    lines.append(f"INFO  overlap   {a} and {b} share {v:.1f} mm3, planned as snap or press fit")
                    continue
                hits.append(f"{a} and {b} share {v:.1f} mm3 at " + ", ".join(f"{x} {box[i]:.1f}..{box[i + 3]:.1f}" for i, x in enumerate("xyz")))
        say(not hits, "overlap", "no two parts share space" if not hits else "; ".join(hits))
        lonely = [a for a in self.names if len(self.names) > 1 and self.solids[a] is not None and not any(
            self.solids[b] is not None and self.solids[a].min_gap(self.solids[b], FLOAT_GAP) < FLOAT_GAP for b in self.names if b != a)]
        say(not lonely, "floating", "every part touches another one" if not lonely else f"nothing within {FLOAT_GAP} mm of: {', '.join(lonely)}")

        groups = self.groups
        inside = set(itertools.chain(*groups.values()))
        units = {**{n: [n] for n in self.names if n not in inside}, **{g: list(p) for g, p in groups.items()}}
        steps, two = {}, set()
        for title, u in [(f"group {g}", {p: [p] for p in m}) for g, m in groups.items()] + [("assembly", units)]:
            seq, faults = self.order(u)
            steps[title] = [n for n, _ in seq]
            for kind, text in faults:
                say(False, kind, text)
            bent = [n for n, e in seq if isinstance(e, tuple)]
            say(not faults, "order", f"{title}: " + (("every part goes in along a straight line" + (f", in two moves: {', '.join(bent)}" if bent else "")) if not faults else "possible only after the points above are solved"))
            for i, (n, e) in enumerate(seq, 1):
                lines.append(f"             {i}. {n}" + (", base" if i == 1 else f", push along {label(-e[2])}, then {e[1]:.1f} mm along {label(-e[0])}" if isinstance(e, tuple) else f", push along {label(-e[0])}" if e else ", NOT POSSIBLE"))
            two.update(bent)
        base = (steps["assembly"] or [None])[0]
        for n, u in units.items():
            if n == base or n in self.screws:
                continue
            e = self.exits(u, set(self.names) - set(u))
            if not e and n in two and (w := self.two_moves(u, set(self.names) - set(u))):
                e = [w[0]]                              # the way it came in is still open
            why = self.plan.get("held_by", {}).get(n)
            if why:
                objection, notes = self.claim(u, why, e)
                if objection:
                    say(False, "retention", f"{n}: {objection}")
                elif e:
                    lines.append(f"INFO  retention {n} can leave along {', '.join(label(d) for d in e[:3])}, held by {why['by'] if isinstance(why, dict) else why}")
                lines += [f"INFO  retention {n}: {t}" for t in notes]
            elif e:
                say(False, "retention", f"{n} can leave along {', '.join(label(d) for d in e[:4])}{' ...' if len(e) > 4 else ''}. What holds it?")
        for ok, text in self.dragged(units):
            if ok:
                lines.append(f"INFO  turning   {text}")
            else:
                say(False, "turning", text)
        lines.append(f"INFO  resolution {self.px:.2f} mm, {len(self.dirs)} directions, {len(self.names)} parts")
        return lines, opened, steps


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    p.add_argument("--plan", type=pathlib.Path)
    p.add_argument("--json", type=pathlib.Path)
    p.add_argument("--px", type=float, help="resolution in mm, default size / 400 between 0.1 and 0.5")
    a = p.parse_args()
    parts = load(a.files)
    if len(parts) < 2:
        sys.exit("An assembly needs at least two parts.")
    plan = json.loads(a.plan.read_text("utf-8")) if a.plan else {}
    lines, opened, steps = Assembly(parts, plan, a.px).run()
    print("\n".join(lines))
    left_out = [n for n in parts if n in plan.get("ignore", [])]
    print((f"NOT CHECKED, tell the person: {', '.join(left_out)}. " if left_out else "") + (f"{len(opened)} open. Change the design or give the reason in the plan." if opened else
          "Nothing open. Still check by hand: parts fitted twice, space for the hand, parts that can go in the wrong way round."))
    if a.json:
        a.json.write_text(json.dumps({"open": opened, "steps": steps}, indent=2), "utf-8")
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
