import json
import math
import os
import subprocess
import ezdxf
from ezdxf.enums import TextEntityAlignment

s2 = 1.0 / math.sqrt(2.0)

# 2D Side profile points on YZ plane
pts = [
    [0.0, 0.0],
    [90.0, 0.0],
    [90.0, 10.0],
    [65.0, 10.0],
    [80.0, 85.0],
    [75.0, 95.0],
    [35.0, 55.0],
    [27.9289, 62.0711],
    [36.4142, 70.5563],
    [33.5858, 73.3848],
    [19.4437, 59.2426],
    [18.0, 10.0],
    [0.0, 10.0]
]

from pathlib import Path

HERE = Path(__file__).resolve().parent
out_dir = str(HERE)
os.makedirs(out_dir, exist_ok=True)

# Mimosa L3 (path traversal): khoá mọi output vào đúng gốc repo open-arm-5dof
_REPO_ROOT = os.path.normcase(os.path.realpath(str(HERE.parents[2])))
try:
    _contained = _REPO_ROOT == os.path.commonpath(
        [_REPO_ROOT, os.path.normcase(os.path.realpath(out_dir))])
except ValueError:  # khác ổ đĩa — chắc chắn không nằm trong repo
    _contained = False
if not _contained:
    raise SystemExit("refusing outputs outside the repository")

# Build the SolidCraft batch script
script = {
    "commands": [
        # Step 1 & 2: Primary side-profile sketch and 80 mm extrusion
        {
            "command": "sketch.create",
            "params": {"plane": "YZ", "name": "SideProfileSketch"}
        },
        {
            "command": "sketch.line",
            "params": {"points": pts, "closed": True}
        },
        {
            "command": "sketch.finish",
            "params": {}
        },
        {
            "command": "solid.extrude",
            "params": {
                "distance": 80.0,
                "operation": "new_body",
                "name": "MainCradleBody"
            }
        },
        # Step 3: Fastener Counterbore Holes (2 x M4 DIN 912 / ISO 4762 spaced 60 mm apart)
        {
            "command": "solid.hole",
            "params": {
                "position": [40.0, 10.0, 10.0],
                "clearance": "M4",
                "head": "ISO 4762",
                "type": "counterbore",
                "depth": 10.0,
                "name": "FrontM4ClampingHole"
            }
        },
        {
            "command": "solid.hole",
            "params": {
                "position": [40.0, 70.0, 10.0],
                "clearance": "M4",
                "head": "ISO 4762",
                "type": "counterbore",
                "depth": 10.0,
                "name": "RearM4ClampingHole"
            }
        },
        # Step 4: Camera & Heat Dissipation Relief (50 x 35 mm window on 45° backrest)
        {
            "command": "sketch.create",
            "params": {
                "plane": {
                    "origin": [0.0, 35.0, 55.0],
                    "x_dir": [1.0, 0.0, 0.0],
                    "y_dir": [0.0, s2, s2]
                },
                "name": "CameraReliefSketch"
            }
        },
        {
            "command": "sketch.rectangle.rounded",
            "params": {
                "p0": [6.0, 6.0],
                "p1": [41.0, 51.0],
                "radius": 3.0
            }
        },
        {
            "command": "sketch.finish",
            "params": {}
        },
        {
            "command": "solid.extrude",
            "params": {
                "distance": -30.0,
                "operation": "cut",
                "name": "CameraWindowCut"
            }
        },
        # Step 5: Corner Fillets (2.0 mm on 4 base vertical corners)
        {
            "command": "solid.fillet",
            "params": {
                "edges": [
                    [0.0, 0.0, 5.0],
                    [80.0, 0.0, 5.0],
                    [0.0, 90.0, 5.0],
                    [80.0, 90.0, 5.0]
                ],
                "radius": 2.0,
                "name": "BaseCornerFillets"
            }
        }
    ]
}

script_path = os.path.join(out_dir, "phone_stand_a03s.json")
Path(script_path).write_text(json.dumps(script, indent=2), encoding="utf-8")

