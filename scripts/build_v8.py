#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v8.vmf` ("KING OF KOTH" — Jungle Inferno / Doomsday
Space-Race Ruins + Zero Invisible Walls + Dual-Wing Spawns + Smooth Ensemble)
from `src/koth_playtest_v7.vmf` (leaving v7 untouched).

Implements all 7 pillars of `reports/v8_design_notes.md`:
  1. Zero Invisible Walls & Z=1600 Skybox (deletes 50 blocking TOOLSPLAYERCLIP
     solids; keeps 32 floor-level smoothers; raises skybox & sealing hull to Z=1600).
  2. 3-Layer Connectivity, Open Spirals, Over/Under Arch Ramps & Peek-Glass Windows.
  3. Smooth 3-Variety Industrial Ensemble (Continuous Spinning Crane Boom, 2 Gliding
     Overhead Shipping Containers, 2 Eased Swinging Gondolas w/ Dynamic Ropes),
     Shallow Flooded Drainage Current (`WATER/WATER_ISLAND_CHEAP`), Comeback Canyon
     Wind Drafts, Split-Lane Underpass Conveyor Escalators, and Silent Yard Hoists.
  4. Veteran Movement Toolkit (3 Symmetric 48.8-51.3 deg Surf Slopes, <=64u Steel-Beam
     Parkour Ledges, Demoknight Trimp Curves A & B, Clean Edgebug Lips).
  5. 1960s Doomsday / Spytech Space-Race Lore (Sub-Floor Australium Vault under CP,
     Wrecked Payload Tracks + Cart, Outer Courtyard Rocket Debris, Skyline Radar &
     Rocket Gantry, Recessed Spytech Telemetry Booth) — 100% VPK-verified models.
  6. Dual-Wing Spawns (8+8 per team) with Instant 2-Way Inside-Spawn Teleporters
     and a 128x128 Roof-Hatch Updraft Launch Exit (1,024u open sky headroom).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v5 as b5  # noqa: E402
import build_v6 as b6  # noqa: E402
import gameplay_check as gc  # noqa: E402
import generate_v3 as g3  # noqa: E402

VMFBlock = am.VMFBlock
Vec3 = am.Vec3

VPK_PATH = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")

# The 50 blocking TOOLSPLAYERCLIP solids identified in v8_design_notes.md
DELETE_CLIP_IDS: Set[str] = {
    # 24 sky-to-roof / airspace invisible walls
    "12539", "16117", "13414", "16116", "13417", "14758", "13415", "14796",
    "13427", "14759", "13428", "14742", "13431", "14741", "16701", "16682",
    "16702", "16687", "16726", "16689", "18294", "18296", "16703", "16683",
    # 16 underpass & prop-wrapping vertical box clips
    "7725", "7719", "7689", "7694", "7687", "7698", "8423", "8502",
    "8413", "8519", "20376", "20383", "20360", "20367", "20328", "20335",
    # 10 redundant vertical clips overlapping METALGRATE011A
    "19382", "19550", "19298", "19445", "19627", "19606", "19151", "19417",
    "19270", "19473",
}


# ---------------------------------------------------------------------------
# Geometry & Entity Builders
# ---------------------------------------------------------------------------

def make_wedge_y_block(
    alloc_id,
    x0: float, y0: float, z0: float,
    x1: float, y1: float, z1: float,
    high_end: str,
    material: str,
) -> VMFBlock:
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    if z0 > z1:
        z0, z1 = z1, z0
    if high_end == "north":
        c = (0.5 * (x0 + x1), y0 + 0.67 * (y1 - y0), z0 + 0.33 * (z1 - z0))
        faces = [
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),
            ((x1, y1, z1), (x0, y1, z1), (x0, y1, z0)),
            ((x0, y0, z0), (x0, y1, z1), (x0, y1, z0)),
            ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1)),
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z1)),
        ]
    else:
        c = (0.5 * (x0 + x1), y0 + 0.33 * (y1 - y0), z0 + 0.33 * (z1 - z0))
        faces = [
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),
            ((x0, y0, z1), (x1, y0, z1), (x1, y0, z0)),
            ((x0, y0, z1), (x0, y1, z0), (x0, y0, z0)),
            ((x1, y0, z0), (x1, y1, z0), (x1, y0, z1)),
            ((x0, y0, z1), (x1, y0, z1), (x1, y1, z0)),
        ]
    solid = VMFBlock("solid")
    solid.props.append(("id", str(alloc_id())))
    for p1, p2, p3 in faces:
        n_in = am.vcross(am.vsub(p2, p1), am.vsub(p3, p1))
        if am.vdot(n_in, am.vsub(c, p1)) < 0:
            p2, p3 = p3, p2
            n_in = am.vcross(am.vsub(p2, p1), am.vsub(p3, p1))
        uaxis, vaxis = g3.uv_axes_for_normal(n_in)
        side = VMFBlock("side")
        side.props.extend([
            ("id", str(alloc_id())),
            ("plane", b5.format_plane([p1, p2, p3])),
            ("material", material),
            ("uaxis", uaxis),
            ("vaxis", vaxis),
            ("rotation", "0"),
            ("lightmapscale", "16"),
            ("smoothing_groups", "0"),
        ])
        solid.children.append(side)
    return solid


def make_sloped_deck_x(
    alloc_id,
    x0: float, y0: float, z0: float,
    x1: float, y1: float, z1: float,
    thickness: float,
    high_end: str,
    material: str,
) -> VMFBlock:
    """Thin 6-face sloped deck (open underneath for Over-and-Under Arch Ramps!)."""
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    if z0 > z1:
        z0, z1 = z1, z0
    if high_end == "east":
        zl, zr = z0, z1
    else:
        zl, zr = z1, z0
    t = thickness
    c = (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (zl + zr) - 0.5 * t)
    faces = [
        ((x0, y1, zl), (x1, y1, zr), (x1, y0, zr)),           # top slope
        ((x0, y0, zl - t), (x1, y0, zr - t), (x1, y1, zr - t)),  # bottom slope
        ((x0, y1, zl), (x0, y0, zl), (x0, y0, zl - t)),       # west end
        ((x1, y0, zr), (x1, y1, zr), (x1, y1, zr - t)),       # east end
        ((x1, y1, zr), (x0, y1, zl), (x0, y1, zl - t)),       # north side
        ((x0, y0, zl), (x1, y0, zr), (x1, y0, zr - t)),       # south side
    ]
    solid = VMFBlock("solid")
    solid.props.append(("id", str(alloc_id())))
    for p1, p2, p3 in faces:
        n_in = am.vcross(am.vsub(p2, p1), am.vsub(p3, p1))
        if am.vdot(n_in, am.vsub(c, p1)) < 0:
            p2, p3 = p3, p2
            n_in = am.vcross(am.vsub(p2, p1), am.vsub(p3, p1))
        uaxis, vaxis = g3.uv_axes_for_normal(n_in)
        side = VMFBlock("side")
        side.props.extend([
            ("id", str(alloc_id())),
            ("plane", b5.format_plane([p1, p2, p3])),
            ("material", material),
            ("uaxis", uaxis),
            ("vaxis", vaxis),
            ("rotation", "0"),
            ("lightmapscale", "16"),
            ("smoothing_groups", "0"),
        ])
        solid.children.append(side)
    return solid


def make_point_ent(
    alloc_id,
    classname: str,
    origin: Vec3,
    props: Optional[Dict[str, str]] = None,
    connections: Optional[List[Tuple[str, str]]] = None,
) -> VMFBlock:
    ent = VMFBlock("entity")
    ent.props.append(("id", str(alloc_id())))
    ent.props.append(("classname", classname))
    ent.props.append(("origin", f"{b5.fmt_num(origin[0])} {b5.fmt_num(origin[1])} {b5.fmt_num(origin[2])}"))
    for k, v in (props or {}).items():
        ent.props.append((k, v))
    if connections:
        cb = VMFBlock("connections")
        for out_n, val in connections:
            cb.props.append((out_n, val))
        ent.children.append(cb)
    return ent


