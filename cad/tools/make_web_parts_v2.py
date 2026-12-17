#!/usr/bin/env python3
"""
make_web_parts_v2.py — đưa các chi tiết đợt in 2 (STL của Thế, 06/12/2026) vào trang điều khiển web.

Mô hình cũ của trang (manual/open_arm_5dof_manual.glb, 11/11) còn khâu 04, 05 bản cũ và kẹp tay quay.
Script này đọc các STL mới trong ../stl/ (đang ở hướng in), xoay về hệ toạ độ cánh tay theo đúng
mã hướng in của oa_export.py (X_DOWN, Y_DOWN, Y_UP, Z_UP), đặt vào vị trí lắp ở tư thế 0 rồi ghi
một file GLB, mỗi chi tiết một node, đơn vị mét, Y hướng lên (cùng hệ với manual GLB).

Vị trí lắp (mm, tư thế 0; trục J5 ở x 0, z −17.9; mặt horn J5 ở y 370.5):
- 04: đỉnh ở y 231 (vòng quanh trục J3 bán kính 17, như bản cũ), x ±17, z −48.2…15.8 (như bản cũ).
- 05: lỗ trục J4 tìm thấy trên STL ở (x 3.0, y −33.6) được đặt vào trục J4 (x 0, y 335);
  z đặt giữa như khâu 04.
- 06: mặt tựa horn (mặt úp xuống ở −6.8 trong STL) nằm trên mặt horn J5 y 370.5, tâm trên trục J5.
- 07 ngồi trên mặt bích 06, 08 ngồi trên 07 (bắt vít M4 theo stl/README.md), tâm trên trục J5.
- 10a / 10b: đáy ngón trên sàn rãnh của 08 (+1.4), má kẹp quay vào nhau; ở độ mở 0 hai má chạm nhau
  tại x 0. Trang web dịch ngón ±độ mở/2 theo trục x.
Các vị trí này suy ra từ kích thước và mặt lắp ghép, không đọc được từ SLDASM (máy không có
SolidWorks): sai lệch vài mm là có thể.

    python cad/tools/make_web_parts_v2.py
Ghi: cad/manual/open_arm_5dof_v2_parts.glb (web/control/build.mjs chép lên web)
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STL = HERE.parent / "stl"
OUT = HERE.parent / "manual" / "open_arm_5dof_v2_parts.glb"

# Giống oa_export.py: ma trận đổi hệ cánh tay -> hệ in (p_in = R @ p_tay)
ROT = {
    "Y_UP": np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float),
    "Z_UP": np.eye(3),
    "Y_DOWN": np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float),
    "X_DOWN": np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float),
}
CZ = -17.9          # trục J5 theo z
HORN_J5 = 370.5     # mặt horn J5
Y06 = HORN_J5 + 6.8           # đỉnh mặt bích 06
Y07 = Y06                     # đáy 07 trên mặt bích 06
Y08 = Y07 + 24.3              # đáy 08 trên đỉnh 07
Y10 = Y08 + 1.4               # đáy ngón trên sàn rãnh của 08

# tên file, mã hướng in, khâu gắn vào, cách đặt: ("bbox", (xmin, ymin, zmin)) hoặc ("move", (dx, dy, dz))
PARTS = [
    ("04_forearm_joint3", "X_DOWN", "forearm", ("bbox", (-17.0, 231.0, -48.2))),
    ("05_wrist_pitch_joint4", "Y_DOWN", "wrist", ("move", (-3.0, 335.0 + 33.6, None))),
    ("05b_j4_bushing", "Z_UP", "forearm", ("center", (0.0, 335.0, -43.5))),
    ("06_wrist_roll_adapter", "Y_DOWN", "hand", ("center_top", (0.0, Y06, CZ))),
    ("07_tc_base_plate", "Y_UP", "hand", ("center_bottom", (0.0, Y07, CZ))),
    ("08_tc_rail_base", "Y_UP", "hand", ("center_bottom", (0.0, Y08, CZ))),
    ("10_tc_finger_a", "Y_UP", "finger_left", ("move_bottom", (10.4, Y10, CZ))),
    ("10_tc_finger_b", "Y_UP", "finger_right", ("move_bottom", (-10.4, Y10, CZ))),
]
Z_MID_04 = (-48.2 + 15.8) / 2   # giữa khâu 04 theo z


def doc_stl(path: Path) -> np.ndarray:
    b = path.read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3).astype(np.float64)


def dat_vi_tri(v: np.ndarray, cach, dich) -> np.ndarray:
    lo, hi = v.min(0), v.max(0)
    mid = (lo + hi) / 2
    if cach == "bbox":
        return v + (np.array(dich) - lo)
    if cach == "move":
        dx, dy, dz = dich
        return v + np.array([dx, dy, (Z_MID_04 - mid[2]) if dz is None else dz])
    if cach == "center":
        return v + (np.array(dich) - mid)
    if cach == "center_top":
        return v + np.array([dich[0] - mid[0], dich[1] - hi[1], dich[2] - mid[2]])
    if cach == "center_bottom":
        return v + np.array([dich[0] - mid[0], dich[1] - lo[1], dich[2] - mid[2]])
    if cach == "move_bottom":
        return v + np.array([dich[0], dich[1] - lo[1], dich[2]])
    raise ValueError(cach)


def ghi_glb(luoi: list[tuple[str, np.ndarray, np.ndarray]], ra: Path) -> None:
    """luoi: (tên node, đỉnh N×3 float32 mét, chỉ số M×3 uint32)."""
    buf = bytearray()
    views, accs, meshes, nodes = [], [], [], []

    def them(arr: np.ndarray, target: int) -> int:
        while len(buf) % 4:
            buf.append(0)
        views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": arr.nbytes, "target": target})
        buf.extend(arr.tobytes())
        return len(views) - 1

    for ten, dinh, chiSo in luoi:
        vp = them(dinh.astype(np.float32), 34962)
        vi = them(chiSo.astype(np.uint32).ravel(), 34963)
        accs.append({"bufferView": vp, "componentType": 5126, "count": len(dinh), "type": "VEC3",
                     "min": dinh.min(0).tolist(), "max": dinh.max(0).tolist()})
        accs.append({"bufferView": vi, "componentType": 5125, "count": int(chiSo.size), "type": "SCALAR"})
        meshes.append({"name": ten, "primitives": [{"attributes": {"POSITION": len(accs) - 2},
                                                    "indices": len(accs) - 1, "material": 0}]})
        nodes.append({"name": ten, "mesh": len(meshes) - 1})
    while len(buf) % 4:
        buf.append(0)
    gltf = {
        "asset": {"version": "2.0", "generator": "make_web_parts_v2.py"},
        "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
        "materials": [{"name": "PETG", "pbrMetallicRoughness": {"baseColorFactor": [0.95, 0.95, 0.96, 1],
                                                                "metallicFactor": 0, "roughnessFactor": 0.6}}],
        "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(buf)}],
    }
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    tong = 12 + 8 + len(js) + 8 + len(buf)
    ra.write_bytes(struct.pack("<III", 0x46546C67, 2, tong) + struct.pack("<II", len(js), 0x4E4F534A) + js
                   + struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))


def main() -> int:
    luoi, bang = [], {}
    for ten, huong, khau, (cach, dich) in PARTS:
        v = doc_stl(STL / f"{ten}.stl") @ ROT[huong]          # hàng: p_tay = p_in @ R  (R trực giao)
        v = dat_vi_tri(v, cach, dich)
        # gộp đỉnh trùng: lưới chỉ số nhỏ hơn nhiều so với STL
        q = np.round(v / 1e-3).astype(np.int64)
        u, inv = np.unique(q, axis=0, return_inverse=True)
        dinh = u.astype(np.float64) * 1e-3 / 1000.0          # mm -> m
        chiSo = inv.reshape(-1, 3)
        chiSo = chiSo[(chiSo[:, 0] != chiSo[:, 1]) & (chiSo[:, 1] != chiSo[:, 2]) & (chiSo[:, 0] != chiSo[:, 2])]
        node = f"v2_{ten}"
        luoi.append((node, dinh, chiSo))
        bang[node] = khau
        lo, hi = v.min(0), v.max(0)
        print(f"{node:28s} {khau:12s} y {lo[1]:6.1f}…{hi[1]:6.1f}  x {lo[0]:6.1f}…{hi[0]:6.1f}  z {lo[2]:6.1f}…{hi[2]:6.1f}  "
              f"{len(chiSo)} tam giác")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    ghi_glb(luoi, OUT)
    print(f"-> {OUT} ({OUT.stat().st_size / 1e6:.2f} MB)")
    print("khâu:", json.dumps(bang, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
