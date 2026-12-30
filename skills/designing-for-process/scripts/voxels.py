"""Solid bodies as a grid of small cubes, shared by the simulations. Column and row lines are moved by an odd fraction so that they never run exactly along an edge."""
import pathlib, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "checking-assembly/scripts"))
from assembly_check import crossings, load


def one(path):
    """All bodies of a file as one mesh."""
    import trimesh
    m = list(load([path]).values())
    return m[0] if len(m) == 1 else trimesh.util.concatenate(m)


class Grid:
    def __init__(self, lo, hi, px, room=0):
        self.px = px
        self.lo = np.asarray(lo, float) - room * px + np.array([.0137, .0071, .0043]) * px
        self.shape = tuple(np.ceil((np.asarray(hi) - lo) / px).astype(int) + 2 * room)

    def fill(self, mesh):
        """True for each cube whose centre lies inside the closed mesh."""
        i, j, z, k = crossings(mesh, np.eye(3), self.lo[:2], self.shape[:2], self.px)
        ok = (i >= 0) & (j >= 0) & (i < self.shape[0]) & (j < self.shape[1])
        i, j, z, k = i[ok], j[ok], z[ok], k[ok]
        step = np.zeros((*self.shape[:2], self.shape[2] + 1), np.int16)
        at = np.clip(np.ceil((z - self.lo[2]) / self.px - .5).astype(int), 0, self.shape[2])
        np.add.at(step, (i, j, at), np.where(mesh.face_normals[k, 2] < 0, 1, -1).astype(np.int16))
        return np.cumsum(step, axis=2)[:, :, :-1] > 0

    def box(self, b):
        a, c = (np.clip(np.round((np.array(v) - self.lo) / self.px).astype(int), 0, self.shape) for v in (b[:3], b[3:]))
        out = np.zeros(self.shape, bool)
        out[a[0]:c[0], a[1]:c[1], a[2]:c[2]] = True
        return out

    def place(self, index):
        return self.lo + (np.asarray(index) + .5) * self.px

    def extent(self, mask):
        q = np.argwhere(mask)
        a, b = self.place(q.min(0)), self.place(q.max(0))
        return " ".join(f"{n} {lo:.0f} to {hi:.0f}" for n, lo, hi in zip("xyz", a, b))
