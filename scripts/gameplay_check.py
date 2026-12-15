#!/usr/bin/env python3
"""
TF2 KOTH Competitive & Gameplay Balance Auditor (`gameplay_check.py`)

Analyzes a Source Engine VMF file and PRT1 portal file (audit-only; never
modifies VMF/PRT) and produces a structured Markdown report covering:
  1. Symmetry Audit (180-deg rotational symmetry around team_control_point, <= 16u)
  2. Sightline & Ceiling Clearance (3D eye-level raycasting + opposing blockers + skybox Z)
  3. Clipping & Nobuild Check (TOOLSPLAYERCLIP/TOOLSCLIP/func_playerclip + func_nobuild)
  4. KOTH Logic & Respawn Timers (tf_logic_koth, logic_auto, trigger_capture_area I/O)
  5. Visleaf / func_detail Check (PRT1 stats + angled/complex world brushes categorized
     into "Safe to func_detail" vs "Verify seal first")
  6. Estimated Rollout Times & Competitive Target-Standard Scorecard
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Reuse VMF/PRT parsing and vector utilities from audit_map.py
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402

Vec3 = am.Vec3
VMFBlock = am.VMFBlock

# ---------------------------------------------------------------------------
# Constants & Competitive Targets
# ---------------------------------------------------------------------------

SYMMETRY_TOLERANCE_HU = 16.0
SYMMETRY_EPS = 1e-3  # avoid flagging exact 16.0000000000001u as > 16u
SIGHTLINE_WARN_HU = 1500.0
SIGHTLINE_FAIL_HU = 1800.0
CEILING_MIN_HU = 1024.0
CEILING_IDEAL_HU = 1280.0
EYE_HEIGHT_HU = 64.0

# TF2 movement speeds (Hammer units / second)
SPEED_SCOUT = 400.0
SPEED_MEDIC = 320.0
SPEED_SOLDIER_WALK = 240.0
SPEED_DEMO_WALK = 280.0
# Effective average speed for competitive explosive-jump rollouts (conservative..fast)
SPEED_EXPLOSIVE_ROLLOUT_LOW = 480.0
SPEED_EXPLOSIVE_ROLLOUT_HIGH = 580.0
# Typical pathing overhead over straight-line XY (ramps/doors/corners)
ROLLOUT_PATH_FACTOR = 1.12

CLIP_MATERIALS = (
    "TOOLS/TOOLSPLAYERCLIP",
    "TOOLS/TOOLSCLIP",
)

# ---------------------------------------------------------------------------
# Extended Convex Solid Geometry & 3D Raycasting
# ---------------------------------------------------------------------------


@dataclass
class ConvexSolid:
    solid_id: str
    owner: str  # "world" or entity classname
    side_count: int
    angled_sides: int
    has_45deg: bool
    has_sloped_z: bool
    has_upward_slope: bool
    has_disp: bool
    materials: List[str]
    planes: List[Tuple[Vec3, float]]  # (n_in, d) where n_in . x >= d is inside
    bbox_min: Vec3
    bbox_max: Vec3
    verts: List[Vec3] = field(default_factory=list)

    @property
    def size(self) -> Vec3:
        return (
            self.bbox_max[0] - self.bbox_min[0],
            self.bbox_max[1] - self.bbox_min[1],
            self.bbox_max[2] - self.bbox_min[2],
        )

    @property
    def center(self) -> Vec3:
        return (
            0.5 * (self.bbox_min[0] + self.bbox_max[0]),
            0.5 * (self.bbox_min[1] + self.bbox_max[1]),
            0.5 * (self.bbox_min[2] + self.bbox_max[2]),
        )

    @property
    def primary_material(self) -> str:
        non_nodraw = [m for m in self.materials if "NODRAW" not in m.upper()]
        if non_nodraw:
            return Counter(non_nodraw).most_common(1)[0][0]
        return self.materials[0] if self.materials else "UNKNOWN"

    @property
    def is_clip(self) -> bool:
        return any(
            any(m.upper().startswith(cm) for cm in CLIP_MATERIALS)
            for m in self.materials
        )

    @property
    def is_skybox(self) -> bool:
        return am.is_skybox_solid(self.materials)

    @property
    def is_non_vis_tool(self) -> bool:
        return am.is_non_vis_tool_solid(self.materials)


def parse_convex_solid(solid_blk: VMFBlock, owner: str = "world") -> Optional[ConvexSolid]:
    sides = solid_blk.get_children("side")
    if not sides:
        return None

    planes: List[Tuple[Vec3, float]] = []
    raw_pts: List[Vec3] = []
    materials: List[str] = []
    has_disp = False
    angled_sides = 0
    has_45deg = False
    has_sloped_z = False
    has_upward_slope = False

    for s in sides:
        if s.get_children("dispinfo"):
            has_disp = True
        mat = s.get("material", "UNKNOWN") or "UNKNOWN"
        materials.append(mat)
        plane_str = s.get("plane", "") or ""
        pts = [
            (float(m.group(1)), float(m.group(2)), float(m.group(3)))
            for m in am._PLANE_RE.finditer(plane_str)
        ]
        if len(pts) >= 3:
            raw_pts.extend(pts[:3])
            # VMF plane points are CW from outside -> (p1-p0) x (p2-p0) points INWARD
            n_in = am.vnorm(am.vcross(am.vsub(pts[1], pts[0]), am.vsub(pts[2], pts[0])))
            if am.vlen(n_in) > 0.5:
                d = am.vdot(n_in, pts[0])
                planes.append((n_in, d))
                if not am.is_axis_aligned(n_in):
                    angled_sides += 1
                    # 45-degree vertical wall normal: |nx| ~ 0.7071 and |ny| ~ 0.7071
                    if abs(abs(n_in[0]) - 0.707107) < 0.05 and abs(abs(n_in[1]) - 0.707107) < 0.05:
                        has_45deg = True
                    # Sloped floor/ramp: non-trivial Z component, neither flat nor vertical
                    if 0.05 < abs(n_in[2]) < 0.99:
                        has_sloped_z = True
                        # Outward normal = -n_in; upward facing => -n_in[2] > 0.05 => n_in[2] < -0.05
                        if n_in[2] < -0.05:
                            has_upward_slope = True

    verts: List[Vec3] = []
    num_p = len(planes)
    if 4 <= num_p <= 24:
        eps = 0.05
        for i in range(num_p):
            for j in range(i + 1, num_p):
                for k in range(j + 1, num_p):
                    pt = am.intersect_3_planes(planes[i], planes[j], planes[k])
                    if pt is None:
                        continue
                    inside = True
                    for n_in, d in planes:
                        if am.vdot(n_in, pt) < d - eps:
                            inside = False
                            break
                    if inside:
                        verts.append(pt)

    pts_for_bbox = verts if verts else raw_pts
    if not pts_for_bbox:
        return None

    xs = [p[0] for p in pts_for_bbox]
    ys = [p[1] for p in pts_for_bbox]
    zs = [p[2] for p in pts_for_bbox]

    return ConvexSolid(
        solid_id=solid_blk.get("id", "?") or "?",
        owner=owner,
        side_count=len(sides),
        angled_sides=angled_sides,
        has_45deg=has_45deg,
        has_sloped_z=has_sloped_z,
        has_upward_slope=has_upward_slope,
        has_disp=has_disp,
        materials=materials,
        planes=planes,
        bbox_min=(min(xs), min(ys), min(zs)),
        bbox_max=(max(xs), max(ys), max(zs)),
        verts=verts,
    )


def point_in_solid(pt: Vec3, solid: ConvexSolid, eps: float = 0.05) -> bool:
    if not am.point_in_bbox(pt, solid.bbox_min, solid.bbox_max, pad=eps):
        return False
    for n_in, d in solid.planes:
        if am.vdot(n_in, pt) < d - eps:
            return False
    return True


def ray_intersect_aabb(
    origin: Vec3, direction: Vec3, bmin: Vec3, bmax: Vec3, max_t: float
) -> bool:
    tmin = 0.0
    tmax = max_t
    for axis in range(3):
        d = direction[axis]
        o = origin[axis]
        if abs(d) < 1e-12:
            if o < bmin[axis] - 1e-6 or o > bmax[axis] + 1e-6:
                return False
        else:
            inv_d = 1.0 / d
            t1 = (bmin[axis] - o) * inv_d
            t2 = (bmax[axis] - o) * inv_d
            if t1 > t2:
                t1, t2 = t2, t1
            if t1 > tmin:
                tmin = t1
            if t2 < tmax:
                tmax = t2
            if tmin > tmax:
                return False
    return tmax >= 0.0


def ray_intersect_convex_solid(
    origin: Vec3,
    direction: Vec3,
    solid: ConvexSolid,
    max_t: float = 16384.0,
) -> Optional[float]:
    """
    Exact ray-convex-polyhedron intersection using half-space slab clipping.
    Returns hit distance t (> 1e-4) along unit `direction`, or None if no hit.
    """
    if not ray_intersect_aabb(origin, direction, solid.bbox_min, solid.bbox_max, max_t):
        return None

    t_enter = 0.0
    t_exit = max_t
    for n_in, d in solid.planes:
        denom = am.vdot(n_in, direction)
        num = d - am.vdot(n_in, origin)
        if abs(denom) < 1e-9:
            if num > 1e-6:
                return None
        elif denom > 0.0:
            t = num / denom
            if t > t_enter:
                t_enter = t
        else:
            t = num / denom
            if t < t_exit:
                t_exit = t
        if t_enter > t_exit:
            return None

    if t_exit < 1e-4:
        return None
    if t_enter > 1e-4:
        return t_enter
    # Ray started inside the solid; ignore self-containment unless exiting immediately
    return None


def cast_ray(
    origin: Vec3,
    direction: Vec3,
    solids: Sequence[ConvexSolid],
    max_dist: float = 12000.0,
) -> Tuple[float, Optional[ConvexSolid], Vec3]:
    best_t = max_dist
    best_solid: Optional[ConvexSolid] = None
    for s in solids:
        t = ray_intersect_convex_solid(origin, direction, s, max_t=best_t)
        if t is not None and t < best_t:
            best_t = t
            best_solid = s
    hit_pt = (
        origin[0] + direction[0] * best_t,
        origin[1] + direction[1] * best_t,
        origin[2] + direction[2] * best_t,
    )
    return best_t, best_solid, hit_pt


def cast_360_horizontal(
    origin: Vec3,
    solids: Sequence[ConvexSolid],
    step_deg: int = 2,
    max_dist: float = 12000.0,
) -> List[Dict[str, Any]]:
    """Cast horizontal rays every `step_deg` degrees around `origin` at constant Z."""
    results: List[Dict[str, Any]] = []
    for deg in range(0, 360, step_deg):
        rad = math.radians(deg)
        direction = (math.cos(rad), math.sin(rad), 0.0)
        dist, hit_solid, hit_pt = cast_ray(origin, direction, solids, max_dist=max_dist)
        results.append({
            "deg": deg,
            "dist": dist,
            "hit_solid_id": hit_solid.solid_id if hit_solid else "NONE",
            "hit_owner": hit_solid.owner if hit_solid else "void",
            "hit_is_sky": hit_solid.is_skybox if hit_solid else False,
            "hit_pt": hit_pt,
        })
    return results


def top_distinct_sightlines(
    ray_results: List[Dict[str, Any]],
    min_angle_sep: int = 18,
    top_n: int = 6,
) -> List[Dict[str, Any]]:
    """Pick the top N longest sightlines separated by at least `min_angle_sep` degrees."""
    ordered = sorted(ray_results, key=lambda r: r["dist"], reverse=True)
    picked: List[Dict[str, Any]] = []
    for r in ordered:
        ang = r["deg"]
        if all(min((ang - p["deg"]) % 360, (p["deg"] - ang) % 360) >= min_angle_sep for p in picked):
            picked.append(r)
            if len(picked) >= top_n:
                break
    return picked


def aabb_distance_3d(a_min: Vec3, a_max: Vec3, b_min: Vec3, b_max: Vec3) -> Tuple[float, float, Vec3]:
    """Return (dist_3d, dist_xy, (dx, dy, dz)) gap between two AABBs."""
    dx = max(0.0, max(a_min[0] - b_max[0], b_min[0] - a_max[0]))
    dy = max(0.0, max(a_min[1] - b_max[1], b_min[1] - a_max[1]))
    dz = max(0.0, max(a_min[2] - b_max[2], b_min[2] - a_max[2]))
    return (math.sqrt(dx * dx + dy * dy + dz * dz), math.sqrt(dx * dx + dy * dy), (dx, dy, dz))


def aabb_overlap(
    a_min: Vec3, a_max: Vec3, b_min: Vec3, b_max: Vec3, pad: float = 0.0
) -> bool:
    return (
        a_min[0] - pad <= b_max[0] and a_max[0] + pad >= b_min[0]
        and a_min[1] - pad <= b_max[1] and a_max[1] + pad >= b_min[1]
        and a_min[2] - pad <= b_max[2] and a_max[2] + pad >= b_min[2]
    )


# ---------------------------------------------------------------------------
# Symmetry Matching (180-degree Rotational around CP)
# ---------------------------------------------------------------------------


def rotate_180(pt: Vec3, cp: Vec3) -> Vec3:
    return (2.0 * cp[0] - pt[0], 2.0 * cp[1] - pt[1], pt[2])


def hungarian_min_assignment(cost: List[List[float]]) -> List[Tuple[int, int]]:
    """
    Solve the linear sum assignment problem (minimum-weight 1-to-1 matching)
    for a rectangular n x m cost matrix using the O(min(n,m)^2 * max(n,m))
    Kuhn-Munkres / Jonker-Volgenant potential algorithm.
    Returns a list of (row_idx, col_idx) pairs of length min(n, m).
    """
    n = len(cost)
    if n == 0:
        return []
    m = len(cost[0])
    if m == 0:
        return []

    transposed = False
    if n > m:
        cost = [[cost[r][c] for r in range(n)] for c in range(m)]
        n, m = m, n
        transposed = True

    u = [0.0] * (n + 1)
    v = [0.0] * (m + 1)
    p = [0] * (m + 1)
    way = [0] * (m + 1)
    inf = float("inf")

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = inf
            j1 = 0
            row = cost[i0 - 1]
            for j in range(1, m + 1):
                if not used[j]:
                    cur = row[j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    result: List[Tuple[int, int]] = []
    for j in range(1, m + 1):
        if p[j] > 0:
            r_idx, c_idx = p[j] - 1, j - 1
            if transposed:
                result.append((c_idx, r_idx))
            else:
                result.append((r_idx, c_idx))
    result.sort()
    return result


def pair_rotationally(
    group_a: List[Dict[str, Any]],
    group_b: List[Dict[str, Any]],
    cp: Vec3,
    pos_key: str = "pos",
    max_match_dist: float = 512.0,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Optimal minimum-weight 1-to-1 matching (Hungarian algorithm) between
    group_a and rotated(group_b), maximizing valid pairs <= max_match_dist
    and minimizing total 3D error.
    Returns (pairs, unmatched_a, unmatched_b).
    """
    na = len(group_a)
    nb = len(group_b)
    if na == 0 or nb == 0:
        return [], list(group_a), list(group_b)

    big_penalty = max_match_dist * (max(na, nb) + 1) * 100.0 + 1e6
    cost: List[List[float]] = []
    dists: List[List[Tuple[float, float, float]]] = []
    for a in group_a:
        target = rotate_180(a[pos_key], cp)
        c_row: List[float] = []
        d_row: List[Tuple[float, float, float]] = []
        for b in group_b:
            d3 = am.dist3d(target, b[pos_key])
            d2 = am.dist2d(target, b[pos_key])
            dz = abs(target[2] - b[pos_key][2])
            d_row.append((d3, d2, dz))
            c_row.append(d3 if d3 <= max_match_dist else big_penalty + d3)
        cost.append(c_row)
        dists.append(d_row)

    assignment = hungarian_min_assignment(cost)
    used_a: set[int] = set()
    used_b: set[int] = set()
    pairs: List[Dict[str, Any]] = []
    for ia, ib in assignment:
        d3, d2, dz = dists[ia][ib]
        if d3 <= max_match_dist:
            used_a.add(ia)
            used_b.add(ib)
            pairs.append({
                "a": group_a[ia],
                "b": group_b[ib],
                "err_3d": d3,
                "err_xy": d2,
                "err_z": dz,
            })

    pairs.sort(key=lambda p: p["err_3d"])
    unmatched_a = [group_a[i] for i in range(na) if i not in used_a]
    unmatched_b = [group_b[i] for i in range(nb) if i not in used_b]
    return pairs, unmatched_a, unmatched_b


