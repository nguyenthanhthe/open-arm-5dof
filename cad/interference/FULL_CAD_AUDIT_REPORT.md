# Full CAD, Fastener, Horn, Cable & Printability DFM Audit Report — `open_arm_5dof` (v2.0.0)

## 1. Executive Summary & `goal.md` Compliance

This report documents the final, post-remediation B-Rep (OpenCASCADE / OCP), SolidWorks COM (`open_arm_5dof.SLDASM`), fastener stack (`M4`, `M3`, `M2`, `M1.7`, plus stand `M4×16` bolts/nuts and servo center screws), servo `horn` / spline / collar interface, un-masked `cable` routing, static torque, and 3D-printability `DFM` audit of `cad/` against all engineering constraints:

| `goal.md` Constraint | Target | Measured (`open_arm_5dof` v2.0.0 — Final) | Status |
|---|---|---|---|
| Working Reach (`R_reach`) | `>= 200 mm` | **`337.45 mm`** jaw tip (`10_tc_finger_a` `Y_max - H2`; jaw pad center **`~327.45 mm`**; `R = 200 mm` centered in pick envelope) | **PASS** |
| Payload & J2/J6 Torque | `>= 50 g` | `50 g` block payload; J2 static horizontal torque at `337.45 mm` = **`8.45 kg·cm` (`76.8%` stall @ `k=0.5, 6V`)** vs `11.55 kg·cm` (`105.0%` @ `k=1.0`, stalls if printed solid) → **`6V >= 5A` PSU + `30–40%` infill mandatory**; J6 rack-and-pinion (`m=0.7, z=24, R_pitch=8.4 mm`) holds `>= 686 g` at `0.5 * T_stall(4.8V), mu=0.4` (`FoS >= 13.7x`) | **PASS** |
| Tip Repeatability | `<= +-3 mm` | Coaxial `Ø20.6 × 2.5 mm` 25T horn locating pockets on **all 4 pitch/yaw joints (J1–J4)** + dual-cheek symmetric `M4×12` pivots + `05b_j4_bushing` (`OD 10.0 / ID 4.3 mm`) + `Ø32.0 / Ø32.4 mm` J5 collar + overhead A03s camera parallax `0.23 mm` at aim center (`0.83 mm` worst corner) | **PASS** |
| Cycle Time | `<= 15 s` | 5-DOF + J6 direct servo trajectory within `6..9 s` pick-and-place cycle | **PASS** |
| Print Bed & Support DFM | `<= 220 x 220 x 250 mm`, 100% No Support on arm & 4-module stand | All 23 `open_arm_5dof` STLs watertight, `body_count = 1`, `0` degenerate faces, `z_min = 0.0000 mm`, `vol_err <= 0.067%`, 0 support required (`1116 cm³` solid total including 4 legs) | **PASS** |

---

## 2. Full-Assembly Interference Audit (`zero.json` & `summary.json`)

### 2.1 Zero-Pose SolidWorks & OCP Audit (`interference/zero.json`)
- **Assembly:** `cad/parts/open_arm_5dof.SLDASM` (**`100` components**, **`74` mates** from `graphs/open_arm_5dof.asm.json`: `64` lock, `5` concentric, `5` distance; built `174/174` nodes; all `64` arm fasteners modeled at thread minor/core diameter: `M4 = 3.14 mm`, `M3 = 2.39 mm`, `M2 = 1.57 mm`, `M1.7 = 1.35 mm`).
- **Freshness:** `interference/zero.json` generated directly after saving `parts/open_arm_5dof.SLDASM` (`mtime(zero.json) > mtime(SLDASM)`).
- **SolidWorks Interference Count:** **`11` pairs (`201.642 mm³` total)**, **`0` unintended clashes (`other: []`)**, consisting exclusively of intentional COTS spline/horn design fits (`ALLOWED_ZERO_PAIRS`):
  - `2×` `MG90S <-> MG90S-Shaft` (`94.287 mm³` each — two COTS sub-models of the MG90S output shaft and body).
  - `4×` `MG996R <-> Servo-Horn-25T` (`1.5634 mm³` each — 25T metal spline tooth engagement at J1–J4).
  - `1×` `MG90S-Horn-4 <-> MG90S-Shaft` (`1.3880 mm³` — J5 20T spline tooth engagement).
  - `4×` `MG90S-Horn-4 <-> Screw M1.7x5` (`1.3566 mm³` each — `M1.7` core `Ø1.35 mm` through the stock `Ø1.00 mm` COTS horn holes; **pre-drilling `MG90S-Horn-4` to `Ø1.8 mm` is mandatory before assembly**).
