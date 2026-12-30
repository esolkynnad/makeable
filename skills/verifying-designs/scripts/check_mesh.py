# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "scipy", "trimesh", "networkx"]
# ///
"""Checks STL files: closed mesh, bodies, size, overhangs. Bed = lowest plane.
uv run check_mesh.py part1.stl [part2.stl ...] [--clean]
--clean removes triangles without area, which exports create at sphere corners, and rewrites the file.
Short bridges are reported as overhang too: up to 5 mm they are fine."""
import sys, numpy as np, trimesh
ok=True
for f in [a for a in sys.argv[1:] if a!='--clean']:
    m=trimesh.load(f)
    if "--clean" in sys.argv:
        q=m.faces; real=(q[:,0]!=q[:,1])&(q[:,1]!=q[:,2])&(q[:,0]!=q[:,2])
        if not real.all(): m.update_faces(real); m.export(f); print(f"{f}: {(~real).sum()} triangles without area removed")
    z0=m.bounds[0][2]
    w=np.degrees(np.arcsin(np.clip(-m.face_normals[:,2],-1,1)))      # 0 = vertical, 90 = ceiling
    s=(m.triangles_center[:,2]-z0>.05)&(w>47); a=m.area_faces[s].sum()
    good=m.is_watertight and a<.5; ok&=good
    print(f"{'OK ' if good else 'FAIL'} {f}: closed={m.is_watertight}, bodies={m.body_count}, "
          f"size={m.extents.round(2).tolist()} mm, volume={m.volume/1000:.1f} cm3, overhang above 45 deg={a:.2f} mm2")
sys.exit(0 if ok else 1)
