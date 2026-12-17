r"""Soak test luồng camera A03s: chạy N phút, đo tính liên tục + chất lượng hình.

Đo trên mỗi mẫu 0.5 s (frame mới nhất từ pipeline):
- nhịp frame: delta index mỗi 0.5 s (dip = stall, spike = dồn ứ)
- độ sáng (mean gray), tương phản (std gray), độ nét (phương sai Laplacian)
  tính trên bản thu nhỏ 480x270 cho nhanh
- sự cố: luồng đứt (reconnect), stall > 1 s, brightness/sharpness tụt sâu

Kết quả: CSV mẫu, danh sách sự kiện, biểu đồ PNG, kết luận in ra màn hình.

Chạy:  python a03s_stream_test.py --minutes 5
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import argparse
import csv
import io
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from a03s_camera import A03sCamera

WARMUP_S = 5.0
SAMPLE_EVERY = 0.5
STALL_GAP_S = 1.0        # cùng một frame index tồn tại quá 1 s => stall
BIN_S = 10.0             # cửa sổ tính fps
RECONNECT_MAX = 5

here = Path(__file__).resolve().parent


def metrics(frame: np.ndarray) -> tuple[float, float, float]:
    small = cv2.resize(frame, (480, 270), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    brightness = float(gray.mean())
    contrast = float(gray.std())
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    return brightness, contrast, sharpness


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=5.0)
    ap.add_argument("--size", default="1280x720",
                    help="độ phân giải luồng (mặc định 1280x720 cho nhẹ RAM)")
    args = ap.parse_args()
    duration = args.minutes * 60.0

    rows: list[dict] = []
    events: list[dict] = []
    reconnects = 0
    stall_count = 0
    worst_gap = 0.0

    cam = A03sCamera(size=args.size)
    cam.open()
    import atexit
    atexit.register(cam.close)
    print(f"Luồng {cam.size} — đang warm-up {WARMUP_S:.0f} s...", flush=True)
    deadline = time.time() + WARMUP_S
    while time.time() < deadline:
        cam.read(timeout=5.0)
        time.sleep(0.2)

    t0 = time.time()
    last_seen = None          # (index, t) của frame lần poll trước
    last_frame_t = None
    samples = 0
    next_sample = t0
    saved: dict[str, str] = {}

    print(f"Bắt đầu đo {duration:.0f} s...", flush=True)
    while True:
        now = time.time()
        rel = now - t0
        if rel >= duration:
            break
        try:
            ok, frame, fts = cam.read(timeout=5.0)
        except RuntimeError as exc:
            events.append({"t_rel": round(rel, 1), "type": "stream_error", "detail": str(exc)})
            print(f"  [t={rel:6.1f}s] LUỒNG ĐỨT: {exc} — thử nối lại...")
            reconnects += 1
            if reconnects > RECONNECT_MAX:
                break
            cam.close()
            time.sleep(2.0)
            cam.open()
            last_seen = last_frame_t = None
            continue
        if not ok:
            events.append({"t_rel": round(rel, 1), "type": "no_frame", "detail": "timeout 5s"})
            reconnects += 1
            if reconnects > RECONNECT_MAX:
                break
            cam.close()
            time.sleep(2.0)
            cam.open()
            last_seen = last_frame_t = None
            continue

        with cam._lock:
            f = cam._frame
        idx, ftime = (f.index, f.t) if f else (None, None)

        # stall: frame index không đổi quá STALL_GAP_S
        if last_seen is not None and idx == last_seen[0] and ftime == last_seen[1]:
            stuck = now - last_seen[2]
            worst_gap = max(worst_gap, stuck)
            if stuck > STALL_GAP_S and (not events or events[-1].get("detail") != f"stall {idx}"):
                stall_count += 1
                events.append({"t_rel": round(rel, 1), "type": "stall",
                               "detail": f"stall {idx}"})
                print(f"  [t={rel:6.1f}s] STALL: frame {idx} đứng quá {stuck:.1f} s")
        last_seen = (idx, ftime, now)

        if ftime is not None and last_frame_t is not None:
            gap = ftime - last_frame_t
            if gap > STALL_GAP_S:
                events.append({"t_rel": round(rel, 1), "type": "frame_gap",
                               "detail": f"{gap:.2f}s giữa frame {last_seen[0]} -> {idx}"})
        last_frame_t = ftime

        # lưu 3 frame mẫu full-res
        for label, at in (("start", 0.0), ("mid", duration / 2), ("end", duration - 10.0)):
            if label not in saved and rel >= at:
                p = here / f"soak_sample_{label}.png"
                cv2.imwrite(str(p), frame)
                saved[label] = str(p)

        if now >= next_sample:
            b, c, s = metrics(frame)
            rows.append({"t_rel": round(rel, 1), "frame_idx": idx,
                         "brightness": round(b, 2), "contrast": round(c, 2),
                         "sharpness": round(s, 2)})
            samples += 1
            next_sample += SAMPLE_EVERY
        time.sleep(0.05)

    cam.close()
    total_s = time.time() - t0

    # ---- tổng hợp ----------------------------------------------------------
    br = [r["brightness"] for r in rows]
    ct = [r["contrast"] for r in rows]
    sh = [r["sharpness"] for r in rows]
    fps_bin: dict[int, list[int]] = {}
    for r in rows:
        fps_bin.setdefault(int(r["t_rel"] // BIN_S), []).append(r["frame_idx"] or 0)
    fps_series = {}
    prev_last = None
    for k in sorted(fps_bin):
        idxs = fps_bin[k]
        if prev_last is not None:
            fps_series[k] = round((idxs[-1] - prev_last) / BIN_S, 1)
        prev_last = idxs[-1] if idxs else prev_last
    fps_vals = [v for v in fps_series.values() if v > 0]

    # sự kiện chất lượng tụt: so với median trượt 60 s
    win = int(60 / SAMPLE_EVERY)
    for i, r in enumerate(rows):
        lo = max(0, i - win)
        hist_b = br[lo:i + 1]
        hist_s = sh[lo:i + 1]
        med_b = statistics.median(hist_b) if hist_b else 0
        med_s = statistics.median(hist_s) if hist_s else 0
        if med_b > 5 and r["brightness"] < 0.6 * med_b:
            events.append({"t_rel": r["t_rel"], "type": "brightness_drop",
                           "detail": f"{r['brightness']:.0f} < 60% median {med_b:.0f}"})
        if med_s > 1 and r["sharpness"] < 0.5 * med_s:
            events.append({"t_rel": r["t_rel"], "type": "sharpness_drop",
                           "detail": f"{r['sharpness']:.1f} < 50% median {med_s:.1f}"})

    buf = io.StringIO()
    wcsv = csv.DictWriter(buf, fieldnames=["t_rel", "frame_idx", "brightness", "contrast", "sharpness"])
    wcsv.writeheader()
    wcsv.writerows(rows)
    (here / "soak_log.csv").write_text(buf.getvalue(), encoding="utf-8", newline="")
    (here / "soak_events.json").write_text(
        json.dumps({"events": events, "reconnects": reconnects, "stalls": stall_count,
                    "worst_gap_s": round(worst_gap, 2)}, ensure_ascii=False, indent=1),
        encoding="utf-8")

    # ---- kết luận (in NGAY, trước khi vẽ biểu đồ) -----------------------------
    n_drop = sum(1 for e in events if "drop" in e["type"])
    print("\n===== KẾT QUẢ SOAK TEST =====", flush=True)
    print(f"Thời lượng đo      : {total_s:.0f} s, {samples} mẫu", flush=True)
    print(f"Luồng đứt/nối lại  : {reconnects}", flush=True)
    print(f"Stall >1s          : {stall_count} (gap xấu nhất {worst_gap:.1f} s)", flush=True)
    if fps_vals:
        print(f"FPS (cửa sổ 10s)   : TB {statistics.mean(fps_vals):.1f}, "
              f"thấp nhất {min(fps_vals):.1f}, cao nhất {max(fps_vals):.1f}", flush=True)
    if br:
        print(f"Độ sáng            : đầu {br[0]:.0f} — cuối {br[-1]:.0f}, "
              f"TB {statistics.mean(br):.0f}, min {min(br):.0f}, max {max(br):.0f}", flush=True)
        print(f"Tương phản (std)   : TB {statistics.mean(ct):.0f}", flush=True)
    if sh:
        print(f"Độ nét (varLap)    : TB {statistics.mean(sh):.1f}, "
              f"min {min(sh):.1f}, max {max(sh):.1f}", flush=True)
    print(f"Sự kiện            : {len(events)} tổng, {n_drop} sự kiện tụt chất lượng", flush=True)
    for e in events[:15]:
        print(f"  t={e['t_rel']:>6}s  {e['type']}: {e['detail']}", flush=True)
    if len(events) > 15:
        print(f"  ... và {len(events) - 15} sự kiện nữa (xem soak_events.json)", flush=True)
    print(f"Frame mẫu: {saved}", flush=True)

    # ---- biểu đồ: tiến trình con riêng — chết cũng không mang theo kết quả ----
    try:
        subprocess.run([sys.executable, str(here / "a03s_soak_chart.py")],
                       capture_output=True, text=True, timeout=420,
                       env={**os.environ, "MPLBACKEND": "Agg"})
    except Exception as exc:  # noqa: BLE001
        print(f"Vẽ biểu đồ lỗi: {exc}", flush=True)
    chart = here / "soak_chart.png"
    print(f"Biểu đồ: {chart} ({'OK' if chart.exists() else 'KHÔNG tạo được — xem soak_log.csv'})",
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