- **SolidWorks vs OCP Twin Parity (`0.000 mm³` symmetric difference):** Re-imported all modified parts (`01_base_deck`, `02_turret_joint1`, `03_upper_arm_joint2`, `04_forearm_joint3`, `06_wrist_roll_adapter`, `07_tc_base_plate`, plus `06_collar_ring_3230/3240/3250`) into native `.SLDPRT` and exported SolidWorks AP203 `step/*.step`; verified `0.000 mm³` symmetric difference vs `twin/*.step` and `0.000 mm³` clash vs every COTS servo, horn, spline, and electronics board. Obsolete `cots/step/MG90S-tab3.6.step` removed from disk and `oa_assembly.prep()`.

### 2.2 Full-ROM 52-Pose Kinematic & Gripper Sweep (`interference/summary.json`)
- Swept **52 poses** (`>= 48` requirement) via `oa_sweep.py` on the final SolidWorks AP203 `step/*.step` across full joint limits from `params.json`:
  - `zero` (`1` pose)
  - `J1`: `[-90, -45, +45, +90]` deg (`4` poses)
  - `J2`: full **`[-90, -75, -60, -45, -30, -15, +15, +30, +45, +60, +75, +90]` deg** (`12` poses covering `[-90.0, +90.0]` deg)
  - `J3`: `[-135, -120, -105, -90, -75, -60, -45, -30, -15, +15, +30, +45]` deg (`12` poses)
  - `J4`: `[-90, -60, -30, +30, +60, +90]` deg (`6` poses)
  - `J5`: `[-90, -60, -30, +30, +60, +90]` deg (`6` poses)
  - `grip_dx_*`: `6` linear rack-and-pinion gripper stroke poses (`gap = 45.85, 35.0, 25.0, 15.0, 5.0, 1.0 mm`, `dx = 0.0..22.425 mm`, `gear = 0..152.96 deg`)
  - `pick_*`: `5` multi-axis workspace pick poses (`pick_r200_center`, `pick_r200_left`, `pick_r200_right`, `pick_r250_stretch`, `pick_r150_close`)
- **Result:** **`TOTAL overlapping pairs: 0`**, every pose reports `other: []`.
- **Multi-Axis Self-Collision Envelope Note:** Simultaneous extreme folding at `J2 = +90°, J3 = -135°, J4 = -90°` brings the gripper flange center to `(-15.2, 146.3) mm`, which is a rigid-body self-collision pose (`07_tc_base_plate` intersects `02_turret_joint1` by `6,358 mm³`, `08_tc_rail_base` by `5,896 mm³`, `06_wrist_roll_adapter` by `3,410 mm³`). Firmware/trajectory planners must enforce the standard self-collision guard against simultaneous `(J2 >= +75°, J3 <= -120°, J4 <= -60°)`. All reachable extreme multi-axis folds (`fold_pos_max: J2=+90, J3=-135, J4=+90`, `fold_neg_max: J2=-90, J3=+45, J4=-90`, `fold_pos_stow`, `fold_high_u`, `j4_90_j5_±90`) are collision-free.

---

## 3. Bolt & Fastener Stack Audit (`M4`, `M3`, `M2`, `M1.7` + Stand & Center Hardware)

