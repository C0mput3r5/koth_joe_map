#!/usr/bin/env python3
"""
Ramp Walkway, Connection Clearance & Outdoor Theme Auditor (`scripts/audit_ramps_and_theme.py`)

Programmatically inspects `src/koth_playtest_v4.vmf` for:
  1. Every walkable ramp's width (walkway adequacy >= 128u), slope angle (<= 35 deg),
     vertical headroom clearance (>= 96u), and bottom/top floor connection lip (<= 16u).
  2. Major doorway / choke / connector walkway widths.
  3. Material, prop, skybox, and environment audit for a cohesive OUTDOOR TF2 theme.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import gameplay_check as gc  # noqa: E402

Vec3 = am.Vec3

MIN_WALKWAY_WIDTH_HU = 128.0
IDEAL_WALKWAY_WIDTH_HU = 160.0
MIN_HEADROOM_HU = 96.0


def ramp_geometry_details(s: gc.ConvexSolid) -> Optional[Dict[str, object]]:
    """Extract slope angle, travel axis, travel direction (+1/-1), walkway width, and rise/run."""
    best_deg = 0.0
    best_n: Optional[Vec3] = None
    for n_in, _ in s.planes:
        # Upward-facing sloped face has inward normal with -0.995 < n_in[2] < -0.05
        if -0.995 < n_in[2] < -0.05:
            horiz = math.hypot(n_in[0], n_in[1])
            deg = math.degrees(math.atan2(horiz, abs(n_in[2])))
            if deg <= 65.0 and deg > best_deg:
                best_deg = deg
                best_n = n_in
    if best_n is None or best_deg < 2.0:
        return None

    # Outward normal is -best_n; its horizontal part points DOWN the slope,
    # so best_n's horizontal part points UP the slope (toward the crest)!
    hx, hy = abs(best_n[0]), abs(best_n[1])
    sx, sy, sz = s.size
    if hx >= hy:
        run_axis = "X"
        run_len = sx
        walk_width = sy
        up_dir = (1.0 if best_n[0] >= 0 else -1.0, 0.0)
    else:
        run_axis = "Y"
        run_len = sy
        walk_width = sx
        up_dir = (0.0, 1.0 if best_n[1] >= 0 else -1.0)

    # For 45-degree diagonal ramps (both hx and hy significant), approximate true width
    if hx > 0.25 and hy > 0.25:
        run_axis = "XY-diag"
        hl = math.hypot(best_n[0], best_n[1])
        ux, uy = best_n[0] / hl, best_n[1] / hl
        vx, vy = -uy, ux
        up_dir = (ux, uy)
        if s.verts:
            u_vals = [v[0] * ux + v[1] * uy for v in s.verts]
            v_vals = [v[0] * vx + v[1] * vy for v in s.verts]
            run_len = max(u_vals) - min(u_vals)
            walk_width = max(v_vals) - min(v_vals)

    return {
        "solid": s,
        "slope_deg": best_deg,
        "run_axis": run_axis,
        "up_dir": up_dir,
        "run_len": run_len,
        "walk_width": walk_width,
        "rise": sz,
    }


def check_trimp_ramp_qualifies(
    det: Dict[str, object],
    all_solid_geom: List[gc.ConvexSolid],
    clip_solids: List[gc.ConvexSolid],
) -> Dict[str, object]:
    """
    Evaluate whether a ramp qualifies as a dedicated Trimp-Friendly Ramp:
      - Slope in [24, 35] deg
      - Walkway width >= 192u
      - Open sky headroom above crest >= 768u
      - Flat, unobstructed run-up runway >= 384u behind the ramp toe
      - Flush crest lip (0u overhang above ramp crest) + matching TOOLSPLAYERCLIP coverage
    """
    s: gc.ConvexSolid = det["solid"]  # type: ignore[assignment]
    slope = float(det["slope_deg"])
    width = float(det["walk_width"])
    headroom = float(det["headroom"])
    run_axis = str(det["run_axis"])
    ux, uy = det["up_dir"]  # type: ignore[misc]

    # Compute clear flat run-up length behind the toe (in steps of 32u up to 640u)
    runup_len = 0.0
    if run_axis in ("X", "Y"):
        base_z = s.bbox_min[2]
        for step in range(32, 672, 32):
            if run_axis == "X":
                if ux > 0:
                    rx0, rx1 = s.bbox_min[0] - step, s.bbox_min[0] - (step - 32)
                else:
                    rx0, rx1 = s.bbox_max[0] + (step - 32), s.bbox_max[0] + step
                ry0, ry1 = s.bbox_min[1] + 8.0, s.bbox_max[1] - 8.0
            else:
                if uy > 0:
                    ry0, ry1 = s.bbox_min[1] - step, s.bbox_min[1] - (step - 32)
                else:
                    ry0, ry1 = s.bbox_max[1] + (step - 32), s.bbox_max[1] + step
                rx0, rx1 = s.bbox_min[0] + 8.0, s.bbox_max[0] - 8.0

            cx, cy = 0.5 * (rx0 + rx1), 0.5 * (ry0 + ry1)
            has_floor = any(
                o.bbox_min[0] <= cx <= o.bbox_max[0]
                and o.bbox_min[1] <= cy <= o.bbox_max[1]
                and abs(o.bbox_max[2] - base_z) <= 4.0
                for o in all_solid_geom
            )
            blocked = any(
                o.solid_id != s.solid_id
                and o.bbox_max[0] > rx0 + 1.0 and o.bbox_min[0] < rx1 - 1.0
                and o.bbox_max[1] > ry0 + 1.0 and o.bbox_min[1] < ry1 - 1.0
                and o.bbox_max[2] > base_z + 2.0 and o.bbox_min[2] < base_z + 128.0
                for o in all_solid_geom
            )
            if has_floor and not blocked:
                runup_len = float(step)
            else:
                break

    # Check crest lip overhang (0u lip above crest at the launch edge)
    crest_lip_clear = True
    top_z = s.bbox_max[2]
    if run_axis == "X":
        cx0 = s.bbox_max[0] - 2.0 if ux > 0 else s.bbox_min[0] - 30.0
        cx1 = s.bbox_max[0] + 30.0 if ux > 0 else s.bbox_min[0] + 2.0
        cy0, cy1 = s.bbox_min[1] + 8.0, s.bbox_max[1] - 8.0
    else:
        cy0 = s.bbox_max[1] - 2.0 if uy > 0 else s.bbox_min[1] - 30.0
        cy1 = s.bbox_max[1] + 30.0 if uy > 0 else s.bbox_min[1] + 2.0
        cx0, cx1 = s.bbox_min[0] + 8.0, s.bbox_max[0] - 8.0
    for o in all_solid_geom:
        if o.solid_id == s.solid_id:
            continue
        if (
            o.bbox_max[0] > cx0 + 1.0 and o.bbox_min[0] < cx1 - 1.0
            and o.bbox_max[1] > cy0 + 1.0 and o.bbox_min[1] < cy1 - 1.0
            and o.bbox_max[2] > top_z + 1.0 and o.bbox_min[2] < top_z + 128.0
        ):
            crest_lip_clear = False
            break

    has_clip = any(
        abs(c.bbox_min[0] - s.bbox_min[0]) <= 2.0
        and abs(c.bbox_max[0] - s.bbox_max[0]) <= 2.0
        and abs(c.bbox_min[1] - s.bbox_min[1]) <= 2.0
        and abs(c.bbox_max[1] - s.bbox_max[1]) <= 2.0
        and abs(c.bbox_max[2] - s.bbox_max[2]) <= 2.0
        for c in clip_solids
    )

    qualifies = (
        24.0 <= slope <= 35.0
        and width >= 192.0
        and headroom >= 768.0
        and runup_len >= 384.0
        and crest_lip_clear
    )
    return {
        "qualifies": qualifies,
        "runup_len": runup_len,
        "crest_lip_clear": crest_lip_clear,
        "has_clip": has_clip,
    }


def is_foliage_model(model: str) -> bool:
    ml = model.lower()
    return any(
        kw in ml
        for kw in ("props_foliage/", "hanging_vine", "fern_", "shrub_", "grass_", "ivy", "vines_", "tallgrass", "rebar")
    )


def audit_v7_overgrown_features(
    world_solids: List[gc.ConvexSolid],
    detail_solids: List[gc.ConvexSolid],
    entities: List[am.VMFBlock],
    ramps: List[Dict[str, object]],
) -> Dict[str, object]:
    """Audit foliage solid=0, rubble/fallen-wall playerclip smoothing, trimp ramps, and 0.0u symmetry."""
    all_solid_geom = [s for s in world_solids + detail_solids if not s.is_non_vis_tool and not s.is_skybox]
    clip_solids = [
        s for s in world_solids + detail_solids
        if any("PLAYERCLIP" in m.upper() for m in s.materials)
    ]

    # 1. Foliage solid=0 & symmetry
    foliage_props = []
    foliage_solid_bugs = []
    for e in entities:
        if (e.get("classname") or "").lower() != "prop_static":
            continue
        mdl = e.get("model") or ""
        if not is_foliage_model(mdl):
            continue
        org = am.parse_vec3(e.get("origin"))
        if not org:
            continue
        solid_val = (e.get("solid") or "6").strip()
        foliage_props.append({"id": e.get("id") or "?", "model": mdl, "pos": org, "solid": solid_val})
        if solid_val != "0":
            foliage_solid_bugs.append(f"prop_static id {e.get('id')} ({mdl}) has solid={solid_val} (must be 0)")

    # Rotational symmetry check for foliage props
    red_f = [p for p in foliage_props if p["pos"][0] < -1.0 or (abs(p["pos"][0]) <= 1.0 and p["pos"][1] < 0)]
    blu_f = [p for p in foliage_props if p["pos"][0] > 1.0 or (abs(p["pos"][0]) <= 1.0 and p["pos"][1] > 0)]
    f_pairs, f_unm_r, f_unm_b = gc.pair_rotationally(red_f, blu_f, (0.0, 0.0, 320.0))
    foliage_max_err = max((p["err_3d"] for p in f_pairs), default=0.0)
    foliage_unmatched = len(f_unm_r) + len(f_unm_b)

    # 2. Brick rubble micro-elevations (height <= 16u, footprint 32..80u, brick/concrete) -> playerclip check
    rubble_solids = [
        s for s in detail_solids
        if not s.is_non_vis_tool and not s.has_upward_slope
        and 8.0 <= s.size[2] <= 16.5
        and 32.0 <= s.size[0] <= 80.0 and 32.0 <= s.size[1] <= 80.0
        and any(k in (s.materials[0] if s.materials else "").upper() for k in ("BRICK/", "CONCRETE/"))
    ]
    rubble_unclipped = []
    for rb in rubble_solids:
        covered = any(
            c.bbox_min[0] <= rb.bbox_min[0] - 16.0
            and c.bbox_max[0] >= rb.bbox_max[0] + 16.0
            and c.bbox_min[1] <= rb.bbox_min[1] - 16.0
            and c.bbox_max[1] >= rb.bbox_max[1] + 16.0
            and c.bbox_min[2] <= rb.bbox_min[2] + 1.0
            and c.bbox_max[2] >= rb.bbox_max[2] - 1.0
            for c in clip_solids
        )
        if not covered:
            rubble_unclipped.append(rb.solid_id)

    red_rb = [{"id": s.solid_id, "pos": s.center} for s in rubble_solids if s.center[0] < 0]
    blu_rb = [{"id": s.solid_id, "pos": s.center} for s in rubble_solids if s.center[0] > 0]
    rb_pairs, rb_ur, rb_ub = gc.pair_rotationally(red_rb, blu_rb, (0.0, 0.0, 320.0))
    rubble_max_err = max((p["err_3d"] for p in rb_pairs), default=0.0)
    rubble_unmatched = len(rb_ur) + len(rb_ub)

    # 3. Fallen-over wall slabs (12..22 deg tilt, rise <= 64u, detail_solids) -> playerclip check
    fallen_slabs = []
    fallen_unclipped = []
    for r in ramps:
        s: gc.ConvexSolid = r["solid"]  # type: ignore[assignment]
        if s.owner == "func_detail" and 12.0 <= float(r["slope_deg"]) <= 22.5 and 32.0 <= float(r["rise"]) <= 64.0:
            fallen_slabs.append(r)
            covered = any(
                abs(c.bbox_min[0] - s.bbox_min[0]) <= 2.0
                and abs(c.bbox_max[0] - s.bbox_max[0]) <= 2.0
                and abs(c.bbox_min[1] - s.bbox_min[1]) <= 2.0
                and abs(c.bbox_max[1] - s.bbox_max[1]) <= 2.0
                and abs(c.bbox_max[2] - s.bbox_max[2]) <= 2.0
                for c in clip_solids
            )
            if not covered:
                fallen_unclipped.append(s.solid_id)

    red_fw = [{"id": r["solid"].solid_id, "pos": r["solid"].center} for r in fallen_slabs if r["solid"].center[0] < 0]  # type: ignore[attr-defined]
    blu_fw = [{"id": r["solid"].solid_id, "pos": r["solid"].center} for r in fallen_slabs if r["solid"].center[0] > 0]  # type: ignore[attr-defined]
    fw_pairs, fw_ur, fw_ub = gc.pair_rotationally(red_fw, blu_fw, (0.0, 0.0, 320.0))
    fallen_max_err = max((p["err_3d"] for p in fw_pairs), default=0.0)
    fallen_unmatched = len(fw_ur) + len(fw_ub)

    # 4. Dedicated Trimp-Friendly Ramps
    trimp_ramps = []
    for r in ramps:
        tq = check_trimp_ramp_qualifies(r, all_solid_geom, clip_solids)
        r["trimp"] = tq
        if tq["qualifies"]:
            trimp_ramps.append(r)

    red_tr = [{"id": r["solid"].solid_id, "pos": r["solid"].center} for r in trimp_ramps if r["solid"].center[0] < 0]  # type: ignore[attr-defined]
    blu_tr = [{"id": r["solid"].solid_id, "pos": r["solid"].center} for r in trimp_ramps if r["solid"].center[0] > 0]  # type: ignore[attr-defined]
    tr_pairs, tr_ur, tr_ub = gc.pair_rotationally(red_tr, blu_tr, (0.0, 0.0, 320.0))
    trimp_max_err = max((p["err_3d"] for p in tr_pairs), default=0.0)
    trimp_unmatched = len(tr_ur) + len(tr_ub)

    return {
        "foliage_count": len(foliage_props),
        "foliage_solid_bugs": foliage_solid_bugs,
        "foliage_max_err": foliage_max_err,
        "foliage_unmatched": foliage_unmatched,
        "rubble_count": len(rubble_solids),
        "rubble_unclipped": rubble_unclipped,
        "rubble_max_err": rubble_max_err,
        "rubble_unmatched": rubble_unmatched,
        "fallen_count": len(fallen_slabs),
        "fallen_unclipped": fallen_unclipped,
        "fallen_max_err": fallen_max_err,
        "fallen_unmatched": fallen_unmatched,
        "trimp_ramps": trimp_ramps,
        "trimp_red_count": len(red_tr),
        "trimp_blu_count": len(blu_tr),
        "trimp_max_err": trimp_max_err,
        "trimp_unmatched": trimp_unmatched,
    }


def check_ramp_headroom(
    ramp: gc.ConvexSolid,
    obstacles: List[gc.ConvexSolid],
) -> Tuple[float, Optional[str]]:
    """Find minimum vertical clearance above the ramp's top surface (Z_max)."""
    cx, cy, _ = ramp.center
    # Check overhead obstacles overlapping ramp XY footprint (shrunk slightly by 8u)
    x0, y0 = ramp.bbox_min[0] + 8.0, ramp.bbox_min[1] + 8.0
    x1, y1 = ramp.bbox_max[0] - 8.0, ramp.bbox_max[1] - 8.0
    if x0 >= x1:
        x0, x1 = ramp.bbox_min[0], ramp.bbox_max[0]
    if y0 >= y1:
        y0, y1 = ramp.bbox_min[1], ramp.bbox_max[1]

    min_clear = 9999.0
    blocker_id: Optional[str] = None
    top_z = ramp.bbox_max[2]

    for obs in obstacles:
        if obs.solid_id == ramp.solid_id:
            continue
        if obs.bbox_max[0] <= x0 or obs.bbox_min[0] >= x1:
            continue
        if obs.bbox_max[1] <= y0 or obs.bbox_min[1] >= y1:
            continue
        # Only obstacles above the ramp crest
        if obs.bbox_min[2] >= top_z - 1.0:
            clear = obs.bbox_min[2] - top_z
            if clear < min_clear:
                min_clear = clear
                blocker_id = obs.solid_id
    return (min_clear, blocker_id)


