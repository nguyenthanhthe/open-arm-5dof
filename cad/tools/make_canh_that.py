"""Khuôn đích và 5 vật cho cảnh 3D của trang điều khiển, lấy từ đúng STL đã in (cad/stl/).

Ghi cad/manual/open_arm_canh_that.glb (mét, hệ của STL: z hướng lên, đáy z = 0). Chạy: python cad/tools/make_canh_that.py
"""
from pathlib import Path

import numpy as np
import trimesh

GOC = Path(__file__).resolve().parents[1]
MAU = {"mat": [58, 24, 140, 255], "than": [236, 236, 238, 255], "vat": [30, 28, 158, 255]}


def ve(mesh, mau):
    mesh.apply_scale(0.001)
    mesh.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(baseColorFactor=MAU[mau], metallicFactor=0.0, roughnessFactor=0.55))
    return mesh


canh = trimesh.Scene()
khuon = trimesh.load(GOC / "stl/khuon_2_dich.stl")
tren = (khuon.face_normals[:, 2] > 0.9) & (khuon.triangles_center[:, 2] > khuon.bounds[1, 2] - 0.1)
for ten, chon, mau in (("khuon_mat", tren, "mat"), ("khuon_than", ~tren, "than")):  # mặt trên tô tím, thân để trắng như khuôn thật
    canh.add_geometry(ve(khuon.submesh([np.flatnonzero(chon)], append=True), mau), node_name=ten, geom_name=ten)

for ten, tep in dict(cyl="block_cylinder", cube="block_square", penta="block_hexagon", prism="block_triangle").items():
    canh.add_geometry(ve(trimesh.load(GOC / f"stl/{tep}.stl"), "vat"), node_name=f"vat_{ten}", geom_name=f"vat_{ten}")

# quả trứng: lấy biên dạng của STL rồi quay lại cho nhẹ (27.608 mặt → ~2.000)
trung = trimesh.load(GOC / "stl/block_egg_flat_bottom.stl")
r, z = np.hypot(*trung.vertices[:, :2].T), trung.vertices[:, 2]
cao = np.linspace(0, z.max(), 25)
bien = [[0, 0]] + [[r[np.abs(z - h) < 0.9].max(), h] for h in cao[:-1]] + [[0, z.max()]]
canh.add_geometry(ve(trimesh.creation.revolve(np.array(bien), sections=48), "vat"), node_name="vat_egg", geom_name="vat_egg")

ra = GOC / "manual/open_arm_canh_that.glb"
ra.write_bytes(canh.export(file_type="glb"))
for ten, g in canh.geometry.items():
    print(f"{ten:12} {len(g.faces):5} mặt  {np.round(g.extents * 1000, 1)} mm")
print(ra.name, ra.stat().st_size, "byte")
