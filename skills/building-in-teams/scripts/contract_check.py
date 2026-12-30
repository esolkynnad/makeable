# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["cadquery-ocp-novtk>=7.8"]
# ///
"""Do separately built modules keep the contract? uv run contract_check.py contract.json [--module name]

Checks on the exported STEP files, in the coordinates of the whole assembly:
  envelope   every part stays inside the box of its module
  round      the hole and the pin exist with the agreed diameter, on the agreed axis, at the agreed place
  plane      both modules have a face on the agreed plane, each on its own side
File patterns are relative to contract.json. --module checks one module and its side of each contact, for work in progress.
Tolerance 0.02 mm. Exit code 1 while something is open. The format is described in SKILL.md."""
import argparse, json, math, pathlib, sys
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

TOL = .02
to_face = getattr(TopoDS, "Face_s", None) or TopoDS.Face                # name differs between OCP 7 and 8
add_box = getattr(BRepBndLib, "AddOptimal_s", None) or BRepBndLib.AddOptimal
xyz = lambda p: (p.X(), p.Y(), p.Z())
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
sub = lambda a, b: tuple(x - y for x, y in zip(a, b))


def unit(v):
    n = math.sqrt(dot(v, v))
    return tuple(x / n for x in v)


class Part:
    def __init__(self, path):
        r = STEPControl_Reader()
        if int(r.ReadFile(str(path))) != 1:
            sys.exit(f"Cannot read {path}")
        r.TransferRoots()
        shape, box = r.OneShape(), Bnd_Box()
        add_box(shape, box, False, False)
        lo, hi = xyz(box.CornerMin()), xyz(box.CornerMax())
        self.name, self.box = path.stem, tuple(v for pair in zip(lo, hi) for v in pair)
        self.cylinders, self.planes = [], []
        ex = TopExp_Explorer(shape, TopAbs_FACE)
        while ex.More():
            face = to_face(ex.Current())
            s, flip = BRepAdaptor_Surface(face), -1 if face.Orientation() == TopAbs_REVERSED else 1
            if s.GetType() == GeomAbs_Cylinder:
                c = s.Cylinder()
                hand = 1 if c.Position().Direct() else -1
                self.cylinders.append((2 * c.Radius(), xyz(c.Axis().Location()), xyz(c.Axis().Direction()), s.FirstVParameter(), s.LastVParameter(), flip * hand > 0))
            elif s.GetType() == GeomAbs_Plane:
                p = s.Plane()
                hand = 1 if p.Position().Direct() else -1
                self.planes.append((xyz(p.Location()), tuple(flip * hand * v for v in xyz(p.Axis().Direction()))))
            ex.Next()

    def round(self, at, axis, outside):
        """Diameters of all holes (outside=False) or pins on this axis that pass the point at."""
        found = []
        for d, origin, direction, v0, v1, is_pin in self.cylinders:
            if is_pin != outside or abs(abs(dot(direction, axis)) - 1) > 1e-5:
                continue
            w = sub(at, origin)
            along = dot(w, direction)
            off = math.sqrt(max(dot(w, w) - along ** 2, 0))
            if off <= TOL and v0 - TOL <= along <= v1 + TOL:
                found.append(d)
        return found

    def plane(self, at, normal):
        return any(dot(n, normal) > 1 - 1e-5 and abs(dot(sub(at, p), normal)) <= TOL for p, n in self.planes)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("contract", type=pathlib.Path)
    a.add_argument("--module")
    a = a.parse_args()
    c = json.loads(a.contract.read_text("utf-8"))
    if a.module and a.module not in c["modules"]:
        sys.exit(f"Unknown module {a.module}. Known: {', '.join(c['modules'])}")
    opened = 0

    def say(good, text):
        nonlocal opened
        print(("OK    " if good else "OPEN  ") + text)
        opened += not good
    parts = {}
    for name, m in c["modules"].items():
        if a.module and name != a.module:
            continue
        files = sorted({f for pattern in m["files"] for f in a.contract.parent.glob(pattern)})
        parts[name] = [Part(f) for f in files]
        if not files:
            say(False, f"envelope  {name}: no file matches {', '.join(m['files'])}")
            continue
        e = m["envelope"]
        out = [f"{p.name} leaves it at {'xxyyzz'[i]} {p.box[i]:.2f}, allowed {e[i]:g}" for p in parts[name] for i in range(6)
               if (e[i] - p.box[i] if i % 2 == 0 else p.box[i] - e[i]) > TOL]
        say(not out, f"envelope  {name}: " + ("; ".join(out) or f"{len(files)} parts inside"))
    for i in c.get("interfaces", []):
        if i["type"] == "round":
            axis, results = unit(i["axis"]), {}
            for side, pin in (("hole", False), ("pin", True)):
                module, d = i[side]["module"], i[side]["d"]
                if module not in c["modules"]:
                    sys.exit(f"{i['name']} names the unknown module {module}")
                if module in parts:
                    found = [f for p in parts[module] for f in p.round(i["at"], axis, pin)]
                    good = any(abs(f - d) <= TOL for f in found)
                    say(good, f"round     {i['name']}: {side} in {module} " + (f"{d:g} mm" if good else
                        f"should be {d:g} mm, found on this axis: {', '.join(f'{f:.2f}' for f in found) or 'nothing'}"))
        elif i["type"] == "plane":
            normal = unit(i["normal"])
            for side, n in (("below", normal), ("above", tuple(-v for v in normal))):
                if i[side] in parts:
                    good = any(p.plane(i["at"], n) for p in parts[i[side]])
                    say(good, f"plane     {i['name']}: {i[side]} " + ("meets the plane" if good else "has no face on this plane"))
                elif i[side] not in c["modules"]:
                    sys.exit(f"{i['name']} names the unknown module {i[side]}")
        else:
            sys.exit(f"{i['name']}: unknown type {i['type']}, use round or plane")
    print(f"{opened} open" if opened else "Contract kept. Run the assembly check on all parts next.")
    sys.exit(bool(opened))


if __name__ == "__main__":
    main()