print(f"Generated SolidCraft command script: {script_path}")

# Run SolidCraft CLI to export STL, STEP, and SC
cli_path = r"D:\Project\solidcraft\target\release\solidcraft-cli.exe"
stl_path = os.path.join(out_dir, "phone_stand_a03s.stl")
step_path = os.path.join(out_dir, "phone_stand_a03s.step")
sc_path = os.path.join(out_dir, "phone_stand_a03s.sc")

run_cmd = [
    cli_path, "run", script_path,
    "--out", stl_path,
    "--out", step_path,
    "--save", sc_path
]

res = subprocess.run(run_cmd, capture_output=True, text=True)
if res.returncode != 0:
    print("SolidCraft Run Failed:", res.stderr)
    exit(1)

model_data = json.loads(res.stdout)
body = model_data["bodies"][0]
print("SolidCraft Run Success!")
print(f"  Body Count: {model_data['body_count']}")
print(f"  Closed/Watertight: {body['closed']}")
print(f"  Volume: {body['volume_mm3']:.2f} mm3")
print(f"  Surface Area: {body['area_mm2']:.2f} mm2")
print(f"  Bounding Box: {body['bbox']}")

# Step 6: Render High-Resolution Snapshots
views = ["iso", "front", "top", "right", "left"]
for v in views:
    img_path = os.path.join(out_dir, f"phone_stand_a03s_{v}.png")
    snap_cmd = [
        cli_path, "snapshot", script_path,
        "--out", img_path,
        "--view", v,
        "--width", "1280",
        "--height", "800"
    ]
    snap_res = subprocess.run(snap_cmd, capture_output=True, text=True)
    if snap_res.returncode == 0:
        print(f"  Snapshot rendered: {v} -> {img_path}")
    else:
        print(f"  Snapshot {v} warning:", snap_res.stderr)

# Step 7: Export 2D Orthographic DXF Views using ezdxf
dxf_path = os.path.join(out_dir, "phone_stand_a03s.dxf")
doc = ezdxf.new(dxfversion="R2010")
msp = doc.modelspace()

# Create layers
doc.layers.add("OUTLINE", color=7)       # White/Black solid
doc.layers.add("HIDDEN", color=8, linetype="DASHED") # Grey dashed
doc.layers.add("CENTER", color=1, linetype="CENTER") # Red center
doc.layers.add("DIMENSION", color=3)     # Green
doc.layers.add("TITLEBLOCK", color=4)    # Cyan

# Layout view centers (Sheet A3 Landscape or wide layout)
# Front View (seen from front Y=0): Width=80 mm, Height=95 mm at (150, 80)
# Top View (seen from top Z=95): Width=80 mm, Depth=90 mm at (150, 240)
# Right Side View (seen from right X=80): Depth=90 mm, Height=95 mm at (300, 80)
# Isometric Projection at (300, 240)

# Draw Front View (X vs Z)
fx0, fz0 = 100.0, 50.0
# Base plate 80 x 10
msp.add_lwpolyline([(fx0, fz0), (fx0+80, fz0), (fx0+80, fz0+10), (fx0, fz0+10)], close=True, dxfattribs={"layer": "OUTLINE"})
# Backrest top 80 x 95
msp.add_lwpolyline([(fx0, fz0+10), (fx0+80, fz0+10), (fx0+80, fz0+95), (fx0, fz0+95)], close=True, dxfattribs={"layer": "OUTLINE"})
# Camera cutout 35 x 45 at X=6..41
msp.add_lwpolyline([(fx0+6, fz0+45), (fx0+41, fz0+45), (fx0+41, fz0+90), (fx0+6, fz0+90)], close=True, dxfattribs={"layer": "OUTLINE"})
# Front Lip top at Z=73.4
msp.add_line((fx0, fz0+73.4), (fx0+80, fz0+73.4), dxfattribs={"layer": "OUTLINE"})
# M4 Holes centerlines
msp.add_line((fx0+40, fz0-5), (fx0+40, fz0+15), dxfattribs={"layer": "CENTER"})