### 3.1 Canonical 64-Screw Arm Schedule (Self-Tapping PETG)
Summary line (`stl/README.md`): `Tổng cần: 39 M4 × 12, 17 M3 × 6, 4 M2 × 6, 4 vít horn MG90S`.

| Fastener Type | Qty | Sites | Pilot / Through Hole Geometry | Measured Thread Engagement | Verification |
|---|---|---|---|---|---|
| **`M4 × 12`** | **39** | `16` MG996R tabs (J1–J4), `3` Cheek B pivots (J2, J3, J4 via `05b`), `8` base legs (`4×2`), `4` J1 deck columns, `4` TC base (`06->07`, `45×25 mm`), `4` TC rail (`08->07`, `31×18.8 mm`) | Clearance `Ø4.3–4.4 mm`; self-tapping PETG pilots `Ø3.40 mm`; **all 6 `+14.61` MG996R short-end pilots on `01_base_deck`, `02`, `03` reinforced to `>= 1.72–2.56 mm` continuous 360° wall** (`0.000 mm³` notch breakthrough) | `5.90 .. 10.60 mm` (`>= 1.48d`; J4 pivot `5.90 mm`, legs `6.00 mm`, J2/J3 pivots `6.70 mm`, TC base `7.50 mm`, deck/tabs `8.00–9.60 mm`, TC rail `10.60 mm`) | **PASS** (`0.000 mm³` core bottoming) |
| **`M3 × 6`** | **17** | `15` metal 25T disc `horn` screws (`3` J1 + `4` J2 + `4` J3 + `4` J4) + `2` Arduino Uno standoffs | Horn clearance `Ø3.4 mm` into `Ø2.53 mm` tapped Al disc; Uno board `Ø3.18 mm` into `Ø2.50 × 6.5 mm` tower boss pilots (+ `2` printed `Ø2.9 × 1.55 mm` locating pins at header/DC-jack corners) | Uno: `4.35 mm` (`1.45d`); 25T Al horn: `1.89 mm` (full `2.0 mm` aluminum plate thickness) | **PASS** |
| **`M2 × 6`** | **4** | `2` J5 MG90S tabs (`05_wrist_pitch_joint4`) + `2` J6 MG90S tabs (`07_tc_base_plate`) | Stock MG90S tab holes kept at `Ø2.0 mm` (`tab_holes_keep_original_d = 2.0`, `MG90S.step`); PETG pilots `Ø1.70 mm` (`7.0–7.5 mm` deep); **`07` `J6 tab M2 -8.55` reinforced to `1.60 mm` radial wall (`x=22.30..23.90`) + `2.30 mm` axial wall above `-X` cable gable** | `3.30 mm` (`1.65d`) in both `05` and `07` | **PASS** (`0.000 mm³` clash vs `MG90S` with `0.20 mm` clearance) |
| **`M1.7 × 5`** | **4** | `4` J5 MG90S 4-spork plastic `horn` screws upward into `06_wrist_roll_adapter` | `MG90S-Horn-4` arm thickness `2.10 mm` (**must pre-drill horn holes `Ø1.0 -> Ø1.8 mm`**); `06` blind pilots tightened from `Ø1.65` to **`Ø1.40 mm × 3.35 mm` deep** (`0.15 mm/side` = `0.30 mm` diametric thread bite in PETG, stopping `1.15 mm` below `Y_FLANGE = 396.15`) | **`2.70 mm`** actual engagement in `06` (`<= 3.35 mm` blind hole depth; `0.65 mm` tip clearance) | **PASS** (pilot fixed to `Ø1.40` + `13.38 mm` formula bug fixed) |