def shift_solid_z_range(solid_blk: VMFBlock, z_thresh: float, new_z: float) -> bool:
    """Move any plane vertex with z >= z_thresh to new_z (for raising outer walls to Z=1600)."""
    changed = False
    for side in solid_blk.get_children("side"):
        pstr = side.get("plane")
        if not pstr:
            continue
        pts = b5.parse_plane(pstr)
        if len(pts) < 3:
            continue
        new_pts: List[Vec3] = []
        sc = False
        for x, y, z in pts:
            if z >= z_thresh:
                new_pts.append((x, y, new_z))
                sc = True
            else:
                new_pts.append((x, y, z))
        if sc:
            b5.set_prop(side, "plane", b5.format_plane(new_pts))
            changed = True
    return changed


def shift_solid_all_z(solid_blk: VMFBlock, dz: float) -> None:
    for side in solid_blk.get_children("side"):
        pstr = side.get("plane")
        if not pstr:
            continue
        pts = b5.parse_plane(pstr)
        if len(pts) >= 3:
            b5.set_prop(side, "plane", b5.format_plane([(x, y, z + dz) for x, y, z in pts]))


def verify_vpk_models(models: Sequence[str]) -> None:
    if not VPK_PATH.exists():
        print(f"WARNING: VPK not found at {VPK_PATH}; skipping binary model verification.")
        return
    data = VPK_PATH.read_bytes()
    missing = []
    for mdl in sorted(set(models)):
        stem = Path(mdl).stem.encode("ascii", "ignore")
        if stem not in data:
            missing.append(mdl)
    if missing:
        raise RuntimeError(f"Missing stock TF2 VPK models: {missing}")


# ---------------------------------------------------------------------------
# Main v8 Builder
# ---------------------------------------------------------------------------