# Draw Right Side View (Y vs Z)
rx0, rz0 = 240.0, 50.0
side_poly = [(rx0 + p[0], rz0 + p[1]) for p in pts]
msp.add_lwpolyline(side_poly, close=True, dxfattribs={"layer": "OUTLINE"})
# Camera window dashed hidden lines through backrest
msp.add_line((rx0+35, rz0+55), (rx0+20, rz0+40), dxfattribs={"layer": "HIDDEN"})
msp.add_line((rx0+70, rz0+90), (rx0+55, rz0+75), dxfattribs={"layer": "HIDDEN"})
# M4 hole centerlines
msp.add_line((rx0+10, rz0-5), (rx0+10, rz0+15), dxfattribs={"layer": "CENTER"})
msp.add_line((rx0+70, rz0-5), (rx0+70, rz0+15), dxfattribs={"layer": "CENTER"})

# Draw Top View (X vs Y)
tx0, ty0 = 100.0, 180.0
# Base boundary 80 x 90
msp.add_lwpolyline([(tx0, ty0), (tx0+80, ty0), (tx0+80, ty0+90), (tx0, ty0+90)], close=True, dxfattribs={"layer": "OUTLINE"})
# Front M4 Hole
msp.add_circle((tx0+40, ty0+10), radius=4.0, dxfattribs={"layer": "OUTLINE"}) # Counterbore
msp.add_circle((tx0+40, ty0+10), radius=2.25, dxfattribs={"layer": "OUTLINE"}) # Clearance
# Rear M4 Hole
msp.add_circle((tx0+40, ty0+70), radius=4.0, dxfattribs={"layer": "OUTLINE"})
msp.add_circle((tx0+40, ty0+70), radius=2.25, dxfattribs={"layer": "OUTLINE"})
# Centerline between M4 holes
msp.add_line((tx0+40, ty0), (tx0+40, ty0+90), dxfattribs={"layer": "CENTER"})
# Camera cutout in top view
msp.add_lwpolyline([(tx0+6, ty0+40), (tx0+41, ty0+40), (tx0+41, ty0+75), (tx0+6, ty0+75)], close=True, dxfattribs={"layer": "OUTLINE"})

# Title block & Annotations
msp.add_text("GALAXY A03s 3D-PRINTABLE PHONE STAND", height=4.5, dxfattribs={"layer": "TITLEBLOCK"}).set_placement((60, 20))
msp.add_text("Material: PLA/PETG | Infill: 15-20% | Layer: 0.2mm | Support: NONE", height=3.0, dxfattribs={"layer": "TITLEBLOCK"}).set_placement((60, 12))
msp.add_text("FRONT VIEW", height=3.5, dxfattribs={"layer": "TITLEBLOCK"}).set_placement((fx0+25, fz0-15))
msp.add_text("RIGHT SIDE VIEW", height=3.5, dxfattribs={"layer": "TITLEBLOCK"}).set_placement((rx0+20, rz0-15))
msp.add_text("TOP VIEW", height=3.5, dxfattribs={"layer": "TITLEBLOCK"}).set_placement((tx0+30, ty0-15))

# Dimensions
msp.add_text("80.0", height=3.0, dxfattribs={"layer": "DIMENSION"}).set_placement((fx0+35, fz0-8))
msp.add_text("90.0", height=3.0, dxfattribs={"layer": "DIMENSION"}).set_placement((rx0+40, rz0-8))
msp.add_text("95.0", height=3.0, dxfattribs={"layer": "DIMENSION"}).set_placement((fx0-12, fz0+45))
msp.add_text("M4 Pitch: 60.0", height=3.0, dxfattribs={"layer": "DIMENSION"}).set_placement((tx0+45, ty0+40))
msp.add_text("Tilt: 45 DEG", height=3.0, dxfattribs={"layer": "DIMENSION"}).set_placement((rx0+50, rz0+50))

doc.saveas(dxf_path)
print(f"  2D Orthographic DXF Drawing exported: {dxf_path}")