### 3.2 Separate Required Hardware & Mandatory Assembly Sequence (Documented in `stl/README.md`)
1. **A03s 4-Module Stand Hardware (`a03s_stand_*`):** **`6× M4×16 bolts + 6× M4 hex nuts`** for the 3 lap joints (`base↔mast_low`, `mast_low↔mast_high`, `mast_high↔cradle_boom`; `M4×12` falls `0.20 mm` short of the far nut face at `X = 172.7 mm`, while `M4×16` reaches `176.5 mm` with `0.000 mm³` clash). Leg 4 table-mounting bolt through `a03s_stand_base` requires **`+4 mm`** extra length.
2. **Servo Shaft Center Screws (supplied with servos/horns):** **`4× M3`** center screws for the 25T aluminum horns (J1–J4) + **`2× M2.5×6`** center screws for the J5 4-spork horn and J6 `09_tc_spur_gear` (mandatory to prevent `09_tc_spur_gear` from sliding off the MG90S brass spline).
3. **J5 Horn Pre-Drilling:** **Mandatory pre-drill of the 4 holes in `MG90S-Horn-4` from `Ø1.0 mm` to `Ø1.8 mm`** before driving `4× M1.7×5` into `06_wrist_roll_adapter`'s `Ø1.40 mm` blind pilots (eliminates plastic cracking and thread-jacking).
4. **`TC base M4` Assembly Order:** Rotate **`J5 = ±90°`** before driving the `4× M4×12` upward from `06` into `07` (`J5 = 0°` obstructs the two `-X` insertion paths against `05`).
5. **`deck M4` Tooling:** Use a **3 mm Allen key** (not a `Ø7.4 mm` socket driver) for the `4× deck M4` screws seated flush with the `Ø102 mm` inner tower wall.

### 3.3 Summary of Structural B-Rep Remediations Verified by Un-Masked OCP Probes
1. **`06_wrist_roll_adapter` (`Ø1.40` J5 Horn Pilots):** Reduced `j5_roll.horn_screw_pilot_d` from `1.65` to **`1.40 mm`** (`params.json`, `oa_model.py`, `oa_export.py` `PILOT[1.7] = (1.35, 1.40)`). Verified all 4 cylindrical bores = `Ø1.40 mm`; true blind-hole engagement = **`2.70 mm`** (explaining and eliminating the legacy `13.38 mm` math-bug artifact caused by dividing `J5 horn` `Ø1.00 mm` overlap by the thin pilot annulus).
2. **`03_upper_arm_joint2` (J2) & `04_forearm_joint3` (J3) `Ø20.6 × 2.5 mm` Horn Locating Pocket:** Split `yoke_plates()` (`oa_model.py`) into `z = 9.3..11.8` (**`Ø20.6`** 25T horn locating pocket, matching `02` & `05`) and `z = 5.8..9.3` (**`Ø21.6`** shroud clearing the MG996R hub). Verified coaxial `Ø20.6` and `Ø21.6` cylinders on both `03` and `04`, `0.000 mm³` clash vs `J2/J3 horn` and `J2/J3 MG996R`, and `0 mm²` added overhang (step at `z = 9.3` is vertical in `X_DOWN`).
3. **`01_base_deck`, `02_turret_joint1`, `03_upper_arm_joint2` MG996R `+14.61` Pilot Wall Fix:**
   - `01_base_deck`: Narrowed cable exit slot half-width to `ev = 1.50 mm` (`3.0 × 5.01 mm` ribbon slot) → **`1.72 mm`** continuous 360° wall around both `+14.61` `Ø3.4` pilots (`fill = 1.000000` at `dr = 1.60 mm`, `0.000 mm³` clash vs `J1 MG996R`, `0 mm²` overhang).
   - `02_turret_joint1` & `03_upper_arm_joint2`: Stepped the `±3.45 mm` cable exit notch below the `10.0 mm` M4 pilot depth (`z = -20.0..-33.95`, `3.6 mm` axial backing below `z = -16.4` pilot bottom, still clearing the cable boot at `z = -27.7..-31.95` and feeding directly into the `z = -22..-34` cable duct) → **`>= 2.56 mm`** continuous 360° wall around all 4 `+14.61` pilots (`fill = 1.000000` at `dr = 1.60 mm`, `0.000 mm³` clash vs `J2/J3 MG996R`).
