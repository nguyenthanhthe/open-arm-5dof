r"""Vẽ biểu đồ soak test từ soak_log.csv + soak_events.json (chạy trong tiến trình con).

Chạy riêng:  python a03s_soak_chart.py
Output:      soak_chart.png (cùng thư mục)
"""

from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

here = Path(__file__).resolve().parent

rows = []
with open(here / "soak_log.csv", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        rows.append({"t_rel": float(r["t_rel"]), "frame_idx": int(r["frame_idx"] or 0),
                     "brightness": float(r["brightness"]), "contrast": float(r["contrast"]),
                     "sharpness": float(r["sharpness"])})

events = []
ev_file = here / "soak_events.json"
if ev_file.exists():
    events = json.loads(ev_file.read_text(encoding="utf-8")).get("events", [])

BIN_S = 10.0
fps_bin: dict[int, list[int]] = {}
for r in rows:
    fps_bin.setdefault(int(r["t_rel"] // BIN_S), []).append(r["frame_idx"])
fps_series: dict[int, float] = {}
prev_last = None
for k in sorted(fps_bin):
    idxs = fps_bin[k]
    if prev_last is not None and idxs:
        fps_series[k] = round((idxs[-1] - prev_last) / BIN_S, 1)
    if idxs:
        prev_last = idxs[-1]

t = [r["t_rel"] for r in rows]
br = [r["brightness"] for r in rows]
sh = [r["sharpness"] for r in rows]
fps_vals = list(fps_series.values())

fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
axes[0].plot([k * BIN_S for k in fps_series], list(fps_series.values()), "-o", ms=3)
axes[0].axhline(25, color="r", ls="--", lw=1, label="ngưỡng 25 fps")
axes[0].set_ylabel("fps / cửa sổ 10s")
axes[0].legend()
axes[1].plot(t, br, lw=1, color="tab:green")
axes[1].set_ylabel("Độ sáng (0-255)")
axes[2].plot(t, sh, lw=1, color="tab:red")
axes[2].set_ylabel("Độ nét (var Laplacian)")
axes[2].set_xlabel("Thời gian (s)")
for ev in events:
    for ax in axes:
        ax.axvline(ev["t_rel"], color="orange", alpha=0.35, lw=0.8)

sub = f"TB {statistics.mean(fps_vals):.1f} fps, min {min(fps_vals):.1f}" if fps_vals else "n/a"
fig.suptitle(f"Soak test A03s {t[-1] if t else 0:.0f}s — {len(rows)} mẫu, "
             f"{len(events)} sự kiện — FPS {sub}")
fig.tight_layout()
fig.savefig(here / "soak_chart.png", dpi=110)
print("saved soak_chart.png")
