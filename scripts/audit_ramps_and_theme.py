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
    """Extract slope angle, travel axis, walkway width, and rise/run of a sloped solid."""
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

    # Horizontal projection of inward normal points UP the slope (or opposite);
    # travel direction is along (best_n[0], best_n[1]), width is perpendicular!
    hx, hy = abs(best_n[0]), abs(best_n[1])
    sx, sy, sz = s.size
    if hx >= hy:
        run_axis = "X"
        run_len = sx
        walk_width = sy
    else:
        run_axis = "Y"
        run_len = sy
        walk_width = sx

    # For 45-degree diagonal ramps (both hx and hy significant), approximate true width
    if hx > 0.25 and hy > 0.25:
        run_axis = "XY-diag"
        # Compute extents projected onto slope dir (ux, uy) and perp dir (-uy, ux)
        hl = math.hypot(best_n[0], best_n[1])
        ux, uy = best_n[0] / hl, best_n[1] / hl
        vx, vy = -uy, ux
        if s.verts:
            u_vals = [v[0] * ux + v[1] * uy for v in s.verts]
            v_vals = [v[0] * vx + v[1] * vy for v in s.verts]
            run_len = max(u_vals) - min(u_vals)
            walk_width = max(v_vals) - min(v_vals)

    return {
        "solid": s,
        "slope_deg": best_deg,
        "run_axis": run_axis,
        "run_len": run_len,
        "walk_width": walk_width,
        "rise": sz,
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
    vmf_path = Path("src/koth_playtest_v4.vmf")
    out_path = Path("reports/v4_ramps_and_theme_audit.md")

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

    narrow_ramps = [r for r in ramps if float(r["walk_width"]) < MIN_WALKWAY_WIDTH_HU]
    tight_headroom = [r for r in ramps if float(r["headroom"]) < MIN_HEADROOM_HU]
    steep_ramps = [r for r in ramps if float(r["slope_deg"]) > 35.0]
    disconnected_top = [r for r in ramps if not r["has_top"]]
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
    flagged = [r for r in ramps if float(r["walk_width"]) < MIN_WALKWAY_WIDTH_HU or float(r["headroom"]) < MIN_HEADROOM_HU or not r["has_top"]]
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
    md.append("### 2.1 Top Materials Currently in `koth_playtest_v4.vmf`")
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

    out_path.write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"Ramps: {len(ramps)} total | narrow(<128u): {len(narrow_ramps)} | steep(>35d): {len(steep_ramps)} | low_headroom(<96u): {len(tight_headroom)} | no_top: {len(disconnected_top)}")
    print(f"Materials: dev={dev_faces} ({dev_pct:.1f}%), real={real_faces}, tool={tool_faces} | sky={skyname}")


if __name__ == "__main__":
    main()