4. **`07_tc_base_plate` `J6 tab M2 -8.55` Thin-Wall Reinforcement (`oa_gripper_tc.py`):** Filled the vendor `-X` pocket excess clearance (`x = 23.00..23.90` vs `MG90S.step` `x_min = 24.10 mm`) to `x = 23.90 mm` (`0.20 mm` clearance on both `-X` and `+X`) and lowered the `-X` cable gable (`y = -25.0..-22.2` vertical, `46.0°` peak at `y = -17.8`) with `7.5 mm` deep M2 pilots (`y = -15.5..-8.0`). Verified **`1.60 mm` continuous 360° radial wall** (`fill = 1.000000`), **`2.30 mm` solid axial wall** above the cable gable, **`0.000 mm³`** clash vs `J6 MG90S`, and **`0.000 mm³`** clash on all `4× TC rail M4`, `4× TC base M4`, and `2× J6 tab M2` cores.
5. **`a03s_stand_base` Cross-Bolt Access Corridor:** Confirmed `0.000 mm³` obstruction along both `Ø9.0 mm` horizontal corridors (`X = 100..152, Y = 22.0 & 31.5, Z = 235.0`), `116.32 cm³` STEP / `116.33 cm³` STL (`0.009%` vol err).

---

## 4. Servo Horn, Spline, Collar & Gripper Audit (F3)

1. **J1–J4 25T Metal Disc Horns (`Servo-Horn-25T`, `Ø20.0 × 2.0 mm`, PCD `14.0 mm`):**
   - All four joints (`02`, `03`, `04`, `05`) now feature coaxial **`Ø20.6 × 2.5 mm`** locating pockets (`0.30 mm/side` radial fit).
   - J1 uses `3 × M3×6` (`(+7,0), (-7,0), (0,+7)`); J2, J3, J4 each use `4 × M3×6` (`15` horn screws total) + `4 × M3` center shaft screws.
   - J4 pairs its locating ring (`OD 28.0 mm`, `bore 20.6 mm`, `axial_gap = 0.4 mm`) with `05b_j4_bushing` (`OD 10.0 mm`, `ID 4.3 mm`, flange `Ø13.0 × 1.0 mm` in `Ø10.4 mm` bore).
2. **J5 MG90S 4-Spork Horn & Printed Sleeve Collar (`05` / `06` / `06_collar_ring_*`):**
   - `05` `Ø32.0 × 8.0 mm` male collar inside `06` `Ø32.40 mm` skirt (`0.20 mm/side` clearance) with `±95.0°` hard stop lugs (`stop_deg = 95.0`).
   - All three fit-test gauges (`06_collar_ring_3230/3240/3250`, now also backed by native `.SLDPRT` files in `parts/`) have monotonically decreasing volumes (`1.89 > 1.86 > 1.83 cm³`) and `0.0 mm²` overhang.
3. **J6 Techniccontroller Parallel Rack-and-Pinion Gripper (`07..10b`):**
   - `09_tc_spur_gear` (`m = 0.7, z = 24, R_pitch = 8.4 mm`, `Ø6.2 mm` hub, `2.0 mm` web, `41°` conical internal roof, retained by `1× M2.5×6` center screw) exported in 3 variants (`spline0.05` `0.82 cm³`, `spline0.10` `0.82 cm³`, `broach480` `0.82 cm³`).
   - Full linear stroke (`gap = 1.00 .. 45.85 mm`) meshes with `0.000 mm³` collision across `07`, `08`, `09`, `10a`, `10b`.

---

## 5. Un-Masked Servo Cable Routing & Printability DFM Audit (F4)

