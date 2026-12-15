#!/usr/bin/env python3
"""
Human Playability, Traverse, Class-Abuse & Map-Weakness Auditor
(`scripts/audit_human_playability.py`)

Programmatically audits a TF2 KOTH VMF (`src/koth_playtest_v9_iter3.vmf` by default)
without ever loading raw VMF text into LLM context. Checks:
  1. Walls, ledges & jumpability (all-class 64u, Scout/explosive 112u, tall blockers,
     micro-snag lips, unintended invisible walls).
  2. Corridors, doorways & tight squeeze gaps (Heavy 48x48x82u hull passability,
     narrow chokes < 128u, low headroom < 96u, entrapment pockets).
  3. Fight arenas & traverse connectivity (Mid, Flanks, Yards, Underpass open area,
     vertical layers, pickup sustain balance, route redundancy).
  4. Air space & vertical traverse (skybox headroom grid, mid/yard bonk zones,
     surf/trimp/updraft clearance).
  5. Class-abuse & uncountered weaknesses:
     - Sniper: 3D eye-level raycast sweep for sightlines > 1,600u & spawn-door sightlines.
     - Engineer: Buildable perches within 1,100u Sentry radius of CP or spawn exits.
     - Demoman: Narrow mandatory chokes (< 160u) & spawn-camp exposure.
     - Pyro / Fall: Sudden high drops (> 260u) or death pits near mid/bridges.
     - Spy / OOB: High ammo-fed perches or skybox-edge ledges.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import gameplay_check as gc  # noqa: E402

Vec3 = Tuple[float, float, float]

# TF2 player physics & combat constants
HEAVY_HALF_W = 24.0
HEAVY_HEIGHT = 82.0
STEP_HEIGHT = 18.0
ALL_CLASS_CROUCH_JUMP = 64.0
SCOUT_DOUBLE_JUMP = 116.0
SENTRY_RANGE = 1100.0
SNIPER_WARN_DIST = 1600.0
SNIPER_CRIT_DIST = 2000.0
FALL_DMG_DROP = 260.0


def is_sky_or_tool_solid(s: gc.ConvexSolid) -> Tuple[bool, bool, bool, bool]:
    """Return (is_sky, is_playerclip, is_trigger_or_nonsolid, is_glass)."""
    mats = [m.upper() for m in s.materials]
    is_sky = any("TOOLSSKYBOX" in m for m in mats)
    is_clip = all(
        any(tok in m for tok in ("TOOLSPLAYERCLIP", "TOOLSCLIP", "TOOLSNODRAW", "TOOLSBLOCKBULLETS"))
        for m in mats
    ) and any("CLIP" in m for m in mats)
    is_nonsolid = all(
        any(tok in m for tok in ("TOOLSTRIGGER", "TOOLSINVISIBLE", "TOOLSHINT", "TOOLSSKIP", "TOOLSAREAPORTAL", "WATER"))
        for m in mats
    )
    is_glass = any("GLASS" in m or "GRATE" in m or "FENCE" in m for m in mats)
    return is_sky, is_clip, is_nonsolid, is_glass


def aabb_overlap(
    amin: Vec3, amax: Vec3, bmin: Vec3, bmax: Vec3, eps: float = 0.5
) -> bool:
    return (
        amin[0] < bmax[0] - eps
        and amax[0] > bmin[0] + eps
        and amin[1] < bmax[1] - eps
        and amax[1] > bmin[1] + eps
        and amin[2] < bmax[2] - eps
        and amax[2] > bmin[2] + eps
    )


def ray_aabb_hit(
    p0: Vec3, p1: Vec3, bmin: Vec3, bmax: Vec3
) -> Optional[float]:
    """Slab test for segment p0->p1 against AABB. Returns t in (0.001, 0.999) or None."""
    tmin = 0.0
    tmax = 1.0
    for i in range(3):
        d = p1[i] - p0[i]
        if abs(d) < 1e-8:
            if p0[i] < bmin[i] or p0[i] > bmax[i]:
                return None
        else:
            inv = 1.0 / d
            t1 = (bmin[i] - p0[i]) * inv
            t2 = (bmax[i] - p0[i]) * inv
            if t1 > t2:
                t1, t2 = t2, t1
            tmin = max(tmin, t1)
            tmax = min(tmax, t2)
            if tmin > tmax:
                return None
    if 0.002 < tmin < 0.998:
        return tmin
    return None


def ray_convex_hit(p0: Vec3, p1: Vec3, s: gc.ConvexSolid) -> Optional[float]:
    """Exact segment-vs-convex-polyhedron intersection using inward-pointing planes."""
    if ray_aabb_hit(p0, p1, s.bbox_min, s.bbox_max) is None:
        return None
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dz = p1[2] - p0[2]
    t_enter = 0.0
    t_exit = 1.0
    for n_in, d_in in s.planes:
        # Inside solid means dot(n_in, p) >= d_in
        # Outside means dot(n_in, p) < d_in
        num = d_in - (n_in[0] * p0[0] + n_in[1] * p0[1] + n_in[2] * p0[2])
        den = n_in[0] * dx + n_in[1] * dy + n_in[2] * dz
        if abs(den) < 1e-8:
            if num > 1e-4:
                return None
        else:
            t = num / den
            if den > 0:
                # Entering half-space
                if t > t_enter:
                    t_enter = t
            else:
                # Exiting half-space
                if t < t_exit:
                    t_exit = t
            if t_enter > t_exit:
                return None
    if 0.002 < t_enter < 0.998:
        return t_enter
    return None


def line_of_sight_clear(
    p0: Vec3,
    p1: Vec3,
    occluders: Sequence[gc.ConvexSolid],
) -> bool:
    """Return True if segment p0->p1 does not intersect any opaque occluder solid."""
    seg_min = (min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2]))
    seg_max = (max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2]))
    for s in occluders:
        if not aabb_overlap(seg_min, seg_max, s.bbox_min, s.bbox_max, eps=-1.0):
            continue
        if ray_convex_hit(p0, p1, s) is not None:
            return False
    return True


def zone_name(x: float, y: float, z: float) -> str:
    if abs(y) > 1536.0:
        return "North Exterior Pipe" if y > 0 else "South Exterior Pipe"
    if z < 240.0:
        return "Underpass/Vault"
    if abs(x) <= 768.0:
        if abs(y) <= 576.0:
            return "Mid Upper/Catwalk" if z >= 512.0 else "Mid CP Arena"
        return "North Flank" if y > 0 else "South Flank"
    side = "RED" if x < 0 else "BLU"
    if abs(x) <= 1600.0:
        if abs(y) > 640.0:
            return f"{side} Flank Approach"
        return f"{side} Mid Approach"
    if abs(x) <= 3600.0:
        return f"{side} Courtyard"
    return f"{side} Spawn/Rear"


def collect_map_geometry(vmf: am.VMFBlock):
    """Extract categorized solids and key entities."""
    world_solids: List[gc.ConvexSolid] = []
    detail_solids: List[gc.ConvexSolid] = []
    clip_solids: List[gc.ConvexSolid] = []
    sky_solids: List[gc.ConvexSolid] = []
    nobuild_boxes: List[Tuple[Vec3, Vec3]] = []
    respawn_boxes: List[Tuple[str, Vec3, Vec3]] = []
    door_boxes: List[Tuple[str, Vec3, Vec3]] = []
    push_triggers: List[Dict[str, object]] = []
    hurt_triggers: List[Tuple[Vec3, Vec3, str]] = []
    teleports: List[Dict[str, object]] = []
    spawns: List[Tuple[str, Vec3]] = []
    pickups: List[Tuple[str, Vec3]] = []
    moving_brushes: List[Tuple[str, str, Vec3, Vec3]] = []
    cp_origin: Vec3 = (0.0, 0.0, 320.0)

    for world in vmf.get_children("world"):
        for sb in world.get_children("solid"):
            cs = gc.parse_convex_solid(sb, "world")
            if cs is None:
                continue
            is_sky, is_clip, is_nonsolid, _ = is_sky_or_tool_solid(cs)
            if is_sky:
                sky_solids.append(cs)
            elif is_clip:
                clip_solids.append(cs)
            elif not is_nonsolid:
                world_solids.append(cs)

    for ent in vmf.get_children("entity"):
        cn = (ent.get("classname") or "").lower()
        tname = ent.get("targetname") or ""
        org = am.parse_vec3(ent.get("origin"))

        if cn == "team_control_point" and org:
            cp_origin = org
        elif cn == "info_player_teamspawn" and org:
            team = "RED" if (ent.get("teamnum") or "") == "2" else "BLU"
            spawns.append((team, org))
        elif cn.startswith("item_healthkit_") or cn.startswith("item_ammopack_"):
            if org:
                pickups.append((cn, org))

        solids_here: List[gc.ConvexSolid] = []
        for sb in ent.get_children("solid"):
            cs = gc.parse_convex_solid(sb, cn)
            if cs is not None:
                solids_here.append(cs)

        if cn == "func_detail":
            for cs in solids_here:
                is_sky, is_clip, is_nonsolid, _ = is_sky_or_tool_solid(cs)
                if is_sky:
                    sky_solids.append(cs)
                elif is_clip:
                    clip_solids.append(cs)
                elif not is_nonsolid:
                    detail_solids.append(cs)
        elif cn == "func_nobuild":
            for cs in solids_here:
                nobuild_boxes.append((cs.bbox_min, cs.bbox_max))
        elif cn == "func_respawnroom":
            team = "RED" if (ent.get("teamnum") or "") == "2" else "BLU"
            for cs in solids_here:
                respawn_boxes.append((team, cs.bbox_min, cs.bbox_max))
        elif cn in ("func_door", "func_door_rotating", "func_movelinear", "func_rotating"):
            for cs in solids_here:
                if cn == "func_door" and not tname.lower().startswith("yard_hoist"):
                    door_boxes.append((tname, cs.bbox_min, cs.bbox_max))
                else:
                    moving_brushes.append((cn, tname, cs.bbox_min, cs.bbox_max))
        elif cn == "trigger_push":
            for cs in solids_here:
                push_triggers.append({
                    "name": tname,
                    "pushdir": ent.get("pushdir") or "0 0 0",
                    "speed": float(ent.get("speed") or 0),
                    "min": cs.bbox_min,
                    "max": cs.bbox_max,
                })
        elif cn == "trigger_hurt":
            for cs in solids_here:
                hurt_triggers.append((cs.bbox_min, cs.bbox_max, ent.get("damage") or "0"))
        elif cn == "trigger_teleport":
            for cs in solids_here:
                teleports.append({
                    "name": tname,
                    "target": ent.get("target") or "",
                    "min": cs.bbox_min,
                    "max": cs.bbox_max,
                })
        elif cn in ("func_brush", "func_wall", "func_illusionary"):
            if cn != "func_illusionary":
                for cs in solids_here:
                    detail_solids.append(cs)

    return {
        "world": world_solids,
        "detail": detail_solids,
        "clips": clip_solids,
        "sky": sky_solids,
        "nobuild": nobuild_boxes,
        "respawn": respawn_boxes,
        "doors": door_boxes,
        "pushes": push_triggers,
        "hurts": hurt_triggers,
        "teleports": teleports,
        "spawns": spawns,
        "pickups": pickups,
        "moving": moving_brushes,
        "cp": cp_origin,
    }


def is_in_respawn(p: Vec3, respawn_boxes: Sequence[Tuple[str, Vec3, Vec3]]) -> Optional[str]:
    for team, bmin, bmax in respawn_boxes:
        if (
            bmin[0] - 16 <= p[0] <= bmax[0] + 16
            and bmin[1] - 16 <= p[1] <= bmax[1] + 16
            and bmin[2] - 16 <= p[2] <= bmax[2] + 16
        ):
            return team
    return None


def is_in_nobuild(p: Vec3, nobuild_boxes: Sequence[Tuple[Vec3, Vec3]]) -> bool:
    for bmin, bmax in nobuild_boxes:
        if (
            bmin[0] <= p[0] <= bmax[0]
            and bmin[1] <= p[1] <= bmax[1]
            and bmin[2] - 8 <= p[2] <= bmax[2] + 8
        ):
            return True
    return False


def hull_collides(
    cx: float, cy: float, z_feet: float, solids: Sequence[gc.ConvexSolid], half_w: float = HEAVY_HALF_W, height: float = HEAVY_HEIGHT
) -> Optional[gc.ConvexSolid]:
    """Check if a player AABB centered at (cx, cy) from z_feet..z_feet+height collides with any solid."""
    pmin = (cx - half_w, cy - half_w, z_feet + 2.0)
    pmax = (cx + half_w, cy + half_w, z_feet + height - 2.0)
    for s in solids:
        if not aabb_overlap(pmin, pmax, s.bbox_min, s.bbox_max, eps=1.0):
            continue
        # Test center and 4 corners at mid-body and head height against convex planes
        # (fast conservative check that avoids false positives on angled wedges)
        for tz in (z_feet + 22.0, z_feet + 48.0, z_feet + height - 6.0):
            for ox, oy in ((0.0, 0.0), (-half_w + 2, -half_w + 2), (half_w - 2, -half_w + 2), (-half_w + 2, half_w - 2), (half_w - 2, half_w - 2)):
                px, py = cx + ox, cy + oy
                inside = True
                for n_in, d_in in s.planes:
                    if n_in[0] * px + n_in[1] * py + n_in[2] * tz < d_in - 0.5:
                        inside = False
                        break
                if inside:
                    return s
    return None


def get_walkable_floors_at(
    x: float, y: float, collidable: Sequence[gc.ConvexSolid]
) -> List[float]:
    """Return sorted distinct walkable floor Z values at (x, y) where a standing hull fits."""
    candidates: List[float] = []
    for s in collidable:
        if s.bbox_min[0] <= x <= s.bbox_max[0] and s.bbox_min[1] <= y <= s.bbox_max[1]:
            # Check if solid has an upward-facing top or walkable ramp face (<= 45 deg)
            for n_in, d_in in s.planes:
                if n_in[2] < -0.70:  # slope <= 45 deg
                    # Solve n_in[0]*x + n_in[1]*y + n_in[2]*z = d_in
                    z = (d_in - n_in[0] * x - n_in[1] * y) / n_in[2]
                    if s.bbox_min[2] - 2.0 <= z <= s.bbox_max[2] + 2.0:
                        # Confirm point (x, y, z - 2) is inside the solid
                        inside = True
                        for n2, d2 in s.planes:
                            if n2[0] * x + n2[1] * y + n2[2] * (z - 2.0) < d2 - 1.5:
                                inside = False
                                break
                        if inside:
                            candidates.append(round(z / 4.0) * 4.0)
    # Deduplicate close Z levels
    candidates.sort()
    floors: List[float] = []
    for z in candidates:
        if not floors or abs(z - floors[-1]) > 24.0:
            # Verify Heavy hull fits standing on z
            if hull_collides(x, y, z, collidable, half_w=20.0, height=HEAVY_HEIGHT) is None:
                floors.append(z)
    return floors


def ceiling_above(
    x: float, y: float, z_floor: float, all_roof: Sequence[gc.ConvexSolid]
) -> float:
    """Find lowest solid/skybox ceiling Z above (x, y, z_floor + 16)."""
    best_z = 2048.0
    for s in all_roof:
        if s.bbox_min[0] <= x <= s.bbox_max[0] and s.bbox_min[1] <= y <= s.bbox_max[1]:
            if s.bbox_min[2] >= z_floor + 16.0 and s.bbox_min[2] < best_z:
                best_z = s.bbox_min[2]
    return best_z


def run_audit(vmf_path: Path, report_path: Path) -> None:
    print(f"[AUDIT] Parsing {vmf_path}...")
    vmf = am.parse_vmf(vmf_path)
    geo = collect_map_geometry(vmf)

    world_and_detail = geo["world"] + geo["detail"]
    collidable = world_and_detail + geo["clips"]
    all_roof = world_and_detail + geo["sky"]

    # Opaque occluders for sniper sightline raycasts (exclude transparent glass/grate/fences & clips)
    opaque_occluders = []
    for s in world_and_detail:
        _, _, _, is_glass = is_sky_or_tool_solid(s)
        if not is_glass:
            opaque_occluders.append(s)

    print(
        f"[AUDIT] Solids: world={len(geo['world'])}, detail={len(geo['detail'])}, "
        f"clips={len(geo['clips'])}, sky={len(geo['sky'])}, nobuild={len(geo['nobuild'])}"
    )

    # ------------------------------------------------------------------
    # 1. WALLS, LEDGES, JUMPABILITY & INVISIBLE WALL AUDIT
    # ------------------------------------------------------------------
    tall_blockers = []
    unclipped_snag_lips = []
    invisible_clip_walls = []
    wall_height_buckets = Counter()

    for s in world_and_detail:
        sx, sy, sz = s.size
        cx, cy, cz = s.center
        # Skip huge outer map walls or floor slabs
        if abs(cx) > 4200 or abs(cy) > 1550:
            continue
        if sz <= 32.0 and (sx >= 192.0 or sy >= 192.0):
            continue  # floor slab
        if sz >= 18.0:
            if sz <= 64.0:
                wall_height_buckets["all_class_jumpable (<=64u)"] += 1
            elif sz <= 116.0:
                wall_height_buckets["scout_or_explosive (65-116u)"] += 1
            elif sz <= 256.0:
                wall_height_buckets["medium_wall (117-256u)"] += 1
            else:
                wall_height_buckets["tall_structure (>256u)"] += 1

        # Flag thin/medium interior walls in mid/flanks (> 160u tall, blocking horizontal travel)
        if abs(cx) <= 1400 and abs(cy) <= 1250 and sz > 192.0 and min(sx, sy) <= 96.0 and max(sx, sy) >= 256.0:
            if s.bbox_min[2] <= 560.0 and s.bbox_max[2] >= 448.0:
                tall_blockers.append({
                    "id": s.solid_id,
                    "zone": zone_name(cx, cy, s.bbox_min[2]),
                    "center": (round(cx), round(cy), round(cz)),
                    "size": (round(sx), round(sy), round(sz)),
                    "z_range": (round(s.bbox_min[2]), round(s.bbox_max[2])),
                    "mat": s.materials[0] if s.materials else "",
                })

        # Flag 20u-48u abrupt vertical step-up blocks in mid/flanks without playerclip smoothing
        if abs(cx) <= 1400 and abs(cy) <= 1200 and 20.0 <= sz <= 48.0 and min(sx, sy) <= 96.0:
            if s.bbox_min[2] in (48.0, 320.0, 560.0) or abs(s.bbox_min[2] - 320.0) <= 16.0:
                # Check if covered by any playerclip ramp
                has_clip = any(
                    aabb_overlap(
                        (s.bbox_min[0] - 16, s.bbox_min[1] - 16, s.bbox_min[2] - 4),
                        (s.bbox_max[0] + 16, s.bbox_max[1] + 16, s.bbox_max[2] + 8),
                        c.bbox_min,
                        c.bbox_max,
                    )
                    for c in geo["clips"]
                )
                if not has_clip:
                    unclipped_snag_lips.append({
                        "id": s.solid_id,
                        "zone": zone_name(cx, cy, s.bbox_min[2]),
                        "center": (round(cx), round(cy), round(s.bbox_min[2])),
                        "size": (round(sx), round(sy), round(sz)),
                    })

    # Check playerclips for unintended invisible walls (tall vertical clip > 96u high above walkable ground)
    for c in geo["clips"]:
        sx, sy, sz = c.size
        cx, cy, cz = c.center
        if sz >= 112.0 and abs(cx) <= 3800 and abs(cy) <= 1450:
            # Check if it's a sloped ramp clip (has a sloped upward face)
            is_sloped = any(-0.98 < n[2] < -0.15 for n, _ in c.planes)
            if not is_sloped:
                invisible_clip_walls.append({
                    "id": c.solid_id,
                    "zone": zone_name(cx, cy, c.bbox_min[2]),
                    "center": (round(cx), round(cy), round(cz)),
                    "size": (round(sx), round(sy), round(sz)),
                    "z_range": (round(c.bbox_min[2]), round(c.bbox_max[2])),
                })

    # ------------------------------------------------------------------
    # 2. WALKABLE GRID SAMPLING: CORRIDORS, HEADROOM, AIRSPACE, ARENAS
    # ------------------------------------------------------------------
    print("[AUDIT] Sampling 3D playable grid (96u resolution)...")
    STEP = 96
    walkable_nodes: Dict[Tuple[int, int, int], Dict[str, object]] = {}
    zone_tiles = Counter()
    low_headroom_spots = []
    low_airspace_spots = []
    narrow_corridors = []
    fall_hazard_drops = []

    xs = list(range(-3648, 3649, STEP))
    ys = list(range(-1824, 1825, STEP))

    for gx, x in enumerate(xs):
        for gy, y in enumerate(ys):
            floors = get_walkable_floors_at(float(x), float(y), collidable)
            for fz in floors:
                if fz < 0 or fz > 900:
                    continue
                # Skip exterior void roof tops above the sealed Exterior Pipes (|Y|>1536, Z>=512)
                if abs(y) > 1536 and abs(x) <= 2816 and fz >= 512:
                    continue
                if is_in_respawn((float(x), float(y), fz + 24), geo["respawn"]):
                    continue
                z_key = int(round(fz / 64.0))
                z_name = zone_name(float(x), float(y), fz)
                ceil_z = ceiling_above(float(x), float(y), fz, all_roof)
                headroom = ceil_z - fz

                walkable_nodes[(gx, gy, z_key)] = {
                    "pos": (float(x), float(y), fz),
                    "zone": z_name,
                    "headroom": headroom,
                    "ceil_z": ceil_z,
                }
                zone_tiles[z_name] += 1

                if headroom < 112.0:
                    low_headroom_spots.append((x, y, int(fz), int(headroom), z_name))
                elif fz >= 300.0 and abs(x) <= 2800 and abs(y) <= 1150 and headroom < 640.0:
                    # Only flag outdoor low ceilings if there's no upper walkable floor right above
                    has_upper_deck = any(fz2 > fz + 128.0 for fz2 in floors)
                    if not has_upper_deck:
                        low_airspace_spots.append((x, y, int(fz), int(headroom), z_name))

    # Build adjacency graph (step <= 64u jumpable, or <= 24u walkable)
    adj_walk: Dict[Tuple[int, int, int], List[Tuple[int, int, int]]] = defaultdict(list)
    adj_jump: Dict[Tuple[int, int, int], List[Tuple[int, int, int]]] = defaultdict(list)

    node_by_xy: Dict[Tuple[int, int], List[Tuple[int, int, int]]] = defaultdict(list)
    for k in walkable_nodes:
        node_by_xy[(k[0], k[1])].append(k)

    for k, info in walkable_nodes.items():
        gx, gy, zk = k
        x, y, fz = info["pos"]  # type: ignore[misc]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = gx + dx, gy + dy
            for nk in node_by_xy.get((nx, ny), ()):
                ninfo = walkable_nodes[nk]
                _, _, nfz = ninfo["pos"]  # type: ignore[misc]
                dz = nfz - fz
                # Check midpoint clearance so we don't step through a wall
                mx = (x + ninfo["pos"][0]) * 0.5  # type: ignore[index]
                my = (y + ninfo["pos"][1]) * 0.5  # type: ignore[index]
                mz = max(fz, nfz)
                if hull_collides(mx, my, mz, collidable, half_w=16.0, height=72.0) is not None:
                    continue
                if -FALL_DMG_DROP <= dz <= 40.0:
                    adj_walk[k].append(nk)
                    adj_jump[k].append(nk)
                elif -FALL_DMG_DROP <= dz <= ALL_CLASS_CROUCH_JUMP + 8.0:
                    adj_jump[k].append(nk)
                elif dz < -FALL_DMG_DROP and abs(x) <= 1200:
                    fall_hazard_drops.append((int(x), int(y), int(fz), int(nfz), int(-dz), info["zone"]))

    # Find narrow single-tile corridors (walkable degree == 2 on opposite sides, blocked on both perpendicular sides)
    for k, info in walkable_nodes.items():
        gx, gy, zk = k
        x, y, fz = info["pos"]  # type: ignore[misc]
        if abs(x) > 3200:
            continue
        nbrs = set(adj_walk.get(k, []))
        has_e = any(nk[0] == gx + 1 and nk[1] == gy for nk in nbrs)
        has_w = any(nk[0] == gx - 1 and nk[1] == gy for nk in nbrs)
        has_n = any(nk[0] == gx and nk[1] == gy + 1 for nk in nbrs)
        has_s = any(nk[0] == gx and nk[1] == gy - 1 for nk in nbrs)
        if (has_e and has_w and not has_n and not has_s) or (has_n and has_s and not has_e and not has_w):
            # Measure actual exact wall-to-wall width perpendicular to travel
            axis = "Y" if (has_e and has_w) else "X"
            clear_pos = 0
            clear_neg = 0
            for step in range(16, 192, 16):
                tx = x + (step if axis == "X" else 0)
                ty = y + (step if axis == "Y" else 0)
                if hull_collides(tx, ty, fz, collidable, half_w=12.0, height=72.0) is None:
                    clear_pos = step
                else:
                    break
            for step in range(16, 192, 16):
                tx = x - (step if axis == "X" else 0)
                ty = y - (step if axis == "Y" else 0)
                if hull_collides(tx, ty, fz, collidable, half_w=12.0, height=72.0) is None:
                    clear_neg = step
                else:
                    break
            width = clear_pos + clear_neg + 24
            if width < 128:
                narrow_corridors.append({
                    "pos": (int(x), int(y), int(fz)),
                    "width": width,
                    "axis": axis,
                    "zone": info["zone"],
                })

    # Find disconnected / trapped islands (not reachable from Mid CP via jump graph)
    cp_node = None
    best_cp_d = 1e9
    for k, info in walkable_nodes.items():
        x, y, fz = info["pos"]  # type: ignore[misc]
        d = math.hypot(x - geo["cp"][0], y - geo["cp"][1]) + abs(fz - geo["cp"][2])
        if d < best_cp_d:
            best_cp_d = d
            cp_node = k

    reachable_from_cp: Set[Tuple[int, int, int]] = set()
    if cp_node is not None:
        q = deque([cp_node])
        reachable_from_cp.add(cp_node)
        while q:
            cur = q.popleft()
            for nxt in adj_jump.get(cur, []):
                if nxt not in reachable_from_cp:
                    reachable_from_cp.add(nxt)
                    q.append(nxt)

    unreachable_tiles = [
        info for k, info in walkable_nodes.items()
        if k not in reachable_from_cp and abs(info["pos"][0]) <= 3400  # type: ignore[index]
    ]

    # ------------------------------------------------------------------
    # 3. SQUEEZE-GAP DETECTOR (Narrow < 56u Gaps Between Adjacent Solids)
    # ------------------------------------------------------------------
    squeeze_gaps = []
    mid_solids = [
        s for s in world_and_detail
        if abs(s.center[0]) <= 1600 and abs(s.center[1]) <= 1300
        and s.size[2] >= 64.0 and s.bbox_min[2] <= 640.0
    ]
    for i in range(len(mid_solids)):
        a = mid_solids[i]
        for j in range(i + 1, len(mid_solids)):
            b = mid_solids[j]
            # Must overlap in Z by at least 48u
            z_ov = min(a.bbox_max[2], b.bbox_max[2]) - max(a.bbox_min[2], b.bbox_min[2])
            if z_ov < 48.0:
                continue
            # Check X gap with Y overlap, or Y gap with X overlap
            y_ov = min(a.bbox_max[1], b.bbox_max[1]) - max(a.bbox_min[1], b.bbox_min[1])
            x_ov = min(a.bbox_max[0], b.bbox_max[0]) - max(a.bbox_min[0], b.bbox_min[0])
            if y_ov >= 48.0:
                gap = max(b.bbox_min[0] - a.bbox_max[0], a.bbox_min[0] - b.bbox_max[0])
                if 16.0 <= gap <= 52.0:
                    gx_mid = (min(a.bbox_max[0], b.bbox_max[0]) + max(a.bbox_min[0], b.bbox_min[0])) * 0.5
                    gy_mid = (max(a.bbox_min[1], b.bbox_min[1]) + min(a.bbox_max[1], b.bbox_max[1])) * 0.5
                    gz_mid = max(a.bbox_min[2], b.bbox_min[2])
                    squeeze_gaps.append({
                        "ids": (a.solid_id, b.solid_id),
                        "gap": round(gap, 1),
                        "axis": "X",
                        "pos": (round(gx_mid), round(gy_mid), round(gz_mid)),
                        "zone": zone_name(gx_mid, gy_mid, gz_mid),
                    })
            if x_ov >= 48.0:
                gap = max(b.bbox_min[1] - a.bbox_max[1], a.bbox_min[1] - b.bbox_max[1])
                if 16.0 <= gap <= 52.0:
                    gx_mid = (max(a.bbox_min[0], b.bbox_min[0]) + min(a.bbox_max[0], b.bbox_max[0])) * 0.5
                    gy_mid = (min(a.bbox_max[1], b.bbox_max[1]) + max(a.bbox_min[1], b.bbox_min[1])) * 0.5
                    gz_mid = max(a.bbox_min[2], b.bbox_min[2])
                    squeeze_gaps.append({
                        "ids": (a.solid_id, b.solid_id),
                        "gap": round(gap, 1),
                        "axis": "Y",
                        "pos": (round(gx_mid), round(gy_mid), round(gz_mid)),
                        "zone": zone_name(gx_mid, gy_mid, gz_mid),
                    })

    # ------------------------------------------------------------------
    # 4. CLASS-ABUSE AUDIT: SNIPER SIGHTLINES (3D RAYCAST SWEEP)
    # ------------------------------------------------------------------
    print("[AUDIT] Running 3D Sniper sightline sweep...")
    # Sample standing eye-level points on a 256u grid across playable zones
    sniper_pts: List[Tuple[Vec3, str]] = []
    for k, info in walkable_nodes.items():
        x, y, fz = info["pos"]  # type: ignore[misc]
        if int(abs(x)) % 192 != 0 or int(abs(y)) % 192 != 0:
            continue
        if abs(x) > 3600 or fz < 280:
            continue
        sniper_pts.append(((x, y, fz + 72.0), str(info["zone"])))

    long_sightlines = []
    cp_eye = (geo["cp"][0], geo["cp"][1], geo["cp"][2] + 72.0)
    cp_sightlines = []

    for p, zn in sniper_pts:
        d_cp = math.hypot(p[0] - cp_eye[0], p[1] - cp_eye[1])
        if d_cp >= SNIPER_WARN_DIST:
            if line_of_sight_clear(p, cp_eye, opaque_occluders):
                cp_sightlines.append((round(d_cp), (round(p[0]), round(p[1]), round(p[2] - 72)), zn))

    # Cross-map sightlines (RED half -> BLU half or vice versa)
    red_pts = [pt for pt in sniper_pts if pt[0][0] < -384]
    blu_pts = [pt for pt in sniper_pts if pt[0][0] > 384]
    for p1, z1 in red_pts:
        for p2, z2 in blu_pts:
            dist = math.hypot(p1[0] - p2[0], p1[1] - p2[1])
            if dist < SNIPER_CRIT_DIST:
                continue
            if line_of_sight_clear(p1, p2, opaque_occluders):
                long_sightlines.append((
                    round(dist),
                    (round(p1[0]), round(p1[1]), round(p1[2] - 72)),
                    z1,
                    (round(p2[0]), round(p2[1]), round(p2[2] - 72)),
                    z2,
                ))

    cp_sightlines.sort(key=lambda t: -t[0])
    long_sightlines.sort(key=lambda t: -t[0])

    # Check if any spawn door can be sniped from > 1400u
    spawn_door_sightlines = []
    for dname, dmin, dmax in geo["doors"]:
        dc = ((dmin[0] + dmax[0]) * 0.5, (dmin[1] + dmax[1]) * 0.5, dmin[2] + 64.0)
        # Step 48u outside the door toward center X=0
        step_x = 64.0 if dc[0] < 0 else -64.0
        outside = (dc[0] + step_x, dc[1], dc[2])
        for p, zn in sniper_pts:
            if (p[0] < 0) == (dc[0] < 0) and abs(p[0]) > abs(dc[0]) - 256:
                continue
            dist = math.hypot(p[0] - outside[0], p[1] - outside[1])
            if dist >= 1400.0 and line_of_sight_clear(p, outside, opaque_occluders):
                spawn_door_sightlines.append((dname, round(dist), (round(p[0]), round(p[1]), round(p[2] - 72)), zn))
    spawn_door_sightlines.sort(key=lambda t: -t[1])

    # ------------------------------------------------------------------
    # 5. CLASS-ABUSE AUDIT: ENGINEER / SENTRY PERCHES
    # ------------------------------------------------------------------
    print("[AUDIT] Auditing Engineer Sentry perches & func_nobuild...")
    sentry_abuses = []
    for k, info in walkable_nodes.items():
        x, y, fz = info["pos"]  # type: ignore[misc]
        if fz < 480.0:
            continue  # elevated perches
        if is_in_nobuild((x, y, fz + 16.0), geo["nobuild"]):
            continue
        d_cp = math.hypot(x - geo["cp"][0], y - geo["cp"][1])
        if d_cp <= SENTRY_RANGE:
            # Check if Sentry at (x, y, fz + 48) has clear LOS to CP
            if line_of_sight_clear((x, y, fz + 48.0), cp_eye, opaque_occluders):
                # Check if this perch has at least 2 ground-walkable approaches or is isolated
                deg = len(adj_walk.get(k, []))
                sentry_abuses.append({
                    "pos": (int(x), int(y), int(fz)),
                    "dist_cp": round(d_cp),
                    "zone": info["zone"],
                    "walk_deg": deg,
                })

    # Check moving brushes for func_nobuild coverage
    unprotected_movers = []
    for cn, tname, bmin, bmax in geo["moving"]:
        mc = ((bmin[0] + bmax[0]) * 0.5, (bmin[1] + bmax[1]) * 0.5, bmax[2] + 8.0)
        if not is_in_nobuild(mc, geo["nobuild"]):
            unprotected_movers.append((cn, tname, (round(mc[0]), round(mc[1]), round(mc[2]))))

    # ------------------------------------------------------------------
    # 6. CLASS-ABUSE AUDIT: PICKUPS NEAR CP / HIGH PERCHES
    # ------------------------------------------------------------------
    cp_close_pickups = []
    high_ammo_perches = []
    for cn, org in geo["pickups"]:
        d_cp = math.hypot(org[0] - geo["cp"][0], org[1] - geo["cp"][1])
        if d_cp < 320.0 and ("full" in cn or "medium" in cn) and abs(org[2] - geo["cp"][2]) < 96.0:
            cp_close_pickups.append((cn, (round(org[0]), round(org[1]), round(org[2])), round(d_cp)))
        if "ammopack" in cn and org[2] >= 544.0 and abs(org[0]) <= 1200.0:
            high_ammo_perches.append((cn, (round(org[0]), round(org[1]), round(org[2])), round(d_cp)))

    # ------------------------------------------------------------------
    # 7. CONSOLIDATE SPATIAL CLUSTERS FOR CLEAN REPORTING
    # ------------------------------------------------------------------
    def cluster_points(pts: List[Tuple[float, float, float]], radius: float = 192.0) -> List[Tuple[Vec3, int]]:
        clusters: List[List[Vec3]] = []
        for p in pts:
            placed = False
            for cl in clusters:
                cx = sum(q[0] for q in cl) / len(cl)
                cy = sum(q[1] for q in cl) / len(cl)
                cz = sum(q[2] for q in cl) / len(cl)
                if math.hypot(p[0] - cx, p[1] - cy) <= radius and abs(p[2] - cz) <= 96.0:
                    cl.append(p)
                    placed = True
                    break
            if not placed:
                clusters.append([p])
        out = []
        for cl in clusters:
            cx = round(sum(q[0] for q in cl) / len(cl))
            cy = round(sum(q[1] for q in cl) / len(cl))
            cz = round(sum(q[2] for q in cl) / len(cl))
            out.append(((cx, cy, cz), len(cl)))
        out.sort(key=lambda t: -t[1])
        return out

    narrow_clusters = cluster_points([c["pos"] for c in narrow_corridors], radius=192.0)
    low_headroom_clusters = cluster_points([(x, y, z) for x, y, z, _, _ in low_headroom_spots], radius=192.0)
    low_air_clusters = cluster_points([(x, y, z) for x, y, z, _, _ in low_airspace_spots], radius=256.0)
    sentry_clusters = cluster_points([s["pos"] for s in sentry_abuses], radius=224.0)
    unreachable_clusters = cluster_points([u["pos"] for u in unreachable_tiles], radius=224.0)

    # ------------------------------------------------------------------
    # 8. WRITE STRUCTURED MARKDOWN REPORT
    # ------------------------------------------------------------------
    lines: List[str] = []
    lines.append(f"# Human Playability, Traverse & Class-Abuse Audit: `{vmf_path.name}`\n")
    lines.append(f"- **Source VMF:** `{vmf_path}`")
    lines.append(f"- **Walkable Grid Sampled (`96u` spacing):** `{len(walkable_nodes)}` standing Heavy-hull nodes across all vertical layers")
    lines.append(f"- **Solids Analyzed:** `{len(geo['world'])}` world + `{len(geo['detail'])}` detail + `{len(geo['clips'])}` clip + `{len(geo['sky'])}` skybox\n")

    lines.append("## Executive Summary Scorecard\n")
    lines.append("| Audit Dimension | Finding Count | Status | Notes |")
    lines.append("|---|---:|---|---|")
    lines.append(f"| Unintended Invisible Clip Walls (`>=112u` vertical) | {len(invisible_clip_walls)} | {'PASS' if len(invisible_clip_walls) == 0 else 'WARN'} | Non-sloped `playerclip` blockers |")
    lines.append(f"| Tall Interior Blocker Walls (`>192u` in Mid/Flanks) | {len(tall_blockers)} | {'PASS' if len(tall_blockers) <= 6 else 'REVIEW'} | Solid walls blocking jump-over |")
    lines.append(f"| Unclipped Micro-Snag Lips (`20u-48u` in Mid/Flanks) | {len(unclipped_snag_lips)} | {'PASS' if len(unclipped_snag_lips) == 0 else 'FIX'} | Abrupt steps without `playerclip` bevel |")
    lines.append(f"| Tight Squeeze Gaps (`16u-52u` between solids) | {len(squeeze_gaps)} | {'PASS' if len(squeeze_gaps) == 0 else 'FIX'} | Player-wedging / nav-trap gaps |")
    lines.append(f"| Narrow Choke Corridors (`<128u` wide) | {len(narrow_clusters)} clusters ({len(narrow_corridors)} tiles) | {'PASS' if len(narrow_clusters) == 0 else 'FIX'} | Single-file body-block / Demo sticky chokes |")
    lines.append(f"| Low Headroom Spots (`<112u` clearance) | {len(low_headroom_clusters)} clusters | {'PASS' if len(low_headroom_clusters) == 0 else 'FIX'} | Tight overhead ceiling / jump bonk |")
    lines.append(f"| Low Outdoor Airspace (`<640u` sky headroom) | {len(low_air_clusters)} clusters | {'PASS' if len(low_air_clusters) == 0 else 'REVIEW'} | Rocket/Sticky jump bonk zones |")
    lines.append(f"| Unreachable / Isolated Walkable Surfaces | {len(unreachable_clusters)} clusters ({len(unreachable_tiles)} tiles) | {'PASS' if len(unreachable_clusters) == 0 else 'REVIEW'} | Require rocket/sticky jump or isolated ledge |")
    lines.append(f"| Sniper Long Sightlines onto CP (`>=1600u`) | {len(cp_sightlines)} | {'PASS' if len(cp_sightlines) == 0 else 'FIX'} | Unobstructed eye-level LOS to CP |")
    lines.append(f"| Cross-Map Sniper Lanes (`>=2000u`) | {len(long_sightlines)} | {'PASS' if len(long_sightlines) == 0 else 'FIX'} | Unobstructed yard-to-yard sightlines |")
    lines.append(f"| Spawn-Exit Sniper Exposure (`>=1400u`) | {len(spawn_door_sightlines)} | {'PASS' if len(spawn_door_sightlines) == 0 else 'FIX'} | Long-range LOS directly to spawn doors |")
    lines.append(f"| Elevated Buildable Sentry Perches Overlooking CP (`<=1100u`) | {len(sentry_clusters)} clusters ({len(sentry_abuses)} tiles) | {'PASS' if len(sentry_clusters) == 0 else 'FIX'} | Missing `func_nobuild` on high CP-facing ledges |")
    lines.append(f"| Unprotected Moving Brushes (Missing `func_nobuild`) | {len(unprotected_movers)} | {'PASS' if len(unprotected_movers) == 0 else 'FIX'} | Prevents building on pendulums/elevators |")
    lines.append(f"| High-Drop Fall Hazards (`>260u` drop near mid) | {len(fall_hazard_drops)} edges | {'PASS' if len(fall_hazard_drops) == 0 else 'REVIEW'} | Pyro airblast / fall-damage cliffs |")
    lines.append("")

    # Section 1: Walls & Jumpability
    lines.append("## 1. Walls, Jumpability & Invisible Walls\n")
    lines.append("**Interior Wall Height Distribution:**")
    for k, v in wall_height_buckets.most_common():
        lines.append(f"- `{k}`: `{v}` brushes")
    lines.append("")

    if invisible_clip_walls:
        lines.append("### Unintended Vertical `playerclip` Walls (`>=112u` tall)")
        for w in invisible_clip_walls[:15]:
            lines.append(f"- Solid `{w['id']}` in **{w['zone']}** at `{w['center']}`, size `{w['size']}`, Z `{w['z_range']}`")
        lines.append("")

    if tall_blockers:
        lines.append("### Tall Solid Walls in Mid/Flanks (`>192u` high)")
        for w in tall_blockers[:20]:
            lines.append(f"- Solid `{w['id']}` in **{w['zone']}** at `{w['center']}`, size `{w['size']}`, Z `{w['z_range']}` (`{w['mat']}`)")
        lines.append("")

    if unclipped_snag_lips:
        lines.append("### Unclipped `20u–48u` Micro-Snag Steps in Mid/Flanks")
        for u in unclipped_snag_lips[:20]:
            lines.append(f"- Solid `{u['id']}` in **{u['zone']}** at `{u['center']}`, size `{u['size']}`")
        lines.append("")

    # Section 2: Corridors, Squeeze Gaps & Choke Points
    lines.append("## 2. Corridors, Squeeze Gaps & Choke Points\n")
    if squeeze_gaps:
        lines.append("### Tight Squeeze Gaps (`16u–52u` between solids — wedging / bot-stuck risk)")
        seen_pos = set()
        for g in squeeze_gaps:
            key = (g["pos"][0] // 64, g["pos"][1] // 64, g["pos"][2] // 64)
            if key in seen_pos:
                continue
            seen_pos.add(key)
            lines.append(
                f"- **{g['zone']}** at `{g['pos']}`: `{g['gap']}u` {g['axis']}-gap between solids `{g['ids'][0]}` & `{g['ids'][1]}`"
            )
            if len(seen_pos) >= 25:
                break
        lines.append("")

    if narrow_clusters:
        lines.append("### Narrow Single-File Choke Corridors (`<128u` wide)")
        for pos, cnt in narrow_clusters[:15]:
            sample = min(narrow_corridors, key=lambda c: math.hypot(c["pos"][0] - pos[0], c["pos"][1] - pos[1]))
            lines.append(
                f"- **{sample['zone']}** near `{pos}` ({cnt} tiles): min width ~`{sample['width']}u` (travel axis perpendicular to `{sample['axis']}`)"
            )
        lines.append("")

    if low_headroom_clusters:
        lines.append("### Low Headroom Spots (`<112u` vertical clearance)")
        for pos, cnt in low_headroom_clusters[:15]:
            sample = min(low_headroom_spots, key=lambda s: math.hypot(s[0] - pos[0], s[1] - pos[1]))
            lines.append(f"- **{sample[4]}** near `{pos}` ({cnt} tiles): clearance `~{sample[3]}u`")
        lines.append("")

    # Section 3: Fight Arenas & Airspace
    lines.append("## 3. Fight Arenas, Traverse Connectivity & Airspace\n")
    lines.append("| Arena / Zone | Walkable Tiles (`96u×96u`) | Approx Open Area (`hu²`) |")
    lines.append("|---|---:|---:|")
    for zn, cnt in zone_tiles.most_common():
        lines.append(f"| {zn} | {cnt} | {cnt * 96 * 96:,} |")
    lines.append("")

    if low_air_clusters:
        lines.append("### Low Outdoor Airspace (`<640u` ceiling clearance)")
        for pos, cnt in low_air_clusters[:12]:
            sample = min(low_airspace_spots, key=lambda s: math.hypot(s[0] - pos[0], s[1] - pos[1]))
            lines.append(f"- **{sample[4]}** near `{pos}` ({cnt} tiles): ceiling clearance `~{sample[3]}u`")
        lines.append("")

    if unreachable_clusters:
        lines.append("### Elevated / Isolated Surfaces (Not reachable by `<=64u` ground-jump chain from Mid CP)")
        lines.append("*(Expected for rocket/sticky-jump perches or high roofs; verify each is either intentionally explosive-jumpable or has a ramp/parkour step-up.)*")
        for pos, cnt in unreachable_clusters[:15]:
            lines.append(f"- **{zone_name(*pos)}** near `{pos}` ({cnt} tiles)")
        lines.append("")

    # Section 4: Class Abuse & Counters
    lines.append("## 4. Class-Abuse & Counterplay Audit\n")

    lines.append("### 4A. Sniper Sightlines (`>=1600u` onto CP / `>=2000u` Cross-Map / Spawn Doors)")
    if cp_sightlines:
        lines.append("**Unobstructed Sightlines onto Mid CP (`>=1600u`):**")
        for d, pt, zn in cp_sightlines[:12]:
            lines.append(f"- `{d}u` from **{zn}** `{pt}` -> Mid CP")
    else:
        lines.append("- **PASS:** `0` unobstructed sightlines `>=1600u` directly onto Mid CP.")

    if long_sightlines:
        lines.append("\n**Longest Cross-Map Unobstructed Sightlines (`>=2000u`):**")
        seen_lanes = set()
        shown = 0
        for d, p1, z1, p2, z2 in long_sightlines:
            lkey = (p1[0] // 512, p1[1] // 384, p2[0] // 512, p2[1] // 384)
            if lkey in seen_lanes:
                continue
            seen_lanes.add(lkey)
            lines.append(f"- `{d}u`: **{z1}** `{p1}` <-> **{z2}** `{p2}`")
            shown += 1
            if shown >= 12:
                break
    else:
        lines.append("- **PASS:** `0` cross-map sightlines `>=2000u`.")

    if spawn_door_sightlines:
        lines.append("\n**Spawn-Exit Sniper Exposure (`>=1400u`):**")
        seen_d = set()
        for dname, d, pt, zn in spawn_door_sightlines:
            if dname in seen_d:
                continue
            seen_d.add(dname)
            lines.append(f"- Door `{dname}` visible from `{d}u` away at **{zn}** `{pt}`")
    else:
        lines.append("- **PASS:** `0` spawn exits exposed to `>=1400u` sniper sightlines.")
    lines.append("")

    lines.append("### 4B. Engineer / Sentry Perch Abuse (`Z>=480u`, `<=1100u` from CP, Missing `func_nobuild`)")
    if sentry_clusters:
        for pos, cnt in sentry_clusters[:12]:
            d_cp = round(math.hypot(pos[0] - geo["cp"][0], pos[1] - geo["cp"][1]))
            lines.append(f"- **{zone_name(*pos)}** near `{pos}` ({cnt} buildable tiles, `{d_cp}u` from CP with direct LOS)")
    else:
        lines.append("- **PASS:** No unguarded high-ground Sentry perches overlooking CP.")

    if unprotected_movers:
        lines.append("\n**Moving Brushes Missing `func_nobuild`:**")
        for cn, tname, mc in unprotected_movers[:10]:
            lines.append(f"- `{cn}` (`{tname}`) at `{mc}`")
    else:
        lines.append("- **PASS:** All moving brushes are protected by `func_nobuild`.")
    lines.append("")

    lines.append("### 4C. Sustain / Pickup Balance & High-Perch Ammo")
    if cp_close_pickups:
        lines.append("**Medium/Full Pickups Too Close to CP (`<320u`):**")
        for cn, pos, d in cp_close_pickups:
            lines.append(f"- `{cn}` at `{pos}` (`{d}u` from CP)")
    else:
        lines.append("- **PASS:** No medium/full health or ammo packs sitting right on the CP.")

    if high_ammo_perches:
        lines.append("\n**High-Ground Ammo Packs (`Z>=544u` near Mid — potential Sentry/Spy fuel):**")
        for cn, pos, d in high_ammo_perches:
            lines.append(f"- `{cn}` at `{pos}` (`{d}u` from CP)")
    lines.append("")

    lines.append("### 4D. Pyro / Fall-Damage Hazards Near Mid")
    if fall_hazard_drops:
        drop_clusters = cluster_points([(x, y, z1) for x, y, z1, _, _, _ in fall_hazard_drops], radius=192.0)
        for pos, cnt in drop_clusters[:10]:
            lines.append(f"- **{zone_name(*pos)}** near `{pos}` ({cnt} high-drop edges `>260u` down)")
    else:
        lines.append("- **PASS:** `0` sudden `>260u` fall-damage cliffs adjacent to mid.")
    lines.append("")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[AUDIT] Saved report -> {report_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit human playability, traverse, and class abuse.")
    parser.add_argument("--vmf", default="src/koth_playtest_v9_iter3.vmf")
    parser.add_argument("--out", default="reports/human_playability_audit_v9_iter3.md")
    args = parser.parse_args()
    run_audit(Path(args.vmf), Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
