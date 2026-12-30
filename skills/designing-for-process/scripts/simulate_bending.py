# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "shapely>=2.0", "ezdxf", "matplotlib"]
# ///
"""Folds a flat pattern on a press brake, bend by bend, and looks for collisions with punch, die, ram, bed and with itself.

  uv run simulate_bending.py bend.json [--find-order] [--picture bend.png]

bend.json: {"thickness": 2, "k": 0.42, "rm": 270, "flat": "flat.dxf",            or "outline": [[x, y], ...], "holes": [[[x, y], ...], ...]
            "bends": [{"name": "left", "line": [[0, 0], [0, 40]], "angle": 90, "radius": 2, "side": "up"}, ...]}        in the order of bending
Optional: "die_v" (opening, else 8 x thickness), "tools": {"name": {"right": [[across, up], ...], "left": [...]}} own punch profiles from the tip upwards,
"ram_half": 30, "die_half": 15, "die_height": 80, "bed_half": 45, "press_kn": 400, "press_length": 1250. Take them from the shop, the defaults are common sizes [P].
"flat" reads closed outlines from a DXF, all layers except those with "bend" in the name.

How: the pattern is cut along the bend lines into plates. In each step both sides swing up around the punch, as in air bending, with all earlier bends in place. Sheet points on both skins
are tested against the tool sections in seven positions. Tools are as long as the bend line, ram and bed run through. Tried: a straight punch, a gooseneck, and the gooseneck turned round.
Not covered: spring-back, marks, back gauge, how the hands hold the part, tolerances. The shop decides. OK, OPEN, INFO lines, exit code 1 while something is open."""
import argparse, itertools, json, math, pathlib, sys
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union

STRAIGHT = {"right": [[.6, 0], [10, 10], [10, 100]], "left": [[-.6, 0], [-10, 10], [-10, 100]]}
GOOSENECK = {"right": [[.6, 0], [8, 8], [8, 18], [-4, 42], [-4, 85], [10, 100]], "left": [[-.6, 0], [-10, 10], [-10, 32], [-24, 56], [-24, 85], [-10, 100]]}
TOLERANCE = .25
opened = 0


def say(good, text):
    global opened
    print(("OK    " if good else "OPEN  ") + text)
    opened += not good


def read_flat(path):
    import ezdxf
    from ezdxf import path as paths
    lines = []
    for e in ezdxf.readfile(path).modelspace():
        if "bend" in e.dxf.layer.lower():
            continue
        try:
            p = [(v.x, v.y) for v in paths.make_path(e).flattening(.05)]
        except TypeError:
            continue
        if len(p) > 1:
            lines.append(LineString(np.round(p, 3)))
    rings = sorted(polygonize(unary_union(lines)), key=lambda p: -Polygon(p.exterior).area)
    if not rings:
        sys.exit(f"No closed outline in {path}")
    outside = Polygon(rings[0].exterior)
    return Polygon(outside.exterior, [r.exterior.coords for r in rings[1:] if outside.contains(r.representative_point())])


class Bend:
    def __init__(self, d, t, k):
        self.name, self.angle, self.radius, self.side = d["name"], math.radians(d["angle"]), d["radius"], 1 if d.get("side", "up") == "up" else -1
        self.a, self.b = np.array(d["line"], float)
        self.length = float(np.linalg.norm(self.b - self.a))
        self.u = (self.b - self.a) / self.length
        self.v = np.array([-self.u[1], self.u[0]])
        self.t, self.k = t, k

    def shift(self, angle):
        """How much longer a sharp fold of the middle plane is than the real arc, per side."""
        return math.tan(angle / 2) * (self.radius + self.t / 2) - angle * (self.radius + self.k * self.t) / 2

    def fold(self, angle, towards):
        """4x4 that carries the plate on the side `towards` (+1: along v) when the other side stays."""
        u, v, w = np.append(self.u, 0), np.append(self.v * towards, 0), np.array([0, 0, 1.])
        f = np.eye(4)
        f[:3, 0], f[:3, 1], f[:3, 2], f[:3, 3] = u, v, w, np.append(self.a, 0)
        move, turn = np.eye(4), np.eye(4)
        move[1, 3] = self.shift(angle)
        c, s = math.cos(angle), math.sin(angle) * self.side
        turn[1:3, 1:3] = [[c, -s], [s, c]]
        return f @ move @ turn @ move @ np.linalg.inv(f)