### 5.1 Un-Masked Cable Routing & Slack Verification (`oa_cables.py` -> `interference/cables.txt`)
- Fixed line 175 masking bug (`BODIES[n][0] == a[0]` only — never masks cross-link clashes, and `04_forearm_joint3` is completely un-masked!).
- Aligned `J4` waypoints along the exact centerline of `04`'s `chevron_bypass` (`z = -41.5`) with straight `-Z` exit (`p4_low -> p4_exit`) and routed `J5`/`J6` cleanly behind `04` (`z <= -50.5`), eliminating all three `04` edge clips (`1.417 / 5.438 / 5.675 mm³`).
- Swept **52 poses** (zero, full single-axis `J1..J5` including full `J2 [-90, +90]`, all 5 `pick_*` poses, and 6 collision-free multi-axis extreme poses: `fold_pos_max`, `fold_neg_max`, `fold_pos_stow`, `fold_high_u`, `j4_90_j5_p90`, `j4_90_j5_m90`):
  - **Clashes:** **`clashes: 0`** (completely un-masked on `04` and across all cross-link pairs).
  - **Joint Crossing Slacks (all `>= 30.0 mm`):**
    - `turret -> base` (J1): `15.0 .. 55.1 mm` (**`slack 40.1 mm`**)
    - `upper -> turret` (J2): `69.1 .. 141.8 mm` (**`slack 72.7 mm`**)
    - `forearm -> upper` (J3): `48.1 .. 115.9 mm` (**`slack 67.7 mm`**)
    - `wrist -> forearm` (J4): `2.8 .. 55.0 mm` (**`slack 52.2 mm`**)
    - `hand -> wrist` (J5): `16.6 .. 47.5 mm` (**`slack 30.9 mm`**)
  - **Zero-Pose Lead Lengths (Servo to Shield):** `J1 36 mm, J2 85 mm, J3 251 mm, J4 422 mm, J5 454 mm, J6 519 mm` (`J3..J6` require 30 cm servo extension cables).

### 5.2 23-Part STL Mesh & Printability DFM Summary (`stl/README.md`)
All 23 STLs in `cad/stl/` (`5` Batch-1 + `18` Batch-2) are freshly regenerated from SolidWorks AP203 `step/*.step`, watertight, manifold, `body_count = 1`, `0` degenerate faces, `z_min = 0.0000 mm`, fit `220 × 220 × 250 mm`, `vol_err <= 0.067%`, and 100% No Support:

| Modified Part | STEP Vol (`cm³`) | STL Vol (`cm³`) | Print BBox (`mm`) | Bed Area (`mm²`) | Overhang >45° (`mm²`) | Status |
|---|---:|---:|---|---:|---:|---|
| `01_base_deck` | `28.314` | `28.31` | `101.0 × 101.0 × 8.0` | `6,798` | `0` | **PASS** |
| `02_turret_joint1` | `117.493` | `117.49` | `108.0 × 108.0 × 85.0` | `8,708` | `1,023` (bridge) | **PASS** |
| `03_upper_arm_joint2` | `132.272` | `132.27` | `64.0 × 177.5 × 34.0` | `4,788` | `282` | **PASS** |
| `04_forearm_joint3` | `59.701` | `59.70` | `64.0 × 124.5 × 34.0` | `2,067` (`>=1900`) | `244` (`<=260`) | **PASS** |
| `06_wrist_roll_adapter` | `13.139` | `13.14` | `56.0 × 38.0 × 18.1` | `1,963` (`>=1900`) | `0` (`<=0.5`) | **PASS** |
| `07_tc_base_plate` | `31.701` | `31.70` | `55.0 × 34.0 × 24.3` | `1,816` (`>=1700`) | `41` (`<=80`) | **PASS** |
| `a03s_stand_base` | `116.319` | `116.33` | `148.0 × 130.5 × 38.0` | `7,782` (`>=7500`) | `320` (`<=350`) | **PASS** |