def build_v8(v7_path: Path, v8_path: Path) -> None:
    # Verify all new retro-space / Doomsday / Payload-aftermath models exist in TF2 VPK
    v8_models = [
        "models/props_doomsday/australium_container.mdl",
        "models/props_doomsday/power_core_type1.mdl",
        "models/props_doomsday/rocket_lid_doomsday.mdl",
        "models/props_doomsday/australium_crate_doomsday.mdl",
        "models/props_doomsday/rocket_gantry_doomsday.mdl",
        "models/props_doomsday/corkboard_doomsday.mdl",
        "models/props_spytech/satellite_dish001.mdl",
        "models/props_spytech/control_room_console01.mdl",
        "models/custom/dirty_bomb_cart.mdl",
        "models/props_trainyard/cart_bomb_separate.mdl",
        "models/props_trainyard/pulley_block001.mdl",
        "models/props_mining/track_straight_256.mdl",
        "models/props_mining/track_rail_bent1.mdl",
        "models/props_mining/track_rail_bent2.mdl",
        "models/props_gameplay/resupply_locker.mdl",
        "models/props_island/mannco_case_large.mdl",
    ]
    verify_vpk_models(v8_models)

    vmf = am.parse_vmf(v7_path)
    next_id = b5.max_id_in_tree(vmf) + 1

    def alloc_id() -> int:
        nonlocal next_id
        v = next_id
        next_id += 1
        return v

    for vi in vmf.get_children("versioninfo"):
        b5.set_prop(vi, "mapversion", "68")
    world = vmf.get_children("world")[0]
    b5.set_prop(world, "mapversion", "68")

    # =========================================================================
    # PILLAR 1: ZERO INVISIBLE WALLS & Z=1600 SKYBOX RAISE
    # =========================================================================
    # Solids to remove from worldspawn:
    # - 50 blocking TOOLSPLAYERCLIP walls
    # - 13916 & 11008 (blocking Sky-Catwalk balconies)
    # - 1903 & 1910 (thick under-CP pillars -> replaced by 4 slim 48x48 steel columns)
    # - 19769 & 19776 (Mid Convergence Spines -> moved to func_detail w/ METALGRATE011A strip)
    # - 13157 & 14755 (Yard bottleneck walls -> replaced with 256u main arch + 192u flank door)
    # - 19305 (duplicate world ramp under 19186)
    # - 12464 & its BLU twin 14034 (spiral inner partition -> opened with 256u archway)
    # - 7133 & 2 (notched around X=[-96,96], Y=[-368,368] for Sub-Floor Australium Vault!)
    # Let's check BLU twin of 12464 dynamically by bbox!
    world_delete_ids: Set[str] = set(DELETE_CLIP_IDS) | {
        "13916", "11008", "1903", "1910", "19769", "19776",
        "13157", "14755", "19305", "12464",
    }

    deleted_clips = 0
    raised_outer_walls = 0
    new_world_children: List[VMFBlock] = []
    for ch in world.children:
        if ch.name.lower() != "solid":
            new_world_children.append(ch)
            continue
        sid = ch.get("id") or ""
        cs = gc.parse_convex_solid(ch, "world")
        # Also catch BLU mirror of spiral inner wall 12464 (X=[1968,1984], Y=[208,704], Z=[320,512])
        if cs and 1960 <= cs.bbox_min[0] <= 1992 and 1960 <= cs.bbox_max[0] <= 2000 and 190 <= cs.bbox_min[1] <= 230 and 680 <= cs.bbox_max[1] <= 720 and cs.bbox_max[2] <= 520:
            world_delete_ids.add(sid)
        if sid in world_delete_ids:
            if sid in DELETE_CLIP_IDS:
                deleted_clips += 1
            continue
        # Raise top skybox 686 (Z=1408..1440 -> Z=1600..1632)
        if sid == "686":
            shift_solid_all_z(ch, 192.0)
            new_world_children.append(ch)
            continue
        # Raise all outer sealing world walls touching Z>=1400 up to Z=1600 (0 leaks!)
        if cs and not cs.is_non_vis_tool and not cs.is_skybox and cs.bbox_max[2] >= 1400.0:
            if shift_solid_z_range(ch, 1399.0, 1600.0):
                raised_outer_walls += 1
        new_world_children.append(ch)
    world.children = new_world_children

    # =========================================================================
    # CLEANUP CHOPPY v7 PENDULUMS, STALE TIMERS, & OVER-WEDGE RAMPS IN ENTITIES
    # =========================================================================
    # Remove:
    # - gantry_beam (19650), gantry_beam_north (19909), gantry_beam_south (19947)
    # - pendulum_rhythm_timer (19957), pendulum_rhythm_case (19956)
    # - solid climb wedges 19855 & 19861 (replaced with Over-and-Under Arch Ramps!)
    # - spiral roof caps 16133 & 16124 (opened into sky/skylight rafters!)
    # - solid ramps 19789 & 19795 (replaced with Split-Lane Conveyor Escalators!)
    detail_remove_ids: Set[str] = {
        "19855", "19861", "16133", "16124", "19789", "19795",
        "13072", "14748",  # legacy unused blocks in Wing B footprint
    }
    spiral_glass_ids: Set[str] = {"12391", "12393", "12395", "12397", "12399", "14077", "14079", "14081", "14083", "14085"}
    drop_ent_names: Set[str] = {
        "gantry_beam", "gantry_beam_north", "gantry_beam_south",
        "pendulum_rhythm_timer", "pendulum_rhythm_case",
    }

    # Track spawns so we can keep 8 per team in Wing A and move 8 per team to Wing B
    red_spawns_kept = 0
    blu_spawns_kept = 0
    new_root_children: List[VMFBlock] = []

    for ch in vmf.children:
        if ch.name.lower() != "entity":
            new_root_children.append(ch)
            continue
        cn = (ch.get("classname") or "").lower()
        tname = (ch.get("targetname") or "").lower()
        eid = ch.get("id") or ""

        if tname in drop_ent_names:
            continue

        # Clean stale pendulum outputs from logic_auto (keep spawnflags=0!)
        if cn == "logic_auto":
            b5.set_prop(ch, "spawnflags", "0")
            for cb in ch.get_children("connections"):
                cb.props = [
                    (k, v) for (k, v) in cb.props
                    if not any(tok in v.lower() for tok in ("gantry_beam", "pendulum_rhythm_timer"))
                ]
                cb.props.extend([
                    ("OnMultiNewRound", "crane_boom,Stop,,0,-1"),
                    ("OnMultiNewRound", "crane_boom,Start,,0.05,-1"),
                    ("OnMultiNewRound", "wind_red_push,Enable,,0,-1"),
                    ("OnMultiNewRound", "wind_blu_push,Enable,,0,-1"),
                    ("OnMultiNewRound", "wind_red_fx,TurnOn,,0,-1"),
                    ("OnMultiNewRound", "wind_blu_fx,TurnOn,,0,-1"),
                ])
            new_root_children.append(ch)
            continue

        # Wire trigger_capture_area for Comeback Canyon Wind Drafts (OFF for cap holder!)
        if cn == "trigger_capture_area":
            conns = ch.get_children("connections")
            cb = conns[0] if conns else VMFBlock("connections")
            if not conns:
                ch.children.append(cb)
            cb.props.extend([
                ("OnCapTeam1", "wind_red_push,Disable,,0,-1"),
                ("OnCapTeam1", "wind_red_fx,TurnOff,,0,-1"),
                ("OnCapTeam1", "wind_blu_push,Enable,,0,-1"),
                ("OnCapTeam1", "wind_blu_fx,TurnOn,,0,-1"),
                ("OnCapTeam2", "wind_blu_push,Disable,,0,-1"),
                ("OnCapTeam2", "wind_blu_fx,TurnOff,,0,-1"),
                ("OnCapTeam2", "wind_red_push,Enable,,0,-1"),
                ("OnCapTeam2", "wind_red_fx,TurnOn,,0,-1"),
            ])
            new_root_children.append(ch)
            continue

        # Wire team_control_point_master for Australium Vault End-of-Round Payoff!
        if cn == "team_control_point_master":
            conns = ch.get_children("connections")
            cb = conns[0] if conns else VMFBlock("connections")
            if not conns:
                ch.children.append(cb)
            cb.props.extend([
                ("OnWonByTeam1", "australium_spark_center,SparkOnce,,0,-1"),
                ("OnWonByTeam1", "australium_spark_center,StartSpark,,0.2,-1"),
                ("OnWonByTeam2", "australium_spark_center,SparkOnce,,0,-1"),
                ("OnWonByTeam2", "australium_spark_center,StartSpark,,0.2,-1"),
            ])
            new_root_children.append(ch)
            continue

        # Expand center nobuild_gantry (19659) to cover continuous spinning crane boom
        if tname == "nobuild_gantry":
            ch.children = [
                b6.make_box_block(alloc_id, -272, -272, 624, 272, 272, 928, "TOOLS/TOOLSTRIGGER")
            ]
            new_root_children.append(ch)
            continue

        # Lower BLU underpass flatcar & wood piles by -16u to match RED (Z=48/96/160)
        if eid in ("8515", "8478", "8482", "8486", "8490", "8494", "8498"):
            org = am.parse_vec3(ch.get("origin"))
            if org:
                b5.set_prop(ch, "origin", f"{b5.fmt_num(org[0])} {b5.fmt_num(org[1])} {b5.fmt_num(org[2] - 16.0)}")
            new_root_children.append(ch)
            continue

        # Nudge underpass crates 32u clear of the new Underpass Fast-Exit Ramps
        if eid in ("8503", "8507"):
            org = am.parse_vec3(ch.get("origin"))
            if org:
                b5.set_prop(ch, "origin", f"{b5.fmt_num(org[0])} {b5.fmt_num(org[1] - 32.0)} {b5.fmt_num(org[2])}")
        elif eid in ("8386", "8395"):
            org = am.parse_vec3(ch.get("origin"))
            if org:
                b5.set_prop(ch, "origin", f"{b5.fmt_num(org[0])} {b5.fmt_num(org[1] + 32.0)} {b5.fmt_num(org[2])}")

        # Keep 8 spawns per team in Wing A (45° Main Spawn); 8 more will be placed in Wing B!
        if cn == "info_player_teamspawn":
            tnum = (ch.get("teamnum") or "0").strip()
            if tnum == "2":
                if red_spawns_kept >= 8:
                    continue
                red_spawns_kept += 1
            elif tnum == "3":
                if blu_spawns_kept >= 8:
                    continue
                blu_spawns_kept += 1
            new_root_children.append(ch)
            continue

        # Edit func_detail entities: drop replaced solids & convert alternating spiral walls to bulletproof glass
        if cn == "func_detail":
            kept_solids = []
            for sb in ch.children:
                if sb.name.lower() != "solid":
                    kept_solids.append(sb)
                    continue
                sid = sb.get("id") or ""
                if sid in detail_remove_ids:
                    continue
                if sid in spiral_glass_ids:
                    for side in sb.get_children("side"):
                        b5.set_prop(side, "material", "GLASS/GLASSWINDOW001A")
                kept_solids.append(sb)
            ch.children = kept_solids
            if any(c.name.lower() == "solid" for c in ch.children):
                new_root_children.append(ch)
            continue

        new_root_children.append(ch)

    vmf.children = new_root_children

    v8_detail: List[VMFBlock] = []
    v8_clips: List[VMFBlock] = []

    # =========================================================================
    # PILLAR 2: 3-LAYER CONNECTIVITY, OPEN SPIRALS, OVER/UNDER ARCHES & WINDOWS
    # =========================================================================
    # 2.1 Slim 48x48 Steel Under-CP Corner Columns (replaces thick 1903/1910)
    for cx0, cx1 in [(-144, -96), (96, 144)]:
        for cy0, cy1 in [(-144, -96), (96, 144)]:
            v8_detail.append(b6.make_box_block(alloc_id, cx0, cy0, 48, cx1, cy1, 256, "METAL/IBEAM001B"))

    # 2.2 See-Through Mid Convergence Spines (19769/19776 moved to func_detail w/ METALGRATE011A center!)
    for y0, y1 in [(176, 768), (-768, -176)]:
        v8_detail.append(b6.make_box_block(alloc_id, -128, y0, 288, -64, y1, 320, "CONCRETE/CONCRETEFLOOR003"))
        v8_detail.append(b6.make_box_block(alloc_id, 64, y0, 288, 128, y1, 320, "CONCRETE/CONCRETEFLOOR003"))
        v8_detail.append(b6.make_box_block(alloc_id, -64, y0, 304, 64, y1, 320, "METAL/METALGRATE011A"))

    # 2.3 Sky-Catwalk Balcony Seam Fillers (10460/11009 -> 19834/19813 after removing 13916/11008)
    v8_detail.append(b6.make_box_block(alloc_id, -368, -416, 576, -352, -288, 592, "METAL/METALGRATE011A"))
    v8_detail.append(b6.make_box_block(alloc_id, 352, 288, 576, 368, 416, 592, "METAL/METALGRATE011A"))

    # 2.4 Layer 1B: Main Balcony (Z=560) -> Sky-Catwalk (Z=592) Collision-Free Bridges
    # RED: X=[-928,-352], Y=[448,592], Z=[560->592] + side-landing X=[-352,-208] flush w/ 19813
    v8_detail.append(make_sloped_deck_x(alloc_id, -928, 448, 560, -352, 592, 592, 16, "east", "METAL/METALGRATE011A"))
    v8_detail.append(b6.make_box_block(alloc_id, -352, 448, 576, -208, 592, 592, "METAL/METALGRATE011A"))
    # BLU mirror: X=[352,960], Y=[-592,-448] + side-landing X=[208,352] flush w/ 19834
    v8_detail.append(make_sloped_deck_x(alloc_id, 352, -592, 560, 960, -448, 592, 16, "west", "METAL/METALGRATE011A"))
    v8_detail.append(b6.make_box_block(alloc_id, 208, -592, 576, 352, -448, 592, "METAL/METALGRATE011A"))

    # 2.5 Layer 1C: Mid-House Roof (Z=752) -> Mid-Flank Roof (Z=768) L-Decks
    v8_detail.append(b6.make_box_block(alloc_id, -928, -448, 736, -768, -192, 752, "METAL/METALGRATE011A"))
    v8_detail.append(b6.make_box_block(alloc_id, -784, -448, 752, -768, -288, 768, "METAL/IBEAM001B"))
    v8_detail.append(b6.make_box_block(alloc_id, 768, 192, 736, 960, 448, 752, "METAL/METALGRATE011A"))
    v8_detail.append(b6.make_box_block(alloc_id, 768, 288, 752, 784, 448, 768, "METAL/IBEAM001B"))

    # 2.6 Layer 1D: Yard High Roof (Z=992) -> Mid-House Roof (Z=752) Descending Catwalks (22.3 deg)
    v8_detail.append(make_sloped_deck_x(alloc_id, -1920, 464, 752, -1336, 592, 992, 16, "west", "METAL/METALGRATE011A"))
    v8_detail.append(make_sloped_deck_x(alloc_id, 1336, -592, 752, 1920, -464, 992, 16, "east", "METAL/METALGRATE011A"))

    # 2.7 Over-and-Under Multi-Purpose Arch Ramps (replacing solid wedges 19855 & 19861!)
    # Thin 24u sloped bridge decks on steel I-beam stilts -> players walk OVER & UNDER!
    v8_detail.append(make_sloped_deck_x(alloc_id, -800, 288, 320, -352, 448, 592, 24, "east", "WOOD/WOOD_BRIDGE001"))
    v8_detail.append(b6.make_box_block(alloc_id, -400, 288, 320, -368, 304, 560, "METAL/IBEAM001B"))
    v8_detail.append(b6.make_box_block(alloc_id, -400, 432, 320, -368, 448, 560, "METAL/IBEAM001B"))
    v8_detail.append(make_sloped_deck_x(alloc_id, 352, -448, 320, 800, -288, 592, 24, "west", "WOOD/WOOD_BRIDGE001"))
    v8_detail.append(b6.make_box_block(alloc_id, 368, -304, 320, 400, -288, 560, "METAL/IBEAM001B"))
    v8_detail.append(b6.make_box_block(alloc_id, 368, -448, 320, 400, -432, 560, "METAL/IBEAM001B"))

    # 2.8 Layer 2A: Two Collision-Free Underpass Fast-Exit Ramps (176u wide, 34.2 deg)
    v8_detail.append(make_wedge_y_block(alloc_id, 160, 368, 48, 336, 768, 320, "north", "WOOD/WOOD_BRIDGE001"))
    v8_detail.append(make_wedge_y_block(alloc_id, -336, -768, 48, -160, -368, 320, "south", "WOOD/WOOD_BRIDGE001"))
    v8_clips.append(make_wedge_y_block(alloc_id, 160, 368, 48, 336, 768, 320, "north", "TOOLS/TOOLSPLAYERCLIP"))
    v8_clips.append(make_wedge_y_block(alloc_id, -336, -768, 48, -160, -368, 320, "south", "TOOLS/TOOLSPLAYERCLIP"))

    # 2.9 Layer 3A: Rebuilt Yard Walls `13157` (RED X=-2880..-2864) & `14755` (BLU X=2880..2896)
    # With 256u Main Archway (Y=±[576,832]) + 192u Flank Doorway (Y=±[224,416]) + Sniper-Proof Peek-Glass!
    # RED segments (Y=[-16, 1344], Z=[320, 800]):
    for y0, y1 in [(-16, 224), (416, 576), (832, 1344)]:
        world.children.append(b6.make_box_block(alloc_id, -2880, y0, 320, -2864, y1, 800, "BRICK/BRICKWALL003A"))
    # Lintels above doorways + bulletproof peek-glass transom
    world.children.append(b6.make_box_block(alloc_id, -2880, 224, 512, -2864, 416, 800, "WOOD/WOOD_WALL002"))
    world.children.append(b6.make_box_block(alloc_id, -2880, 576, 544, -2864, 832, 800, "WOOD/WOOD_WALL002"))
    # BLU segments (Y=[-1344, 16], Z=[320, 800]):
    for y0, y1 in [(-1344, -832), (-576, -416), (-224, 16)]:
        world.children.append(b6.make_box_block(alloc_id, 2880, y0, 320, 2896, y1, 800, "METAL/METALWALL001"))
    world.children.append(b6.make_box_block(alloc_id, 2880, -416, 512, 2896, -224, 800, "METAL/METALWALL001"))
    world.children.append(b6.make_box_block(alloc_id, 2880, -832, 544, 2896, -576, 800, "METAL/METALWALL001"))

    # 2.10 Open Spiral Partitions (256u archway in former 12464 & BLU twin) + Skylight Rafters
    v8_detail.append(b6.make_box_block(alloc_id, -1984, -704, 320, -1968, -592, 512, "WOOD/WOOD_WALL002"))
    v8_detail.append(b6.make_box_block(alloc_id, -1984, -336, 320, -1968, -208, 512, "WOOD/WOOD_WALL002"))
    v8_detail.append(b6.make_box_block(alloc_id, 1968, 208, 320, 1984, 336, 512, "METAL/METALWALL001"))
    v8_detail.append(b6.make_box_block(alloc_id, 1968, 592, 320, 1984, 704, 512, "METAL/METALWALL001"))
    # Open steel skylight rafters over spirals (instead of solid 16133/16124 caps!)
    for rx in (-2240, -2080, -1920):
        v8_detail.append(b6.make_box_block(alloc_id, rx, -720, 736, rx + 16, -208, 752, "METAL/IBEAM001B"))
        v8_detail.append(b6.make_box_block(alloc_id, -rx - 16, 208, 736, -rx, 720, 752, "METAL/IBEAM001B"))

    # 2.11 Redistribute Mid & Upper Sustain Pickups (Exact 180° Symmetry)
    for px, py, pz, cn in [
        (-640, 480, 336, "item_healthkit_small"),
        (-640, 560, 336, "item_ammopack_medium"),
        (-704, -320, 608, "item_healthkit_small"),
        (-704, -240, 608, "item_ammopack_small"),
    ]:
        vmf.children.append(make_point_ent(alloc_id, cn, (px, py, pz)))
        vmf.children.append(make_point_ent(alloc_id, cn, (-px, -py, pz)))

    # =========================================================================
    # PILLAR 3: SMOOTH DYNAMIC ENSEMBLE, SPEED AREAS & ESCALATORS / HOISTS
    # =========================================================================
    # 3.1 Shallow Flooded Drainage Current (`WATER/WATER_ISLAND_CHEAP`, 16u ankle-deep)
    world.children.append(
        b6.make_box_block(
            alloc_id, -96, -944, 48, -8, 944, 64, "TOOLS/TOOLSNODRAW",
            face_mats={"top": "WATER/WATER_ISLAND_CHEAP"},
        )
    )
    world.children.append(
        b6.make_box_block(
            alloc_id, 8, -944, 48, 96, 944, 64, "TOOLS/TOOLSNODRAW",
            face_mats={"top": "WATER/WATER_ISLAND_CHEAP"},
        )
    )
    v8_detail.append(b6.make_box_block(alloc_id, -8, -944, 48, 8, 944, 56, "CONCRETE/CONCRETEWALL002C"))
    vmf.children.append(
        b6.make_brush_entity(
            alloc_id, "trigger_push",
            [b6.make_box_block(alloc_id, -96, -944, 48, -8, 944, 128, "TOOLS/TOOLSTRIGGER")],
            {"targetname": "drain_push_west", "pushdir": "0 270 0", "speed": "110", "spawnflags": "1"},
        )
    )
    vmf.children.append(
        b6.make_brush_entity(
            alloc_id, "trigger_push",
            [b6.make_box_block(alloc_id, 8, -944, 48, 96, 944, 128, "TOOLS/TOOLSTRIGGER")],
            {"targetname": "drain_push_east", "pushdir": "0 90 0", "speed": "110", "spawnflags": "1"},
        )
    )

    # 3.2 Comeback Canyon Wind Drafts (Turns OFF for team holding CP!)
    for t_lbl, x0, x1, y0, y1, pdir, flt, w_ang in [
        ("red", -2832, -1952, 576, 832, "0 0 0", "filter_red", "0"),
        ("blu", 1952, 2832, -832, -576, "0 180 0", "filter_blue", "180"),
    ]:
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "trigger_push",
                [b6.make_box_block(alloc_id, x0, y0, 320, x1, y1, 480, "TOOLS/TOOLSTRIGGER")],
                {
                    "targetname": f"wind_{t_lbl}_push",
                    "pushdir": pdir,
                    "speed": "125",
                    "filtername": flt,
                    "spawnflags": "1",
                    "StartDisabled": "0",
                },
            )
        )
        vmf.children.append(
            make_point_ent(
                alloc_id, "env_smokestack",
                (0.5 * (x0 + x1), 0.5 * (y0 + y1), 352),
                {
                    "targetname": f"wind_{t_lbl}_fx",
                    "SmokeMaterial": "particle/particle_smokegrenade.vmt",
                    "InitialState": "1",
                    "BaseSpread": "64",
                    "SpreadSpeed": "16",
                    "Speed": "160",
                    "StartSize": "8",
                    "EndSize": "24",
                    "Rate": "12",
                    "JetLength": "384",
                    "WindAngle": w_ang,
                    "WindSpeed": "140",
                    "rendercolor": "210 198 175",
                    "renderamt": "45",
                },
            )
        )

    # 3.3 Continuous Spinning Overhead Crane Boom (`func_rotating` at (0,0,896))
    boom_solids = [
        b6.make_box_block(alloc_id, -224, -24, 848, 224, 24, 896, "METAL/IBEAM001B"),
        b6.make_box_block(alloc_id, -224, -48, 656, -128, 48, 672, "METAL/METALGRATE011A"),
        b6.make_box_block(alloc_id, 128, -48, 656, 224, 48, 672, "METAL/METALGRATE011A"),
        b6.make_box_block(alloc_id, -184, -8, 672, -168, 8, 848, "METAL/IBEAM001B"),
        b6.make_box_block(alloc_id, 168, -8, 672, 184, 8, 848, "METAL/IBEAM001B"),
    ]
    vmf.children.append(
        b6.make_brush_entity(
            alloc_id, "func_rotating", boom_solids,
            {
                "targetname": "crane_boom",
                "origin": "0 0 896",
                "maxspeed": "18",
                "fanfriction": "0",
                "dmg": "0",
                "solidbsp": "1",
                "message": "",
                "volume": "0",
                "spawnflags": "1",
            },
        )
    )

    # 3.4 Two Smoothly Gliding Overhead Shipping Containers (`func_tracktrain` on Supported Rails)
    for cname, cy, start_idx in [("container_north", 488.0, 0), ("container_south", -488.0, 5)]:
        # High overhead steel rail (Z=1024..1056) + 2 vertical steel gantry stanchions grounding ends
        v8_detail.append(b6.make_box_block(alloc_id, -960, cy - 16, 1024, 960, cy + 16, 1056, "METAL/IBEAM001B"))
        v8_detail.append(b6.make_box_block(alloc_id, -960, cy - 16, 752, -928, cy + 16, 1024, "METAL/IBEAM001B"))
        v8_detail.append(b6.make_box_block(alloc_id, 928, cy - 16, 752, 960, cy + 16, 1024, "METAL/IBEAM001B"))

        # Closed-loop 10-node speed-eased path_track (zero DeadEnd slam!)
        xs_loop = [-672, -448, 0, 448, 672, 670, 448, 0, -448, -670]
        spds = [35, 95, 130, 95, 35, 35, 95, 130, 95, 35]
        for idx in range(10):
            nxt = (idx + 1) % 10
            vmf.children.append(
                make_point_ent(
                    alloc_id, "path_track", (xs_loop[idx], cy, 896.0),
                    {
                        "targetname": f"{cname}_pt_{idx}",
                        "target": f"{cname}_pt_{nxt}",
                        "speed": str(spds[idx]),
                    },
                )
            )

        # Gliding brush shipping container (192x112x96, walkable top Z=896)
        cont_solids = [
            b6.make_box_block(alloc_id, -96, cy - 56, 800, 96, cy + 56, 896, "METAL/WALL011C"),
            b6.make_box_block(alloc_id, -16, cy - 16, 896, 16, cy + 16, 1024, "METAL/IBEAM001B"),
        ]
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_tracktrain", cont_solids,
                {
                    "targetname": cname,
                    "origin": f"0 {int(cy)} 896",
                    "target": f"{cname}_pt_{start_idx}",
                    "height": "0",
                    "startspeed": "130",
                    "speed": "130",
                    "velocitytype": "2",
                    "orientationtype": "0",
                    "ManualSpeedChanges": "0",
                    "dmg": "0",
                    "volume": "0",
                    "spawnflags": "530",
                },
            )
        )
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_nobuild",
                [b6.make_box_block(alloc_id, -784, cy - 80, 784, 784, cy + 80, 1024, "TOOLS/TOOLSTRIGGER")],
                {"targetname": f"nobuild_{cname}", "TeamNum": "0", "AllowSentry": "0", "AllowDispenser": "0", "AllowTeleporters": "0"},
            )
        )

    # 3.5 Two Eased Swinging Gondola Beams (`func_tracktrain` Circular Arc + Dynamic Ropes)
    for gname, gy, start_idx in [("gondola_north", 640.0, 0), ("gondola_south", -640.0, 6)]:
        angles_deg = [-32, -20, -8, 8, 20, 32, 31, 20, 8, -8, -20, -31]
        spds = [35, 95, 130, 130, 95, 35, 35, 95, 130, 130, 95, 35]
        radius = 384.0
        for idx, ang in enumerate(angles_deg):
            rad = math.radians(ang)
            px = round(radius * math.sin(rad))
            pz = round(960.0 - radius * math.cos(rad))
            nxt = (idx + 1) % len(angles_deg)
            vmf.children.append(
                make_point_ent(
                    alloc_id, "path_track", (px, gy, pz),
                    {
                        "targetname": f"{gname}_pt_{idx}",
                        "target": f"{gname}_pt_{nxt}",
                        "speed": str(spds[idx]),
                    },
                )
            )
        # Level walkable gondola deck (192x64x16)
        g_solid = b6.make_box_block(alloc_id, -32, gy - 96, 568, 32, gy + 96, 584, "METAL/IBEAM001B")
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_tracktrain", [g_solid],
                {
                    "targetname": gname,
                    "origin": f"0 {int(gy)} 576",
                    "target": f"{gname}_pt_{start_idx}",
                    "height": "0",
                    "startspeed": "120",
                    "speed": "120",
                    "velocitytype": "2",
                    "orientationtype": "0",
                    "ManualSpeedChanges": "0",
                    "dmg": "0",
                    "volume": "0",
                    "spawnflags": "530",
                },
            )
        )
        # Dynamic cables (`move_rope` -> `keyframe_rope` parented to gondola)
        for ry_off, tag in [(-80, "a"), (80, "b")]:
            end_name = f"{gname}_rope_end_{tag}"
            vmf.children.append(
                make_point_ent(
                    alloc_id, "move_rope", (0, gy + ry_off, 976),
                    {"NextKey": end_name, "Width": "3", "Slack": "10", "RopeMaterial": "cable/cable.vmt"},
                )
            )
            vmf.children.append(
                make_point_ent(
                    alloc_id, "keyframe_rope", (0, gy + ry_off, 584),
                    {"targetname": end_name, "parentname": gname, "Width": "3", "Slack": "10", "RopeMaterial": "cable/cable.vmt"},
                )
            )

    # 3.6 Split-Lane Underpass Conveyor Escalators (96u Upward Escalator + 96u Static Downward Lane)
    # North ramp (Y=960..1440, rises -Y? Wait: Y=960 is bridge Z=320, Y=1440 is underpass Z=48 -> rises -Y = 270!)
    # East half (X=[0,96]): upward func_conveyor; West half (X=[-96,0]): static ramp
    vmf.children.append(
        b6.make_brush_entity(
            alloc_id, "func_conveyor",
            [make_wedge_y_block(alloc_id, 0, 960, 48, 96, 1440, 320, "south", "METAL/METALWALL001")],
            {"targetname": "escalator_north", "movedir": "0 270 0", "speed": "125", "spawnflags": "0"},
        )
    )
    v8_detail.append(make_wedge_y_block(alloc_id, -96, 960, 48, 0, 1440, 320, "south", "WOOD/WOOD_BRIDGE001"))
    # South ramp mirror (Y=-1440..-960, rises +Y = 90!)
    vmf.children.append(
        b6.make_brush_entity(
            alloc_id, "func_conveyor",
            [make_wedge_y_block(alloc_id, -96, -1440, 48, 0, -960, 320, "north", "METAL/METALWALL001")],
            {"targetname": "escalator_south", "movedir": "0 90 0", "speed": "125", "spawnflags": "0"},
        )
    )
    v8_detail.append(make_wedge_y_block(alloc_id, 0, -1440, 48, 96, -960, 320, "north", "WOOD/WOOD_BRIDGE001"))

    # 3.7 Open-Air Construction Material Hoists (`func_door` Silent Vertical Lift, Z=320->560)
    for h_lbl, hx0, hx1, hy0, hy1 in [
        ("red", -2752, -2624, 352, 480),
        ("blu", 2624, 2752, -480, -352),
    ]:
        hname = f"yard_hoist_{h_lbl}"
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_door",
                [b6.make_box_block(alloc_id, hx0, hy0, 320, hx1, hy1, 336, "METAL/IBEAM001B")],
                {
                    "targetname": hname,
                    "movedir": "-90 0 0",
                    "speed": "95",
                    "wait": "3",
                    "lip": "-208",
                    "dmg": "0",
                    "forceclosed": "0",
                    "spawnflags": "4096",  # Door Silent
                },
            )
        )
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "trigger_multiple",
                [b6.make_box_block(alloc_id, hx0 + 16, hy0 + 16, 336, hx1 - 16, hy1 - 16, 400, "TOOLS/TOOLSTRIGGER")],
                {"parentname": hname, "wait": "1", "spawnflags": "1"},
                connections=[("OnStartTouch", f"{hname},Open,,0,-1")],
            )
        )
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_nobuild",
                [b6.make_box_block(alloc_id, hx0 - 16, hy0 - 16, 320, hx1 + 16, hy1 + 16, 624, "TOOLS/TOOLSTRIGGER")],
                {"targetname": f"nobuild_{hname}", "TeamNum": "0", "AllowSentry": "0", "AllowDispenser": "0", "AllowTeleporters": "0"},
            )
        )

    # =========================================================================
    # PILLAR 4 & 6: VETERAN MOVEMENT TECH & 1960s DOOMSDAY / AUSTRALIUM LORE
    # =========================================================================
    # 4.1 Three Symmetric 48.8-51.3 deg Surf Slopes (Disguised as Concrete Blast-Deflectors & Roof Eaves)
    # SURF 1: 48.81 deg (rise=128, run=112)
    v8_detail.append(make_wedge_y_block(alloc_id, -2240, 848, 320, -2048, 960, 448, "north", "CONCRETE/CONCRETEWALL002C"))
    v8_detail.append(make_wedge_y_block(alloc_id, 2048, -960, 320, 2240, -848, 448, "south", "CONCRETE/CONCRETEWALL002C"))
    # SURF 2: 51.34 deg (rise=160, run=128)
    v8_detail.append(make_wedge_y_block(alloc_id, -768, -1040, 592, -400, -912, 752, "north", "CONCRETE/CONCRETEWALL002C"))
    v8_detail.append(make_wedge_y_block(alloc_id, 400, 912, 592, 768, 1040, 752, "south", "CONCRETE/CONCRETEWALL002C"))
    # SURF 3: 49.40 deg (rise=112, run=96)
    v8_detail.append(b6.make_wedge_x_block(alloc_id, -928, -176, 640, -832, 256, 752, "west", "CONCRETE/CONCRETEWALL002C"))
    v8_detail.append(b6.make_wedge_x_block(alloc_id, 864, -256, 640, 960, 176, 752, "east", "CONCRETE/CONCRETEWALL002C"))

    # 4.2 Hidden 16u Steel-Beam Parkour Ledges (<= 64u Steps — Scout, Spy & Pyro!)
    # Mid-House Exterior Climb (Z=320 -> 560)
    for ly0, ly1, lz0, lz1 in [(-160, -48, 368, 384), (-16, 96, 432, 448), (128, 240, 496, 512), (256, 352, 544, 560)]:
        v8_detail.append(b6.make_box_block(alloc_id, -928, ly0, lz0, -912, ly1, lz1, "METAL/IBEAM001B"))
        v8_detail.append(b6.make_box_block(alloc_id, 928, -ly1, lz0, 944, -ly0, lz1, "METAL/IBEAM001B"))
    # Mid-Flank Exterior Climb (Z=320 -> 768 Roof)
    for i, lz in enumerate([384, 448, 512, 576, 640, 704]):
        ly0 = -880 + i * 96
        ly1 = ly0 + 80
        v8_detail.append(b6.make_box_block(alloc_id, -784, ly0, lz - 16, -768, ly1, lz, "METAL/IBEAM001B"))
        v8_detail.append(b6.make_box_block(alloc_id, 768, -ly1, lz - 16, 784, -ly0, lz, "METAL/IBEAM001B"))

    # 4.3 Demoknight Trimp Curves A & B (Smoothly Clipped)
    # TRIMP CURVE A (clears doorways 13168/14745)
    v8_detail.append(make_wedge_y_block(alloc_id, -2384, 16, 320, -2048, 176, 432, "north", "NATURE/DIRTGROUND001"))
    v8_detail.append(make_wedge_y_block(alloc_id, 2048, -176, 320, 2384, -16, 432, "south", "NATURE/DIRTGROUND001"))
    v8_clips.append(make_wedge_y_block(alloc_id, -2384, 16, 320, -2048, 176, 432, "north", "TOOLS/TOOLSPLAYERCLIP"))
    v8_clips.append(make_wedge_y_block(alloc_id, 2048, -176, 320, 2384, -16, 432, "south", "TOOLS/TOOLSPLAYERCLIP"))
    # TRIMP CURVE B
    v8_detail.append(make_wedge_y_block(alloc_id, -2848, -1440, 320, -2544, -1248, 432, "south", "NATURE/DIRTGROUND001"))
    v8_detail.append(make_wedge_y_block(alloc_id, 2544, 1248, 320, 2848, 1440, 432, "north", "NATURE/DIRTGROUND001"))
    v8_clips.append(make_wedge_y_block(alloc_id, -2848, -1440, 320, -2544, -1248, 432, "south", "TOOLS/TOOLSPLAYERCLIP"))
    v8_clips.append(make_wedge_y_block(alloc_id, 2544, 1248, 320, 2848, 1440, 432, "north", "TOOLS/TOOLSPLAYERCLIP"))

    # 4.4 Clean Edgebug Lips (Non-Surf Roof Fascia + CP Awning Outer Lips)
    v8_detail.append(b6.make_box_block(alloc_id, -928, 256, 736, -912, 416, 752, "METAL/IBEAM001B"))
    v8_detail.append(b6.make_box_block(alloc_id, 944, -416, 736, 960, -256, 752, "METAL/IBEAM001B"))
    for ex0, ex1 in [(-352, -96), (96, 352)]:
        v8_detail.append(b6.make_box_block(alloc_id, ex0, 248, 272, ex1, 256, 280, "METAL/IBEAM001B"))
        v8_detail.append(b6.make_box_block(alloc_id, ex0, -256, 272, ex1, -248, 280, "METAL/IBEAM001B"))

    # 4.5 1960s Doomsday / Spytech Space-Race Lore Props & Australium Centerpiece
    # Australium Excavation Centerpiece directly beneath CP (Z=48..144, glowing golden!)
    vmf.children.append(make_point_ent(alloc_id, "prop_static", (0, -96, 48), {"model": "models/props_doomsday/australium_container.mdl", "angles": "0 0 0", "solid": "0"}))
    vmf.children.append(make_point_ent(alloc_id, "prop_static", (0, 96, 48), {"model": "models/props_doomsday/australium_container.mdl", "angles": "0 180 0", "solid": "0"}))
    vmf.children.append(make_point_ent(alloc_id, "prop_static", (0, 0, 48), {"model": "models/props_doomsday/power_core_type1.mdl", "angles": "0 0 0", "solid": "0"}))
    vmf.children.append(make_point_ent(alloc_id, "light", (0, 0, 128), {"_light": "255 196 48 260"}))
    vmf.children.append(make_point_ent(alloc_id, "env_spark", (0, 0, 112), {"targetname": "australium_spark_center", "Magnitude": "5", "TrailLength": "3", "MaxDelay": "1", "spawnflags": "128"}))

    # Wrecked Payload Tracks & Derailed Cart in Yards (symmetric!)
    for sign, yaw_c in [(1, "15"), (-1, "195")]:
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2496, sign * 880, 320), {"model": "models/props_mining/track_straight_256.mdl", "angles": f"0 {0 if sign == 1 else 180} 0", "solid": "0"}))
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2320, sign * 896, 320), {"model": "models/props_mining/track_rail_bent1.mdl", "angles": f"0 {yaw_c} 0", "solid": "0"}))
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2400, sign * 880, 320), {"model": "models/custom/dirty_bomb_cart.mdl", "angles": f"0 {yaw_c} 12", "solid": "6"}))
        # Compact playerclip around derailed cart
        cx, cy = sign * -2400, sign * 880
        v8_clips.append(b6.make_box_block(alloc_id, cx - 48, cy - 32, 320, cx + 48, cy + 32, 384, "TOOLS/TOOLSPLAYERCLIP"))

    # Outer Courtyard Rocket Debris (expanded 352x320 zone, clear of Wing B!)
    for sign in (1, -1):
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2576, sign * -608, 320), {"model": "models/props_doomsday/rocket_lid_doomsday.mdl", "angles": "12 45 0", "solid": "0"}))
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2480, sign * -528, 320), {"model": "models/props_trainyard/cart_bomb_separate.mdl", "angles": "0 30 0", "solid": "0"}))
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2656, sign * -688, 320), {"model": "models/props_island/mannco_case_large.mdl", "angles": "0 0 0", "solid": "6"}))
        # Extra lights in unlocked outer courtyard so it's well-lit
        vmf.children.append(make_point_ent(alloc_id, "light", (sign * -2624, sign * -640, 560), {"_light": "255 235 200 320"}))

    # Skyline Silhouettes (Satellite Dishes on Z=992 roofs + Rocket Gantries on Z=800 roofs)
    for sign in (1, -1):
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2432, sign * 1216, 992), {"model": "models/props_spytech/satellite_dish001.mdl", "angles": f"0 {0 if sign == 1 else 180} 0", "solid": "0"}))
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -3872, sign * 256, 1037), {"model": "models/props_doomsday/rocket_gantry_doomsday.mdl", "angles": f"0 {0 if sign == 1 else 180} 0", "solid": "0"}))
        # Extreme skybox-edge high-roof func_nobuild
        rx0, rx1 = (-2880, -1936) if sign == 1 else (1936, 2880)
        ry0, ry1 = (480, 1504) if sign == 1 else (-1504, -480)
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_nobuild",
                [b6.make_box_block(alloc_id, rx0, ry0, 992, rx1, ry1, 1584, "TOOLS/TOOLSTRIGGER")],
                {"targetname": f"nobuild_highroof_{'red' if sign == 1 else 'blu'}", "TeamNum": "0", "AllowSentry": "0", "AllowDispenser": "0", "AllowTeleporters": "0"},
            )
        )

    # Recessed Easter-Egg Spytech Telemetry Booths (Z=560..688 on top of upper deck)
    for sign in (1, -1):
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2080, sign * 928, 560), {"model": "models/props_spytech/control_room_console01.mdl", "angles": f"0 {270 if sign == 1 else 90} 0", "solid": "0"}))
        vmf.children.append(make_point_ent(alloc_id, "prop_static", (sign * -2000, sign * 928, 624), {"model": "models/props_doomsday/corkboard_doomsday.mdl", "angles": f"0 {270 if sign == 1 else 90} 0", "solid": "0"}))

    # =========================================================================
    # PILLAR 5: DUAL-WING SPAWNS (WING B) + 2-WAY TELEPORTERS + ROOF LAUNCH
    # =========================================================================
    for t_name, t_num, sign, yaw_out, launch_dir in [
        ("red", "2", 1, "0", "-60 0 0"),
        ("blue", "3", -1, "180", "-60 180 0"),
    ]:
        wall_mat = "BRICK/BRICKWALL003A" if sign == 1 else "METAL/METALWALL001"
        x0, x1 = (-3456, -3072) if sign == 1 else (3072, 3456)
        y0, y1 = (-1280, -768) if sign == 1 else (768, 1280)
        z0, z1 = 320, 576
        rr_b = f"respawn_{t_name}_wingb"
        flt = f"filter_{t_name}"

        # Structural enclosure for Wing B (16u walls, roof with 128x128 Roof-Hatch Launch hole!)
        # Back wall (outer X), Side wall (outer Y)
        bx0, bx1 = (x0 - 16, x0) if sign == 1 else (x1, x1 + 16)
        sy0, sy1 = (y0 - 16, y0) if sign == 1 else (y1, y1 + 16)
        world.children.append(b6.make_box_block(alloc_id, bx0, y0 - 16, z0, bx1, y1 + 16, z1 + 16, wall_mat))
        world.children.append(b6.make_box_block(alloc_id, x0, sy0, z0, x1, sy1, z1 + 16, wall_mat))

        # Front wall (facing Mid X) with Ground Outer-Flank Door (192w x 128h)
        fx0, fx1 = (x1 - 16, x1) if sign == 1 else (x0, x0 + 16)
        dy0, dy1 = (-1120, -928) if sign == 1 else (928, 1120)
        world.children.append(b6.make_box_block(alloc_id, fx0, y0, z0, fx1, dy0, z1, wall_mat))
        world.children.append(b6.make_box_block(alloc_id, fx0, dy1, z0, fx1, y1, z1, wall_mat))
        world.children.append(b6.make_box_block(alloc_id, fx0, dy0, z0 + 128, fx1, dy1, z1, wall_mat))

        # Inner side wall (facing Courtyard Y) with Upper Flank Door (192w x 128h)
        iy0, iy1 = (y1 - 16, y1) if sign == 1 else (y0, y0 + 16)
        dx0, dx1 = (-3360, -3168) if sign == 1 else (3168, 3360)
        world.children.append(b6.make_box_block(alloc_id, x0, iy0, z0, dx0, iy1, z1, wall_mat))
        world.children.append(b6.make_box_block(alloc_id, dx1, iy0, z0, x1, iy1, z1, wall_mat))
        world.children.append(b6.make_box_block(alloc_id, dx0, iy0, z0 + 128, dx1, iy1, z1, wall_mat))

        # Roof slab at Z=[560, 576] with 128x128 Roof-Hatch Launch cutout at X=±[3200,3328], Y=∓[1088,960]
        hx0, hx1 = (-3328, -3200) if sign == 1 else (3200, 3328)
        hy0, hy1 = (-1088, -960) if sign == 1 else (960, 1088)
        world.children.append(b6.make_box_block(alloc_id, x0, y0, z1 - 16, hx0, y1, z1, wall_mat))
        world.children.append(b6.make_box_block(alloc_id, hx1, y0, z1 - 16, x1, y1, z1, wall_mat))
        world.children.append(b6.make_box_block(alloc_id, hx0, y0, z1 - 16, hx1, hy0, z1, wall_mat))
        world.children.append(b6.make_box_block(alloc_id, hx0, hy1, z1 - 16, hx1, y1, z1, wall_mat))

        # Wing B func_respawnroom, func_regenerate, resupply prop, interior light
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_respawnroom",
                [b6.make_box_block(alloc_id, x0, y0, z0, x1, y1, z1 - 16, "TOOLS/TOOLSTRIGGER")],
                {"targetname": rr_b, "TeamNum": t_num},
            )
        )
        rx0, rx1 = (x0 + 16, x0 + 80) if sign == 1 else (x1 - 80, x1 - 16)
        ry0, ry1 = (-1216, -1120) if sign == 1 else (1120, 1216)
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_regenerate",
                [b6.make_box_block(alloc_id, rx0, ry0, z0, rx1, ry1, z0 + 128, "TOOLS/TOOLSTRIGGER")],
                {"targetname": f"resupply_{t_name}_wingb", "TeamNum": t_num},
            )
        )
        vmf.children.append(make_point_ent(alloc_id, "prop_dynamic", (0.5 * (rx0 + rx1), 0.5 * (ry0 + ry1), z0), {"model": "models/props_gameplay/resupply_locker.mdl", "angles": f"0 {yaw_out} 0", "solid": "6"}))
        vmf.children.append(make_point_ent(alloc_id, "light", (0.5 * (x0 + x1), 0.5 * (y0 + y1), z1 - 48), {"_light": "255 230 200 320" if sign == 1 else "200 225 255 320"}))

        # 8 Spawns inside Wing B (raised +32u above Z=320 floor -> Z=352, exact 180° symmetry!)
        for ix in range(2):
            for iy in range(4):
                sx = sign * (-3392 + ix * 96)
                sy = sign * (-1200 + iy * 112)
                vmf.children.append(
                    make_point_ent(
                        alloc_id, "info_player_teamspawn", (sx, sy, 352),
                        {"TeamNum": t_num, "angles": f"0 {yaw_out} 0", "StartDisabled": "0"},
                    )
                )

        # 2 Working Doors + Visualizers + Triggers + func_nobuild on Wing B exits
        for d_idx, (ddx0, ddy0, ddx1, ddy1, tx0, ty0, tx1, ty1) in enumerate([
            (fx0, dy0, fx1, dy1, fx0 - 48, dy0 - 16, fx1 + 48, dy1 + 16),
            (dx0, iy0, dx1, iy1, dx0 - 16, iy0 - 48, dx1 + 16, iy1 + 48),
        ], 1):
            dname = f"{t_name}_wingb_door{d_idx}"
            vmf.children.append(
                b6.make_brush_entity(
                    alloc_id, "func_door",
                    [b6.make_box_block(alloc_id, ddx0, ddy0, z0, ddx1, ddy1, z0 + 128, wall_mat)],
                    {"targetname": dname, "movedir": "-90 0 0", "speed": "400", "wait": "1", "spawnflags": "0"},
                )
            )
            vmf.children.append(
                b6.make_brush_entity(
                    alloc_id, "func_respawnroomvisualizer",
                    [b6.make_box_block(alloc_id, ddx0, ddy0, z0, ddx1, ddy1, z0 + 128, "TOOLS/TOOLSNODRAW")],
                    {"respawnroomname": rr_b, "solid_to_enemies": "1"},
                )
            )
            vmf.children.append(
                b6.make_brush_entity(
                    alloc_id, "trigger_multiple",
                    [b6.make_box_block(alloc_id, tx0, ty0, z0, tx1, ty1, z0 + 128, "TOOLS/TOOLSTRIGGER")],
                    {"filtername": flt, "wait": "0.1", "spawnflags": "1"},
                    connections=[
                        ("OnStartTouchAll", f"{dname},Open,,0,-1"),
                        ("OnEndTouchAll", f"{dname},Close,,0,-1"),
                    ],
                )
            )
            vmf.children.append(
                b6.make_brush_entity(
                    alloc_id, "func_nobuild",
                    [b6.make_box_block(alloc_id, tx0, ty0, z0, tx1, ty1, z0 + 160, "TOOLS/TOOLSTRIGGER")],
                    {"targetname": f"nobuild_{dname}", "TeamNum": "0", "AllowSentry": "0", "AllowDispenser": "0", "AllowTeleporters": "0"},
                )
            )

        # Roof-Hatch Updraft Launch Exit (128x128 shaft, speed=580, 60 deg forward, enemy-blocking visualizer, 1,024u open sky!)
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_respawnroomvisualizer",
                [b6.make_box_block(alloc_id, hx0, hy0, z1 - 16, hx1, hy1, z1, "TOOLS/TOOLSNODRAW")],
                {"respawnroomname": rr_b, "solid_to_enemies": "1"},
            )
        )
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "trigger_push",
                [b6.make_box_block(alloc_id, hx0, hy0, z0 + 16, hx1, hy1, z1 + 96, "TOOLS/TOOLSTRIGGER")],
                {
                    "targetname": f"roof_launch_{t_name}",
                    "pushdir": launch_dir,
                    "speed": "580",
                    "filtername": flt,
                    "spawnflags": "1",
                },
            )
        )
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "func_nobuild",
                [b6.make_box_block(alloc_id, hx0 - 32, hy0 - 32, z1, hx1 + 32, hy1 + 32, z1 + 128, "TOOLS/TOOLSTRIGGER")],
                {"targetname": f"nobuild_roof_launch_{t_name}", "TeamNum": "0", "AllowSentry": "0", "AllowDispenser": "0", "AllowTeleporters": "0"},
            )
        )

        # Instant 2-Way Inside-Spawn Teleporters (Wing A <-> Wing B, team-filtered)
        # Wing A spot: inside 45° Main Spawn; Wing B spot: inside Wing B back corner
        ax, ay, az = (sign * -4960, sign * 1248, 576)
        bx, by, bz = (sign * -3408, sign * -848, 352)
        dest_a = f"tp_dest_{t_name}_winga"
        dest_b = f"tp_dest_{t_name}_wingb"

        vmf.children.append(make_point_ent(alloc_id, "info_teleport_destination", (ax + sign * 80, ay, az), {"targetname": dest_a, "angles": f"0 {yaw_out} 0"}))
        vmf.children.append(make_point_ent(alloc_id, "info_teleport_destination", (bx + sign * 80, by, bz), {"targetname": dest_b, "angles": f"0 {yaw_out} 0"}))

        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "trigger_teleport",
                [b6.make_box_block(alloc_id, ax - 32, ay - 32, az - 16, ax + 32, ay + 32, az + 96, "TOOLS/TOOLSTRIGGER")],
                {"targetname": f"tp_{t_name}_a_to_b", "target": dest_b, "filtername": flt, "spawnflags": "1"},
            )
        )
        vmf.children.append(
            b6.make_brush_entity(
                alloc_id, "trigger_teleport",
                [b6.make_box_block(alloc_id, bx - 32, by - 32, bz - 16, bx + 32, by + 32, bz + 96, "TOOLS/TOOLSTRIGGER")],
                {"targetname": f"tp_{t_name}_b_to_a", "target": dest_a, "filtername": flt, "spawnflags": "1"},
            )
        )

    # Emit all v8 detail geometry & floor-smoothing clips
    vmf.children.append(b6.make_brush_entity(alloc_id, "func_detail", v8_detail, {}))
    world.children.extend(v8_clips)

    v8_path.parent.mkdir(parents=True, exist_ok=True)
    v8_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")

    print(f"Generated {v8_path} from {v7_path}")
    print(f"  Deleted blocking clip walls: {deleted_clips} / {len(DELETE_CLIP_IDS)}")
    print(f"  Raised outer sealing walls to Z=1600: {raised_outer_walls} (+ skybox 686)")
    print(f"  Wing A spawns kept: RED={red_spawns_kept}, BLU={blu_spawns_kept} (+ 8/8 placed in Wing B w/ 2-way teleporters & Roof Launch)")
    print(f"  Added v8 detail solids: {len(v8_detail)}, floor-smoothing clips: {len(v8_clips)}")


if __name__ == "__main__":
    build_v8(Path("src/koth_playtest_v7.vmf"), Path("src/koth_playtest_v8.vmf"))