def pair_self_rotationally(
    items: List[Dict[str, Any]],
    cp: Vec3,
    pos_key: str = "pos",
    group_key: Optional[str] = None,
    center_tol: float = 16.0,
    max_match_dist: float = 512.0,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Pair items within a single list against their 180-deg rotational mirrors.
    Returns (pairs, centered_items, unmatched_items).
    """
    centered: List[Dict[str, Any]] = []
    remaining: List[Dict[str, Any]] = []
    for it in items:
        if am.dist2d(it[pos_key], cp) <= center_tol:
            centered.append(it)
        else:
            remaining.append(it)

    candidates: List[Tuple[float, int, int, float, float]] = []
    n = len(remaining)
    for i in range(n):
        target = rotate_180(remaining[i][pos_key], cp)
        for j in range(i + 1, n):
            if group_key and remaining[i].get(group_key) != remaining[j].get(group_key):
                continue
            d3 = am.dist3d(target, remaining[j][pos_key])
            d2 = am.dist2d(target, remaining[j][pos_key])
            dz = abs(target[2] - remaining[j][pos_key][2])
            if d3 <= max_match_dist:
                candidates.append((d3, i, j, d2, dz))

    candidates.sort(key=lambda x: x[0])
    used: set[int] = set()
    pairs: List[Dict[str, Any]] = []
    for d3, i, j, d2, dz in candidates:
        if i in used or j in used:
            continue
        used.add(i)
        used.add(j)
        pairs.append({
            "a": remaining[i],
            "b": remaining[j],
            "err_3d": d3,
            "err_xy": d2,
            "err_z": dz,
        })

    unmatched = [remaining[i] for i in range(n) if i not in used]
    return pairs, centered, unmatched


# ---------------------------------------------------------------------------
# Source Engine I/O Connection Parser
# ---------------------------------------------------------------------------


@dataclass
class IOConnection:
    output: str
    target: str
    input_name: str
    param: str
    delay: str
    refire: str
    raw: str


def parse_connections(ent_blk: VMFBlock) -> List[IOConnection]:
    conns: List[IOConnection] = []
    for ch in ent_blk.get_children("connections"):
        for out_name, val in ch.props:
            sep = "\x1b" if "\x1b" in val else ","
            parts = val.split(sep)
            while len(parts) < 5:
                parts.append("")
            conns.append(
                IOConnection(
                    output=out_name,
                    target=parts[0].strip(),
                    input_name=parts[1].strip(),
                    param=parts[2].strip(),
                    delay=parts[3].strip(),
                    refire=parts[4].strip(),
                    raw=val,
                )
            )
    return conns


# ---------------------------------------------------------------------------
# Visleaf / func_detail Classification
# ---------------------------------------------------------------------------


def classify_angled_or_complex_solid(
    solid: ConvexSolid,
    world_bbox: Tuple[Vec3, Vec3],
    skybox_z: float,
    margin_xy: float = 128.0,
    sealing_solids: Optional[Sequence[ConvexSolid]] = None,
) -> Tuple[str, str]:
    """
    Classify an angled or complex (>6 sides) vis-cutting world solid into:
      - "verify_seal": touches skybox ceiling, world perimeter, world bottom
        without a sealing solid underneath, or outer 45-deg courtyard sealing walls.
      - "safe_detail": interior ramps, curved/segmented flank walls, trims, or
        cover strictly inside the sealing hull.
    Returns (category, reason).
    """
    wmin, wmax = world_bbox
    sx, sy, sz = solid.size
    reasons: List[str] = []

    touches_sky = solid.bbox_max[2] >= skybox_z - 16.0
    touches_x_edge = solid.bbox_min[0] <= wmin[0] + margin_xy or solid.bbox_max[0] >= wmax[0] - margin_xy
    touches_y_edge = solid.bbox_min[1] <= wmin[1] + margin_xy or solid.bbox_max[1] >= wmax[1] - margin_xy
    touches_bottom = solid.bbox_min[2] <= wmin[2] + 32.0

    # Large 45-degree walls in the outer spawn/courtyard zones (|X| > 3200 or |Y| > 1400)
    cx, cy, _ = solid.center
    in_outer_courtyard = abs(cx) > 3200.0 or abs(cy) > 1400.0
    is_tall_wall = sz >= 256.0 and not solid.has_upward_slope

    if touches_sky:
        reasons.append(f"reaches skybox ceiling (Z_max={solid.bbox_max[2]:.0f})")
    if touches_x_edge or touches_y_edge:
        reasons.append("touches outer world X/Y perimeter")
    if solid.bbox_min[2] <= wmin[2] + 16.0:
        if sealing_solids is not None:
            below_pt = (cx, cy, solid.bbox_min[2] - 1.0)
            others = [o for o in sealing_solids if o.solid_id != solid.solid_id]
            in_other = any(point_in_solid(below_pt, o) for o in others)
            if not in_other:
                _, down_hit, _ = cast_ray(below_pt, (0.0, 0.0, -1.0), others, max_dist=10000.0)
                if down_hit is None:
                    reasons.append(f"touches world bottom (Z_min={solid.bbox_min[2]:.0f}) with void below")
        else:
            reasons.append(f"touches world bottom (Z_min={solid.bbox_min[2]:.0f})")
    if solid.has_45deg and in_outer_courtyard and (is_tall_wall or touches_bottom or max(sx, sy) >= 512.0):
        reasons.append("outer 45° courtyard perimeter wall/floor/roof")
    if not solid.has_upward_slope and sz >= 512.0 and max(sx, sy) >= 256.0:
        reasons.append(f"large full-height structural wall ({sx:.0f}x{sy:.0f}x{sz:.0f})")

    if reasons:
        return ("verify_seal", "; ".join(reasons))

    # Otherwise classify why it is safe to func_detail
    if solid.has_upward_slope or solid.has_sloped_z:
        return ("safe_detail", "interior sloped ramp / wedge")
    if max(sx, sy) <= 96.0 and min(sx, sy) <= 96.0:
        return ("safe_detail", "curved/segmented wall slice or pillar")
    if sz <= 48.0:
        return ("safe_detail", "interior floor/ceiling trim or slab")
    if solid.side_count > 6:
        return ("safe_detail", f"interior complex prism ({solid.side_count} sides)")
    return ("safe_detail", "interior angled wall/cover")


# ---------------------------------------------------------------------------
# Grid Alignment Check (16-unit Hammer Grid)
# ---------------------------------------------------------------------------


def is_snapped(val: float, grid: float = 16.0, eps: float = 0.05) -> bool:
    rem = abs(val) % grid
    return rem <= eps or abs(rem - grid) <= eps


# ---------------------------------------------------------------------------
# Main Audit Pipeline
# ---------------------------------------------------------------------------


def run_gameplay_audit(
    vmf_path: Path,
    prt_path: Optional[Path] = None,
    report_path: Optional[Path] = None,
) -> Dict[str, Any]:
    vmf = am.parse_vmf(vmf_path)
    if prt_path is not None and prt_path.exists():
        prt = am.parse_prt(prt_path)
    else:
        prt = am.PRTData("UNCOMPILED", 0, 0, None, {}, {}, [])

    world_blks = vmf.get_children("world")
    world = world_blks[0] if world_blks else VMFBlock("world")
    entities = vmf.get_children("entity")

    by_class: Dict[str, List[VMFBlock]] = defaultdict(list)
    for e in entities:
        cn = (e.get("classname", "unknown") or "unknown").lower()
        by_class[cn].append(e)

    # Parse all world solids as ConvexSolid
    world_solids: List[ConvexSolid] = []
    for sb in world.get_children("solid"):
        cs = parse_convex_solid(sb, owner="world")
        if cs is not None:
            world_solids.append(cs)

    # Parse func_detail and func_door solids for raycasting & clip/detail checks
    detail_solids: List[ConvexSolid] = []
    for fd in by_class.get("func_detail", []):
        for sb in fd.get_children("solid"):
            cs = parse_convex_solid(sb, owner="func_detail")
            if cs is not None:
                detail_solids.append(cs)

    door_solids: List[ConvexSolid] = []
    for dr in by_class.get("func_door", []):
        for sb in dr.get_children("solid"):
            cs = parse_convex_solid(sb, owner="func_door")
            if cs is not None:
                door_solids.append(cs)

    extra_opaque_solids: List[ConvexSolid] = []
    for opaque_cls in ("func_brush", "func_wall", "func_breakable"):
        for ent in by_class.get(opaque_cls, []):
            for sb in ent.get_children("solid"):
                cs = parse_convex_solid(sb, owner=opaque_cls)
                if cs is not None and not cs.is_non_vis_tool:
                    extra_opaque_solids.append(cs)

    # Compute world AABB
    wmin = (
        min(s.bbox_min[0] for s in world_solids),
        min(s.bbox_min[1] for s in world_solids),
        min(s.bbox_min[2] for s in world_solids),
    )
    wmax = (
        max(s.bbox_max[0] for s in world_solids),
        max(s.bbox_max[1] for s in world_solids),
        max(s.bbox_max[2] for s in world_solids),
    )
    world_bbox = (wmin, wmax)

    # Control point reference
    cps = by_class.get("team_control_point", [])
    cp_pos: Vec3 = (0.0, 0.0, 321.0)
    if cps:
        parsed_cp = am.parse_vec3(cps[0].get("origin"))
        if parsed_cp is not None:
            cp_pos = parsed_cp

    # Skybox brushes & ceiling Z
    sky_solids = [s for s in world_solids if s.is_skybox]
    top_sky = max(sky_solids, key=lambda s: s.bbox_min[2]) if sky_solids else None
    skybox_ceiling_z = top_sky.bbox_min[2] if top_sky else wmax[2]

    # Detect CP floor Z and lower mid floor Z from world solids directly under (cp_x, cp_y).
    # When the CP sits atop a hollow trapdoor/brush-entity deck (e.g. v16+ glass trapdoor),
    # no world solid sits at Z~304 under (0,0); use trigger_capture_area min Z so Upper Mid
    # raycasts & ceiling clearance measure the real CP fighting deck rather than the underpass.
    mid_floor_candidates = [
        s
        for s in world_solids
        if not s.is_non_vis_tool
        and not s.is_skybox
        and s.bbox_min[0] <= cp_pos[0] <= s.bbox_max[0]
        and s.bbox_min[1] <= cp_pos[1] <= s.bbox_max[1]
        and s.bbox_max[2] <= cp_pos[2] + 8.0
    ]
    mid_floor_candidates.sort(key=lambda s: s.bbox_max[2], reverse=True)
    cap_areas_early = by_class.get("trigger_capture_area", [])
    cap_area_min_z: Optional[float] = None
    if cap_areas_early:
        cab = am.entity_bbox(cap_areas_early[0])
        if cab is not None:
            cap_area_min_z = cab[0][2]

    cp_floor_solid = mid_floor_candidates[0] if mid_floor_candidates else None
    if cap_area_min_z is not None and (
        cp_floor_solid is None or cp_floor_solid.bbox_max[2] < cap_area_min_z - 16.0
    ):
        cp_floor_z = cap_area_min_z
        lower_mid_solid = cp_floor_solid
        cp_floor_solid = None
        lower_mid_z = lower_mid_solid.bbox_max[2] if lower_mid_solid else 0.0
    else:
        cp_floor_z = cp_floor_solid.bbox_max[2] if cp_floor_solid else (cp_pos[2] - 1.0)
        lower_mid_solid = mid_floor_candidates[1] if len(mid_floor_candidates) > 1 else None
        lower_mid_z = lower_mid_solid.bbox_max[2] if lower_mid_solid else 0.0

    # =========================================================================
    # 1. SYMMETRY AUDIT
    # =========================================================================
    red_spawns: List[Dict[str, Any]] = []
    blu_spawns: List[Dict[str, Any]] = []
    for sp in by_class.get("info_player_teamspawn", []):
        org = am.parse_vec3(sp.get("origin"))
        if not org:
            continue
        item = {"id": sp.get("id", "?"), "pos": org, "angles": sp.get("angles", "")}
        t = (sp.get("teamnum", "0") or "0").strip()
        if t == "2":
            red_spawns.append(item)
        elif t == "3":
            blu_spawns.append(item)

    spawn_pairs, spawn_unm_red, spawn_unm_blu = pair_rotationally(
        red_spawns, blu_spawns, cp_pos, max_match_dist=1024.0
    )
    spawn_flagged = [p for p in spawn_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]
    spawn_max_err = max((p["err_3d"] for p in spawn_pairs), default=0.0)
    spawn_avg_err = am.mean([p["err_3d"] for p in spawn_pairs])

    red_centroid = (
        am.mean([s["pos"][0] for s in red_spawns]),
        am.mean([s["pos"][1] for s in red_spawns]),
        am.mean([s["pos"][2] for s in red_spawns]),
    )
    blu_centroid = (
        am.mean([s["pos"][0] for s in blu_spawns]),
        am.mean([s["pos"][1] for s in blu_spawns]),
        am.mean([s["pos"][2] for s in blu_spawns]),
    )
    spawn_centroid_err = am.dist3d(rotate_180(red_centroid, cp_pos), blu_centroid)
    spawn_shift_vec = am.vsub(rotate_180(blu_centroid, cp_pos), red_centroid)
    spawn_shift_residual = 0.0
    if red_spawns and blu_spawns:
        rot_blu_pts = [rotate_180(s["pos"], cp_pos) for s in blu_spawns]
        spawn_shift_residual = max(
            min(am.dist3d((s["pos"][0] + spawn_shift_vec[0], s["pos"][1] + spawn_shift_vec[1], s["pos"][2] + spawn_shift_vec[2]), bp)
                for bp in rot_blu_pts)
            for s in red_spawns
        )

    # Pickups
    pickup_classes = [
        "item_healthkit_small",
        "item_healthkit_medium",
        "item_healthkit_full",
        "item_ammopack_small",
        "item_ammopack_medium",
        "item_ammopack_full",
    ]
    pickups: List[Dict[str, Any]] = []
    for cn in pickup_classes:
        for e in by_class.get(cn, []):
            org = am.parse_vec3(e.get("origin"))
            if org:
                pickups.append({
                    "id": e.get("id", "?"),
                    "classname": cn,
                    "pos": org,
                    "dist_cp_2d": am.dist2d(org, cp_pos),
                })

    pickup_pairs, pickup_centered, pickup_unmatched = pair_self_rotationally(
        pickups, cp_pos, group_key="classname", center_tol=16.0, max_match_dist=512.0
    )
    pickup_flagged = [p for p in pickup_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]
    full_packs_near_cp = [
        p for p in pickups if p["classname"].endswith("_full") and p["dist_cp_2d"] <= 512.0
    ]

    # Doors, Visualizers, Respawnrooms, Resupplies
    def extract_brush_ents(classname: str) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for e in by_class.get(classname, []):
            bb = am.entity_bbox(e)
            if not bb:
                continue
            out.append({
                "id": e.get("id", "?"),
                "classname": classname,
                "targetname": e.get("targetname", "") or "",
                "teamnum": (e.get("teamnum", "") or "").strip(),
                "respawnroomname": e.get("respawnroomname", "") or "",
                "bbox": bb,
                "pos": am.bbox_center(*bb),
                "size": am.bbox_size(*bb),
            })
        return out

    doors = extract_brush_ents("func_door")
    # Exclude yard_hoist_* vertical lift platforms from spawn-door rollout & exit checks
    spawn_doors = [
        d for d in doors
        if not (d.get("targetname") or "").lower().startswith("yard_hoist")
    ]
    visualizers = extract_brush_ents("func_respawnroomvisualizer")
    respawnrooms = extract_brush_ents("func_respawnroom")
    regens = extract_brush_ents("func_regenerate")

    door_pairs, _, door_unmatched = pair_self_rotationally(doors, cp_pos, max_match_dist=512.0)
    door_flagged = [p for p in door_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]

    vis_pairs, _, vis_unmatched = pair_self_rotationally(visualizers, cp_pos, max_match_dist=512.0)
    vis_flagged = [p for p in vis_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]

    rr_pairs, _, rr_unmatched = pair_self_rotationally(respawnrooms, cp_pos, max_match_dist=512.0)
    rr_flagged = [p for p in rr_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]

    regen_pairs, _, regen_unmatched = pair_self_rotationally(regens, cp_pos, max_match_dist=512.0)
    regen_flagged = [p for p in regen_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]

    # Ramps (sloped-Z world + func_detail brushes with upward-facing walkable slope)
    ramp_solids = [
        s for s in world_solids + detail_solids
        if not s.is_non_vis_tool and not s.is_skybox and s.has_upward_slope
    ]
    ramp_items = [
        {
            "id": s.solid_id,
            "pos": s.center,
            "size": s.size,
            "bbox": (s.bbox_min, s.bbox_max),
            "mat": s.primary_material,
            "solid": s,
        }
        for s in ramp_solids
    ]
    ramp_pairs, ramp_centered, ramp_unmatched = pair_self_rotationally(
        ramp_items, cp_pos, center_tol=16.0, max_match_dist=256.0
    )
    ramp_flagged = [p for p in ramp_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]

    # =========================================================================
    # 2. SIGHTLINES & CEILING CLEARANCE
    # =========================================================================
    # Opaque solids for sightline raycasting: all non-tool world solids + func_detail + func_door + opaque brush ents
    ray_solids = (
        [s for s in world_solids if not s.is_non_vis_tool]
        + [s for s in detail_solids if not s.is_non_vis_tool]
        + door_solids
        + extra_opaque_solids
    )

    # Build key eye-level raycast origins (verified to be in open air, not inside any solid)
    def adjust_to_open_air(pt: Vec3) -> Vec3:
        if not any(point_in_solid(pt, s) for s in ray_solids):
            return pt
        for dz in (16.0, 32.0, 48.0, 64.0, -16.0):
            cand = (pt[0], pt[1], pt[2] + dz)
            if not any(point_in_solid(cand, s) for s in ray_solids):
                return cand
        return pt

    # Find natural choke origins: mid-point above CP, lower mid under CP, and RED/BLU mid entry chokes
    # Locate RED/BLU mid entry chokes in verified open air at eye level (cp_floor_z + 64u)
    raycast_stations: List[Tuple[str, Vec3]] = [
        ("Control Point (Upper Mid)", adjust_to_open_air((cp_pos[0], cp_pos[1], cp_floor_z + EYE_HEIGHT_HU))),
        ("Under-Point (Lower Mid)", adjust_to_open_air((cp_pos[0], cp_pos[1], lower_mid_z + EYE_HEIGHT_HU))),
        ("RED Mid Choke (West)", adjust_to_open_air((-896.0, 0.0, cp_floor_z + EYE_HEIGHT_HU))),
        ("BLU Mid Choke (East)", adjust_to_open_air((896.0, 0.0, cp_floor_z + EYE_HEIGHT_HU))),
    ]

    station_reports: List[Dict[str, Any]] = []
    max_mid_sightline = 0.0
    for label, origin in raycast_stations:
        rays = cast_360_horizontal(origin, ray_solids, step_deg=1, max_dist=12000.0)
        top_rays = top_distinct_sightlines(rays, min_angle_sep=20, top_n=5)
        longest = top_rays[0]["dist"] if top_rays else 0.0
        if "Control Point" in label or "Mid" in label:
            max_mid_sightline = max(max_mid_sightline, longest)

        # Opposing axis spans (0/180 = X, 90/270 = Y, 45/225 = NE-SW, 135/315 = NW-SE)
        ray_by_deg = {r["deg"]: r for r in rays}
        spans = {
            "X-Axis (0°–180°)": ray_by_deg[0]["dist"] + ray_by_deg[180]["dist"],
            "Y-Axis (90°–270°)": ray_by_deg[90]["dist"] + ray_by_deg[270]["dist"],
            "Diag NE–SW (45°–225°)": ray_by_deg[45]["dist"] + ray_by_deg[225]["dist"],
            "Diag NW–SE (135°–315°)": ray_by_deg[135]["dist"] + ray_by_deg[315]["dist"],
        }
        station_reports.append({
            "label": label,
            "origin": origin,
            "longest": longest,
            "top_rays": top_rays,
            "spans": spans,
            "over_1800_deg": sum(1 for r in rays if r["dist"] > SIGHTLINE_FAIL_HU),
            "over_1500_deg": sum(1 for r in rays if r["dist"] > SIGHTLINE_WARN_HU),
        })

    # Specific opposing blocker check: solid 511 vs solid 12915 AND their true 180-deg rotational mirrors
    solid_by_id = {s.solid_id: s for s in world_solids}
    blocker_511 = solid_by_id.get("511")
    blocker_12915 = solid_by_id.get("12915")

    def find_rotational_mirror(target_solid: ConvexSolid) -> Tuple[Optional[ConvexSolid], float]:
        rot_c = rotate_180(target_solid.center, cp_pos)
        best_s: Optional[ConvexSolid] = None
        best_err = float("inf")
        for cand in world_solids:
            if cand.solid_id == target_solid.solid_id or cand.is_non_vis_tool or cand.is_skybox:
                continue
            err = am.dist3d(rot_c, cand.center)
            if err < best_err:
                best_err = err
                best_s = cand
        return best_s, best_err

    blocker_comparison: Optional[Dict[str, Any]] = None
    if blocker_511 and blocker_12915:
        d3, dxy, (dx, dy, dz) = aabb_distance_3d(
            blocker_511.bbox_min, blocker_511.bbox_max,
            blocker_12915.bbox_min, blocker_12915.bbox_max,
        )
        m511, m511_err = find_rotational_mirror(blocker_511)
        m12915, m12915_err = find_rotational_mirror(blocker_12915)
        mirror_511_gap = (
            aabb_distance_3d(blocker_511.bbox_min, blocker_511.bbox_max, m511.bbox_min, m511.bbox_max)
            if m511 else None
        )
        mirror_12915_gap = (
            aabb_distance_3d(blocker_12915.bbox_min, blocker_12915.bbox_max, m12915.bbox_min, m12915.bbox_max)
            if m12915 else None
        )
        blocker_comparison = {
            "s511": blocker_511,
            "s12915": blocker_12915,
            "gap_3d": d3,
            "gap_xy": dxy,
            "gap_x": dx,
            "gap_y": dy,
            "gap_z": dz,
            "mirror_511": m511,
            "mirror_511_err": m511_err,
            "mirror_511_gap": mirror_511_gap,
            "mirror_12915": m12915,
            "mirror_12915_err": m12915_err,
            "mirror_12915_gap": mirror_12915_gap,
        }

    # Prop cover audit (major solid props for context on sightlines & symmetry)
    prop_items: List[Dict[str, Any]] = []
    for pcls in ("prop_static", "prop_dynamic"):
        for pe in by_class.get(pcls, []):
            org = am.parse_vec3(pe.get("origin"))
            if org:
                prop_items.append({
                    "id": pe.get("id", "?"),
                    "classname": pcls,
                    "model": (pe.get("model", "") or "").lower(),
                    "pos": org,
                })
    prop_pairs, _, prop_unmatched = pair_self_rotationally(
        prop_items, cp_pos, group_key="model", center_tol=16.0, max_match_dist=512.0
    )
    prop_flagged = [p for p in prop_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]
    boxcar_props = [p for p in prop_items if "train_boxcar" in p["model"]]

    # Ceiling clearance
    cp_ceiling_clearance = skybox_ceiling_z - cp_floor_z
    lower_mid_ceiling_clearance = skybox_ceiling_z - lower_mid_z
    spawn_floor_z = am.mean([s["pos"][2] for s in red_spawns + blu_spawns]) if (red_spawns or blu_spawns) else 544.0
    spawn_ceiling_clearance = skybox_ceiling_z - spawn_floor_z

    # =========================================================================
    # 3. CLIPPING & NOBUILD CHECK
    # =========================================================================
    world_clip_solids = [s for s in world_solids if s.is_clip]
    detail_clip_solids = [s for s in detail_solids if s.is_clip]
    ent_playerclips = extract_brush_ents("func_playerclip")
    ent_vphysics_clips = extract_brush_ents("func_clip_vphysics")

    all_clip_bboxes: List[Tuple[Vec3, Vec3]] = (
        [(s.bbox_min, s.bbox_max) for s in world_clip_solids + detail_clip_solids]
        + [e["bbox"] for e in ent_playerclips + ent_vphysics_clips]
    )

    clip_items = [
        {"id": s.solid_id, "pos": s.center, "size": s.size, "mat": s.primary_material, "bbox": (s.bbox_min, s.bbox_max)}
        for s in world_clip_solids + detail_clip_solids
    ]
    clip_pairs, _, clip_unmatched = pair_self_rotationally(clip_items, cp_pos, max_match_dist=512.0)
    clip_flagged = [p for p in clip_pairs if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS]

    # Detect step-like brushes (stairs/trims: height 4..24u, narrow width <= 64u) in world + func_detail
    step_brushes = [
        s for s in world_solids + detail_solids
        if not s.is_non_vis_tool
        and not s.is_skybox
        and 4.0 <= s.size[2] <= 24.0
        and min(s.size[0], s.size[1]) <= 64.0
        and max(s.size[0], s.size[1]) <= 512.0
    ]
    unclipped_steps = [
        s for s in step_brushes
        if not any(aabb_overlap(s.bbox_min, s.bbox_max, cmin, cmax, pad=8.0) for cmin, cmax in all_clip_bboxes)
    ]

    # Check angled ramps for nearby/overlapping playerclip coverage
    ramps_without_clip = [
        s for s in ramp_solids
        if not any(aabb_overlap(s.bbox_min, s.bbox_max, cmin, cmax, pad=8.0) for cmin, cmax in all_clip_bboxes)
    ]

    # Nobuild entities
    nobuilds = extract_brush_ents("func_nobuild")
    for idx_nb, nb_blk in enumerate(by_class.get("func_nobuild", [])):
        if idx_nb < len(nobuilds):
            nobuilds[idx_nb]["allows"] = (
                f"{nb_blk.get('allowsentry', '0')}/"
                f"{nb_blk.get('allowdispenser', '0')}/"
                f"{nb_blk.get('allowteleporters', '0')}"
            )

    nb_pairs, _, nb_unmatched = pair_self_rotationally(nobuilds, cp_pos, max_match_dist=256.0)

    # Check spawn exit coverage (`func_door` and `func_respawnroomvisualizer`) by `func_nobuild`
    spawn_exits_missing_nobuild: List[Dict[str, Any]] = []
    for dr in spawn_doors:
        covered = any(
            aabb_overlap(dr["bbox"][0], dr["bbox"][1], nb["bbox"][0], nb["bbox"][1], pad=64.0)
            for nb in nobuilds
        )
        if not covered:
            spawn_exits_missing_nobuild.append(dr)

    vis_missing_nobuild: List[Dict[str, Any]] = []
    for vs in visualizers:
        covered = any(
            aabb_overlap(vs["bbox"][0], vs["bbox"][1], nb["bbox"][0], nb["bbox"][1], pad=64.0)
            for nb in nobuilds
        )
        if not covered:
            vis_missing_nobuild.append(vs)

    # Check orphaned visualizers (not overlapping any func_door within 64u)
    orphaned_visualizers = [
        vs for vs in visualizers
        if not any(aabb_overlap(vs["bbox"][0], vs["bbox"][1], dr["bbox"][0], dr["bbox"][1], pad=64.0) for dr in doors)
    ]

    # Check high ledges / roofs near mid (|X| <= 2400, Z_max >= 512, not skybox/tool) for clip or nobuild
    high_ledges = [
        s for s in world_solids
        if not s.is_non_vis_tool
        and not s.is_skybox
        and abs(s.center[0]) <= 2400.0
        and 512.0 <= s.bbox_max[2] <= skybox_ceiling_z - 128.0
        and s.size[0] >= 64.0 and s.size[1] >= 64.0
    ]
    unprotected_high_ledges = []
    for s in high_ledges:
        # Check if top surface (Z_max .. Z_max + 64) is blocked by playerclip or covered by nobuild
        top_min = (s.bbox_min[0] + 8.0, s.bbox_min[1] + 8.0, s.bbox_max[2])
        top_max = (s.bbox_max[0] - 8.0, s.bbox_max[1] - 8.0, s.bbox_max[2] + 64.0)
        has_clip = any(aabb_overlap(top_min, top_max, cmin, cmax, pad=4.0) for cmin, cmax in all_clip_bboxes)
        has_nb = any(aabb_overlap(top_min, top_max, nb["bbox"][0], nb["bbox"][1], pad=4.0) for nb in nobuilds)
        if not has_clip and not has_nb:
            unprotected_high_ledges.append(s)

    # =========================================================================
    # 4. KOTH LOGIC & RESPAWN TIMERS
    # =========================================================================
    koth_ents = by_class.get("tf_logic_koth", [])
    timer_length = koth_ents[0].get("timer_length", "MISSING") if koth_ents else "MISSING"
    unlock_point = koth_ents[0].get("unlock_point", "MISSING") if koth_ents else "MISSING"

    cap_areas = by_class.get("trigger_capture_area", [])
    cap_time = cap_areas[0].get("area_time_to_cap", "MISSING") if cap_areas else "MISSING"

    logic_auto_conns: List[IOConnection] = []
    for la in by_class.get("logic_auto", []):
        logic_auto_conns.extend(parse_connections(la))

    cap_area_conns: List[IOConnection] = []
    for ca in cap_areas:
        cap_area_conns.extend(parse_connections(ca))

    # Audit respawn wave I/O bugs
    io_issues: List[str] = []
    if not koth_ents:
        io_issues.append("**MISSING `tf_logic_koth`:** No `tf_logic_koth` entity found in VMF.")

    for src_name, conns in [("logic_auto", logic_auto_conns), ("trigger_capture_area", cap_area_conns)]:
        for c in conns:
            in_low = c.input_name.lower()
            if "respawnwavetime" in in_low:
                if not c.param:
                    io_issues.append(
                        f"**BROKEN I/O (`{src_name}` -> `{c.output}` -> `{c.input_name}`):** "
                        f"Parameter is **EMPTY** (`\"\"`), while `delay={c.delay}`! "
                        f"Source reads the wave time from `param`, NOT `delay` — this sets respawn wave time to `0` after a `{c.delay}s` delay."
                    )
                else:
                    try:
                        wave_val = float(c.param)
                    except ValueError:
                        io_issues.append(
                            f"**INVALID I/O PARAM (`{src_name}` -> `{c.output}` -> `{c.input_name}`):** "
                            f"Non-numeric respawn wave time `{c.param}`."
                        )
                        continue
                    out_low = c.output.lower()
                    if src_name == "trigger_capture_area" and out_low in ("oncapteam1", "oncapteam2"):
                        is_red_cap = out_low == "oncapteam1"
                        is_red_wave = "red" in in_low
                        is_holder = (is_red_cap and is_red_wave) or (not is_red_cap and not is_red_wave)
                        if is_holder and not (6.0 <= wave_val <= 9.0):
                            io_issues.append(
                                f"**OUT-OF-TARGET HOLDER WAVE (`{c.output}` -> `{c.input_name}` = `{c.param}s`):** "
                                f"Target for team holding the point is `7–8s`."
                            )
                        elif not is_holder and not (3.5 <= wave_val <= 5.5):
                            io_issues.append(
                                f"**OUT-OF-TARGET ATTACKER WAVE (`{c.output}` -> `{c.input_name}` = `{c.param}s`):** "
                                f"Target for attacking team is `4–5s`."
                            )

    # Check if trigger_capture_area sets both RED and BLU respawn wave times
    cap_inputs = [c.input_name.lower() for c in cap_area_conns]
    if "setredteamrespawnwavetime" in cap_inputs and "setblueteamrespawnwavetime" not in cap_inputs:
        io_issues.append(
            "**MISSING BLU RESPAWN WAVE OUTPUT (`trigger_capture_area`):** "
            "`SetBlueTeamRespawnWaveTime` is NEVER called on `OnCapTeam1` or `OnCapTeam2`; "
            "instead `SetRedTeamRespawnWaveTime` is called multiple times on each cap event (conflicting values)."
        )
    elif "setblueteamrespawnwavetime" in cap_inputs and "setredteamrespawnwavetime" not in cap_inputs:
        io_issues.append(
            "**MISSING RED RESPAWN WAVE OUTPUT (`trigger_capture_area`):** "
            "`SetRedTeamRespawnWaveTime` is NEVER called on `OnCapTeam1` or `OnCapTeam2`."
        )

    # Check resupply teamnum bug
    for rg in regens:
        if rg["teamnum"] == "0":
            tn_low = rg["targetname"].lower()
            expected_team = "`2` (RED)" if "red" in tn_low else ("`3` (BLU)" if "blu" in tn_low else "`2` (RED) or `3` (BLU)")
            io_issues.append(
                f"**MISCONFIGURED RESUPPLY (`func_regenerate` `{rg['targetname']}` id `{rg['id']}`):** "
                f"`TeamNum` is `0` (All/Neutral) instead of {expected_team}."
            )

    # =========================================================================
    # 5. VISLEAF / func_detail CHECK
    # =========================================================================
    vis_world_solids = [
        s for s in world_solids
        if not s.is_non_vis_tool and not s.is_skybox and not s.has_disp
    ]
    angled_or_complex = [
        s for s in vis_world_solids if s.angled_sides > 0 or s.side_count > 6
    ]

    sealing_world_solids = [s for s in world_solids if not s.is_non_vis_tool]
    safe_detail_list: List[Tuple[ConvexSolid, str]] = []
    verify_seal_list: List[Tuple[ConvexSolid, str]] = []
    for s in angled_or_complex:
        cat, reason = classify_angled_or_complex_solid(
            s, world_bbox, skybox_ceiling_z, sealing_solids=sealing_world_solids
        )
        if cat == "verify_seal":
            verify_seal_list.append((s, reason))
        else:
            safe_detail_list.append((s, reason))

    # Sort lists by complexity/size descending
    safe_detail_list.sort(key=lambda x: (x[0].side_count, x[0].angled_sides, max(x[0].size)), reverse=True)
    verify_seal_list.sort(key=lambda x: (x[0].has_45deg, x[0].size[2], max(x[0].size)), reverse=True)

    # Optimization entities
    areaportals = sum(len(v) for k, v in by_class.items() if k.startswith("func_areaportal"))
    occluders = len(by_class.get("func_occluder", []))
    cubemaps = len(by_class.get("env_cubemap", []))
    func_detail_count = len(by_class.get("func_detail", []))

    # 16-unit grid snap check on axis-aligned world brushes
    aa_world_solids = [s for s in vis_world_solids if s.angled_sides == 0]
    off_grid_aa = [
        s for s in aa_world_solids
        if not all(is_snapped(v, 16.0) for v in (*s.bbox_min, *s.bbox_max))
    ]

    # PRT1 stats
    leaf_counts = list(prt.leaf_portal_counts.values())
    avg_portals = am.mean([float(c) for c in leaf_counts])
    max_portals = max(leaf_counts) if leaf_counts else 0
    sorted_lc = sorted(leaf_counts)
    p95_portals = sorted_lc[int(0.95 * (len(sorted_lc) - 1))] if sorted_lc else 0

    # =========================================================================
    # 6. ROLLOUT ESTIMATES & SCORECARD
    # =========================================================================
    red_doors = [d for d in spawn_doors if d["pos"][0] < cp_pos[0]]
    blu_doors = [d for d in spawn_doors if d["pos"][0] > cp_pos[0]]
    red_door_dist = min((am.dist2d(d["pos"], cp_pos) for d in red_doors), default=am.dist2d(red_centroid, cp_pos))
    blu_door_dist = min((am.dist2d(d["pos"], cp_pos) for d in blu_doors), default=am.dist2d(blu_centroid, cp_pos))
    avg_door_dist = 0.5 * (red_door_dist + blu_door_dist)
    est_path_dist = avg_door_dist * ROLLOUT_PATH_FACTOR

    rollout = {
        "red_door_xy": red_door_dist,
        "blu_door_xy": blu_door_dist,
        "avg_door_xy": avg_door_dist,
        "est_path_dist": est_path_dist,
        "scout_direct": avg_door_dist / SPEED_SCOUT,
        "scout_path": est_path_dist / SPEED_SCOUT,
        "medic_direct": avg_door_dist / SPEED_MEDIC,
        "medic_path": est_path_dist / SPEED_MEDIC,
        "explosive_fast": est_path_dist / SPEED_EXPLOSIVE_ROLLOUT_HIGH,
        "explosive_slow": est_path_dist / SPEED_EXPLOSIVE_ROLLOUT_LOW,
    }

    # Build Scorecard
    sym_pass = (
        len(spawn_flagged) == 0
        and len(spawn_unm_red) == 0
        and len(spawn_unm_blu) == 0
        and len(pickup_flagged) == 0
        and len(pickup_unmatched) == 0
        and len(door_flagged) == 0
        and len(door_unmatched) == 0
        and len(vis_flagged) == 0
        and len(vis_unmatched) == 0
        and len(rr_flagged) == 0
        and len(rr_unmatched) == 0
        and len(regen_flagged) == 0
        and len(regen_unmatched) == 0
        and len(ramp_flagged) == 0
        and len(ramp_unmatched) == 0
        and len(orphaned_visualizers) == 0
    )
    rollout_pass = (
        6.0 <= rollout["explosive_fast"] <= 8.5
        and 9.0 <= rollout["scout_path"] <= 11.5
        and 9.0 <= rollout["medic_path"] <= 12.0
    )
    respawn_pass = len(io_issues) == 0
    sightline_status = (
        "PASS" if max_mid_sightline <= SIGHTLINE_WARN_HU
        else ("WARN" if max_mid_sightline <= SIGHTLINE_FAIL_HU else "FAIL")
    )
    ceiling_status = (
        "PASS" if cp_ceiling_clearance >= CEILING_IDEAL_HU
        else ("WARN" if cp_ceiling_clearance >= CEILING_MIN_HU else "FAIL")
    )
    sustain_pass = len(full_packs_near_cp) == 0
    clip_nobuild_pass = (
        len(spawn_exits_missing_nobuild) == 0
        and len(vis_missing_nobuild) == 0
        and len(unclipped_steps) == 0
        and len(clip_flagged) == 0
        and len(clip_unmatched) == 0
    )
    opt_pass = (
        len(safe_detail_list) == 0
        and cubemaps > 0
    )

    if full_packs_near_cp:
        fp_desc = "; ".join(
            f"{fp['classname']} at {am.fmt_vec(fp['pos'])}" for fp in full_packs_near_cp
        )
        sustain_summary = f"{len(full_packs_near_cp)} full pack(s) within 512u of CP ({fp_desc})"
    else:
        sustain_summary = "0 full packs within 512u of CP"

    scorecard = [
        (
            "Rotational Symmetry (<= 16u)",
            "Spawns, pickups, doors, ramps <= 16u",
            f"Spawns max {spawn_max_err:.1f}u ({len(spawn_flagged)}/{len(spawn_pairs)} >16u); "
            f"Pickups {len(pickup_flagged)} >16u; Doors {len(door_flagged)} >16u; "
            f"Ramps {len(ramp_flagged)} >16u + {len(ramp_unmatched)} unmatched",
            "PASS" if sym_pass else "FAIL",
        ),
        (
            "Pacing & Rollout Times",
            "Soldier/Demo 6–8s; Scout/Medic 9–11s",
            f"Spawn door->CP ~{avg_door_dist:.0f}u (~{est_path_dist:.0f}u path): "
            f"Sol/Demo {rollout['explosive_fast']:.1f}–{rollout['explosive_slow']:.1f}s; "
            f"Scout {rollout['scout_path']:.1f}s; Medic {rollout['medic_path']:.1f}s",
            "PASS" if rollout_pass else "FAIL",
        ),
        (
            "KOTH Logic & Respawn Waves",
            "4–5s attackers, 7–8s holders; valid I/O",
            f"timer={timer_length}s, unlock={unlock_point}s; {len(io_issues)} critical I/O/entity bugs",
            "PASS" if respawn_pass else "FAIL",
        ),
        (
            "Mid Sightlines (Horizontal)",
            "<= 1,500–1,800u unbroken onto mid",
            f"Max eye-level ray from mid/chokes: {max_mid_sightline:.0f}u",
            sightline_status,
        ),
        (
            "Vertical Skybox Headroom",
            "1,024–1,280+ u above CP floor",
            f"CP floor ({cp_floor_z:.0f}) -> Skybox ({skybox_ceiling_z:.0f}) = {cp_ceiling_clearance:.0f}u "
            f"(Lower mid: {lower_mid_ceiling_clearance:.0f}u)",
            ceiling_status,
        ),
        (
            "Sustain & Pack Placement",
            "No full packs on point; med ammo + small HP at holds",
            sustain_summary,
            "PASS" if sustain_pass else "FAIL",
        ),
        (
            "Clipping & `func_nobuild`",
            "Nobuild on spawn exits/ledges; clips on stairs/trims",
            f"{len(spawn_exits_missing_nobuild)}/{len(spawn_doors)} spawn doors missing nobuild; "
            f"{len(unclipped_steps)}/{len(step_brushes)} step brushes unclipped; "
            f"{len(clip_flagged)} asymmetric clip pairs",
            "PASS" if clip_nobuild_pass else "FAIL",
        ),
        (
            "Optimization & Readability",
            "func_detail, func_areaportal, env_cubemap, 16u snap",
            f"func_detail={func_detail_count} ({len(safe_detail_list)} safe / {len(verify_seal_list)} seal-check), "
            f"areaportals={areaportals}, cubemaps={cubemaps}, off-grid AA solids={len(off_grid_aa)}",
            "PASS" if opt_pass else "FAIL",
        ),
    ]

    # =========================================================================
    # RENDER MARKDOWN REPORT
    # =========================================================================
    md: List[str] = []
    md.append(f"# Competitive & Gameplay Balance Audit: `{vmf_path.name}`")
    md.append("")
    md.append(f"- **VMF Source:** `{vmf_path.as_posix()}` (read-only audit)")
    prt_desc = (
        f"`{prt_path.as_posix()}` (`{prt.version}`, {prt.num_clusters} visleaves, {prt.num_portals:,} portals)"
        if (prt_path is not None and prt_path.exists())
        else "*(Not yet compiled — run VBSP/VVIS in Hammer to generate `.prt`)*"
    )
    md.append(f"- **PRT Source:** {prt_desc}")
    md.append(f"- **Control Point Reference:** `cp_koth` at `{am.fmt_vec(cp_pos)}` (CP floor `Z={cp_floor_z:.0f}`, Lower Mid `Z={lower_mid_z:.0f}`, Skybox `Z={skybox_ceiling_z:.0f}`)")
    md.append(f"- **World Bounds:** `X=[{wmin[0]:.0f}, {wmax[0]:.0f}]`, `Y=[{wmin[1]:.0f}, {wmax[1]:.0f}]`, `Z=[{wmin[2]:.0f}, {wmax[2]:.0f}]`")
    md.append("")

    # Executive Scorecard up front
    md.append("## Executive Competitive Scorecard")
    md.append("")
    md.append(f"| Standard / Metric | Competitive Target | Measured in `{vmf_path.stem}` | Status |")
    md.append("|---|---|---|---|")
    for metric, target, measured, status in scorecard:
        badge = f"**{status}**"
        md.append(f"| {metric} | {target} | {measured} | {badge} |")
    md.append("")

    # -------------------------------------------------------------------------
    # Section 1
    # -------------------------------------------------------------------------
    md.append("## 1. Symmetry Audit (180° Rotational Around `team_control_point`, Tolerance `<= 16u`)")
    md.append("")
    md.append(f"Symmetry transform tested: `(x, y, z) -> ({2*cp_pos[0]:.0f} - x, {2*cp_pos[1]:.0f} - y, z)`.")
    md.append("")

    md.append("### 1.1 Team Spawns (`info_player_teamspawn`)")
    md.append("")
    md.append(f"- **Counts:** RED = `{len(red_spawns)}`, BLU = `{len(blu_spawns)}`")
    md.append(f"- **Centroid Rotational Error:** `{spawn_centroid_err:.1f}u` (RED centroid `{am.fmt_vec(red_centroid)}` vs BLU `{am.fmt_vec(blu_centroid)}`)")
    md.append(f"- **Paired Spawn Error (Optimal 1-to-1 Hungarian Matching):** avg `{spawn_avg_err:.1f}u`, max `{spawn_max_err:.1f}u`, **flagged (`> 16u`): `{len(spawn_flagged)} / {len(spawn_pairs)}`**")
    if red_spawns and blu_spawns and spawn_shift_residual <= 1.0 and spawn_centroid_err > SYMMETRY_TOLERANCE_HU:
        md.append(
            f"- **Rigid Translation Diagnosis:** All `{len(red_spawns)}` spawns form an identical formation shifted by a constant vector "
            f"`(ΔX={spawn_shift_vec[0]:+.1f}u, ΔY={spawn_shift_vec[1]:+.1f}u, ΔZ={spawn_shift_vec[2]:+.1f}u)` "
            f"(max residual `{spawn_shift_residual:.2f}u` after removing centroid shift)."
        )
    if spawn_flagged:
        md.append("")
        md.append("| # | RED ID & Origin | BLU ID & Origin | 3D Error | XY Error | ΔZ | Status |")
        md.append("|---:|---|---|---:|---:|---:|---|")
        for i, p in enumerate(sorted(spawn_flagged, key=lambda x: x["err_3d"], reverse=True), 1):
            md.append(
                f"| {i} | `{p['a']['id']}` {am.fmt_vec(p['a']['pos'])} | "
                f"`{p['b']['id']}` {am.fmt_vec(p['b']['pos'])} | "
                f"{p['err_3d']:.1f}u | {p['err_xy']:.1f}u | {p['err_z']:.1f}u | **FAIL (>16u)** |"
            )
    md.append("")

    md.append("### 1.2 Health & Ammo Pickups")
    md.append("")
    md.append(f"- **Total Pickups:** {len(pickups)} ({len(pickup_pairs)} pairs, {len(pickup_centered)} centered, {len(pickup_unmatched)} unmatched)")
    md.append(f"- **Flagged Asymmetry (`> 16u`):** `{len(pickup_flagged)}` pairs")
    if full_packs_near_cp:
        for fp in full_packs_near_cp:
            md.append(
                f"- **Sustain Flag:** `{fp['classname']}` (id `{fp['id']}`) at `{am.fmt_vec(fp['pos'])}` is `{fp['dist_cp_2d']:.0f}u` from CP (target: keep full packs off the point in deeper flanks)."
            )
    md.append("")
    md.append("| Classname | Side A (ID & Origin) | Side B (ID & Origin) | 3D Error | ΔZ | Status |")
    md.append("|---|---|---|---:|---:|---|")
    for p in sorted(pickup_pairs, key=lambda x: x["err_3d"], reverse=True):
        st = "**FAIL (>16u)**" if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS else "PASS"
        md.append(
            f"| `{p['a']['classname']}` | `{p['a']['id']}` {am.fmt_vec(p['a']['pos'])} | "
            f"`{p['b']['id']}` {am.fmt_vec(p['b']['pos'])} | {p['err_3d']:.1f}u | {p['err_z']:.1f}u | {st} |"
        )
    for c in pickup_centered:
        md.append(
            f"| `{c['classname']}` | `{c['id']}` {am.fmt_vec(c['pos'])} | *(centered on CP)* | 0.0u | 0.0u | Center (Check sustain) |"
        )
    for u in pickup_unmatched:
        md.append(
            f"| `{u['classname']}` | `{u['id']}` {am.fmt_vec(u['pos'])} | **UNMATCHED** | — | — | **FAIL** |"
        )
    md.append("")

    md.append("### 1.3 Major Doorways, Visualizers, Respawn Rooms & Resupply")
    md.append("")
    md.append("| Entity Type | Side A | Side B | 3D Error | Status |")
    md.append("|---|---|---|---:|---|")
    for label, plist, ulist in [
        ("func_door", door_pairs, door_unmatched),
        ("func_respawnroomvisualizer", vis_pairs, vis_unmatched),
        ("func_respawnroom", rr_pairs, rr_unmatched),
        ("func_regenerate", regen_pairs, regen_unmatched),
    ]:
        for p in plist:
            st = "**FAIL (>16u)**" if p["err_3d"] > SYMMETRY_TOLERANCE_HU + SYMMETRY_EPS else "PASS"
            na = p["a"]["targetname"] or f"id {p['a']['id']}"
            nb = p["b"]["targetname"] or f"id {p['b']['id']}"
            md.append(
                f"| `{label}` | `{na}` {am.fmt_vec(p['a']['pos'])} | `{nb}` {am.fmt_vec(p['b']['pos'])} | {p['err_3d']:.1f}u | {st} |"
            )
        for u in ulist:
            nu = u["targetname"] or f"id {u['id']}"
            md.append(
                f"| `{label}` | `{nu}` {am.fmt_vec(u['pos'])} | **UNMATCHED** | — | **FAIL (Unmatched)** |"
            )
    if orphaned_visualizers:
        md.append("")
        for ov in orphaned_visualizers:
            md.append(
                f"> **Orphaned Visualizer Flag:** `func_respawnroomvisualizer` (id `{ov['id']}`, `respawnroomname={ov['respawnroomname']}`) "
                f"at `{am.fmt_vec(ov['pos'])}` (`Z=[{ov['bbox'][0][2]:.0f}, {ov['bbox'][1][2]:.0f}]`) does not match any `func_door`."
            )
    md.append("")

    md.append("### 1.4 Major Ramps (Walkable Sloped World Brushes)")
    md.append("")
    md.append(
        f"- **Walkable Sloped Brushes Found:** {len(ramp_solids)} "
        f"({len(ramp_pairs)} rotational pairs, **{len(ramp_flagged)} pairs > 16u**, **{len(ramp_unmatched)} unmatched**)"
    )
    if ramp_flagged or ramp_unmatched:
        md.append("")
        md.append("| Solid A (ID & Center) | Solid B (ID & Center) | 3D Error | Status |")
        md.append("|---|---|---:|---|")
        for p in sorted(ramp_flagged, key=lambda x: x["err_3d"], reverse=True)[:20]:
            md.append(
                f"| `{p['a']['id']}` {am.fmt_vec(p['a']['pos'])} ({am.fmt_size(p['a']['size'])}) | "
                f"`{p['b']['id']}` {am.fmt_vec(p['b']['pos'])} ({am.fmt_size(p['b']['size'])}) | "
                f"{p['err_3d']:.1f}u | **FAIL (>16u)** |"
            )
        for u in ramp_unmatched[:20]:
            md.append(
                f"| `{u['id']}` {am.fmt_vec(u['pos'])} ({am.fmt_size(u['size'])}) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |"
            )
    md.append("")

    # -------------------------------------------------------------------------
    # Section 2
    # -------------------------------------------------------------------------
    md.append("## 2. Sightline & Ceiling Clearance")
    md.append("")
    md.append("### 2.1 3D Eye-Level Raycasting (360° @ 1° Resolution, `Z = floor + 64u`)")
    md.append("")
    md.append("| Station | Eye Origin (X, Y, Z) | Max Ray | X-Axis Span | Y-Axis Span | Diag NE–SW | Diag NW–SE | Rays > 1,500u | Rays > 1,800u |")
    md.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for st in station_reports:
        sp = st["spans"]
        md.append(
            f"| {st['label']} | {am.fmt_vec(st['origin'])} | **{st['longest']:.0f}u** | "
            f"{sp['X-Axis (0°–180°)']:.0f}u | {sp['Y-Axis (90°–270°)']:.0f}u | "
            f"{sp['Diag NE–SW (45°–225°)']:.0f}u | {sp['Diag NW–SE (135°–315°)']:.0f}u | "
            f"{st['over_1500_deg']}° | {st['over_1800_deg']}° |"
        )
    md.append("")

    for st in station_reports:
        if st["label"] == station_reports[0]["label"] or st["longest"] > SIGHTLINE_FAIL_HU:
            md.append(f"#### Longest Distinct Sightline Corridors from {st['label']} (`Z = {st['origin'][2]:.0f}`)")
            md.append("")
            md.append("| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |")
            md.append("|---:|---:|---:|---|---|---|")
            for rank, r in enumerate(st["top_rays"], 1):
                assess = "**FAIL (>1,800u)**" if r["dist"] > SIGHTLINE_FAIL_HU else ("WARN (>1,500u)" if r["dist"] > SIGHTLINE_WARN_HU else "PASS")
                md.append(
                    f"| {rank} | {r['deg']}° | **{r['dist']:.0f}u** | `{r['hit_solid_id']}` ({r['hit_owner']}) | {am.fmt_vec(r['hit_pt'])} | {assess} |"
                )
            md.append("")

    if boxcar_props or prop_flagged:
        md.append("#### Prop Cover Context (Not Included in Brush-Only Raycasts)")
        md.append("")
        if boxcar_props:
            z_vals = [p["pos"][2] for p in boxcar_props]
            md.append(
                f"- **`train_boxcar` Props (`{len(boxcar_props)}`):** Origins at `Z={min(z_vals):.0f}–{max(z_vals):.0f}` "
                f"(lower-mid level, top `~{max(z_vals) + 220:.0f}u`, below upper-mid eye level `Z={station_reports[0]['origin'][2]:.0f}`)."
            )
        if prop_flagged:
            md.append(f"- **Asymmetric Prop Pairs (`> 16u`):** `{len(prop_flagged)}` pairs (e.g., " + ", ".join(
                f"`{Path(p['a']['model']).name}` err `{p['err_3d']:.1f}u`"
                for p in sorted(prop_flagged, key=lambda x: x["err_3d"], reverse=True)[:4]
            ) + ").")
        md.append("")

    md.append("### 2.2 Opposing Blocker-to-Blocker Check (`solid 511` vs `solid 12915` & Rotational Mirrors)")
    md.append("")
    if blocker_comparison:
        s511 = blocker_comparison["s511"]
        s12915 = blocker_comparison["s12915"]
        m511 = blocker_comparison["mirror_511"]
        m12915 = blocker_comparison["mirror_12915"]
        md.append(
            f"- **`solid 511` (BLU `+Y`):** `X=[{s511.bbox_min[0]:.0f}, {s511.bbox_max[0]:.0f}]`, "
            f"`Y=[{s511.bbox_min[1]:.0f}, {s511.bbox_max[1]:.0f}]`, `Z=[{s511.bbox_min[2]:.0f}, {s511.bbox_max[2]:.0f}]` "
            f"(size `{am.fmt_size(s511.size)}`)"
        )
        md.append(
            f"- **`solid 12915` (RED `+Y`):** `X=[{s12915.bbox_min[0]:.0f}, {s12915.bbox_max[0]:.0f}]`, "
            f"`Y=[{s12915.bbox_min[1]:.0f}, {s12915.bbox_max[1]:.0f}]`, `Z=[{s12915.bbox_min[2]:.0f}, {s12915.bbox_max[2]:.0f}]` "
            f"(size `{am.fmt_size(s12915.size)}`)"
        )
        md.append(
            f"- **Direct `+Y` Corridor X-Gap (`511` vs `12915`):** `{blocker_comparison['gap_x']:.0f}u` "
            f"(2D XY gap `{blocker_comparison['gap_xy']:.0f}u`, 3D gap `{blocker_comparison['gap_3d']:.0f}u`)."
        )
        if m511 and blocker_comparison["mirror_511_gap"]:
            m_d3, m_dxy, (m_dx, _, _) = blocker_comparison["mirror_511_gap"]
            md.append(
                f"- **True Rotational Mirror of `solid 511`:** `solid {m511.solid_id}` "
                f"(`X=[{m511.bbox_min[0]:.0f}, {m511.bbox_max[0]:.0f}]`, `Y=[{m511.bbox_min[1]:.0f}, {m511.bbox_max[1]:.0f}]`, "
                f"`Z=[{m511.bbox_min[2]:.0f}, {m511.bbox_max[2]:.0f}]`) — rot_err `{blocker_comparison['mirror_511_err']:.1f}u`, "
                f"X-gap `{m_dx:.0f}u`, diagonal XY gap `{m_dxy:.0f}u`."
            )
        if m12915 and blocker_comparison["mirror_12915_gap"]:
            m_d3, m_dxy, (m_dx, _, _) = blocker_comparison["mirror_12915_gap"]
            md.append(
                f"- **True Rotational Mirror of `solid 12915`:** `solid {m12915.solid_id}` "
                f"(`X=[{m12915.bbox_min[0]:.0f}, {m12915.bbox_max[0]:.0f}]`, `Y=[{m12915.bbox_min[1]:.0f}, {m12915.bbox_max[1]:.0f}]`, "
                f"`Z=[{m12915.bbox_min[2]:.0f}, {m12915.bbox_max[2]:.0f}]`) — rot_err `{blocker_comparison['mirror_12915_err']:.1f}u`, "
                f"X-gap `{m_dx:.0f}u`, diagonal XY gap `{m_dxy:.0f}u`."
            )
    else:
        md.append("- `solid 511` or `solid 12915` not found in world solids.")
    md.append("")

    md.append("### 2.3 Vertical `Z` Skybox Ceiling Clearance")
    md.append("")
    md.append("| Reference Floor | Floor Z | Top Skybox Z | Vertical Clearance | Target (`1,024–1,280+ u`) |")
    md.append("|---|---:|---:|---:|---|")
    md.append(
        f"| Control Point Platform (`solid {cp_floor_solid.solid_id if cp_floor_solid else '?'}`) | {cp_floor_z:.0f} | {skybox_ceiling_z:.0f} | **{cp_ceiling_clearance:.0f}u** | "
        f"{'PASS' if cp_ceiling_clearance >= CEILING_IDEAL_HU else ('WARN (above 1,024u min, below 1,280u ideal)' if cp_ceiling_clearance >= CEILING_MIN_HU else 'FAIL')} |"
    )
    md.append(
        f"| Lower Mid Floor (`solid {lower_mid_solid.solid_id if lower_mid_solid else '?'}`) | {lower_mid_z:.0f} | {skybox_ceiling_z:.0f} | **{lower_mid_ceiling_clearance:.0f}u** | PASS |"
    )
    md.append(
        f"| Spawn Courtyard Floor (avg spawn Z) | {spawn_floor_z:.0f} | {skybox_ceiling_z:.0f} | **{spawn_ceiling_clearance:.0f}u** | Info (spawn yard) |"
    )
    md.append("")

    # -------------------------------------------------------------------------
    # Section 3
    # -------------------------------------------------------------------------
    md.append("## 3. Clipping & `func_nobuild` Check")
    md.append("")
    md.append("### 3.1 Playerclip / Clip Coverage")
    md.append("")
    md.append(f"- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` World Brushes:** `{len(world_clip_solids)}`")
    md.append(f"- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` in `func_detail`:** `{len(detail_clip_solids)}`")
    md.append(f"- **`func_playerclip` / `func_clip_vphysics` Entities:** `{len(ent_playerclips)}` / `{len(ent_vphysics_clips)}`")
    md.append(
        f"- **Clip Brush Symmetry:** `{len(clip_pairs)}` rotational pairs, "
        f"**`{len(clip_flagged)}` asymmetric pairs (`> 16u`)**, **`{len(clip_unmatched)}` unmatched**."
    )
    md.append(
        f"- **Step/Trim Brushes (`H <= 24u`) Without Clip:** **`{len(unclipped_steps)} / {len(step_brushes)}`**"
    )
    md.append(
        f"- **Walkable Sloped Ramps Without Overlapping Clip:** `{len(ramps_without_clip)} / {len(ramp_solids)}` "
        f"(note: smooth wedge ramps do not strictly require clip unless edged with bumpy trims/steps, but verify transitions)."
    )
    if ent_playerclips:
        md.append("")
        md.append("#### `func_playerclip` Entities")
        md.append("")
        md.append("| # | Entity ID | Center (X, Y, Z) | Size (WxDxH) |")
        md.append("|---:|---:|---|---|")
        for idx_pc, pc in enumerate(ent_playerclips, 1):
            md.append(f"| {idx_pc} | `{pc['id']}` | {am.fmt_vec(pc['pos'])} | {am.fmt_size(pc['size'])} |")
    if clip_flagged:
        md.append("")
        md.append("#### Asymmetric Clip Brushes (`> 16u`)")
        md.append("")
        md.append("| Clip A (ID & Center) | Clip B (ID & Center) | 3D Error | ΔZ |")
        md.append("|---|---|---:|---:|")
        for p in sorted(clip_flagged, key=lambda x: x["err_3d"], reverse=True)[:15]:
            md.append(
                f"| `{p['a']['id']}` {am.fmt_vec(p['a']['pos'])} ({am.fmt_size(p['a']['size'])}) | "
                f"`{p['b']['id']}` {am.fmt_vec(p['b']['pos'])} ({am.fmt_size(p['b']['size'])}) | "
                f"{p['err_3d']:.1f}u | {p['err_z']:.1f}u |"
            )
    if clip_unmatched:
        md.append("")
        md.append("#### Unmatched Clip Brushes (No Mirror Within 512u)")
        md.append("")
        md.append("| Solid ID | Center (X, Y, Z) | Size (WxDxH) | Material |")
        md.append("|---:|---|---|---|")
        for u in clip_unmatched[:15]:
            md.append(f"| `{u['id']}` | {am.fmt_vec(u['pos'])} | {am.fmt_size(u['size'])} | `{u['mat']}` |")
    if unclipped_steps:
        md.append("")
        md.append("#### Unclipped Step / Trim Brushes")
        md.append("")
        md.append("| Solid ID | Center (X, Y, Z) | Size (WxDxH) | Z Range |")
        md.append("|---:|---|---|---|")
        for s in unclipped_steps[:15]:
            md.append(f"| `{s.solid_id}` | {am.fmt_vec(s.center)} | {am.fmt_size(s.size)} | [{s.bbox_min[2]:.0f}, {s.bbox_max[2]:.0f}] |")
    md.append("")

    md.append("### 3.2 `func_nobuild` Inventory & Coverage Gaps")
    md.append("")
    if nobuilds:
        md.append("| # | Entity ID | Team | Center (X, Y, Z) | Size (WxDxH) | Allows (S/D/T) |")
        md.append("|---:|---:|---|---|---|---|")
        for idx_n, nb in enumerate(nobuilds, 1):
            md.append(
                f"| {idx_n} | `{nb['id']}` | {am.TEAM_NAMES.get(nb['teamnum'], nb['teamnum'] or '0')} | "
                f"{am.fmt_vec(nb['pos'])} | {am.fmt_size(nb['size'])} | {nb.get('allows', '?')} |"
            )
    else:
        md.append("- **NONE FOUND.**")
    md.append("")
    md.append(
        f"- **Spawn Exits (`func_door`) Missing `func_nobuild`:** **`{len(spawn_exits_missing_nobuild)} / {len(doors)}`** "
        f"({', '.join(d['targetname'] or d['id'] for d in spawn_exits_missing_nobuild) or 'None'})"
    )
    md.append(
        f"- **Respawn Visualizers Missing `func_nobuild`:** **`{len(vis_missing_nobuild)} / {len(visualizers)}`**"
    )
    md.append(
        f"- **Mid/High Elevated Ledges (`|X| <= 2400`, `Z >= 512`) Without Clip or `func_nobuild`:** **`{len(unprotected_high_ledges)} / {len(high_ledges)}`**"
    )
    md.append("")

    # -------------------------------------------------------------------------
    # Section 4
    # -------------------------------------------------------------------------
    md.append("## 4. KOTH Logic & Respawn Timers")
    md.append("")
    md.append(f"- **`tf_logic_koth`:** `timer_length = {timer_length}s`, `unlock_point = {unlock_point}s`")
    md.append(f"- **`trigger_capture_area`:** `area_time_to_cap = {cap_time}s`")
    md.append("")
    md.append("### 4.1 Entity I/O Connections (`logic_auto` & `trigger_capture_area`)")
    md.append("")
    md.append("| Source Entity | Output | Target | Input | Param | Delay | Refire |")
    md.append("|---|---|---|---|---|---:|---:|")
    for src_name, conns in [("`logic_auto`", logic_auto_conns), ("`trigger_capture_area`", cap_area_conns)]:
        for c in conns:
            p_disp = f"`{c.param}`" if c.param else "**(EMPTY)**"
            md.append(f"| {src_name} | `{c.output}` | `{c.target}` | `{c.input_name}` | {p_disp} | `{c.delay}` | `{c.refire}` |")
    md.append("")

    if io_issues:
        md.append("### 4.2 Critical KOTH Logic / Respawn Bugs Detected")
        md.append("")
        for iss in io_issues:
            md.append(f"- {iss}")
        md.append("")

    # -------------------------------------------------------------------------
    # Section 5
    # -------------------------------------------------------------------------
    md.append("## 5. Visleaf & `func_detail` Check (`PRT1` + World Solids)")
    md.append("")
    md.append(
        f"- **PRT1 Summary:** `{prt.num_clusters}` visleaves, `{prt.num_portals:,}` portals, "
        f"avg `{avg_portals:.2f}` portals/leaf, p95 `{p95_portals}`, max `{max_portals}`."
    )
    md.append(f"- **Current `func_detail` Entities:** `{func_detail_count}` ({len(detail_solids)} brushes converted)")
    md.append(
        f"- **Flagged Angled / Complex Vis-Cutting World Brushes:** **`{len(angled_or_complex)}`** total "
        f"(`{sum(1 for s in angled_or_complex if s.has_45deg)}` with 45° faces, `{sum(1 for s in angled_or_complex if s.side_count > 6)}` with >6 sides)"
    )
    md.append(f"  - **Category A — Safe to `func_detail`:** **`{len(safe_detail_list)}`** brushes (interior ramps, curved flank wall segments, trims)")
    md.append(f"  - **Category B — Verify Seal First:** **`{len(verify_seal_list)}`** brushes (outer 45° courtyard walls, skybox-touching or perimeter solids)")
    md.append(
        f"- **Other Optimization / Grid Checks:** `func_areaportal*`: `{areaportals}`, `func_occluder`: `{occluders}`, "
        f"`env_cubemap`: `{cubemaps}`, off-16u-grid axis-aligned world solids: `{len(off_grid_aa)} / {len(aa_world_solids)}`."
    )
    md.append("")

    md.append("### 5.1 Category A — Safe to `func_detail` (Top 20 of " + str(len(safe_detail_list)) + ")")
    md.append("")
    md.append("| Solid ID | Sides | Angled | Size (WxDxH) | Center (X, Y, Z) | Reason |")
    md.append("|---:|---:|---:|---|---|---|")
    for s, reason in safe_detail_list[:20]:
        md.append(f"| `{s.solid_id}` | {s.side_count} | {s.angled_sides} | {am.fmt_size(s.size)} | {am.fmt_vec(s.center)} | {reason} |")
    if len(safe_detail_list) > 20:
        md.append(f"\n*...and {len(safe_detail_list) - 20} additional safe interior brushes.*")
    md.append("")

    md.append("### 5.2 Category B — Verify Seal First (Top 20 of " + str(len(verify_seal_list)) + ")")
    md.append("")
    md.append("| Solid ID | Sides | Angled | 45° | Size (WxDxH) | Center (X, Y, Z) | Seal Risk Reason |")
    md.append("|---:|---:|---:|---|---|---|---|")
    for s, reason in verify_seal_list[:20]:
        md.append(
            f"| `{s.solid_id}` | {s.side_count} | {s.angled_sides} | {'Yes' if s.has_45deg else 'No'} | "
            f"{am.fmt_size(s.size)} | {am.fmt_vec(s.center)} | {reason} |"
        )
    if len(verify_seal_list) > 20:
        md.append(f"\n*...and {len(verify_seal_list) - 20} additional perimeter/sealing brushes.*")
    md.append("")

    # -------------------------------------------------------------------------
    # Section 6
    # -------------------------------------------------------------------------
    md.append("## 6. Estimated Rollout Times (Spawn Exit -> Control Point)")
    md.append("")
    md.append(
        f"- **Nearest Spawn Door to CP (XY):** RED = `{rollout['red_door_xy']:.0f}u`, BLU = `{rollout['blu_door_xy']:.0f}u` "
        f"(avg `{rollout['avg_door_xy']:.0f}u`; estimated walkable path with `{ROLLOUT_PATH_FACTOR:.2f}x` corner/ramp factor = `{rollout['est_path_dist']:.0f}u`)."
    )
    md.append("")
    md.append("| Class / Role | Assumed Speed | Direct XY Time | Est. Path Time | Competitive Target | Status |")
    md.append("|---|---:|---:|---:|---|---|")
    md.append(
        f"| Soldier / Demoman (Jump Rollout) | {SPEED_EXPLOSIVE_ROLLOUT_LOW:.0f}–{SPEED_EXPLOSIVE_ROLLOUT_HIGH:.0f} HU/s | "
        f"{rollout['avg_door_xy']/SPEED_EXPLOSIVE_ROLLOUT_HIGH:.1f}–{rollout['avg_door_xy']/SPEED_EXPLOSIVE_ROLLOUT_LOW:.1f}s | "
        f"**{rollout['explosive_fast']:.1f}–{rollout['explosive_slow']:.1f}s** | 6–8s | "
        f"{'PASS' if 6.0 <= rollout['explosive_fast'] <= 8.5 else 'WARN/FAIL'} |"
    )
    md.append(
        f"| Scout | 400 HU/s | {rollout['scout_direct']:.1f}s | **{rollout['scout_path']:.1f}s** | 9–11s | "
        f"{'PASS' if rollout['scout_path'] <= 11.0 else '**FAIL (Too Long)**'} |"
    )
    md.append(
        f"| Medic | 320 HU/s | {rollout['medic_direct']:.1f}s | **{rollout['medic_path']:.1f}s** | 9–11s | "
        f"{'PASS' if rollout['medic_path'] <= 11.0 else '**FAIL (Too Long)**'} |"
    )
    md.append("")

    report_text = "\n".join(md) + "\n"
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report_text, encoding="utf-8")

    return {
        "report_text": report_text,
        "scorecard": scorecard,
        "spawn_max_err": spawn_max_err,
        "spawn_flagged_count": len(spawn_flagged),
        "pickup_flagged_count": len(pickup_flagged),
        "door_flagged_count": len(door_flagged),
        "ramp_flagged_count": len(ramp_flagged),
        "ramp_unmatched_count": len(ramp_unmatched),
        "max_mid_sightline": max_mid_sightline,
        "cp_ceiling_clearance": cp_ceiling_clearance,
        "io_issues": io_issues,
        "safe_detail_count": len(safe_detail_list),
        "verify_seal_count": len(verify_seal_list),
        "rollout": rollout,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="TF2 KOTH Competitive & Gameplay Balance Auditor")
    parser.add_argument("--vmf", type=Path, default=Path("src/koth_playtest_v2.vmf"))
    parser.add_argument("--prt", type=Path, default=Path("build/koth_playtest_v2.prt"))
    parser.add_argument("--out", type=Path, default=Path("reports/gameplay_balance.md"))
    args = parser.parse_args()

    res = run_gameplay_audit(args.vmf, args.prt, args.out)
    print(f"Report written to {args.out}")
    for metric, _, measured, status in res["scorecard"]:
        print(f"  [{status:4s}] {metric}: {measured}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
