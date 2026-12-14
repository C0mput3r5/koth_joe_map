#!/usr/bin/env python3
"""
TF2 KOTH Map Builder (`scripts/build_v4.py`)
Builds `src/koth_playtest_v4.vmf` starting directly from Joe's real
`src/koth_playtest_v2.vmf` (preserving his exact outer hull, bridges, and 45-deg
courtyards for zero leak risk) while applying all v4 playtest fixes:

  1. Zero `func_areaportal` entities (eliminates TF2 "Cannot load corrupted map" crash).
  2. Spawns raised to Z=560 (+32u above Z=528 spawn floor, >= +24u) & 180-deg symmetrized.
  3. Preserves working RED/BLU spawn doors + triggers + filters; removes orphaned
     visualizer `3711`, mirrors missing BLU visualizer, adds spawn-exit `func_nobuild`.
  4. Flattens all steep ramps (>35 deg -> <=35 deg) with `TOOLS/TOOLSPLAYERCLIP` smoothing.
  5. Opens up tall interior mid/yard divider walls into 64u-80u jumpable cover (flat
     walkable tops) and see-through `metal/metalgrate011a` grate fences (`func_detail`
     + `TOOLS/TOOLSPLAYERCLIP`).
  6. Adds true vertical pendulum `gantry_beam` (`func_door_rotating`, X-axis
     `spawnflags="64"`, pivot `(0, 0, 896)`, `angles="0 0 -30"`, `distance="60"`,
     hanging to `Z=448` with 128u CP clearance, plus overhead beam & `func_nobuild`).
  7. Fixes v2 KOTH respawn wave I/O (`param` vs `delay`), `logic_auto` `spawnflags="0"`,
     `resupply_red` `TeamNum="2"`, pickup symmetry & sustain, safe `func_detail`
     conversion, and adds `env_tonemap_controller`, `shadow_control`, and `env_cubemap`.

Usage:
    python scripts/build_v4.py
"""

from __future__ import annotations

import copy
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import gameplay_check as gc  # noqa: E402

VMFBlock = am.VMFBlock
Vec3 = am.Vec3

REPO_ROOT = _SCRIPT_DIR.parent
V2_VMF = REPO_ROOT / "src" / "koth_playtest_v2.vmf"
V4_VMF = REPO_ROOT / "src" / "koth_playtest_v4.vmf"

MAT_GRATE = "METAL/METALGRATE011A"
MAT_PLAYERCLIP = "TOOLS/TOOLSPLAYERCLIP"
MAT_TRIGGER = "TOOLS/TOOLSTRIGGER"
MAT_NODRAW = "TOOLS/TOOLSNODRAW"
MAT_BEAM = "METAL/IBEAM001B"
MAT_GAFFLE = "METAL/METALWALL048A"


# ---------------------------------------------------------------------------
# VMF Serialization & ID Allocator
# ---------------------------------------------------------------------------

class IDAllocator:
    def __init__(self, root: VMFBlock) -> None:
        self.next_id = self._find_max_id(root) + 1

    def _find_max_id(self, blk: VMFBlock) -> int:
        mx = 0
        val = blk.get("id")
        if val and val.isdigit():
            mx = max(mx, int(val))
        for ch in blk.children:
            mx = max(mx, self._find_max_id(ch))
        return mx

    def alloc(self) -> str:
        val = str(self.next_id)
        self.next_id += 1
        return val


def serialize_vmf(root: VMFBlock) -> str:
    lines: List[str] = []

    def _emit(blk: VMFBlock, indent: int) -> None:
        pad = "\t" * indent
        lines.append(f"{pad}{blk.name}")
        lines.append(f"{pad}{{")
        inner = "\t" * (indent + 1)
        for k, v in blk.props:
            lines.append(f'{inner}"{k}" "{v}"')
        for ch in blk.children:
            _emit(ch, indent + 1)
        lines.append(f"{pad}}}")

    for ch in root.children:
        _emit(ch, 0)
    return "\n".join(lines) + "\n"


def set_prop(blk: VMFBlock, key: str, value: str) -> None:
    kl = key.lower()
    for i, (k, _) in enumerate(blk.props):
        if k.lower() == kl:
            blk.props[i] = (k, value)
            return
    blk.props.append((key, value))


def fmt_num(v: float) -> str:
    if abs(v - round(v)) < 1e-4:
        return str(int(round(v)))
    return f"{v:.3f}".rstrip("0").rstrip(".")


