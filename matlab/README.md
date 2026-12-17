# MATLAB Package — `open_arm_5dof`

Thư mục này chứa mô hình động học trên MATLAB cho cánh tay robot 5 bậc tự do `open_arm_5dof`.

## Thành phần

- [`open_arm_5dof_kinematics.m`](open_arm_5dof_kinematics.m): Động học thuận (`fk`, `fkT`), động học nghịch giải tích (`ik`), tham số CAD (`params`) khớp với `cad/params.json`, và bộ tự kiểm thử + xuất đồ thị (`test`).
- [`ket_qua_open_arm/`](ket_qua_open_arm/): Đồ thị vùng làm việc, tư thế và quỹ đạo mẫu (`ket_qua.json`, `*.png`).

## Sử dụng nhanh

```matlab
P = open_arm_5dof_kinematics('params');
[p, pts] = open_arm_5dof_kinematics('fk', [0 0 0 0 0]);
[q, ok] = open_arm_5dof_kinematics('ik', [0.20, 0.05, 0], pi, 0);
open_arm_5dof_kinematics('test', 'ket_qua_open_arm');
```
