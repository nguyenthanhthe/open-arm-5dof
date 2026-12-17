"""Render illustrative exploded views in each joint's own coordinate frame."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh as tm
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import generate_mini_model as g
import simulate_mini_model as sim

out = Path(__file__).resolve().parents[2] / "docs" / "mini_model_images"
out.mkdir(exist_ok=True)
parts = sim.load_parts()
tfs = sim.fk(sim.HOME)
for i in range(1, 7):
    fig = plt.figure(figsize=(13, 8), facecolor="white")
    ax = fig.add_subplot(111, projection="3d")
    seat = tfs[f"P{i}"]
    inv = np.linalg.inv(seat)
    parent = parts[f"L{i-1}"].copy().apply_transform(inv @ tfs[f"L{i-1}"])
    child = parts[f"L{i}"].copy().apply_transform(inv @ tfs[f"L{i}"])
    # Exploded distance is a visual convention, not an assembled dimension.
    child.apply_translation([0, 0, 26])
    body = g.mesh(g.disk(8.51, -10, 0) + g.box(-7.6, 7.6, -11.55, -4, -3.3, -1.55))
    body.apply_translation([0, 0, -14])
    thread = g.mesh(g.disk(3.5, -1, 6.6)).apply_translation([0, 0, -14])
    shaft = parts[f"S{i}"].copy().apply_translation([0, 0, -14])
    washer = g.mesh(g.disk(6.5, 0, .5) - g.disk(3.7, -1, 1)).apply_translation([0, 0, 7])
    nut = g.mesh(g.disk(11/np.sqrt(3), 0, 2.5, n=6) - g.disk(3.7, -1, 3)).apply_translation([0, 0, 14])
    objects = [(parent,"#b6bec4"),(body,"#3974b5"),(thread,"#9aa6b2"),
               (shaft,"#e2aa2b"),(washer,"#5bab73"),(nut,"#ce5e66"),(child,"#f28b25")]
    for m, color in objects:
        ax.add_collection3d(Poly3DCollection(m.vertices[m.faces], facecolor=color, edgecolor="none", alpha=.96))
    for x, color in [(-5.12,"#272b30"),(0,"#eec340"),(5.12,"#d94343")]:
        ax.plot([x,x,x*.6],[-9,-22,-37],[-16,-18,-23], color=color, linewidth=3)
    ax.plot([0,0],[0,0],[-30,50], color="#555555", linestyle="--", linewidth=1)
    ax.set_xlim(-30,30); ax.set_ylim(-42,18); ax.set_zlim(-30,50)
    ax.set_box_aspect((60,60,80))
    ax.view_init(elev=20,azim=-55)
    ax.set_axis_off()
    ax.set_title(f"J{i}  |  Khớp giữa chi tiết {i:02} và {i+1:02}",fontsize=19,weight="bold")
    fig.text(.08,.14,"Xám  tấm gắn",color="#4c5258",fontsize=13,weight="bold")
    fig.text(.08,.10,"Xanh  thân WH148",color="#3974b5",fontsize=13,weight="bold")
    fig.text(.08,.06,"Đỏ / vàng / đen  dây minh họa",fontsize=12)
    fig.text(.57,.14,"Xanh lá  long đen  •  Đỏ hồng  đai ốc",fontsize=12)
    fig.text(.57,.10,"Vàng  trục  •  Cam  khâu ép lên trục",fontsize=12)
    fig.text(.57,.06,"Tách dọc trục để dễ nhìn, không theo tỷ lệ lắp",fontsize=11)
    fig.savefig(out/f"tach_roi_j{i}.png",dpi=170,bbox_inches="tight")
    plt.close(fig)
