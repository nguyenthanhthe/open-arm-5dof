"""Conservative full-range separation of leader parts, independent of table tests."""

import itertools
import json

import numpy as np
import trimesh as tm


def bounds(corners):
    return np.array([corners.min(axis=0), corners.max(axis=0)])


def turn(rect, lo, hi):
    # A linear projection attains its extrema at a box corner. Rotating each
    # corner traces a sinusoid; include both endpoints and every stationary point.
    xy = tm.bounds.corners(rect)[:, :2]
    angles = np.arctan2(xy[:, 1], xy[:, 0])
    radii = np.linalg.norm(xy, axis=1)
    out = rect.copy()
    for i in range(2):
        start = angles + np.deg2rad(lo) - i * np.pi / 2
        stop = angles + np.deg2rad(hi) - i * np.pi / 2
        values = np.cos([start, stop]) * radii
        out[:, i] = values.min(), values.max()
        for k in range(-3, 4):
            hits = (start <= k * np.pi) & (k * np.pi <= stop)
            if hits.any():
                r = radii[hits].max()
                if k % 2:
                    out[0, i] = min(out[0, i], -r)
                else:
                    out[1, i] = max(out[1, i], r)
    return out


def full_range(parts, fk, group_index, ordered, limits, mates, height, output):
    t = fk([0] * 6)
    # Express all solids in their rigid link frames at zero angles.
    links = [t[f"L{i}"] for i in range(7)]
    local = {
        k: tm.transform_points(m.vertices, np.linalg.inv(links[group_index(k)]) @ t[k])
        for k, m in parts.items()
    }
    boxes = {k: bounds(v) for k, v in local.items()}
    # Child link to parent at zero. Rotation around child Z commutes with the
    # hub's Z offset. Cancel yaw by enclosing stationary parts in a cylinder.
    steps = [np.linalg.inv(a) @ b for a, b in itertools.pairwise(links)]

    def check(a, b, left, radial):
        start, end = group_index(a), group_index(b)
        best = -np.inf
        for pivot in range(start, end + 1):
            right = boxes[b]
            for i in reversed(range(pivot, end)):
                if i > 0:
                    right = turn(right, *limits[i])
                right = bounds(tm.transform_points(tm.bounds.corners(right), steps[i]))
            gap = np.maximum(left[0] - right[1], right[0] - left[1])
            if start == 0 and end > 0:
                rmin = np.linalg.norm(
                    np.maximum(0, np.maximum(right[0, :2], -right[1, :2]))
                )
                return max(gap[2], rmin - radial)
            best = max(best, gap.max())
            if best > 1 or pivot == end:
                break
            # Compare in another joint frame if world-aligned boxes are inconclusive.
            left = bounds(
                tm.transform_points(
                    tm.bounds.corners(left), np.linalg.inv(steps[pivot])
                )
            )
            lo, hi = limits[pivot]
            left = turn(left, -hi, -lo)
        return best

    result = {}
    for u, v in itertools.combinations(parts, 2):
        a, b = ordered(u, v)
        if (a, b) in mates:
            continue
        # Partition the base and turret by triangles to separate the elevated
        # overhangs from the wider foot/disc. Never clip a triangle.
        triangles = local[a][parts[a].faces]
        levels = {"L0": 5.01, "L1": 12.01}
        groups = [triangles]
        if a in levels:
            mask = triangles[:, :, 2].max(axis=1) <= levels[a]
            groups = [triangles[mask], triangles[~mask]]
        distances = []
        for group in groups:
            points = group.reshape(-1, 3)
            r = np.linalg.norm(points[:, :2], axis=1).max()
            distances.append(check(a, b, bounds(points), r))
        d = min(distances)
        if d < 0.001:
            raise ValueError(("Separation inconclusive", a, b, d))
        result[a + "-" + b] = round(float(d), 5)
    # A tabletop is an external obstacle. Reuse the base cylinder argument
    # for an optional support below z=0. For any rotating pitch in the official
    # shoulder range, the J3 axis is at least H above the base (cos q2 >= 0).
    if limits[1][0] < -90 or limits[1][1] > 90:
        raise ValueError("Shoulder no longer bounded above its horizontal plane")
    seats = np.array([t[f"S{i}"][:3, 3] for i in range(1, 7)])
    floor = {}
    supported = {}
    for k, m in parts.items():
        i = group_index(k)
        if i <= 1:
            # The only motion of these groups is yaw.
            floor[k] = float(tm.transform_points(m.vertices, t[k])[:, 2].min())
        else:
            # Origin of J2 and J3 are both at or above H. Bound the rest
            # by the sum of successive seat distances and final vertex radius.
            start = min(2, i - 1)
            length = np.linalg.norm(np.diff(seats[start:i], axis=0), axis=1).sum()
            r = np.linalg.norm(
                tm.transform_points(m.vertices, t[k]) - seats[i - 1], axis=1
            ).max()
            floor[k] = float(height - length - r)
        # A part below the foot can only pass the L0 check by radial separation.
        if k != "L0":
            # Include a top allowance for low-profile M4 fasteners and washers.
            # P1 is fixed in the opening, so use its actual Z directly.
            left = np.array([[-45.0, -45.0, -110.0], [45.0, 45.0, 8.0]])
            d = max(floor[k] - 8, check("L0", k, left, 45.0))
            if d <= 0:
                raise ValueError(("Riser", k, d))
            supported[k] = float(d)
    if min(floor.values()) <= -110:
        raise ValueError("Insufficient riser height")
    q = [0, -90, -90, 0, 0, 90]
    tf = fk(q)
    low = min(
        float((m.vertices @ tf[k][2, :3] + tf[k][2, 3]).min()) for k, m in parts.items()
    )
    report = {
        "pair_lower_bounds_mm": result,
        "z_lower_bounds_mm": floor,
        "support_lower_bounds_mm": supported,
        "optional_riser_radius_mm": 45,
        "optional_riser_height_mm": 110,
        "table_bound_with_riser_mm": 110 + min(floor.values()),
        "flat_table_counterexample": {"angles_deg": q, "min_z_mm": low},
    }
    (output / "range_bounds.json").write_text(json.dumps(report, indent=2))
    print("Free pairs", len(result), "lower bound", min(result.values()), "mm")
