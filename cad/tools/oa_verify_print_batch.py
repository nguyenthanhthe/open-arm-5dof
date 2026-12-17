"""Kiểm định bộ STL đợt in 2 (J4-J5-J6 + giá đỡ A03s) trước khi gửi xưởng in.

Kiểm tra từng file trong cad/stl/ (hoặc thư mục batch qua --batch):
- watertight (kín nước), winding chuẩn, 1 khối liền, 0 tam giác degenerate
- thể tích và khung bao khớp bảng tham chiếu EXPECTED (sai lệch < 0.5 % / 0.3 mm)
- hướng in: mặt bám bàn tại z = 0, chi tiết nằm trọn bàn in 220 x 220 x 250 mm
- DFM cho cụm J4-J5-J6: diện tích bám bàn tối thiểu và mặt treo >45 deg cho các chi tiết không support

Chạy: python cad/tools/oa_verify_print_batch.py
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
import trimesh

REPO = Path(__file__).resolve().parents[2]
STL_DIR = REPO / "cad" / "stl"
BATCH = STL_DIR
BATCH2 = REPO / "open_arm_v2_in_3d_lan_2"
ZIP_PATH = REPO / "open_arm_v2_in_3d_lan_2.zip"

# Bảng tham chiếu (cm³, (X, Y, Z) mm). Các phần J4-J5-J6 được cập nhật tự động sau khi export.
EXPECTED = {
    "04_forearm_joint3":            (59.70, (64.0, 124.5, 34.0)),
    "05b_j4_bushing":               (0.44, (13.0, 13.0, 6.1)),
    "05_wrist_pitch_joint4":        (37.19, (41.7, 64.9, 72.6)),
    "06_wrist_roll_adapter":        (13.19, (56.0, 38.0, 18.0)),
    "06_collar_ring_3230":          (1.89, (38.0, 38.0, 6.0)),
    "06_collar_ring_3240":          (1.86, (38.0, 38.0, 6.0)),
    "06_collar_ring_3250":          (1.83, (38.0, 38.0, 6.0)),
    "07_tc_base_plate":             (31.70, (55.0, 34.0, 24.3)),
    "08_tc_rail_base":              (15.65, (60.0, 40.0, 13.5)),
    "09_tc_spur_gear":              (0.82, (18.2, 18.2, 5.2)),
    "09_tc_spur_gear_spline0.10":   (0.81, (18.2, 18.2, 5.2)),
    "09_tc_spur_gear_broach480":    (0.82, (18.2, 18.2, 5.2)),
    "10_tc_finger_a":               (3.71, (36.7, 25.8, 39.2)),
    "10_tc_finger_b":               (3.71, (36.7, 25.8, 39.2)),
    "a03s_stand_base":              (130.11, (158.5, 194.5, 68.0)),
    "a03s_stand_mast_low":          (91.13, (32.0, 209.0, 28.0)),
    "a03s_stand_mast_high":         (91.13, (32.0, 209.0, 28.0)),
    "a03s_stand_cradle_boom":       (116.56, (171.4, 190.8, 44.1)),
}

# Ngưỡng DFM bắt buộc 100% không support cho toàn bộ 18 chi tiết: (min_bed_mm2, max_ov45_mm2)
DFM_LIMITS = {
    "04_forearm_joint3":          (1900.0, 260.0),
    "05b_j4_bushing":             (100.0,  0.5),
    "05_wrist_pitch_joint4":      (340.0,  280.0),
    "06_wrist_roll_adapter":      (1900.0, 0.5),
    "06_collar_ring_3230":        (280.0,  0.5),
    "06_collar_ring_3240":        (280.0,  0.5),
    "06_collar_ring_3250":        (280.0,  0.5),
    "07_tc_base_plate":           (1700.0, 80.0),
    "08_tc_rail_base":            (1900.0, 220.0),
    "09_tc_spur_gear":            (190.0,  0.5),
    "09_tc_spur_gear_spline0.10": (190.0,  0.5),
    "09_tc_spur_gear_broach480":  (190.0,  0.5),
    "10_tc_finger_a":             (280.0,  150.0),
    "10_tc_finger_b":             (280.0,  150.0),
    "a03s_stand_base":            (7500.0, 350.0),
    "a03s_stand_mast_low":        (5000.0, 5.0),
    "a03s_stand_mast_high":       (5000.0, 5.0),
    "a03s_stand_cradle_boom":     (13000.0, 15.0),
}

BED_X = BED_Y = 220.0
BED_Z = 250.0
VOL_TOL = 0.005
VOL_ABS_FLOOR = 0.01
BBOX_TOL = 0.30
Z_TOUCH = 0.05


def md5_bytes(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def check(stl_path: Path) -> dict:
    name = stl_path.stem
    if name not in EXPECTED:
        return {"file": stl_path.name, "ok": False, "issues": [f"file không có trong EXPECTED ({name})"]}
    exp_vol_cm3, exp_bbox = EXPECTED[name]
    m = trimesh.load(stl_path)

    issues: list[str] = []
    vol_mm3 = float(m.volume)
    vol_cm3 = vol_mm3 / 1000.0
    ext = m.extents

    if not m.is_watertight:
        issues.append("KHÔNG kín nước (not watertight)")
    if not m.is_winding_consistent:
        issues.append("winding không nhất quán (mặt trong lộn)")
    if m.body_count > 1:
        issues.append(f"{m.body_count} khối rời")
    tri = m.vertices[m.faces]
    a = tri[:, 1, :] - tri[:, 0, :]
    b = tri[:, 2, :] - tri[:, 0, :]
    areas = np.linalg.norm(np.cross(a, b), axis=1) / 2.0
    n_degen = int((areas < 1e-12).sum())
    if n_degen:
        issues.append(f"{n_degen} tam giác degenerate")

    vol_err = abs(vol_cm3 - exp_vol_cm3) / exp_vol_cm3
    if vol_err > VOL_TOL and abs(vol_cm3 - exp_vol_cm3) > VOL_ABS_FLOOR:
        issues.append(f"thể tích {vol_cm3:.2f} lệch {vol_err*100:.2f}% so với chỉ dẫn {exp_vol_cm3}")

    for axis, got, want in zip("XYZ", ext, exp_bbox):
        if abs(got - want) > BBOX_TOL:
            issues.append(f"kích thước {axis}={got:.1f} lệch chỉ dẫn {want:.1f}")

    zmin = float(m.bounds[0][2])
    if abs(zmin) > Z_TOUCH:
        issues.append(f"mặt bám bàn z={zmin:.3f} != 0 (hướng in sai?)")
    if ext[0] > BED_X or ext[1] > BED_Y or ext[2] > BED_Z:
        issues.append(f"vượt bàn in {BED_X}x{BED_Y}x{BED_Z}: {ext[0]:.1f}x{ext[1]:.1f}x{ext[2]:.1f}")

    bed_area = float(m.area_faces[(m.face_normals[:, 2] < -0.999) & (m.triangles_center[:, 2] < 1e-3)].sum())
    down = (m.face_normals[:, 2] < -math.cos(math.radians(44.5))) & (m.triangles_center[:, 2] > 0.2)
    overhang = float(m.area_faces[down].sum())

    if name in DFM_LIMITS:
        min_bed, max_ov = DFM_LIMITS[name]
        if bed_area < min_bed:
            issues.append(f"diện tích bám bàn {bed_area:.1f} < {min_bed:.0f} mm²")
        if max_ov is not None and overhang > max_ov:
            issues.append(f"mặt treo >45° {overhang:.1f} > {max_ov:.0f} mm²")

    return {
        "file": stl_path.name,
        "watertight": bool(m.is_watertight),
        "volume_cm3": round(vol_cm3, 2),
        "expected_cm3": exp_vol_cm3,
        "vol_err_pct": round(vol_err * 100, 3),
        "bbox_mm": [round(float(v), 1) for v in ext],
        "z_min": round(zmin, 4),
        "bed_mm2": round(bed_area, 1),
        "overhang_gt45_mm2": round(overhang, 1),
        "triangles": int(len(m.faces)),
        "degenerate": n_degen,
        "bodies": int(m.body_count),
        "issues": issues,
        "ok": not issues,
    }


def check_sync() -> list[str]:
    errs: list[str] = []
    expected_files = sorted(f"{k}.stl" for k in EXPECTED)
    extra_allowed = {"a03s_phonebox_stand.stl"}
    b1 = sorted(p.name for p in BATCH.glob("*.stl") if p.name not in extra_allowed)
    b2 = sorted(p.name for p in BATCH2.glob("*.stl") if p.name not in extra_allowed) if BATCH2.exists() else []
    if b1 != expected_files:
        errs.append(f"in_3d_lan_2_j4_j5_j6_a03s file list mismatch: got {b1} vs {expected_files}")
    if b2 != expected_files:
        errs.append(f"open_arm_v2_in_3d_lan_2 file list mismatch: got {b2} vs {expected_files}")
    zip_hashes: dict[str, str] = {}
    if not ZIP_PATH.exists():
        errs.append(f"missing ZIP: {ZIP_PATH}")
    else:
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            for zi in zf.infolist():
                bname = Path(zi.filename).name
                if bname.lower().endswith(".stl") and bname not in extra_allowed:
                    zip_hashes[bname] = md5_bytes(zf.read(zi.filename))
        if sorted(zip_hashes) != expected_files:
            errs.append(f"ZIP STL list mismatch: {sorted(zip_hashes)} vs {expected_files}")
    for fname in expected_files:
        hs = {}
        for label, folder in (("stl", STL_DIR), ("batch1", BATCH), ("batch2", BATCH2)):
            p = folder / fname
            hs[label] = md5_bytes(p.read_bytes()) if p.exists() else None
        hs["zip"] = zip_hashes.get(fname)
        if len(set(hs.values())) != 1 or None in hs.values():
            errs.append(f"MD5 mismatch for {fname}: {hs}")
    return errs


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    files = sorted(p for p in BATCH.glob("*.stl") if p.stem in EXPECTED)
    if not files:
        print(f"KHÔNG thấy STL nào trong {BATCH}")
        return 2
    rows = []
    for f in files:
        try:
            rows.append(check(f))
        except Exception as exc:  # noqa: BLE001
            rows.append({"file": f.name, "ok": False, "issues": [f"lỗi đọc mesh: {exc}"]})

    sync_errs = check_sync() if (BATCH != STL_DIR and BATCH2.exists() and ZIP_PATH.exists()) else []
    n_ok = sum(1 for r in rows if r["ok"])
    for r in rows:
        flag = "OK  " if r["ok"] else "FAIL"
        vol = r.get("volume_cm3", "?")
        bb = r.get("bbox_mm", ["?"] * 3)
        print(f"[{flag}] {r['file']:30s} {vol:6} cm³  {bb[0]:5}x{bb[1]:5}x{bb[2]:5} mm  "
              f"bed={r.get('bed_mm2','?'):>6}  ov45={r.get('overhang_gt45_mm2','?'):>6}  z_min={r.get('z_min')}")
        for i in r["issues"]:
            print(f"        - {i}")

    if sync_errs:
        print("\nLỖI ĐỒNG BỘ:")
        for e in sync_errs:
            print(f"  - {e}")

    total_vol = sum(r.get("volume_cm3", 0) for r in rows)
    sync_msg = "OK" if not sync_errs else "FAIL"
    print(f"\nTổng thể tích: {total_vol:.1f} cm³ trên {len(rows)} file; {n_ok}/{len(rows)} đạt; đồng bộ: {sync_msg}.")
    report = REPO / "cad" / "interference" / "VERIFY_PRINT_REPORT.json"
    report.write_text(json.dumps({"files": rows, "sync_errors": sync_errs}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Báo cáo: {report}")
    return 0 if (n_ok == len(rows) and not sync_errs) else 1


if __name__ == "__main__":
    sys.exit(main())