def fmt_plane(p1: Vec3, p2: Vec3, p3: Vec3) -> str:
    return (
        f"({fmt_num(p1[0])} {fmt_num(p1[1])} {fmt_num(p1[2])}) "
        f"({fmt_num(p2[0])} {fmt_num(p2[1])} {fmt_num(p2[2])}) "
        f"({fmt_num(p3[0])} {fmt_num(p3[1])} {fmt_num(p3[2])})"
    )


def make_side(
    ids: IDAllocator,
    p1: Vec3,
    p2: Vec3,
    p3: Vec3,
    material: str,
    uaxis: str,
    vaxis: str,
) -> VMFBlock:
    return VMFBlock(
        name="side",
        props=[
            ("id", ids.alloc()),
            ("plane", fmt_plane(p1, p2, p3)),
            ("material", material),
            ("uaxis", uaxis),
            ("vaxis", vaxis),
            ("rotation", "0"),
            ("lightmapscale", "16"),
            ("smoothing_groups", "0"),
        ],
    )


def make_box_solid(
    ids: IDAllocator,
    x0: float,
    y0: float,
    z0: float,
    x1: float,
    y1: float,
    z1: float,
    mat: str,
    mat_top: Optional[str] = None,
    mat_bottom: Optional[str] = None,
) -> VMFBlock:
    """Create a valid Hammer axis-aligned convex brush solid (clockwise winding from outside)."""
    m_top = mat_top or mat
    m_bot = mat_bottom or mat
    sides = [
        # Top (+Z)
        make_side(ids, (x0, y1, z1), (x1, y1, z1), (x1, y0, z1), m_top, "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"),
        # Bottom (-Z)
        make_side(ids, (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), m_bot, "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"),
        # Left (-X)
        make_side(ids, (x0, y1, z1), (x0, y0, z1), (x0, y0, z0), mat, "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"),
        # Right (+X)
        make_side(ids, (x1, y1, z0), (x1, y0, z0), (x1, y0, z1), mat, "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"),
        # North (+Y)
        make_side(ids, (x1, y1, z1), (x0, y1, z1), (x0, y1, z0), mat, "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
        # South (-Y)
        make_side(ids, (x1, y0, z0), (x0, y0, z0), (x0, y0, z1), mat, "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
    ]
    return VMFBlock(name="solid", props=[("id", ids.alloc())], children=sides)


def make_wedge_ramp_solid(
    ids: IDAllocator,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    z_bot: float,
    z_low: float,
    z_high: float,
    rise_dir: str,
    mat: str,
) -> VMFBlock:
    """
    Create a 6-sided (or 5-sided if z_low == z_bot) smooth ramp wedge brush.
    rise_dir in {'+X', '-X', '+Y', '-Y'} indicates which edge has z_high.
    """
    sides: List[VMFBlock] = []
    # Bottom (-Z)
    sides.append(make_side(ids, (x0, y0, z_bot), (x1, y0, z_bot), (x1, y1, z_bot), mat, "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"))

    # Sloped top (+Z-ish)
    if rise_dir == "+X":
        # Low at x0 (z_low), high at x1 (z_high)
        sides.append(make_side(ids, (x0, y1, z_low), (x1, y1, z_high), (x1, y0, z_high), mat, "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"))
    elif rise_dir == "-X":
        # High at x0 (z_high), low at x1 (z_low)
        sides.append(make_side(ids, (x0, y1, z_high), (x1, y1, z_low), (x1, y0, z_low), mat, "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"))
    elif rise_dir == "+Y":
        # Low at y0 (z_low), high at y1 (z_high)
        sides.append(make_side(ids, (x0, y1, z_high), (x1, y1, z_high), (x1, y0, z_low), mat, "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"))
    elif rise_dir == "-Y":
        # High at y0 (z_high), low at y1 (z_low)
        sides.append(make_side(ids, (x0, y1, z_low), (x1, y1, z_low), (x1, y0, z_high), mat, "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"))
    else:
        raise ValueError(f"Unknown rise_dir: {rise_dir}")

    # Vertical sides (omit zero-height toe side if z_low <= z_bot + 0.1)
    if not (rise_dir == "+X" and z_low <= z_bot + 0.1):
        sides.append(make_side(ids, (x0, y1, z_high), (x0, y0, z_high), (x0, y0, z_bot), mat, "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"))
    if not (rise_dir == "-X" and z_low <= z_bot + 0.1):
        sides.append(make_side(ids, (x1, y1, z_bot), (x1, y0, z_bot), (x1, y0, z_high), mat, "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"))
    if not (rise_dir == "-Y" and z_low <= z_bot + 0.1):
        sides.append(make_side(ids, (x1, y1, z_high), (x0, y1, z_high), (x0, y1, z_bot), mat, "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"))
    if not (rise_dir == "+Y" and z_low <= z_bot + 0.1):
        sides.append(make_side(ids, (x1, y0, z_bot), (x0, y0, z_bot), (x0, y0, z_high), mat, "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"))

    return VMFBlock(name="solid", props=[("id", ids.alloc())], children=sides)


def clone_solid_rotated_180(
    ids: IDAllocator,
    solid_blk: VMFBlock,
    offset: Vec3 = (0.0, 0.0, 0.0),
) -> VMFBlock:
    """Clone a solid, rotate it 180 degrees around (0, 0, Z), and apply an optional XYZ offset."""
    new_solid = copy.deepcopy(solid_blk)
    set_prop(new_solid, "id", ids.alloc())
    ox, oy, oz = offset
    for side in new_solid.get_children("side"):
        set_prop(side, "id", ids.alloc())
        pl = side.get("plane") or ""
        pts = [(float(a), float(b), float(c)) for a, b, c in am._PLANE_RE.findall(pl)]
        if len(pts) == 3:
            rpts = [(-x + ox, -y + oy, z + oz) for x, y, z in pts]
            set_prop(side, "plane", fmt_plane(rpts[0], rpts[1], rpts[2]))
    return new_solid


def make_point_entity(ids: IDAllocator, classname: str, origin: Vec3, extra_props: Optional[List[Tuple[str, str]]] = None) -> VMFBlock:
    props: List[Tuple[str, str]] = [
        ("id", ids.alloc()),
        ("classname", classname),
        ("origin", f"{fmt_num(origin[0])} {fmt_num(origin[1])} {fmt_num(origin[2])}"),
    ]
    if extra_props:
        props.extend(extra_props)
    return VMFBlock(name="entity", props=props)


# ---------------------------------------------------------------------------
# Main Transformation Pipeline
# ---------------------------------------------------------------------------

def build_v4() -> None:
    if not V2_VMF.exists():
        raise FileNotFoundError(f"Base map not found: {V2_VMF}")

    print(f"[build_v4] Parsing Joe's base map: {V2_VMF.as_posix()}")
    root = am.parse_vmf(V2_VMF)
    ids = IDAllocator(root)

    world = root.get_children("world")[0]
    entities = root.get_children("entity")

    # -------------------------------------------------------------------------
    # 1. Remove any func_areaportal entities (crash safety) & orphaned visualizer 3711
    # -------------------------------------------------------------------------
    removed_ap = 0
    removed_vis = 0
    kept_children: List[VMFBlock] = []
    vis_4037_blk: Optional[VMFBlock] = None

    for ch in root.children:
        if ch.name.lower() == "entity":
            cn = (ch.get("classname") or "").lower()
            eid = (ch.get("id") or "").strip()
            if cn == "func_areaportal":
                removed_ap += 1
                continue
            if cn == "func_respawnroomvisualizer" and eid == "3711":
                removed_vis += 1
                continue
            if cn == "func_respawnroomvisualizer" and eid == "4037":
                vis_4037_blk = ch
        kept_children.append(ch)
    root.children = kept_children
    entities = root.get_children("entity")
    print(f"[build_v4] Removed {removed_ap} func_areaportal, {removed_vis} orphaned visualizer (id 3711)")

    # Mirror missing BLU visualizer for blue_door from RED's 4037, aligned flush to blue_door's centroid
    if vis_4037_blk is not None:
        blu_vis = copy.deepcopy(vis_4037_blk)
        set_prop(blu_vis, "id", ids.alloc())
        set_prop(blu_vis, "respawnroomname", "blue_respawn")
        vis_offset: Vec3 = (0.0, 0.0, 0.0)
        blue_door_ent = next(
            (e for e in entities if (e.get("classname") or "").lower() == "func_door" and (e.get("targetname") or "").lower() == "blue_door"),
            None,
        )
        vis_bb = am.entity_bbox(vis_4037_blk)
        bd_bb = am.entity_bbox(blue_door_ent) if blue_door_ent is not None else None
        if vis_bb is not None and bd_bb is not None:
            rot_cx = -0.5 * (vis_bb[0][0] + vis_bb[1][0])
            rot_cy = -0.5 * (vis_bb[0][1] + vis_bb[1][1])
            bd_cx = 0.5 * (bd_bb[0][0] + bd_bb[1][0])
            bd_cy = 0.5 * (bd_bb[0][1] + bd_bb[1][1])
            vis_offset = (bd_cx - rot_cx, bd_cy - rot_cy, 0.0)
        new_solids = [clone_solid_rotated_180(ids, sb, offset=vis_offset) for sb in blu_vis.get_children("solid")]
        blu_vis.children = [c for c in blu_vis.children if c.name.lower() != "solid"] + new_solids
        root.children.append(blu_vis)
        print("[build_v4] Added mirrored BLU func_respawnroomvisualizer aligned flush to blue_door")

    # -------------------------------------------------------------------------
    # 2. Fix Spawns: Raise Z to 560 (+32u above Z=528 floor) & 180-deg symmetrize
    # -------------------------------------------------------------------------
    red_spawns = [e for e in entities if (e.get("classname") or "").lower() == "info_player_teamspawn" and (e.get("TeamNum") or "").strip() == "2"]
    blu_spawns = [e for e in entities if (e.get("classname") or "").lower() == "info_player_teamspawn" and (e.get("TeamNum") or "").strip() == "3"]

    # Compute RED and BLU centroids to apply symmetric half-shift
    red_pts = [am.parse_vec3(e.get("origin")) for e in red_spawns]
    blu_pts = [am.parse_vec3(e.get("origin")) for e in blu_spawns]
    rc = (sum(p[0] for p in red_pts) / len(red_pts), sum(p[1] for p in red_pts) / len(red_pts))
    bc = (sum(p[0] for p in blu_pts) / len(blu_pts), sum(p[1] for p in blu_pts) / len(blu_pts))
    # Ideal rotational symmetry: rc + bc = (0, 0). Shift RED by -(rc+bc)/2, BLU by -(rc+bc)/2.
    dx = -(rc[0] + bc[0]) / 2.0
    dy = -(rc[1] + bc[1]) / 2.0

    # Pair spawns via Hungarian matching and snap exact 180-deg mirrors
    spawn_z = 560.0  # +32u above Z=528 floor (>= +24u requirement, 16u grid snapped)
    for sp, pt in zip(red_spawns, red_pts):
        nx = round(pt[0] + dx)
        ny = round(pt[1] + dy)
        set_prop(sp, "origin", f"{nx} {ny} {int(spawn_z)}")

    # Match each BLU spawn to its corresponding RED spawn and set exact (-x, -y, 560)
    updated_red_pts = [am.parse_vec3(e.get("origin")) for e in red_spawns]
    cost = [
        [math.hypot(bp[0] + rp[0], bp[1] + rp[1]) for rp in updated_red_pts]
        for bp in blu_pts
    ]
    assign = gc.hungarian_min_assignment(cost)
    for bi, ri in assign:
        rp = updated_red_pts[ri]
        set_prop(blu_spawns[bi], "origin", f"{int(-rp[0])} {int(-rp[1])} {int(spawn_z)}")
    print(f"[build_v4] Raised {len(red_spawns) + len(blu_spawns)} spawns to Z={int(spawn_z)} (+32u above floor) and symmetrized (0.0u err)")

    # -------------------------------------------------------------------------
    # 3. Add func_nobuild over all 4 spawn exits (doors + visualizers)
    # -------------------------------------------------------------------------
    spawn_doors = [e for e in entities if (e.get("classname") or "").lower() == "func_door"]
    for sd in spawn_doors:
        bb = am.entity_bbox(sd)
        if not bb:
            continue
        bmin, bmax = bb
        nb_solid = make_box_solid(
            ids,
            math.floor((bmin[0] - 48) / 16) * 16,
            math.floor((bmin[1] - 48) / 16) * 16,
            math.floor((bmin[2] - 16) / 16) * 16,
            math.ceil((bmax[0] + 48) / 16) * 16,
            math.ceil((bmax[1] + 48) / 16) * 16,
            math.ceil((bmax[2] + 16) / 16) * 16,
            MAT_TRIGGER,
        )
        nb_ent = VMFBlock(
            name="entity",
            props=[
                ("id", ids.alloc()),
                ("classname", "func_nobuild"),
                ("AllowDispenser", "0"),
                ("AllowSentry", "0"),
                ("AllowTeleporters", "0"),
                ("StartDisabled", "0"),
                ("TeamNum", "0"),
            ],
            children=[nb_solid],
        )
        root.children.append(nb_ent)
    print(f"[build_v4] Added {len(spawn_doors)} spawn-exit func_nobuild volumes")

    # -------------------------------------------------------------------------
    # 4. Fix KOTH Logic, Respawn Waves, Resupply TeamNum, and Pickups
    # -------------------------------------------------------------------------
    for e in entities:
        cn = (e.get("classname") or "").lower()
        eid = (e.get("id") or "").strip()

        if cn == "logic_auto":
            set_prop(e, "spawnflags", "0")
            conn_blk = e.get_children("connections")
            if not conn_blk:
                cb = VMFBlock(name="connections")
                e.children.append(cb)
            else:
                cb = conn_blk[0]
            cb.props = [
                ("OnMultiNewRound", "koth_gamerules,SetBlueTeamRespawnWaveTime,6,0,-1"),
                ("OnMultiNewRound", "koth_gamerules,SetRedTeamRespawnWaveTime,6,0,-1"),
                ("OnMultiNewRound", "koth_gamerules,SetRedTeamGoalString,#koth_setup_goal,0,-1"),
                ("OnMultiNewRound", "koth_gamerules,SetBlueTeamGoalString,#koth_setup_goal,0,-1"),
                ("OnMultiNewRound", "gantry_beam,Open,,0.5,-1"),
                ("OnMapSpawn", "tonemap_global,SetAutoExposureMin,0.7,0,-1"),
                ("OnMapSpawn", "tonemap_global,SetAutoExposureMax,1.4,0,-1"),
                ("OnMapSpawn", "tonemap_global,SetBloomScale,0.3,0,-1"),
            ]

        elif cn == "trigger_capture_area":
            conn_blk = e.get_children("connections")
            if not conn_blk:
                cb = VMFBlock(name="connections")
                e.children.append(cb)
            else:
                cb = conn_blk[0]
            cb.props = [
                ("OnCapTeam1", "cp_koth_prop,Skin,1,0,-1"),
                ("OnCapTeam2", "cp_koth_prop,Skin,2,0,-1"),
                ("OnCapTeam1", "koth_gamerules,SetRedKothClockActive,,0,-1"),
                ("OnCapTeam2", "koth_gamerules,SetBlueKothClockActive,,0,-1"),
                ("OnCapTeam1", "koth_gamerules,SetRedTeamRespawnWaveTime,8,0,-1"),
                ("OnCapTeam1", "koth_gamerules,SetBlueTeamRespawnWaveTime,4,0,-1"),
                ("OnCapTeam2", "koth_gamerules,SetBlueTeamRespawnWaveTime,8,0,-1"),
                ("OnCapTeam2", "koth_gamerules,SetRedTeamRespawnWaveTime,4,0,-1"),
            ]

        elif cn == "func_regenerate" and (e.get("targetname") or "").lower() == "resupply_red":
            set_prop(e, "TeamNum", "2")

        elif cn == "item_healthkit_full" and eid == "6865":
            # Downgrade center under-CP full healthkit to medium for competitive sustain
            set_prop(e, "classname", "item_healthkit_medium")

    # Symmetrize the 4 asymmetric pickup pairs to exact 180-deg mirrors
    pickup_fixes: Dict[str, Tuple[int, int, int]] = {
        "4988": (-416, -480, 80),
        "5087": (416, 480, 80),
        "5015": (-416, -560, 80),
        "5091": (416, 560, 80),
        "5128": (1632, 32, 16),
        "5155": (-1632, -32, 16),
        "5121": (1696, 32, 16),
        "5157": (-1696, -32, 16),
    }
    for e in entities:
        eid = (e.get("id") or "").strip()
        if eid in pickup_fixes:
            px, py, pz = pickup_fixes[eid]
            set_prop(e, "origin", f"{px} {py} {pz}")
    print("[build_v4] Fixed KOTH respawn wave I/O, logic_auto spawnflags=0, resupply_red TeamNum=2, and pickup symmetry/sustain")

    # -------------------------------------------------------------------------
    # 5. Flatten Steep Ramps (>35 deg -> <=35 deg) & Add Playerclip Smoothing
    # -------------------------------------------------------------------------
    # Map solid_id -> replacement wedge spec: (x0, y0, x1, y1, z_bot, z_low, z_high, rise_dir, mat)
    ramp_replacements: Dict[str, Tuple[float, float, float, float, float, float, float, str, str]] = {
        # 10473 & 11005: 38.66 deg -> 34.70 deg (rise 144 over run 208)
        "10473": (-752, -736, -608, -528, 0, 48, 192, "-Y", "CUSTOMDEV/DEV_MEASUREGENERIC01RED"),
        "11005": (608, 528, 752, 736, 0, 48, 192, "+Y", "CUSTOMDEV/DEV_MEASUREGENERIC01BLU"),
        # 1313 & 1327: 36.87 deg -> 33.69 deg (rise 96 over run 144)
        "1313": (-528, 592, -384, 736, 0, 16, 112, "-X", "DEV/DEV_MEASUREGENERIC01B"),
        "1327": (384, -736, 528, -592, 0, 16, 112, "+X", "DEV/DEV_MEASUREGENERIC01B"),
        # 7178, 12834, 14363: 37.57 deg -> 33.69 deg (rise 160 over run 240)
        "7178": (-1280, 1376, -1040, 1504, 128, 160, 320, "-X", "CUSTOMDEV/DEV_MEASUREGENERIC01RED"),
        "12834": (-1280, 1376, -1040, 1504, -32, 128, 288, "-X", "DEV/DEV_MEASUREGENERIC01B"),
        "14363": (1040, -1504, 1280, -1376, 128, 160, 320, "+X", "CUSTOMDEV/DEV_MEASUREGENERIC01BLU"),
        # 12931 & 14355: 36.61 deg -> 34.29 deg (rise 240 over run 352)
        # Keep 14355 aligned to BLU's corridor X=[960,1120] and landing Y=-48 (extend only low toe -Y to -400)
        "12931": (-1104, 32, -944, 384, 304, 320, 560, "-Y", "CUSTOMDEV/DEV_MEASUREGENERIC01RED"),
        "14355": (960, -400, 1120, -48, 304, 320, 560, "+Y", "CUSTOMDEV/DEV_MEASUREGENERIC01BLU"),
        # 13234 & 14787: 35.84 deg (with 45 deg lip) -> 33.02 deg (rise 208 over run 320)
        "13234": (-4064, 448, -3840, 768, 304, 320, 528, "+Y", "CUSTOMDEV/DEV_MEASUREGENERIC01RED"),
        "14787": (3840, -768, 4064, -448, 304, 320, 528, "-Y", "CUSTOMDEV/DEV_MEASUREGENERIC01BLU"),
    }

    # -------------------------------------------------------------------------
    # 6. Lower Tall Interior Mid/Yard Divider Walls -> 64u-80u Jumpable Cover
    #    and See-Through Grate Fences (metal/metalgrate011a + playerclip)
    # -------------------------------------------------------------------------
    # wall_id -> (new_solid_top_z, optional_grate_top_z)
    # If grate_top_z is None: pure jumpable cover with flat walkable top.
    # If grate_top_z is set: solid base up to new_solid_top_z + grate brush (func_detail)
    #   + TOOLS/TOOLSPLAYERCLIP from new_solid_top_z to grate_top_z.
    wall_transforms: Dict[str, Tuple[float, Optional[float]]] = {
        # Mid-bridge flank walls: 80u jumpable cover (Z=320..400, blocks eye-level 384 sniper rays)
        # (Note: 12891 & BLU twin 17485 are structural under-deck walls supporting Z=544 platforms; preserve both!)
        "10462": (400, None),
        "11003": (400, None),
        # Upper mid choke parapets: 64u universal crouch-jumpable cover
        "12963": (608, None),
        "14350": (608, None),
        "12959": (608, None),
        "14344": (608, None),
        "12967": (592, None),
        "14343": (592, None),
        # Mid-yard tall dividers: 80u solid base + see-through grate fence (Z=400..544)
        "665": (400, 544),
        "14055": (400, 544),
        "18263": (400, 544),
        "17550": (400, 544),
        "12504": (400, 544),
        "14059": (400, 544),
        # Yard upper dividers: 64u crouch-jumpable cover
        "12389": (576, None),
        "14056": (576, None),
        "12402": (576, None),
        "14088": (576, None),
        "12490": (576, None),
        "14061": (576, None),
        # Yard mid-height tall screen: 80u solid base + see-through grate fence
        "12470": (592, 704),
        "14062": (592, 704),
        "13255": (384, 528),
        "14765": (384, 528),
        # Outer yard parapets: 64u crouch-jumpable cover (exact RED/BLU pairs)
        "13385": (864, None),
        "14768": (864, None),
        "13345": (864, None),
        "16203": (864, None),
        "13224": (624, None),
        "14777": (624, None),
    }

    grate_detail_solids: List[VMFBlock] = []
    added_clip_solids: List[VMFBlock] = []
    ramp_fixed_count = 0
    wall_lowered_count = 0
    grate_fence_count = 0

    new_world_children: List[VMFBlock] = []
    for ch in world.children:
        if ch.name.lower() != "solid":
            new_world_children.append(ch)
            continue

        sid = (ch.get("id") or "").strip()

        # Check steep ramp replacement
        if sid in ramp_replacements:
            x0, y0, x1, y1, z_bot, z_low, z_high, rdir, mat = ramp_replacements[sid]
            new_ramp = make_wedge_ramp_solid(ids, x0, y0, x1, y1, z_bot, z_low, z_high, rdir, mat)
            new_world_children.append(new_ramp)
            # Add matching TOOLS/TOOLSPLAYERCLIP smoothing wedge on walkable ramps
            if sid != "12834":
                clip_wedge = make_wedge_ramp_solid(ids, x0, y0, x1, y1, z_bot, z_low, z_high, rdir, MAT_PLAYERCLIP)
                added_clip_solids.append(clip_wedge)
            ramp_fixed_count += 1
            continue

        # Check interior tall wall transformation
        if sid in wall_transforms:
            cs = gc.parse_convex_solid(ch, owner="world")
            if cs is not None:
                new_z_top, grate_z_top = wall_transforms[sid]
                x0, y0, z0 = cs.bbox_min
                x1, y1, _ = cs.bbox_max
                mat = cs.primary_material
                # Lowered jumpable cover base (flat walkable top)
                base_solid = make_box_solid(ids, x0, y0, z0, x1, y1, new_z_top, mat)
                new_world_children.append(base_solid)
                wall_lowered_count += 1
                if grate_z_top is not None:
                    # See-through grate fence brush (func_detail) + playerclip
                    grate_solid = make_box_solid(ids, x0, y0, new_z_top, x1, y1, grate_z_top, MAT_GRATE)
                    grate_detail_solids.append(grate_solid)
                    clip_solid = make_box_solid(ids, x0, y0, new_z_top, x1, y1, grate_z_top, MAT_PLAYERCLIP)
                    added_clip_solids.append(clip_solid)
                    grate_fence_count += 1
                continue

        new_world_children.append(ch)

    new_world_children.extend(added_clip_solids)
    world.children = new_world_children
    print(f"[build_v4] Flattened {ramp_fixed_count} steep ramps (<=35 deg), lowered {wall_lowered_count} tall walls, created {grate_fence_count} see-through grate fences")

    # -------------------------------------------------------------------------
    # 7. Convert Safe Category-A Interior Angled/Complex Brushes to func_detail
    #    (Preserving ALL Category-B sealing/perimeter/skybox-touching brushes!)
    # -------------------------------------------------------------------------
    parsed_world: List[Tuple[VMFBlock, gc.ConvexSolid]] = []
    for ch in world.children:
        if ch.name.lower() == "solid":
            cs = gc.parse_convex_solid(ch, owner="world")
            if cs is not None:
                parsed_world.append((ch, cs))

    wmin = (
        min(cs.bbox_min[0] for _, cs in parsed_world),
        min(cs.bbox_min[1] for _, cs in parsed_world),
        min(cs.bbox_min[2] for _, cs in parsed_world),
    )
    wmax = (
        max(cs.bbox_max[0] for _, cs in parsed_world),
        max(cs.bbox_max[1] for _, cs in parsed_world),
        max(cs.bbox_max[2] for _, cs in parsed_world),
    )
    sky_solids = [cs for _, cs in parsed_world if cs.is_skybox]
    skybox_ceiling_z = min(cs.bbox_min[2] for cs in sky_solids) if sky_solids else wmax[2]

    sealing_solids = [cs for _, cs in parsed_world if not cs.is_non_vis_tool and not cs.is_skybox]
    safe_detail_ids: Set[str] = set()
    for sb, cs in parsed_world:
        if cs.is_non_vis_tool or cs.is_skybox or cs.has_disp:
            continue
        if cs.angled_sides > 0 or len(cs.planes) > 6:
            cat, _ = gc.classify_angled_or_complex_solid(
                cs, (wmin, wmax), skybox_ceiling_z, sealing_solids=sealing_solids
            )
            if cat == "safe_detail":
                safe_detail_ids.add(cs.solid_id)

    detail_solids: List[VMFBlock] = list(grate_detail_solids)
    final_world_children: List[VMFBlock] = []
    for ch in world.children:
        if ch.name.lower() == "solid" and (ch.get("id") or "").strip() in safe_detail_ids:
            detail_solids.append(ch)
        else:
            final_world_children.append(ch)
    world.children = final_world_children

    if detail_solids:
        fd_ent = VMFBlock(
            name="entity",
            props=[
                ("id", ids.alloc()),
                ("classname", "func_detail"),
            ],
            children=detail_solids,
        )
        root.children.append(fd_ent)
    print(f"[build_v4] Converted {len(safe_detail_ids)} safe interior angled/complex brushes + {len(grate_detail_solids)} grates to func_detail")

    # -------------------------------------------------------------------------
    # 8. Add True Vertical Pendulum Gantry (`gantry_beam`) + Support + Nobuild
    # -------------------------------------------------------------------------
    # Pivot at (0, 0, 896), X-axis rotation (spawnflag 64) -> swings North-South
    # (left-to-right across the main RED-BLU bridge), +-30 deg (`angles="0 0 -30"`, `distance="60"`).
    # Lowest point Z=448 -> 128u clearance above Z=320 CP floor!
    gantry_solids = [
        # West hanger strut (meets baffle cleanly at Z=512, zero overlap/Z-fighting)
        make_box_solid(ids, -128, -16, 512, -112, 16, 896, MAT_BEAM),
        # East hanger strut (meets baffle cleanly at Z=512, zero overlap/Z-fighting)
        make_box_solid(ids, 112, -16, 512, 128, 16, 896, MAT_BEAM),
        # Bottom swinging baffle/beam (256u x 64u x 64u, Z=[448, 512])
        make_box_solid(ids, -128, -32, 448, 128, 32, 512, MAT_GAFFLE),
    ]
    gantry_ent = VMFBlock(
        name="entity",
        props=[
            ("id", ids.alloc()),
            ("classname", "func_door_rotating"),
            ("targetname", "gantry_beam"),
            ("origin", "0 0 896"),
            ("angles", "0 0 -30"),
            ("distance", "60"),
            ("speed", "25"),
            ("dmg", "0"),
            ("wait", "-1"),
            ("forceclosed", "0"),
            ("spawnflags", "64"),  # X-axis vertical pendulum swing (left-to-right across RED-BLU bridge)
        ],
        children=gantry_solids + [
            VMFBlock(
                name="connections",
                props=[
                    ("OnFullyOpen", "!self,Close,,0.2,-1"),
                    ("OnFullyClosed", "!self,Open,,0.2,-1"),
                ],
            )
        ],
    )
    root.children.append(gantry_ent)

    # Static overhead support truss above the pivot (Z=[912, 944], clear of pendulum sweep)
    support_beam = VMFBlock(
        name="entity",
        props=[
            ("id", ids.alloc()),
            ("classname", "func_detail"),
        ],
        children=[
            make_box_solid(ids, -352, -16, 912, 352, 16, 944, MAT_BEAM),
        ],
    )
    root.children.append(support_beam)

    # func_nobuild enclosing the full pendulum sweep volume (X=[-160,160], Y=[-288,288], Z=[432,912])
    gantry_nobuild = VMFBlock(
        name="entity",
        props=[
            ("id", ids.alloc()),
            ("classname", "func_nobuild"),
            ("AllowDispenser", "0"),
            ("AllowSentry", "0"),
            ("AllowTeleporters", "0"),
            ("StartDisabled", "0"),
            ("TeamNum", "0"),
        ],
        children=[
            make_box_solid(ids, -160, -288, 432, 160, 288, 912, MAT_TRIGGER),
        ],
    )
    root.children.append(gantry_nobuild)
    print("[build_v4] Added vertical pendulum gantry_beam (X-axis spawnflag=64, pivot=(0,0,896), Z=[448,896], +-30 deg) + support + nobuild")

    # -------------------------------------------------------------------------
    # 9. Add Lighting & Environment Polish Entities
    # -------------------------------------------------------------------------
    root.children.append(
        make_point_entity(
            ids,
            "env_tonemap_controller",
            (0, 0, 768),
            [("targetname", "tonemap_global")],
        )
    )
    root.children.append(
        make_point_entity(
            ids,
            "shadow_control",
            (0, 64, 768),
            [
                ("angles", "37 51 0"),
                ("color", "156 178 215"),
                ("distance", "100"),
                ("disableallshadows", "0"),
            ],
        )
    )
    cubemap_origins: List[Vec3] = [
        (0, 0, 384),
        (0, 0, 128),
        (-960, 0, 384),
        (960, 0, 384),
        (-2400, 400, 448),
        (2400, -400, 448),
        (-4900, 1350, 624),
        (4900, -1350, 624),
    ]
    for cm_org in cubemap_origins:
        root.children.append(make_point_entity(ids, "env_cubemap", cm_org))
    print(f"[build_v4] Added env_tonemap_controller, shadow_control, and {len(cubemap_origins)} env_cubemap entities")

    # -------------------------------------------------------------------------
    # 10. Write Output VMF
    # -------------------------------------------------------------------------
    V4_VMF.parent.mkdir(parents=True, exist_ok=True)
    V4_VMF.write_text(serialize_vmf(root), encoding="utf-8")
    print(f"[build_v4] Wrote {V4_VMF.as_posix()} ({V4_VMF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_v4()