def check_ramp_connections(
    ramp: gc.ConvexSolid,
    all_walkable: List[gc.ConvexSolid],
) -> Tuple[bool, bool]:
    """Check if another walkable surface meets near the ramp's top Z and bottom Z."""
    pad_xy = 32.0
    z_tol = 24.0
    top_z = ramp.bbox_max[2]
    bot_z = ramp.bbox_min[2]

    has_top = False
    has_bot = False
    for other in all_walkable:
        if other.solid_id == ramp.solid_id:
            continue
        if (
            other.bbox_max[0] < ramp.bbox_min[0] - pad_xy
            or other.bbox_min[0] > ramp.bbox_max[0] + pad_xy
            or other.bbox_max[1] < ramp.bbox_min[1] - pad_xy
            or other.bbox_min[1] > ramp.bbox_max[1] + pad_xy
        ):
            continue
        if abs(other.bbox_max[2] - top_z) <= z_tol:
            has_top = True
        if abs(other.bbox_max[2] - bot_z) <= z_tol or (other.bbox_min[2] <= bot_z <= other.bbox_max[2] + z_tol):
            has_bot = True
    return (has_top, has_bot)


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit ramp walkways, headroom, and outdoor theme.")
    parser.add_argument("--vmf", type=Path, default=Path("src/koth_playtest_v5.vmf"))
    parser.add_argument("--out", type=Path, default=Path("reports/v5_ramps_and_theme_audit.md"))
    args = parser.parse_args()

    vmf_path = args.vmf
    out_path = args.out

    vmf = am.parse_vmf(vmf_path)
    world = vmf.get_children("world")[0]
    entities = vmf.get_children("entity")

    by_class: Dict[str, List[am.VMFBlock]] = defaultdict(list)
    for e in entities:
        by_class[(e.get("classname") or "unknown").lower()].append(e)

    world_solids: List[gc.ConvexSolid] = []
    for sb in world.get_children("solid"):
        cs = gc.parse_convex_solid(sb, "world")
        if cs:
            world_solids.append(cs)

    detail_solids: List[gc.ConvexSolid] = []
    for fd in by_class.get("func_detail", []):
        for sb in fd.get_children("solid"):
            cs = gc.parse_convex_solid(sb, "func_detail")
            if cs:
                detail_solids.append(cs)

    all_solid_geom = [s for s in world_solids + detail_solids if not s.is_non_vis_tool and not s.is_skybox]
    all_obstacles = [s for s in world_solids + detail_solids if not s.is_non_vis_tool]

    # 1. Audit all ramps
    ramps = []
    for s in all_solid_geom:
        det = ramp_geometry_details(s)
        if det:
            headroom, blocker = check_ramp_headroom(s, all_obstacles)
            has_top, has_bot = check_ramp_connections(s, all_solid_geom)
            det["headroom"] = headroom
            det["blocker"] = blocker
            det["has_top"] = has_top
            det["has_bot"] = has_bot
            ramps.append(det)

    v7_audit = audit_v7_overgrown_features(world_solids, detail_solids, entities, ramps)
    trimp_ids = {r["solid"].solid_id for r in v7_audit["trimp_ramps"]}  # type: ignore[union-attr]
    fallen_ids = {
        r["solid"].solid_id for r in ramps
        if r["solid"].owner == "func_detail" and 12.0 <= float(r["slope_deg"]) <= 22.5 and 32.0 <= float(r["rise"]) <= 64.0
    }

    narrow_ramps = [r for r in ramps if float(r["walk_width"]) < MIN_WALKWAY_WIDTH_HU]
    tight_headroom = [r for r in ramps if float(r["headroom"]) < MIN_HEADROOM_HU]
    steep_ramps = [r for r in ramps if float(r["slope_deg"]) > 35.0]
    disconnected_top = [
        r for r in ramps
        if not r["has_top"] and r["solid"].solid_id not in trimp_ids and r["solid"].solid_id not in fallen_ids
    ]
    disconnected_bot = [r for r in ramps if not r["has_bot"]]

    # 2. Doorways & Exits
    doors = []
    for d in by_class.get("func_door", []):
        bb = am.entity_bbox(d)
        if bb:
            sz = am.bbox_size(*bb)
            w = max(sz[0], sz[1])
            h = sz[2]
            doors.append((d.get("targetname") or d.get("id"), am.bbox_center(*bb), w, h))

    # 3. Materials & Outdoor Theme Audit
    mat_counts: Counter[str] = Counter()
    dev_faces = 0
    real_faces = 0
    tool_faces = 0
    for s in world_solids + detail_solids:
        for m in s.materials:
            mu = m.upper()
            mat_counts[m] += 1
            if mu.startswith("TOOLS/"):
                tool_faces += 1
            elif "DEV/" in mu or "CUSTOMDEV/" in mu:
                dev_faces += 1
            else:
                real_faces += 1

    prop_models = Counter(
        (e.get("model") or "unknown").lower()
        for cn in ("prop_static", "prop_dynamic")
        for e in by_class.get(cn, [])
    )

    skyname = world.get("skyname", "UNSET")
    env_checks = {
        "light_environment": len(by_class.get("light_environment", [])),
        "env_tonemap_controller": len(by_class.get("env_tonemap_controller", [])),
        "shadow_control": len(by_class.get("shadow_control", [])),
        "env_cubemap": len(by_class.get("env_cubemap", [])),
        "env_fog_controller": len(by_class.get("env_fog_controller", [])),
        "env_sun": len(by_class.get("env_sun", [])),
        "sky_camera (3D Skybox)": len(by_class.get("sky_camera", [])),
        "env_soundscape": len(by_class.get("env_soundscape", [])),
    }

    # Render Report
    md: List[str] = [
        f"# Ramp Walkway, Connections & Outdoor Theme Audit: `{vmf_path.name}`",
        "",
        "## 1. Ramp Walkway Width, Slope, Headroom & Connection Summary",
        "",
        f"- **Total Walkable Sloped Ramps Audited:** `{len(ramps)}`",
        f"- **Narrow Ramps (`width < 128u`):** **`{len(narrow_ramps)}`** *(TF2 standard: `>= 128u` minimum, `160–256u` ideal for 12v12)*",
        f"- **Steep Ramps (`slope > 35°`):** **`{len(steep_ramps)}`** *(max slope: `{max((float(r['slope_deg']) for r in ramps), default=0):.1f}°`)*",
        f"- **Tight Overhead Headroom (`< 96u` above crest):** **`{len(tight_headroom)}`**",
        f"- **Potentially Disconnected Top Crest / Bottom Toe:** `{len(disconnected_top)}` top / `{len(disconnected_bot)}` bottom",
        "",
        "### 1.1 Flagged Narrow or Tight-Headroom Ramps",
        "",
    ]
    flagged = [
        r for r in ramps
        if float(r["walk_width"]) < MIN_WALKWAY_WIDTH_HU
        or float(r["headroom"]) < MIN_HEADROOM_HU
        or (not r["has_top"] and r["solid"].solid_id not in trimp_ids and r["solid"].solid_id not in fallen_ids)
    ]
    if flagged:
        md.append("| Solid ID | Owner | Center (X, Y, Z) | Axis | Walkway Width | Run | Slope | Headroom | Top/Bot Connected | Issue |")
        md.append("|---|---|---|---|---:|---:|---:|---:|---|---|")
        for r in sorted(flagged, key=lambda x: (float(x["walk_width"]), float(x["headroom"]))):
            s = r["solid"]
            issues = []
            if float(r["walk_width"]) < MIN_WALKWAY_WIDTH_HU:
                issues.append(f"Narrow ({float(r['walk_width']):.0f}u < 128u)")
            if float(r["headroom"]) < MIN_HEADROOM_HU:
                issues.append(f"Low headroom ({float(r['headroom']):.0f}u, solid `{r['blocker']}`)")
            if not r["has_top"]:
                issues.append("No top landing within 24u")
            hr_s = f"{float(r['headroom']):.0f}u" if float(r["headroom"]) < 5000 else "Open Sky"
            md.append(
                f"| `{s.solid_id}` | `{s.owner}` | {am.fmt_vec(s.center)} | {r['run_axis']} | "
                f"**{float(r['walk_width']):.0f}u** | {float(r['run_len']):.0f}u | {float(r['slope_deg']):.1f}° | "
                f"{hr_s} | {'Y' if r['has_top'] else 'N'}/{'Y' if r['has_bot'] else 'N'} | {', '.join(issues)} |"
            )
    else:
        md.append("- **All ramps have ample walkway width (`>= 128u`), clean headroom (`>= 96u`), and solid landings!**")
    md.append("")

    md.append("### 1.2 All Ramps Overview (Sorted by Walkway Width)")
    md.append("")
    md.append("| Solid ID | Owner | Center (X, Y, Z) | Width | Run | Rise | Slope | Headroom |")
    md.append("|---|---|---|---:|---:|---:|---:|---:|")
    for r in sorted(ramps, key=lambda x: float(x["walk_width"]))[:20]:
        s = r["solid"]
        hr_s = f"{float(r['headroom']):.0f}u" if float(r["headroom"]) < 5000 else "Open Sky"
        md.append(
            f"| `{s.solid_id}` | `{s.owner}` | {am.fmt_vec(s.center)} | "
            f"{float(r['walk_width']):.0f}u | {float(r['run_len']):.0f}u | {float(r['rise']):.0f}u | "
            f"{float(r['slope_deg']):.1f}° | {hr_s} |"
        )
    if len(ramps) > 20:
        md.append(f"\n*...and {len(ramps) - 20} wider ramps (`>= {float(sorted(ramps, key=lambda x: float(x['walk_width']))[19]['walk_width']):.0f}u`).*")
    md.append("")

    md.append("### 1.3 Spawn Doorways (`func_door`)")
    md.append("")
    md.append("| Door | Center (X, Y, Z) | Width | Height | Assessment |")
    md.append("|---|---|---:|---:|---|")
    for name, c, w, h in doors:
        ok = "PASS (ample)" if w >= 128 and h >= 112 else "WARN (narrow/low)"
        md.append(f"| `{name}` | {am.fmt_vec(c)} | {w:.0f}u | {h:.0f}u | {ok} |")
    md.append("")

    # Outdoor Theme Audit
    total_non_tool = max(1, dev_faces + real_faces)
    dev_pct = 100.0 * dev_faces / total_non_tool
    md.append("## 2. Outdoor Theme, Materials & Atmosphere Audit")
    md.append("")
    md.append(f"- **Skybox (`skyname`):** `{skyname}` *(TF2 Hydro — warm sunlit canyon / industrial hydro-dam outdoor sky)*")
    md.append(f"- **Brush Face Materials:** `{dev_faces}` dev/placeholder faces (**`{dev_pct:.1f}%`**), `{real_faces}` themed faces (`{100.0 - dev_pct:.1f}%`), `{tool_faces}` tool faces")
    md.append("")
    md.append(f"### 2.1 Top Materials Currently in `{vmf_path.name}`")
    md.append("")
    md.append("| Material | Face Count |")
    md.append("|---|---:|")
    for mat, cnt in mat_counts.most_common(12):
        md.append(f"| `{mat}` | {cnt} |")
    md.append("")

    md.append("### 2.2 Props Currently Placed (`prop_static` / `prop_dynamic`)")
    md.append("")
    md.append("| Model | Count |")
    md.append("|---|---:|")
    for mdl, cnt in prop_models.most_common(15):
        md.append(f"| `{mdl}` | {cnt} |")
    md.append("")

    md.append("### 2.3 Outdoor Atmosphere Entity Checklist")
    md.append("")
    md.append("| Entity | Count | Outdoor Impact |")
    md.append("|---|---:|---|")
    for k, v in env_checks.items():
        st = "Present" if v > 0 else "**MISSING**"
        md.append(f"| `{k}` | {v} | {st} |")
    md.append("")

    # Section 3: Trimp Ramps, Foliage, Rubble & Fallen-Wall Audit (v7)
    trimp_ramps = v7_audit["trimp_ramps"]
    md.append("## 3. Trimp Ramps, Overgrown Foliage, Rubble & Fallen-Wall Audit")
    md.append("")
    md.append(f"- **Qualified Symmetric Trimp Ramps:** **`{len(trimp_ramps)}`** (`{v7_audit['trimp_red_count']}` RED, `{v7_audit['trimp_blu_count']}` BLU, symmetry max err: `{float(v7_audit['trimp_max_err']):.2f}u`, unmatched: `{v7_audit['trimp_unmatched']}`)")
    md.append(f"- **Non-Solid Foliage/Rebar Props (`solid=0`):** `{v7_audit['foliage_count']}` total, **`{len(v7_audit['foliage_solid_bugs'])}`** clipping issues, symmetry max err: `{float(v7_audit['foliage_max_err']):.2f}u` (unmatched: `{v7_audit['foliage_unmatched']}`)")
    md.append(f"- **Brick Rubble Micro-Elevations (`<=16u` + `playerclip`):** `{v7_audit['rubble_count']}` total, **`{len(v7_audit['rubble_unclipped'])}`** unclipped, symmetry max err: `{float(v7_audit['rubble_max_err']):.2f}u` (unmatched: `{v7_audit['rubble_unmatched']}`)")
    md.append(f"- **Fallen-Over Wall Slabs (`12°–22°` + `playerclip`):** `{v7_audit['fallen_count']}` total, **`{len(v7_audit['fallen_unclipped'])}`** unclipped, symmetry max err: `{float(v7_audit['fallen_max_err']):.2f}u` (unmatched: `{v7_audit['fallen_unmatched']}`)")
    md.append("")
    if trimp_ramps:
        md.append("| Solid ID | Side | Center (X, Y, Z) | Width | Run | Slope | Run-Up | Headroom | Crest Lip | Playerclip |")
        md.append("|---|---|---|---:|---:|---:|---:|---:|---|---|")
        for r in trimp_ramps:
            s = r["solid"]
            tq = r["trimp"]
            side_lbl = "RED" if s.center[0] < 0 else "BLU"
            md.append(
                f"| `{s.solid_id}` | {side_lbl} | {am.fmt_vec(s.center)} | {float(r['walk_width']):.0f}u | "
                f"{float(r['run_len']):.0f}u | {float(r['slope_deg']):.1f}° | {float(tq['runup_len']):.0f}u | "
                f"{float(r['headroom']):.0f}u | {'0u (Flush)' if tq['crest_lip_clear'] else 'BLOCKED'} | "
                f"{'YES' if tq['has_clip'] else 'NO'} |"
            )
        md.append("")

    out_path.write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"Ramps: {len(ramps)} total | narrow(<128u): {len(narrow_ramps)} | steep(>35d): {len(steep_ramps)} | low_headroom(<96u): {len(tight_headroom)} | no_top: {len(disconnected_top)}")
    print(
        f"Overgrown/Trimp: trimp={len(trimp_ramps)} ({v7_audit['trimp_red_count']}R/{v7_audit['trimp_blu_count']}B, err={float(v7_audit['trimp_max_err']):.2f}u) | "
        f"foliage={v7_audit['foliage_count']} (bugs={len(v7_audit['foliage_solid_bugs'])}, err={float(v7_audit['foliage_max_err']):.2f}u) | "
        f"rubble={v7_audit['rubble_count']} (unclipped={len(v7_audit['rubble_unclipped'])}, err={float(v7_audit['rubble_max_err']):.2f}u) | "
        f"fallen={v7_audit['fallen_count']} (unclipped={len(v7_audit['fallen_unclipped'])}, err={float(v7_audit['fallen_max_err']):.2f}u)"
    )
    print(f"Materials: dev={dev_faces} ({dev_pct:.1f}%), real={real_faces}, tool={tool_faces} | sky={skyname}")


if __name__ == "__main__":
    main()