class Job:
    def __init__(self, d, folder):
        self.d, self.t, self.k = d, d["thickness"], d.get("k", .42)
        self.flat = read_flat(folder / d["flat"]) if "flat" in d else Polygon(d["outline"], d.get("holes", []))
        self.bends = [Bend(b, self.t, self.k) for b in d["bends"]]
        self.v = d.get("die_v", 8 * self.t)
        cuts = [LineString([b.a - b.u * .3, b.b + b.u * .3]) for b in self.bends]
        self.plates = [p for p in polygonize(unary_union([self.flat.boundary, *cuts])) if p.area > 1 and self.flat.contains(p.representative_point())]
        self.links = []
        for b, c in zip(self.bends, cuts):
            sides = {1: [], -1: []}
            for i, p in enumerate(self.plates):
                if p.boundary.intersection(c.buffer(.02)).length > .4 * b.length:
                    r = np.array(p.intersection(c.buffer(3)).representative_point().coords[0])
                    sides[1 if (r - b.a) @ b.v > 0 else -1].append(i)
            if len(sides[1]) != 1 or len(sides[-1]) != 1:
                sys.exit(f"Bend {b.name}: the line has to run from edge to edge and separate exactly two plates. Found {len(sides[-1])} and {len(sides[1])}")
            self.links.append((sides[-1][0], sides[1][0]))
        if len(self.links) != len(self.plates) - 1:
            sys.exit(f"{len(self.plates)} plates and {len(self.links)} bends do not form one open chain. A closed ring cannot be bent from one piece")
        self.points = [self.sample(p) for p in self.plates]
        self.tools = {"straight punch": STRAIGHT, "gooseneck": GOOSENECK, "gooseneck turned round": self.turned(GOOSENECK)} if "tools" not in d else d["tools"]
        self.memory = {}

    turned = staticmethod(lambda t: {"right": [[-x, z] for x, z in t["left"]], "left": [[-x, z] for x, z in t["right"]]})

    def sample(self, p, step=1.5):
        x0, y0, x1, y1 = p.bounds
        g = np.array(list(itertools.product(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step))))
        g = g[shapely.contains_xy(p, g[:, 0], g[:, 1])]
        edge = np.array([p.exterior.interpolate(s).coords[0] for s in np.arange(0, p.exterior.length, step)])
        q = np.vstack([g, edge])
        return np.vstack([np.column_stack([q, np.full(len(q), z), np.ones(len(q))]) for z in (-self.t / 2, self.t / 2)])

    def poses(self, angles, root):
        """Pose of every plate, starting from the plate that stays."""
        pose, todo = {root: np.eye(4)}, [root]
        while todo:
            i = todo.pop()
            for b, a, (lo, hi) in zip(self.bends, angles, self.links):
                for here, there, towards in ((lo, hi, 1), (hi, lo, -1)):
                    if here == i and there not in pose:
                        pose[there] = pose[i] @ b.fold(a, towards)
                        todo.append(there)
        return pose

    def in_press(self, n, done, angle):
        """All plates in press coordinates: along the bend, across, up from the middle plane at the bend."""
        b = self.bends[n]
        angles = [angle if i == n else x.angle if i in done else 0 for i, x in enumerate(self.bends)]
        lo = self.links[n][0]
        f = np.eye(4)
        f[:3, 0], f[:3, 1], f[:3, 2], f[:3, 3] = np.append(b.u, 0), np.append(b.v, 0), [0, 0, 1], np.append(b.a, 0)
        back = np.eye(4)
        back[1, 3] = -b.shift(angle)                    # origin into the corner of the fold
        c, s = math.cos(-angle / 2), math.sin(-angle / 2) * b.side
        turn = np.eye(4)
        turn[1:3, 1:3] = [[c, -s], [s, c]]
        g = turn @ back @ np.linalg.inv(f)
        out = {}
        for i, m in self.poses(angles, lo).items():
            q = (self.points[i] @ (g @ m).T)[:, :3]
            q[:, 2] *= b.side
            out[i] = q
        return out

    def sections(self, n, angle, tool):
        b, half = self.bends[n], angle / 2
        r, t = b.radius, self.t
        tip = (r + t / 2) * (1 / math.cos(half) - 1) + t / 2
        top = self.v / 2 * math.tan(half) - t / 2 / math.cos(half)
        d, low = self.d, top - self.d.get("die_height", 80)
        w, ram = d.get("die_half", 15), max(z for _, z in tool["right"] + tool["left"])
        body = lambda pts, z: Polygon([(x, h + z) for x, h in pts])
        return {"punch": (body(tool["right"] + tool["left"][::-1], tip), True),
                "die": (Polygon([(-w, top), (-self.v / 2, top), (0, top - self.v / 2), (self.v / 2, top), (w, top), (w, low), (-w, low)]), True),
                "ram": (body([[-d.get("ram_half", 30), ram], [d.get("ram_half", 30), ram], [d.get("ram_half", 30), ram + 400], [-d.get("ram_half", 30), ram + 400]], tip), False),
                "bed": (Polygon([(-d.get("bed_half", 45), low), (d.get("bed_half", 45), low), (d.get("bed_half", 45), low - 700), (-d.get("bed_half", 45), low - 700)]), False)}

    def collide(self, n, done, tool):
        """First collision while bend n closes, or None."""
        b = self.bends[n]
        for part in np.linspace(0, 1, 7):
            a = b.angle * part
            plates = self.in_press(n, done, a)
            for what, (section, short) in self.sections(n, a, tool).items():
                small = section.buffer(-TOLERANCE)
                for i, q in plates.items():
                    hit = shapely.contains_xy(small, q[:, 1], q[:, 2])
                    if short:
                        hit &= (q[:, 0] > 0) & (q[:, 0] < b.length)
                    if hit.any():
                        deep = max(section.exterior.distance(Point(*p)) for p in q[hit][:: max(hit.sum() // 40, 1), 1:])
                        return f"{what}, {deep:.1f} mm deep at {math.degrees(a):.0f} degrees, plate {i + 1}, {q[hit, 0].min():.0f} to {q[hit, 0].max():.0f} mm along the bend"
        return self.itself(plates, n)

    def itself(self, plates, n):
        for i, j in itertools.combinations(plates, 2):
            if any({i, j} == set(l) for l in self.links):
                continue
            p, q = plates[i][::3], plates[j][::3]
            if (p.max(0) + self.t < q.min(0)).any() or (q.max(0) + self.t < p.min(0)).any():
                continue
            near = min(np.linalg.norm(q - x, axis=1).min() for x in p[::2])
            if near < .6 * self.t:
                return f"itself: plates {i + 1} and {j + 1} meet"
        return None

    def step(self, n, done):
        """(tool, None) for the first tool that fits, else (None, reasons)."""
        key = n, frozenset(done)
        if key not in self.memory:
            why = {}
            for name, tool in self.tools.items():
                why[name] = self.collide(n, done, tool)
                if why[name] is None:
                    self.memory[key] = name, None
                    break
            else:
                self.memory[key] = None, why
        return self.memory[key]

    def order(self, done=()):
        if len(done) == len(self.bends):
            return done
        dead = self.memory.setdefault("dead", set())
        if frozenset(done) in dead:
            return None
        for n in range(len(self.bends)):
            if n not in done and self.step(n, done)[0]:
                r = self.order((*done, n))
                if r:
                    return r
        dead.add(frozenset(done))
        return None

    def flange(self, n):
        """Shortest sheet beside the bend line, over the middle 90 % of its length, and the nearest hole."""
        b, short = self.bends[n], math.inf
        for s in np.linspace(.05, .95, 19) * b.length:
            p = b.a + b.u * s
            for way in (1, -1):
                ray = LineString([p + b.v * way * .05, p + b.v * way * 300]).intersection(self.flat)
                first = min(getattr(ray, "geoms", [ray]), key=lambda g: g.distance(Point(*p)))
                short = min(short, first.length + .05)
        holes = [LineString([b.a, b.b]).distance(Polygon(r)) for r in self.flat.interiors]
        return short, min(holes, default=math.inf)


def picture(job, order, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(order), figsize=(4 * len(order), 5), squeeze=False)
    for at, (n, ax) in enumerate(zip(order, axes[0])):
        tool, why = job.step(n, order[:at])
        name = tool or next(iter(job.tools))
        for what, (s, _) in job.sections(n, job.bends[n].angle, job.tools[name]).items():
            ax.fill(*s.exterior.xy, color={"punch": "#8a94a6", "die": "#8a94a6"}.get(what, "#c9ced8"), lw=0)
        for q in job.in_press(n, order[:at], job.bends[n].angle).values():
            ax.plot(q[:, 1], q[:, 2], ".", ms=1.5, color="#1f6feb" if tool else "#d1242f")
        size = max(np.abs(np.vstack(list(job.in_press(n, order[:at], job.bends[n].angle).values()))[:, 1:]).max() * 1.1, 60)
        ax.set(xlim=(-size, size), ylim=(-size, size), aspect="equal", title=f"{at + 1}. {job.bends[n].name}\n{tool or 'collision'}")
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=110)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("job", type=pathlib.Path)
    a.add_argument("--find-order", action="store_true")
    a.add_argument("--picture")
    a = a.parse_args()
    d = json.loads(a.job.read_text("utf-8"))
    job, t = Job(d, a.job.parent), d["thickness"]
    say(job.flat.is_valid, f"flat pattern {job.flat.area / 100:.1f} cm2, {job.flat.bounds[2] - job.flat.bounds[0]:.1f} x {job.flat.bounds[3] - job.flat.bounds[1]:.1f} mm, {len(job.plates)} plates, "
        + ("no overlap" if job.flat.is_valid else "outline crosses itself"))
    order = tuple(range(len(job.bends)))
    if a.find_order:
        found = job.order()
        say(bool(found), "order that works: " + ", ".join(job.bends[n].name for n in found) if found else "no order works with these tools")
        order = found or order
    for at, n in enumerate(order):
        b = job.bends[n]
        tool, why = job.step(n, order[:at])
        say(bool(tool), f"step {at + 1}, {b.name}, {math.degrees(b.angle):.0f} degrees {'up' if b.side > 0 else 'down'}: " + (f"free with the {tool}" if tool else "hits with every punch"))
        for name, text in (why or {}).items():
            print(f"             {name}: {text}")
        short, hole = job.flange(n)
        say(short >= .7 * job.v, f"        shortest sheet beside the line {short:.1f} mm, die opening {job.v:g} needs {.7 * job.v:.1f}")
        if hole < math.inf:
            say(hole >= 3 * t + b.radius, f"        nearest hole edge {hole:.1f} mm from the line, wanted {3 * t + b.radius:.1f}")
        kn = 1.42 * d.get("rm", 400) * t * t * b.length / job.v / 1000
        say(kn <= d.get("press_kn", 400) and b.length <= d.get("press_length", 1250), f"        force about {kn:.0f} kN over {b.length:.0f} mm")
    flips = sum(job.bends[p].side != job.bends[q].side for p, q in zip(order, order[1:]))
    print(f"INFO  {len(order)} bends, blank turned over {flips} times")
    if a.picture:
        picture(job, order, a.picture)
    print(f"{opened} open" if opened else "Nothing open. The shop still has to confirm tools and order.")
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
