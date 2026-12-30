# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx"]
# ///
"""All measurable checks of one part in one call, before anyone sees it.

uv run accept.py part.stl part.step --radii 8,4,2.4,0.9 [--stand X,Y,Z | no]
The STL is in print orientation. --stand turns it (degrees) into the position in which it stands later, no = hangs or is built in.
OK / OPEN are results, REASON lines need a reason in the edge plan, INFO is information. Exit code 1 while something is open.
Does not replace looking at close-ups."""
import math, os, pathlib, re, subprocess, sys, tempfile
import numpy as np, trimesh
from scipy.spatial import ConvexHull

HERE = pathlib.Path(__file__).resolve().parent


def option(a, name):
    if name not in a:
        return None
    i = a.index(name)
    value = a[i + 1]
    del a[i:i + 2]
    return value


def start(script, *args):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    return subprocess.Popen(["uv", "run", str(HERE / script), *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=env)


def tipping(m):
    """Smallest tipping angle in degrees over all edges of the footprint, and its direction."""
    foot = m.vertices[m.vertices[:, 2] < m.bounds[0][2] + .05][:, :2]
    p, s = foot[ConvexHull(foot).vertices], m.center_mass
    h, best = s[2] - m.bounds[0][2], (90, "")
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        n = np.array([b[1] - a[1], a[0] - b[0]])
        if (length := np.linalg.norm(n)) < 1e-6:
            continue
        n /= length
        w = math.degrees(math.atan2(float(n @ (a - s[:2])), h))
        best = min(best, (w, ("+X" if n[0] > 0 else "-X") if abs(n[0]) > abs(n[1]) else ("+Y" if n[1] > 0 else "-Y")))
    return best


def main():
    a = sys.argv[1:]
    radii, stand = option(a, "--radii"), option(a, "--stand")
    if len(a) != 2 or not radii:
        sys.exit(__doc__)
    stl, step = a
    picture = pathlib.Path(tempfile.mkdtemp()) / "edges.png"
    edges, net = start("check_edges.py", step, picture, "--radii", radii), start("check_mesh.py", stl)
    opened = 0

    def line(good, text):
        nonlocal opened
        print(("OK     " if good else "OPEN   ") + text)
        opened += not good
    n = net.communicate()[0].strip().splitlines()
    line(net.returncode == 0, "mesh and overhang: " + (n[-1].split(": ", 1)[-1] if n else "no output"))
    if stand != "no":
        m = trimesh.load(stl)
        for axis, angle in zip(np.eye(3), (float(v) for v in (stand or "0,0,0").split(","))):
            m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(angle), axis))
        w, where = tipping(m)
        line(w >= 15, f"tipping empty: {w:.0f} degrees towards {where}, needs 15. Calculate full and pushed by hand")
    k = edges.communicate()[0]
    if edges.returncode:
        line(False, "edge check stopped: " + k.strip()[-300:])
    else:
        for name, pattern in (("uneven walls in round corners", r"UNEVEN WALL[^\n]*?: (\d+) places"), ("kinks", r"kink: (\d+) edges"),
                              ("slivers", r"slivers[^\n]*?: (\d+)"), ("stub edges", r"stub edges[^\n]*?: (\d+)")):
            t = re.search(pattern, k)
            line(bool(t) and t.group(1) == "0", f"{name}: {t.group(1) if t else 'not reported, see the output of check_edges.py'}")
        foreign = [" ".join(z.split()) for z in k.splitlines() if "NOT IN PLAN" in z]
        line(not foreign, "radii outside the edge plan: " + ("; ".join(foreign) or "0"))
        section = ""
        for z in k.splitlines():
            if not z.startswith(" "):
                section = z.split(":")[0].split(" ")[0]
            if z.startswith("INNER") and not z.startswith("INNER: 0"):
                print("REASON sharp inner edges: " + z.split(":", 1)[1].strip())
            elif z.startswith(("wall thickness", "slivers", "stub edges")):
                print("INFO   " + " ".join(z.split())[:200])
            elif z.startswith(" ") and section in ("INNER", "kink", "UNEVEN"):
                print("         " + " ".join(z.split())[:150])
        print(f"INFO   picture of the edges: {picture}")
    print(f"{opened} open" if opened else "No measurement open. Now give a reason for each REASON line and look at every opening, corner and run-out in close-up.")
    sys.exit(bool(opened))


main()
