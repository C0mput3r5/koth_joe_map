#!/usr/bin/env python3
"""
Automated TF2 Map QA, Testing & Review Pipeline (`scripts/run_qa.py`)

Runs a complete, reproducible suite of structural, Hammer-compile, entity-I/O,
kinematics, and competitive gameplay audits against any VMF in `src/` (and its
optional `.prt` in `build/`), writing a structured review report to `reports/`.

Checks performed:
  1. Brush Geometry & Convexity Audit (plane winding, degenerate solids, 16u grid snap)
  2. Outer-Shell Enclosure / Leak Pre-Check (all entities strictly inside sealing hull)
  3. Entity I/O Graph Integrity (every targetname referenced in connections/fields exists)
  4. Spawn Clearance & Containment (inside matching func_respawnroom, no solid overlap, >=72u headroom)
  5. Moving Brush / Swinging Gantry Kinematics Audit (func_door_rotating symmetry, sweep clearance, nobuild)
  6. Areaportal & Optimization Sanity (TOOLS/TOOLSAREAPORTAL, func_detail, cubemaps, lighting)
  7. Competitive & Gameplay Balance Audit (delegates to `scripts/gameplay_check.py`)
  8. Unit Test Suite Execution (runs `scripts/test_map_qa.py` when `--with-tests` is passed)

Exit codes:
  0 = All critical QA gates PASSED
  1 = One or more critical QA gates FAILED
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import audit_ramps_and_theme as art  # noqa: E402
import gameplay_check as gc  # noqa: E402

Vec3 = am.Vec3
VMFBlock = am.VMFBlock

PLAYER_HALF_W = 24.0
PLAYER_HEIGHT = 72.0

# Built-in Source Engine special target keywords that don't need an entity targetname
SPECIAL_TARGETS = {"!self", "!activator", "!caller", "!player", "!picker"}


@dataclass
class QAFinding:
    severity: str  # "CRITICAL", "WARN", "INFO"
    category: str
    message: str


def bbox_intersects(a_min: Vec3, a_max: Vec3, b_min: Vec3, b_max: Vec3, eps: float = 0.5) -> bool:
    return (
        a_min[0] < b_max[0] - eps and a_max[0] > b_min[0] + eps
        and a_min[1] < b_max[1] - eps and a_max[1] > b_min[1] + eps
        and a_min[2] < b_max[2] - eps and a_max[2] > b_min[2] + eps
    )


def player_intersects_convex_solid(pmin: Vec3, pmax: Vec3, obs: gc.ConvexSolid, eps: float = 0.5) -> bool:
    """Separating-axis check between player AABB and a convex solid's inward-normal half-spaces (n . x >= d)."""
    if not bbox_intersects(pmin, pmax, obs.bbox_min, obs.bbox_max, eps=eps):
        return False
    for n, d in obs.planes:
        # obs.planes uses inward-pointing normals (solid interior is n . x >= d).
        # If the AABB corner maximizing n . v is still < d + eps, the AABB is strictly outside this face.
        vx = pmax[0] if n[0] >= 0 else pmin[0]
        vy = pmax[1] if n[1] >= 0 else pmin[1]
        vz = pmax[2] if n[2] >= 0 else pmin[2]
        if n[0] * vx + n[1] * vy + n[2] * vz < d + eps:
            return False
    return True


def walkable_ramp_slope_deg(solid: gc.ConvexSolid) -> Optional[float]:
    """Return the upward-facing sloped-top angle (in degrees from horizontal) if solid is a ramp."""
    if solid.is_non_vis_tool or solid.is_skybox or solid.has_disp:
        return None
    sloped_angles: List[float] = []
    for n, _ in solid.planes:
        # obs.planes uses inward normals; upward-facing face has outward normal +Z => n[2] < 0.
        if -0.995 < n[2] < -0.05:
            ang = math.degrees(math.acos(min(1.0, -n[2])))
            if ang <= 65.0:
                sloped_angles.append(ang)
    if not sloped_angles:
        return None
    return min(sloped_angles)


