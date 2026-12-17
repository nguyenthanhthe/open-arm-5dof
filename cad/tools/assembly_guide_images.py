"""Render assembly stages from the verified leader model."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import simulate_mini_model as sim

OUT = Path(__file__).resolve().parents[2] / "docs" / "mini_model_images"
OUT.mkdir(exist_ok=True)
parts = sim.load_parts()
tfs = sim.fk(sim.HOME)
for step in range(1, 7):
    fig = plt.figure(figsize=(10, 7), facecolor="white")
    ax = fig.add_subplot(projection="3d")
    selected = [f"L{i}" for i in range(step + 1)] + [f"{p}{i}" for i in range(1, step + 1) for p in ("P", "S")]
    vertices = []
    for name in selected:
        m = parts[name].copy().apply_transform(tfs[name])
        vertices.append(m.vertices)
        color = "#f07c24" if name == f"L{step}" else ("#286cbe" if name == f"P{step}" else ("#e2b342" if name[0] == "S" else ("#92aec4" if name[0] == "P" else "#c5cdd2")))
        ax.add_collection3d(Poly3DCollection(m.vertices[m.faces], facecolor=color, edgecolor="none", alpha=1))
    pts = np.vstack(vertices)
    center = (pts.max(axis=0) + pts.min(axis=0))/2
    span = max((pts.max(axis=0)-pts.min(axis=0)).max(), 75)*0.58
    for setter, c in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), center):
        setter(c-span,c+span)
    ax.set_box_aspect((1,1,1))
    ax.view_init(elev=20, azim=-58)
    ax.set_axis_off()
    ax.set_title(f"Bước {step}  •  WH148 J{step} và chi tiết {step+1:02d}", fontsize=18, weight="bold")
    fig.text(.08,.06, "Xanh: cụm WH148 và đai ốc   •   Vàng: trục   •   Cam: chi tiết vừa lắp", fontsize=11)
    fig.savefig(OUT/f"buoc_{step}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