def audit_vmf_qa(
    vmf_path: Path,
    prt_path: Optional[Path] = None,
    out_report: Optional[Path] = None,
) -> Dict[str, Any]:
    findings: List[QAFinding] = []

    vmf = am.parse_vmf(vmf_path)
    world_blks = vmf.get_children("world")
    world = world_blks[0] if world_blks else VMFBlock("world")
    entities = vmf.get_children("entity")

    by_class: Dict[str, List[VMFBlock]] = defaultdict(list)
    targetnames: Set[str] = set()
    for e in entities:
        cn = (e.get("classname", "unknown") or "unknown").lower()
        by_class[cn].append(e)
        tn = (e.get("targetname") or "").strip()
        if tn:
            targetnames.add(tn.lower())

    # -------------------------------------------------------------------------
    # 1. Brush Geometry, Convexity & Grid Alignment
    # -------------------------------------------------------------------------
    world_solids: List[gc.ConvexSolid] = []
    degenerate_solids: List[str] = []
    empty_mat_solids: List[str] = []
    trigger_on_world: List[str] = []

    for sb in world.get_children("solid"):
        cs = gc.parse_convex_solid(sb, owner="world")
        sid = sb.get("id", "?") or "?"
        if cs is None or min(cs.size) <= 0.1 or not cs.verts:
            degenerate_solids.append(sid)
            continue
        world_solids.append(cs)
        if any(not m or m.upper() == "UNKNOWN" for m in cs.materials):
            empty_mat_solids.append(sid)
        if any("TOOLSTRIGGER" in m.upper() for m in cs.materials):
            trigger_on_world.append(sid)

    detail_solids: List[gc.ConvexSolid] = []
    for fd in by_class.get("func_detail", []):
        for sb in fd.get_children("solid"):
            cs = gc.parse_convex_solid(sb, owner="func_detail")
            sid = sb.get("id", "?") or "?"
            if cs is None or min(cs.size) <= 0.1 or not cs.verts:
                degenerate_solids.append(f"func_detail:{sid}")
            else:
                detail_solids.append(cs)

    if degenerate_solids:
        findings.append(QAFinding("CRITICAL", "Geometry", f"{len(degenerate_solids)} degenerate/inverted solids: {', '.join(degenerate_solids[:10])}"))
    if empty_mat_solids:
        findings.append(QAFinding("CRITICAL", "Materials", f"{len(empty_mat_solids)} solids with empty/UNKNOWN material"))
    if trigger_on_world:
        findings.append(QAFinding("CRITICAL", "Materials", f"{len(trigger_on_world)} worldspawn solids textured with TOOLSTRIGGER (should be brush entities)"))

    # Check 16-unit grid snap on axis-aligned world solids
    aa_world = [s for s in world_solids if s.angled_sides == 0 and not s.has_disp]
    off_grid_aa = []
    for s in aa_world:
        coords = (*s.bbox_min, *s.bbox_max)
        if any(abs(c - round(c / 16.0) * 16.0) > 0.05 for c in coords):
            off_grid_aa.append(s.solid_id)
    if off_grid_aa:
        findings.append(QAFinding("WARN", "Grid Alignment", f"{len(off_grid_aa)}/{len(aa_world)} axis-aligned world solids off 16u grid: {', '.join(off_grid_aa[:8])}"))

    # -------------------------------------------------------------------------
    # 2. Outer-Shell Enclosure / Leak Pre-Check
    # -------------------------------------------------------------------------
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
    leaked_entities: List[str] = []
    for e in entities:
        org = am.parse_vec3(e.get("origin"))
        if org is None:
            continue
        if not (wmin[0] < org[0] < wmax[0] and wmin[1] < org[1] < wmax[1] and wmin[2] < org[2] < wmax[2]):
            leaked_entities.append(f"{e.get('classname')} (id {e.get('id')}) at {am.fmt_vec(org)}")
    if leaked_entities:
        findings.append(QAFinding("CRITICAL", "Leak Pre-Check", f"{len(leaked_entities)} entities outside outer world hull: {'; '.join(leaked_entities[:5])}"))

    # Check that skybox brushes exist on top
    sky_solids = [s for s in world_solids if s.is_skybox]
    if not sky_solids:
        findings.append(QAFinding("CRITICAL", "Leak Pre-Check", "No TOOLS/TOOLSSKYBOX brushes found in worldspawn"))

    # -------------------------------------------------------------------------
    # 3. Entity I/O Graph & Cross-Reference Integrity
    # -------------------------------------------------------------------------
    broken_io_targets: List[str] = []
    total_connections = 0
    for e in entities:
        cn = e.get("classname", "?") or "?"
        eid = e.get("id", "?") or "?"
        for conn in gc.parse_connections(e):
            total_connections += 1
            tgt = conn.target.lower()
            if tgt and tgt not in SPECIAL_TARGETS and "*" not in tgt and tgt not in targetnames:
                broken_io_targets.append(f"{cn}(id {eid}).{conn.output} -> missing target `{conn.target}`")

        # Check key entity cross-references
        for ref_key in ("area_cap_point", "respawnroomname", "filtername"):
            ref_val = (e.get(ref_key) or "").strip()
            if ref_val and ref_val.lower() not in targetnames:
                broken_io_targets.append(f"{cn}(id {eid}).{ref_key} -> missing `{ref_val}`")

    if broken_io_targets:
        findings.append(QAFinding("CRITICAL", "Entity I/O", f"{len(broken_io_targets)} broken target references: {'; '.join(broken_io_targets[:6])}"))

    # -------------------------------------------------------------------------
    # 4. Spawn Containment & Player Clearance Check
    # -------------------------------------------------------------------------
    solid_obstacles = [s for s in world_solids + detail_solids if not s.is_non_vis_tool and not s.is_skybox]
    rr_boxes: List[Tuple[str, Vec3, Vec3]] = []
    for rr in by_class.get("func_respawnroom", []):
        bb = am.entity_bbox(rr)
        if bb:
            rr_boxes.append(((rr.get("teamnum") or "0").strip(), bb[0], bb[1]))

    spawn_stuck: List[str] = []
    spawn_outside_rr: List[str] = []
    spawn_floor_low: List[str] = []
    min_spawn_floor_delta: Optional[float] = None
    for sp in by_class.get("info_player_teamspawn", []):
        org = am.parse_vec3(sp.get("origin"))
        if not org:
            continue
        tnum = (sp.get("teamnum") or "0").strip()
        sid = sp.get("id", "?") or "?"
        # Check respawnroom containment
        if not any(rt == tnum and am.point_in_bbox(org, rmin, rmax, pad=2.0) for rt, rmin, rmax in rr_boxes):
            spawn_outside_rr.append(f"id {sid} (team {tnum})")
        # Check player hull [x-24..x+24, y-24..y+24, z+1..z+72] doesn't intersect solid geometry
        pmin = (org[0] - PLAYER_HALF_W, org[1] - PLAYER_HALF_W, org[2] + 1.0)
        pmax = (org[0] + PLAYER_HALF_W, org[1] + PLAYER_HALF_W, org[2] + PLAYER_HEIGHT)
        for obs in solid_obstacles:
            if player_intersects_convex_solid(pmin, pmax, obs, eps=0.5):
                spawn_stuck.append(f"spawn id {sid} overlaps solid {obs.solid_id}")
                break
        # Check spawn_z >= floor_z + 16
        floors = [
            obs for obs in solid_obstacles
            if obs.bbox_min[0] <= org[0] <= obs.bbox_max[0]
            and obs.bbox_min[1] <= org[1] <= obs.bbox_max[1]
            and obs.bbox_max[2] <= org[2] + 32.0
            and gc.point_in_solid((org[0], org[1], obs.bbox_max[2] - 1.0), obs, eps=1.0)
        ]
        if floors:
            floor_z = max(obs.bbox_max[2] for obs in floors)
            delta = org[2] - floor_z
            if min_spawn_floor_delta is None or delta < min_spawn_floor_delta:
                min_spawn_floor_delta = delta
            if delta < 16.0 - 0.1:
                spawn_floor_low.append(f"id {sid} (Z={org[2]:.0f}, floor={floor_z:.0f}, delta={delta:+.1f}u)")

    if spawn_outside_rr:
        findings.append(QAFinding("CRITICAL", "Spawns", f"{len(spawn_outside_rr)} spawns outside matching func_respawnroom"))
    if spawn_stuck:
        findings.append(QAFinding("CRITICAL", "Spawns", f"{len(spawn_stuck)} spawns intersect solid geometry (stuck player risk): {'; '.join(spawn_stuck[:5])}"))
    if spawn_floor_low:
        findings.append(QAFinding("CRITICAL", "Spawns", f"{len(spawn_floor_low)} spawns below floor_z + 16u: {'; '.join(spawn_floor_low[:5])}"))

    # -------------------------------------------------------------------------
    # 4b. Walkable Ramp Slope Check (<= 38 deg)
    # -------------------------------------------------------------------------
    steep_ramps: List[str] = []
    max_ramp_angle = 0.0
    ramp_count = 0
    surf_slope_count = 0
    for s in solid_obstacles:
        ang = walkable_ramp_slope_deg(s)
        if ang is not None:
            # Intentional 47-53 deg concrete surf-eaves/deflectors (Source surf > 45.57 deg)
            if 47.0 <= ang <= 53.0 and any("CONCRETEWALL002C" in m.upper() for m in s.materials):
                surf_slope_count += 1
                continue
            ramp_count += 1
            if ang > max_ramp_angle:
                max_ramp_angle = ang
            if ang > 38.0 + 0.05:
                steep_ramps.append(f"solid {s.solid_id} ({ang:.1f}°)")
    if steep_ramps:
        findings.append(
            QAFinding("CRITICAL", "Ramps", f"{len(steep_ramps)} walkable ramps exceed 38° (max {max_ramp_angle:.1f}°): {', '.join(steep_ramps[:6])}")
        )

    # -------------------------------------------------------------------------
    # 4c. Overgrown Foliage, Rubble/Fallen-Wall Clipping & Trimp Ramp Audit
    # -------------------------------------------------------------------------
    all_obs_with_sky = [s for s in world_solids + detail_solids if not s.is_non_vis_tool]
    ramps_meta = []
    for s in solid_obstacles:
        det = art.ramp_geometry_details(s)
        if det:
            hr, blk = art.check_ramp_headroom(s, all_obs_with_sky)
            det["headroom"] = hr
            det["blocker"] = blk
            ramps_meta.append(det)
    v7_audit = art.audit_v7_overgrown_features(world_solids, detail_solids, entities, ramps_meta)

    if v7_audit["foliage_solid_bugs"]:
        findings.append(
            QAFinding("CRITICAL", "Foliage Clipping", f"{len(v7_audit['foliage_solid_bugs'])} foliage props are solid (!=0): {'; '.join(v7_audit['foliage_solid_bugs'][:4])}")
        )
    if v7_audit["rubble_unclipped"]:
        findings.append(
            QAFinding("CRITICAL", "Rubble Clipping", f"{len(v7_audit['rubble_unclipped'])} rubble mounds missing playerclip smoothing: {', '.join(v7_audit['rubble_unclipped'][:6])}")
        )
    if v7_audit["fallen_unclipped"]:
        findings.append(
            QAFinding("CRITICAL", "Fallen-Wall Clipping", f"{len(v7_audit['fallen_unclipped'])} fallen walls missing playerclip smoothing: {', '.join(v7_audit['fallen_unclipped'][:6])}")
        )
    for feat_lbl, err_k, unm_k in [
        ("Foliage", "foliage_max_err", "foliage_unmatched"),
        ("Rubble", "rubble_max_err", "rubble_unmatched"),
        ("Fallen Walls", "fallen_max_err", "fallen_unmatched"),
        ("Trimp Ramps", "trimp_max_err", "trimp_unmatched"),
    ]:
        if float(v7_audit[err_k]) > 0.05 or int(v7_audit[unm_k]) > 0:
            findings.append(
                QAFinding("CRITICAL", f"Symmetry: {feat_lbl}", f"max_err={float(v7_audit[err_k]):.2f}u, unmatched={v7_audit[unm_k]}")
            )
    if v7_audit["foliage_count"] > 0 or "_v7" in vmf_path.stem.lower():
        if int(v7_audit["trimp_red_count"]) < 2 or int(v7_audit["trimp_blu_count"]) < 2:
            findings.append(
                QAFinding("CRITICAL", "Trimp Ramps", f"Expected >= 4 symmetric trimp ramps (2 RED, 2 BLU), found {v7_audit['trimp_red_count']} RED / {v7_audit['trimp_blu_count']} BLU")
            )

    # -------------------------------------------------------------------------
    # 5. Moving Brush / Swinging Gantry Kinematics Audit
    # -------------------------------------------------------------------------
    gantry_summary: List[str] = []
    rot_doors = by_class.get("func_door_rotating", [])
    nobuild_bbs = [bb for nb in by_class.get("func_nobuild", []) if (bb := am.entity_bbox(nb))]
    cp_pos = (0.0, 0.0, 320.0)
    if by_class.get("team_control_point"):
        cp_pos = am.parse_vec3(by_class["team_control_point"][0].get("origin")) or cp_pos

    for rd in rot_doors:
        rd_id = rd.get("id", "?") or "?"
        rd_name = rd.get("targetname", "") or "(unnamed)"
        rd_org = am.parse_vec3(rd.get("origin"))
        rd_bb = am.entity_bbox(rd)
        rd_dmg = float(rd.get("dmg") or "0")
        rd_speed = float(rd.get("speed") or "0")
        rd_dist = float(rd.get("distance") or "0")
        rd_sf = int(float(rd.get("spawnflags") or "0"))
        is_x_axis = bool(rd_sf & 64)
        is_y_axis = bool(rd_sf & 128)
        is_vertical_pendulum = is_x_axis or is_y_axis
        rd_conns = gc.parse_connections(rd)
        has_open_loop = any(c.output.lower() == "onfullyopen" for c in rd_conns)
        has_close_loop = any(c.output.lower() == "onfullyclosed" for c in rd_conns)

        if rd_org is None:
            findings.append(QAFinding("CRITICAL", "Swinging Gantry", f"`{rd_name}` (id {rd_id}) missing `origin` pivot"))
            continue

        if rd_name.lower() == "gantry_beam" and not is_vertical_pendulum:
            findings.append(
                QAFinding("CRITICAL", "Swinging Gantry", f"`{rd_name}` (id {rd_id}) missing vertical pendulum axis spawnflag (64=X-axis or 128=Y-axis; got spawnflags={rd_sf})")
            )

        pivot_xy_err = math.hypot(rd_org[0] - cp_pos[0], rd_org[1] - cp_pos[1])
        if pivot_xy_err > 1.0:
            findings.append(QAFinding("WARN", "Swinging Gantry", f"`{rd_name}` pivot {am.fmt_vec(rd_org)} offset {pivot_xy_err:.1f}u from CP XY"))

        if rd_dmg > 0:
            findings.append(QAFinding("WARN", "Swinging Gantry", f"`{rd_name}` has dmg={rd_dmg:.0f} (recommend dmg=0 to prevent unfair crush deaths)"))

        if not (has_open_loop and has_close_loop):
            findings.append(QAFinding("WARN", "Swinging Gantry", f"`{rd_name}` missing self-looping OnFullyOpen/OnFullyClosed outputs"))

        # Check sweep clearance against static solid obstacles & nobuild coverage
        if rd_bb:
            bmin, bmax = rd_bb
            if is_x_axis:
                # Vertical pendulum swinging in Y-Z plane around X-axis
                half_arc_rad = math.radians(min(90.0, max(15.0, rd_dist / 2.0)))
                arm_len = max(
                    math.hypot(y - rd_org[1], z - rd_org[2])
                    for y in (bmin[1], bmax[1])
                    for z in (bmin[2], bmax[2])
                )
                radius = arm_len
                max_y_ext = arm_len * math.sin(half_arc_rad) + max(abs(bmin[1] - rd_org[1]), abs(bmax[1] - rd_org[1]))
                sweep_min = (bmin[0], rd_org[1] - max_y_ext, bmin[2])
                sweep_max = (bmax[0], rd_org[1] + max_y_ext, bmax[2])
            elif is_y_axis:
                # Vertical pendulum swinging in X-Z plane around Y-axis
                half_arc_rad = math.radians(min(90.0, max(15.0, rd_dist / 2.0)))
                arm_len = max(
                    math.hypot(x - rd_org[0], z - rd_org[2])
                    for x in (bmin[0], bmax[0])
                    for z in (bmin[2], bmax[2])
                )
                radius = arm_len
                max_x_ext = arm_len * math.sin(half_arc_rad) + max(abs(bmin[0] - rd_org[0]), abs(bmax[0] - rd_org[0]))
                sweep_min = (rd_org[0] - max_x_ext, bmin[1], bmin[2])
                sweep_max = (rd_org[0] + max_x_ext, bmax[1], bmax[2])
            else:
                # Horizontal Z-axis spin
                radius = max(
                    math.hypot(x - rd_org[0], y - rd_org[1])
                    for x in (bmin[0], bmax[0])
                    for y in (bmin[1], bmax[1])
                )
                sweep_min = (rd_org[0] - radius, rd_org[1] - radius, bmin[2])
                sweep_max = (rd_org[0] + radius, rd_org[1] + radius, bmax[2])

            # Verify clearance above CP floor (walkable headroom >= 72u under lowest baffle)
            under_clearance = bmin[2] - cp_pos[2]
            if under_clearance < PLAYER_HEIGHT:
                findings.append(
                    QAFinding("CRITICAL", "Swinging Gantry", f"`{rd_name}` lowest Z={bmin[2]:.0f} leaves only {under_clearance:.0f}u above CP Z={cp_pos[2]:.0f} (<72u player height)")
                )

            # Check if sweep volume clips any static structural wall/pillar
            clipping_solids = []
            for obs in solid_obstacles:
                if is_vertical_pendulum:
                    if bbox_intersects(sweep_min, sweep_max, obs.bbox_min, obs.bbox_max, eps=1.0):
                        clipping_solids.append(obs.solid_id)
                else:
                    if obs.bbox_max[2] <= sweep_min[2] + 0.5 or obs.bbox_min[2] >= sweep_max[2] - 0.5:
                        continue
                    cx = max(obs.bbox_min[0], min(rd_org[0], obs.bbox_max[0]))
                    cy = max(obs.bbox_min[1], min(rd_org[1], obs.bbox_max[1]))
                    if math.hypot(cx - rd_org[0], cy - rd_org[1]) < radius - 1.0:
                        clipping_solids.append(obs.solid_id)
            if clipping_solids:
                findings.append(
                    QAFinding("CRITICAL", "Swinging Gantry", f"`{rd_name}` sweep envelope clips {len(clipping_solids)} static solid(s): {', '.join(clipping_solids[:6])}")
                )

            # Check func_nobuild coverage over gantry
            covered_nb = any(
                nb_min[0] <= sweep_min[0] + 16 and nb_max[0] >= sweep_max[0] - 16
                and nb_min[1] <= sweep_min[1] + 16 and nb_max[1] >= sweep_max[1] - 16
                and nb_min[2] <= bmin[2] + 16 and nb_max[2] >= bmax[2] - 16
                for nb_min, nb_max in nobuild_bbs
            )
            if not covered_nb:
                findings.append(QAFinding("WARN", "Swinging Gantry", f"`{rd_name}` sweep volume not fully enclosed by a `func_nobuild` brush"))

            axis_str = "X-axis (vertical pendulum)" if is_x_axis else ("Y-axis (vertical pendulum)" if is_y_axis else "Z-axis (horizontal spin)")
            gantry_summary.append(
                f"`{rd_name}` (axis `{axis_str}`, pivot `{am.fmt_vec(rd_org)}`, arm `{radius:.0f}u`, Z=`[{bmin[2]:.0f}, {bmax[2]:.0f}]`, "
                f"speed `{rd_speed:.0f}°/s`, arc `{rd_dist:.0f}°`, under-CP clearance `{under_clearance:.0f}u`, "
                f"clips `{len(clipping_solids)}` solids, nobuild=`{'YES' if covered_nb else 'NO'}`)"
            )

    # -------------------------------------------------------------------------
    # 6. Areaportal Crash Safety & Lighting/Env Presence
    # -------------------------------------------------------------------------
    ap_ents = by_class.get("func_areaportal", [])
    if ap_ents:
        findings.append(
            QAFinding("CRITICAL", "Areaportal Safety", f"{len(ap_ents)} `func_areaportal` entities present (TF2 crash risk until manually sealed in Hammer)")
        )

    for req_env in ("light_environment", "env_tonemap_controller", "shadow_control", "env_cubemap"):
        if not by_class.get(req_env):
            findings.append(QAFinding("WARN", "Lighting/Env", f"Missing `{req_env}` entity"))

    # -------------------------------------------------------------------------
    # 7. Run Competitive Gameplay Balance Audit
    # -------------------------------------------------------------------------
    gp_report_path = out_report.with_name(f"gameplay_balance_{vmf_path.stem}.md") if out_report else None
    gp_res = gc.run_gameplay_audit(vmf_path, prt_path, gp_report_path)
    for metric, _, measured, status in gp_res["scorecard"]:
        if status == "FAIL":
            findings.append(QAFinding("CRITICAL", f"Gameplay: {metric}", measured))
        elif status == "WARN":
            findings.append(QAFinding("WARN", f"Gameplay: {metric}", measured))

    # -------------------------------------------------------------------------
    # Render Unified QA Review Report
    # -------------------------------------------------------------------------
    crit_cnt = sum(1 for f in findings if f.severity == "CRITICAL")
    warn_cnt = sum(1 for f in findings if f.severity == "WARN")
    overall = "PASS" if crit_cnt == 0 else "FAIL"

    md: List[str] = [
        f"# Automated QA & Review Report: `{vmf_path.name}`",
        "",
        f"- **Overall QA Gate:** **`{overall}`** (`{crit_cnt}` Critical, `{warn_cnt}` Warnings)",
        f"- **VMF:** `{vmf_path.as_posix()}` (`{len(world_solids)}` world solids, `{len(detail_solids)}` `func_detail` solids, `{len(entities)}` entities)",
        f"- **Entity I/O Connections Verified:** `{total_connections}` (broken targets: `{len(broken_io_targets)}`)",
        f"- **Outer Hull Bounds:** `X=[{wmin[0]:.0f}, {wmax[0]:.0f}]`, `Y=[{wmin[1]:.0f}, {wmax[1]:.0f}]`, `Z=[{wmin[2]:.0f}, {wmax[2]:.0f}]` (leaked entities: `{len(leaked_entities)}`)",
        "",
        "## 1. Structural & Hammer Compile-Safety Gates",
        "",
        "| Gate | Result | Details |",
        "|---|---|---|",
        f"| Convexity & Plane Winding | **{'PASS' if not degenerate_solids else 'FAIL'}** | `{len(degenerate_solids)}` degenerate solids |",
        f"| Material Sanity | **{'PASS' if not (empty_mat_solids or trigger_on_world) else 'FAIL'}** | `{len(empty_mat_solids)}` empty mats, `{len(trigger_on_world)}` world trigger brushes |",
        f"| 16-Unit Grid Alignment | **{'PASS' if not off_grid_aa else 'WARN'}** | `{len(off_grid_aa)}/{len(aa_world)}` axis-aligned world solids off 16u grid |",
        f"| Leak / Hull Enclosure | **{'PASS' if not leaked_entities and sky_solids else 'FAIL'}** | `{len(leaked_entities)}` entities outside hull, `{len(sky_solids)}` skybox brushes |",
        f"| Entity I/O Cross-Refs | **{'PASS' if not broken_io_targets else 'FAIL'}** | `{len(broken_io_targets)}` broken targets across `{total_connections}` outputs |",
        f"| Spawn Clearance & Rooms | **{'PASS' if not (spawn_outside_rr or spawn_stuck or spawn_floor_low) else 'FAIL'}** | `{len(spawn_outside_rr)}` outside respawnroom, `{len(spawn_stuck)}` stuck in solids, min floor delta `{min_spawn_floor_delta:.1f}u` |" if min_spawn_floor_delta is not None else f"| Spawn Clearance & Rooms | **{'PASS' if not (spawn_outside_rr or spawn_stuck) else 'FAIL'}** | `{len(spawn_outside_rr)}` outside respawnroom, `{len(spawn_stuck)}` stuck in solids |",
        f"| Walkable Ramp Angles (<=38°) | **{'PASS' if not steep_ramps else 'FAIL'}** | `{ramp_count}` ramps checked, max angle `{max_ramp_angle:.1f}°`, `{len(steep_ramps)}` > 38° |",
        f"| Foliage Non-Solid (`solid=0`) | **{'PASS' if not v7_audit['foliage_solid_bugs'] else 'FAIL'}** | `{v7_audit['foliage_count']}` foliage/rebar props, `{len(v7_audit['foliage_solid_bugs'])}` clipping issues, sym err `{float(v7_audit['foliage_max_err']):.2f}u` |",
        f"| Rubble & Fallen-Wall Clipping | **{'PASS' if not (v7_audit['rubble_unclipped'] or v7_audit['fallen_unclipped']) else 'FAIL'}** | `{v7_audit['rubble_count']}` rubble (`{len(v7_audit['rubble_unclipped'])}` unclipped), `{v7_audit['fallen_count']}` fallen walls (`{len(v7_audit['fallen_unclipped'])}` unclipped) |",
        f"| Dedicated Trimp Ramps | **{'PASS' if (int(v7_audit['trimp_red_count']) >= 2 and int(v7_audit['trimp_blu_count']) >= 2) or (v7_audit['foliage_count'] == 0 and '_v7' not in vmf_path.stem.lower()) else 'FAIL'}** | `{len(v7_audit['trimp_ramps'])}` qualified (`{v7_audit['trimp_red_count']}` RED / `{v7_audit['trimp_blu_count']}` BLU), sym err `{float(v7_audit['trimp_max_err']):.2f}u` |",
        f"| Areaportal Crash Safety | **{'PASS' if not ap_ents else 'FAIL'}** | `{len(ap_ents)}` `func_areaportal` entities (target: `0`) |",
        "",
        "## 2. Swinging Gantry Kinematics Audit",
        "",
    ]
    if gantry_summary:
        for gs in gantry_summary:
            md.append(f"- {gs}")
    else:
        md.append("- No `func_door_rotating` gantry entities found.")
    md.append("")

    md.append("## 3. Competitive Gameplay Scorecard")
    md.append("")
    md.append("| Metric | Target | Measured | Status |")
    md.append("|---|---|---|---|")
    for metric, target, measured, status in gp_res["scorecard"]:
        md.append(f"| {metric} | {target} | {measured} | **{status}** |")
    md.append("")

    md.append("## 4. Findings Log")
    md.append("")
    if findings:
        md.append("| Severity | Category | Details |")
        md.append("|---|---|---|")
        for f in findings:
            md.append(f"| **{f.severity}** | {f.category} | {f.message} |")
    else:
        md.append("- **Zero critical issues or warnings.** Ready for Hammer VBSP/VVIS/VRAD compile and DCAVE playtest!")
    md.append("")

    report_text = "\n".join(md)
    if out_report is not None:
        out_report.parent.mkdir(parents=True, exist_ok=True)
        out_report.write_text(report_text, encoding="utf-8")

    return {
        "overall": overall,
        "critical_count": crit_cnt,
        "warning_count": warn_cnt,
        "findings": findings,
        "gameplay": gp_res,
        "report_text": report_text,
        "min_spawn_floor_delta": min_spawn_floor_delta,
        "max_ramp_angle": max_ramp_angle,
        "steep_ramps": steep_ramps,
        "areaportal_count": len(ap_ents),
        "v7_audit": v7_audit,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Automated TF2 Map QA & Review Runner")
    parser.add_argument("--vmf", type=Path, default=Path("src/koth_playtest_v4.vmf"))
    parser.add_argument("--prt", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--all", action="store_true", help="Audit all .vmf files in src/")
    parser.add_argument("--with-tests", action="store_true", help="Also run unittest suite in scripts/")
    args = parser.parse_args()

    exit_code = 0
    targets = sorted(Path("src").glob("*.vmf")) if args.all else [args.vmf]

    for vmf_p in targets:
        prt_p = args.prt if (not args.all and args.prt) else Path("build") / f"{vmf_p.stem}.prt"
        out_p = args.out if (not args.all and args.out) else Path("reports") / f"qa_review_{vmf_p.stem}.md"
        res = audit_vmf_qa(vmf_p, prt_p, out_p)
        print(f"[{res['overall']}] {vmf_p.as_posix()} -> {out_p.as_posix()} ({res['critical_count']} critical, {res['warning_count']} warnings)")
        for f in res["findings"]:
            print(f"   - [{f.severity}] {f.category}: {f.message}")
        if res["critical_count"] > 0:
            exit_code = 1

    if args.with_tests:
        print("\nRunning automated unittest suite...")
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "scripts", "-p", "test_*.py", "-v"],
            check=False,
        )
        if proc.returncode != 0:
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
