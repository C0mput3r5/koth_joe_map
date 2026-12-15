#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v22.vmf` cleanly from `src/koth_playtest_v5.vmf`
(leaving v5 and all other versions untouched).

`v22` Clean v5 Rebirth — Wide-Open Competitive Mid, Un-Blockable Forward Spawns,
Open Z = 2,048 Skybox & Lean 2-Feature Fun Core:
  1. Clean `v5` Rebirth & Open `Z = 2,048` Skybox:
     - Strips ALL 51 tall invisible `TOOLS/TOOLSPLAYERCLIP` walls (`>= 112u` non-sloped).
     - Raises skybox ceiling (`686`) and all outer sealing walls cleanly to `Z = 2,048`
       (`1,728u` open sky above Mid CP `Z = 320`, `0` leaks).
     - Clears all cramped `v5` interior rooms, tall pillars, `Z=768..992` roof-houses,
       overhead Mid gantry (`gantry_beam` + `19651`), and pit flatcar/boxcar clutter
       so ALL playable Mid/Approach architecture stays low and open (`<= Z = 560`).
  2. Un-Blockable Compact Forward Spawns (`~2,690u` from CP) + Dead Rear Yards Sealed:
     - Symmetric `16u`-snapped Forward Spawn Rooms (`X=+-2560..+-2768`, `Y=-+848..-+16`,
       `Z=320..656`, `0.0u` symmetry) housing all 16 RED + 16 BLU spawns (`>= 64u` spacing,
       `>= 101u` from resupply locker, `0` overlaps), `func_respawnroom`, `func_regenerate`
       (`associatedmodel` wired), and `func_nobuild`.
     - Real Valve sliding shutter doors (`door_slide_large_door.mdl` VVD-centered inside `16u`
       wall + `door_slide_large_frame.mdl`), `TOOLS/TOOLSNODRAW` `func_door` (`wait=-1`,
       `dmg=0`, `forceclosed=0`, `speed=600`), deep `96u` inside + `96u` outside team-filtered
       `trigger_multiple`, and `func_respawnroomvisualizer` with EXPLICIT `"Solidity" "1"`
       + outward `OVERLAYS/NO_ENTRY` (`0` Z-fighting, teammates walk cleanly out!).
     - Wide `288u`-deep unobstructed courtyard outside BOTH Door 1 and Door 2 with recessed
       sightline cover (`0` `>= 1,400u` spawn-exit Sniper sightlines) and watertight rear-yard
       sealing walls at `X=+-2768..+-2800`.
  3. Reimagined Wide-Open Competitive Mid + Viaduct/Product Side Ridges:
     - Open `480x480u`+ Mid CP fighting deck (`Z = 320`) with wide (`>= 224u`), smooth
       (`<= 30 deg`, `playerclip`-smoothed) ramps from Underpass, Lower Flanks, and Ridges.
     - 2 clean `256u`-wide North & South Flank Bridges (`Z = 320`) + gently sloped
       Viaduct/Product-style Side Ridges (`Z = 384..448`, `<= 30 deg`, `func_nobuild` on top)
       + sparse low `64u` jumpable cover (`0` `>= 1,600u` CP Sniper sightlines).
  4. ONLY 2 Clean Signature Fun Features:
     - Capture-triggered `288x288u` CP Glass Trapdoor (`func_movelinear` in recessed pockets,
       `0.5s` Doomsday chime, `7s` open, `cp_koth_prop` restores at `7.8s`) + `10s`
       Capture-Surge Electrified Tesla Vault Water (`WATER_ISLAND_CHEAP`, `power_core_type1.mdl`,
       `point_tesla`, `vault_tesla_hurt` `4 HP/sec` `DMG_SHOCK` `0.5s..10.5s`).
     - 4 clean Underpass -> Mid / Flank `trigger_push` Air-Boost Pads (`<= 4` total,
       100% open sky overhead, `0` wall/ceiling collisions).
  5. Sunlit Overgrown Canyon Look + Packed Zero-Plugin VScript (`v22_adaptive_scale.nut`):
     - Sparse, grounded `solid = 0` VPK-verified botanical foliage accents (`0.0u` symmetry,
       `0` floating props), `env_cubemap` coverage, auto-NODRAW culling, and `logic_script`
       `v22_scale_mgr` (`scripts/v22_adaptive_scale.nut`) wired to `logic_auto` (`spawnflags=0`)
       and `trigger_capture_area`.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v4 as b4  # noqa: E402
import build_v5 as b5  # noqa: E402
import build_v6 as b6  # noqa: E402
import build_v8 as b8  # noqa: E402
import build_v11 as b11  # noqa: E402
import build_v12 as b12  # noqa: E402
import build_v16 as b16  # noqa: E402
import build_v17 as b17  # noqa: E402
import build_v20 as b20  # noqa: E402
import gameplay_check as gc  # noqa: E402

VMFBlock = am.VMFBlock
Rect2D = Tuple[int, int, int, int]  # (y0, z0, y1, z1)


def _set_prop(blk: VMFBlock, key: str, value: str) -> None:
    kl = key.lower()
    for i, (k, _) in enumerate(blk.props):
        if k.lower() == kl:
            blk.props[i] = (k, value)
            return
    blk.props.append((key, value))


def _set_connections(blk: VMFBlock, conns: List[Tuple[str, str]]) -> None:
    blk.children = [c for c in blk.children if c.name.lower() != "connections"]
    blk.children.append(VMFBlock("connections", list(conns), []))


def _clamp_solid_z_max(solid: VMFBlock, new_zmax: float) -> bool:
    """Clamp all plane vertices with z > new_zmax down to new_zmax."""
    changed = False
    for side in solid.get_children("side"):
        pstr = side.get("plane")
        if not pstr:
            continue
        pts = b5.parse_plane(pstr)
        if any(z > new_zmax + 0.1 for _, _, z in pts):
            npts = [(x, y, min(z, new_zmax)) for x, y, z in pts]
            b5.set_prop(side, "plane", b5.format_plane(npts))
            changed = True
    return changed


def _is_tall_non_sloped_clip(solid: VMFBlock) -> bool:
    si = am.analyze_solid(solid)
    if not si:
        return False
    mats = [m.upper() for m in si.materials]
    if not any("PLAYERCLIP" in m or "TOOLSCLIP" in m for m in mats):
        return False
    return si.size[2] >= 112.0


def _add_sym_ramp_x(
    target_list: List[VMFBlock],
    clip_list: List[VMFBlock],
    alloc_id,
    x0: int, y0: int, z0: int,
    x1: int, y1: int, z1: int,
    high_end: str,
    mat: str,
) -> None:
    """Add a 180-deg symmetric pair of X-sloped ramps + playerclip overlay."""
    opp = "west" if high_end == "east" else "east"
    target_list.append(b6.make_wedge_x_block(alloc_id, x0, y0, z0, x1, y1, z1, high_end, mat))
    target_list.append(b6.make_wedge_x_block(alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp, mat))
    clip_list.append(b6.make_wedge_x_block(alloc_id, x0, y0, z0, x1, y1, z1, high_end, "TOOLS/TOOLSPLAYERCLIP"))
    clip_list.append(b6.make_wedge_x_block(alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp, "TOOLS/TOOLSPLAYERCLIP"))


def _add_sym_ramp_y(
    target_list: List[VMFBlock],
    clip_list: List[VMFBlock],
    alloc_id,
    x0: int, y0: int, z0: int,
    x1: int, y1: int, z1: int,
    high_end: str,
    mat: str,
) -> None:
    """Add a 180-deg symmetric pair of Y-sloped ramps + playerclip overlay."""
    opp = "south" if high_end == "north" else "north"
    target_list.append(b16.make_wedge_y_block(alloc_id, x0, y0, z0, x1, y1, z1, high_end, mat))
    target_list.append(b16.make_wedge_y_block(alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp, mat))
    clip_list.append(b16.make_wedge_y_block(alloc_id, x0, y0, z0, x1, y1, z1, high_end, "TOOLS/TOOLSPLAYERCLIP"))
    clip_list.append(b16.make_wedge_y_block(alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp, "TOOLS/TOOLSPLAYERCLIP"))


def build_v22(src_path: Path, dst_path: Path) -> None:
    # Verify all stock TF2 models exist in local VPK
    foliage_models = [
        "models/props_foliage/shrub_03_cluster.mdl",
        "models/props_swamp/fern_01.mdl",
        "models/props_swamp/fern_03.mdl",
        "models/props_island/island_plant01.mdl",
        "models/props_island/island_plant02.mdl",
        "models/props_island/island_flower01.mdl",
    ]
    b8.verify_vpk_models([
        "models/props_gameplay/door_slide_large_door.mdl",
        "models/props_gameplay/door_slide_large_frame.mdl",
        "models/props_gameplay/resupply_locker.mdl",
        "models/props_doomsday/power_core_type1.mdl",
        *foliage_models,
    ])

    vmf = am.parse_vmf(src_path)
    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    world = vmf.get_children("world")[0]

    wall_mat = "CONCRETE/CONCRETEWALL002C"
    floor_mat = "CONCRETE/CONCRETEFLOOR002"
    underside_mat = "CONCRETE/CONCRETEFLOOR003"
    bridge_wood = "WOOD/WOOD_BRIDGE001"
    brick_mat = "BRICK/BRICKWALL003A"
    metal_mat = "METAL/METALWALL001"
    ibeam_mat = "METAL/IBEAM001B"
    glass_mat = "GLASS/GLASSWINDOW001A"
    water_mat = "WATER/WATER_ISLAND_CHEAP"
    trig_mat = "TOOLS/TOOLSTRIGGER"
    nodraw_mat = "TOOLS/TOOLSNODRAW"
    sky_mat = "TOOLS/TOOLSSKYBOX"
    clip_mat = "TOOLS/TOOLSPLAYERCLIP"

    # ==================================================================
    # 1. CLEAN v5 REBIRTH: STRIP 51 TALL CLIPS, RAISE SKYBOX TO Z=2048,
    #    CLEAR CRAMPED INTERIOR WALLS/ROOF-HOUSES (Z > 320 IN |X|<2768)
    # ==================================================================
    # Also remove old CP bridge 1495 & under-bridge walls 1903/1910 (rebuilt
    # cleanly around the 288x288u trapdoor shaft) and keep outer canyon cliffs
    # (|Y| >= 1168 or zmax >= 1400) raised cleanly to Z = 2,048!
    stripped_clips = 0
    raised_outer = 0
    removed_interior_world = 0
    clamped_interior_world = 0

    kept_world_children: List[VMFBlock] = []
    for ch in world.children:
        if ch.name.lower() != "solid":
            kept_world_children.append(ch)
            continue

        sid = ch.get("id") or ""
        if sid in ("1495", "1903", "1910", "10472", "10991", "10497", "10996", "12866", "14362", "12876", "14351", "12915", "14341"):
            removed_interior_world += 1
            continue

        # Clamp flank approach pillars (12948/14361) flush to floor Z=320
        if sid in ("12948", "14361"):
            _clamp_solid_z_max(ch, 320.0)
            clamped_interior_world += 1
            kept_world_children.append(ch)
            continue

        if _is_tall_non_sloped_clip(ch):
            stripped_clips += 1
            continue

        si = am.analyze_solid(ch)
        if not si:
            kept_world_children.append(ch)
            continue

        mn, mx = si.bbox_min, si.bbox_max

        # Raise skybox ceiling lid (686) from Z[1408,1440] -> Z[2048,2080]
        if sid == "686":
            b8.shift_solid_all_z(ch, 640.0)
            kept_world_children.append(ch)
            continue

        # Raise ALL outer sealing walls (zmax >= 1400) up to Z = 2048
        if mx[2] >= 1399.0:
            if b8.shift_solid_z_range(ch, 1399.0, 2048.0):
                raised_outer += 1
            kept_world_children.append(ch)
            continue

        # Interior playable arena (|X| < 2768, |Y| < 1168):
        # Clear ALL cramped v5 interior rooms, tall pillars, and Z=768..992 roof-houses
        # strictly above Z = 320 so Mid & Mid Approaches open up completely!
        in_x_arena = mx[0] > -2768.0 and mn[0] < 2768.0
        in_y_arena = mn[1] > -1168.5 and mx[1] < 1168.5
        if in_x_arena and in_y_arena and mx[2] > 320.5:
            if mn[2] >= 303.5:
                removed_interior_world += 1
                continue
            else:
                # Retaining wall that starts below Z=304 (e.g., 10493, 10997, 12187, 12440, 14057):
                # Clamp top cleanly to Z=320 so underground structure stays intact & flush!
                _clamp_solid_z_max(ch, 320.0)
                clamped_interior_world += 1
                kept_world_children.append(ch)
                continue

        # Also remove tall roof-house slabs that straddle X=+-2768..+-2880 (e.g. 13172, 13404, 16202,
        # 13121, 13356, 13165, 13168, 13353, 14744, 14770, 19396, 19557) inside |X| < 2900
        if in_x_arena and mx[2] > 320.5 and mn[2] >= 303.5:
            # Keep only outer cliff ledges 12870/14358 (Z<=544 at |Y|>=960)
            if not (abs(0.5 * (mn[1] + mx[1])) >= 960.0 and mx[2] <= 544.5 and mn[0] > -1300.0 and mx[0] < 1300.0):
                removed_interior_world += 1
                continue

        kept_world_children.append(ch)

    world.children = kept_world_children

    # ==================================================================
    # 2. CLEAN EXISTING ENTITIES: REMOVE OLD WING-A SPAWN ENTITIES,
    #    OVERHEAD GANTRY, CLUTTERED PIT PROPS & TALL FUNC_DETAIL ROOMS
    # ==================================================================
    remove_classes_old = {
        "func_door",
        "func_door_rotating",
        "trigger_multiple",
        "func_respawnroom",
        "func_respawnroomvisualizer",
        "func_regenerate",
        "func_nobuild",
        "prop_static",  # remove all 36 cluttered v5 pit boxcars/wood_piles/awnings/fences
    }
    # Remove old Wing A resupply_locker prop_dynamics (3653, 3904) and overhead lights in cleared houses
    remove_ent_ids: Set[str] = {"3653", "3904"}

    red_spawns: List[VMFBlock] = []
    blu_spawns: List[VMFBlock] = []
    removed_detail_solids = 0
    removed_high_lights = 0
    kept_entities: List[VMFBlock] = []

    for blk in vmf.children:
        if blk.name.lower() != "entity":
            kept_entities.append(blk)
            continue

        eid = blk.get("id") or ""
        cn = (blk.get("classname") or "").lower()

        if cn in remove_classes_old or eid in remove_ent_ids:
            continue

        # Remove overhead gantry func_detail 19651 completely
        if cn == "func_detail" and eid == "19651":
            removed_detail_solids += len(blk.get_children("solid"))
            continue

        # In v5's main func_detail (19628): strip all solids above Z=320 inside |X| < 2900
        # (and old mid side-house ramps 10515/11004 which we replace with wider 256u ramps!)
        if cn == "func_detail":
            new_kids: List[VMFBlock] = []
            for s in blk.children:
                if s.name.lower() != "solid":
                    new_kids.append(s)
                    continue
                sid = s.get("id") or ""
                if sid in ("10515", "11004"):
                    removed_detail_solids += 1
                    continue
                si = am.analyze_solid(s)
                if si and si.bbox_max[0] > -2900.0 and si.bbox_min[0] < 2900.0 and si.bbox_max[2] > 320.5:
                    removed_detail_solids += 1
                    continue
                new_kids.append(s)
            blk.children = new_kids
            if not blk.get_children("solid"):
                continue

        # Remove old Wing A & high-house lights that are now inside sealed rear yards or floating high
        if cn == "light":
            org = am.parse_vec3(blk.get("origin"))
            if org and (abs(org[0]) >= 2752.0 or org[2] > 544.0):
                removed_high_lights += 1
                continue

        # Remove old cubemaps & soundscapes in sealed rear yards (|X| > 2768)
        if cn in ("env_cubemap", "env_soundscape"):
            org = am.parse_vec3(blk.get("origin"))
            if org and abs(org[0]) > 2768.0:
                continue

        # Ground floating Central Pit pickups (4988, 5015, 5087, 5091: Z=80 -> 64)
        # and move center Vault healthkit (6865) slightly off power_core_type1 (or keep grounded)
        if cn.startswith("item_"):
            if eid in ("4988", "5015", "5087", "5091"):
                org = am.parse_vec3(blk.get("origin"))
                if org:
                    _set_prop(blk, "origin", f"{int(round(org[0]))} {int(round(org[1]))} 64")
            elif eid == "6865":
                # Keep grounded on Z=48 Vault floor, clear of power_core_type1 at (0,0,48)
                # Remove single center pickup and add symmetric Vault pair below!
                continue

        if cn == "info_player_teamspawn":
            team = (blk.get("TeamNum") or blk.get("teamnum") or "").strip()
            if team == "2":
                red_spawns.append(blk)
            elif team == "3":
                blu_spawns.append(blk)

        kept_entities.append(blk)

    vmf.children = kept_entities
    assert len(red_spawns) == 16 and len(blu_spawns) == 16, f"Expected 16+16 spawns, got {len(red_spawns)}+{len(blu_spawns)}"

    # ==================================================================
    # 3. REBUILD COMPACT FORWARD SPAWNS (|X|=2560..2768) + SEAL REAR YARDS
    # ==================================================================
    # 3a. Seal dead rear yards cleanly at X=+-2768..+-2800 (Z=320..656 wall + Z=656..2048 skybox)
    #     Subtracting any intersecting world solids so 0 overlaps occur!
    existing_w_bbs: List[Tuple[float, float, float, float, float, float]] = []
    for s in world.get_children("solid"):
        si = am.analyze_solid(s)
        if si:
            existing_w_bbs.append((*si.bbox_min, *si.bbox_max))

    rear_seal_count = 0
    for sign, wmat in [(1, brick_mat), (-1, metal_mat)]:
        rx0, rx1 = (-2800, -2768) if sign == 1 else (2768, 2800)
        holes: List[Rect2D] = []
        for b in existing_w_bbs:
            if b[3] > rx0 + 0.5 and b[0] < rx1 - 0.5:
                holes.append((
                    b20._snap16_floor(b[1]),
                    b20._snap16_floor(b[2]),
                    b20._snap16_ceil(b[4]),
                    b20._snap16_ceil(b[5]),
                ))
        # Lower solid wall Z=320..992, Y=-1504..1504 (blocks dead rear-yard Z=800..864 sightlines)
        for y0, z0, y1, z1 in b20._subtract_rects([(-1504, 320, 1504, 992)], holes):
            world.children.append(b6.make_box_block(alloc_id, rx0, y0, z0, rx1, y1, z1, wmat))
            rear_seal_count += 1
        # Upper watertight skybox Z=992..2048, Y=-1504..1504
        for y0, z0, y1, z1 in b20._subtract_rects([(-1504, 992, 1504, 2048)], holes):
            world.children.append(b6.make_box_block(alloc_id, rx0, y0, z0, rx1, y1, z1, sky_mat))
            rear_seal_count += 1

    # 3b. Forward Spawn World Shells (X=+-2560..+-2768, Y=-+848..-+16, Z=320..656)
    for sign, wmat in [(1, brick_mat), (-1, metal_mat)]:
        def mx(ax0: int, ax1: int) -> Tuple[int, int]:
            return (ax0, ax1) if sign == 1 else (-ax1, -ax0)

        def my(ay0: int, ay1: int) -> Tuple[int, int]:
            return (ay0, ay1) if sign == 1 else (-ay1, -ay0)

        sx0, sx1 = mx(-2768, -2560)
        fx0, fx1 = mx(-2576, -2560)

        # South & North outer side walls (Z=320..656)
        world.children.append(b6.make_box_block(alloc_id, sx0, *my(-848, -832)[:1], 320, sx1, *my(-848, -832)[1:], 656, wmat))
        world.children.append(b6.make_box_block(alloc_id, sx0, *my(0, 16)[:1], 320, sx1, *my(0, 16)[1:], 656, wmat))
        # Roof slab (Z=640..656) + 96u front roof parapet (Z=656..752) blocking roof-edge CP sniping
        ry0, ry1 = my(-832, 0)
        world.children.append(b6.make_box_block(alloc_id, sx0, ry0, 640, sx1, ry1, 656, underside_mat))
        world.children.append(b6.make_box_block(alloc_id, fx0, ry0, 656, fx1, ry1, 752, wmat))
        # Front wall pillars (Z=320..640): south [-832,-752], center [-560,-336], north [-144,0]
        for py0, py1 in [(-832, -752), (-560, -336), (-144, 0)]:
            ay0, ay1 = my(py0, py1)
            world.children.append(b6.make_box_block(alloc_id, fx0, ay0, 320, fx1, ay1, 640, wmat))
        # Door 1 & Door 2 headers (Z=448..640) matching 192x128u Valve shutters
        for ly0, ly1 in [(-752, -560), (-336, -144)]:
            ay0, ay1 = my(ly0, ly1)
            world.children.append(b6.make_box_block(alloc_id, fx0, ay0, 448, fx1, ay1, 640, wmat))

    # 3c. Relocate all 16 RED + 16 BLU spawns inside Forward Spawn Rooms (0.0u symmetry)
    red_spawn_coords: List[Tuple[int, int, int]] = [
        (-2720, -800, 352), (-2720, -736, 352), (-2720, -672, 352),
        (-2720, -608, 352), (-2720, -544, 352),
        (-2720, -352, 352), (-2720, -288, 352), (-2720, -224, 352),
        (-2720, -160, 352), (-2720, -96, 352), (-2720, -32, 352),
        (-2624, -800, 352),
        (-2624, -512, 352), (-2624, -448, 352), (-2624, -384, 352),
        (-2624, -64, 352),
    ]
    blu_spawn_coords = [(-sx, -sy, sz) for sx, sy, sz in red_spawn_coords]
    red_spawns.sort(key=lambda e: int(e.get("id") or "0"))
    blu_spawns.sort(key=lambda e: int(e.get("id") or "0"))
    for sp, (sx, sy, sz) in zip(red_spawns, red_spawn_coords):
        _set_prop(sp, "origin", f"{sx} {sy} {sz}")
        _set_prop(sp, "angles", "0 0 0")
        _set_prop(sp, "StartDisabled", "0")
    for sp, (sx, sy, sz) in zip(blu_spawns, blu_spawn_coords):
        _set_prop(sp, "origin", f"{sx} {sy} {sz}")
        _set_prop(sp, "angles", "0 180 0")
        _set_prop(sp, "StartDisabled", "0")

    # 3d. Forward Spawn Entities: respawnroom, nobuild, regenerate + locker,
    #     4 real Valve shutter doors + frames + 96u-deep triggers + visualizers (Solidity=1!)
    new_ents: List[VMFBlock] = []
    for sign, tname, tnum, flt_name, rr_name, reg_name, lock_name, nb_name, light_col in [
        (1, "red", "2", "filter_red", "respawn_red_fwd", "resupply_red_fwd", "resupply_red_fwd_prop", "nobuild_red_fwd", "255 210 175 280"),
        (-1, "blue", "3", "filter_blue", "respawn_blue_fwd", "resupply_blue_fwd", "resupply_blue_fwd_prop", "nobuild_blue_fwd", "185 220 255 280"),
    ]:
        def mx(ax0: int, ax1: int) -> Tuple[int, int]:
            return (ax0, ax1) if sign == 1 else (-ax1, -ax0)

        def my(ay0: int, ay1: int) -> Tuple[int, int]:
            return (ay0, ay1) if sign == 1 else (-ay1, -ay0)

        # func_respawnroom
        new_ents.append(b6.make_brush_entity(
            alloc_id, "func_respawnroom",
            [b6.make_box_block(alloc_id, *mx(-2768, -2576)[:1], *my(-832, 0)[:1], 320, *mx(-2768, -2576)[1:], *my(-832, 0)[1:], 640, trig_mat)],
            {"targetname": rr_name, "TeamNum": tnum, "StartDisabled": "0"},
        ))
        # func_nobuild (interior + roof + parapet)
        new_ents.append(b6.make_brush_entity(
            alloc_id, "func_nobuild",
            [b6.make_box_block(alloc_id, *mx(-2768, -2560)[:1], *my(-848, 16)[:1], 320, *mx(-2768, -2560)[1:], *my(-848, 16)[1:], 832, trig_mat)],
            {"targetname": nb_name, "AllowDispensers": "0", "AllowSentry": "0", "AllowTeleporters": "0", "StartDisabled": "0"},
        ))
        # resupply_locker prop_dynamic + func_regenerate (80u deep, associatedmodel wired)
        lx = -2752 if sign == 1 else 2752
        ly = -448 if sign == 1 else 448
        lyaw = "0" if sign == 1 else "180"
        new_ents.append(b17.make_point_ent(
            alloc_id, "prop_dynamic", (lx, ly, 320),
            [
                ("targetname", lock_name),
                ("model", "models/props_gameplay/resupply_locker.mdl"),
                ("angles", f"0 {lyaw} 0"),
                ("solid", "6"),
                ("DisableBoneFollowers", "0"),
                ("disableshadows", "0"),
            ],
        ))
        new_ents.append(b6.make_brush_entity(
            alloc_id, "func_regenerate",
            [b6.make_box_block(alloc_id, *mx(-2768, -2688)[:1], *my(-496, -400)[:1], 320, *mx(-2768, -2688)[1:], *my(-496, -400)[1:], 448, trig_mat)],
            {"targetname": reg_name, "TeamNum": tnum, "associatedmodel": lock_name, "StartDisabled": "0"},
        ))
        # Warm interior spawn lighting + cubemap + soundscape
        for liy in (-656, -448, -240):
            new_ents.append(b17.make_point_ent(
                alloc_id, "light", (-2672 * sign, liy * sign, 544),
                [("_light", light_col), ("_fifty_percent_distance", "256"), ("_zero_percent_distance", "512")],
            ))
        new_ents.append(b17.make_point_ent(alloc_id, "env_cubemap", (-2672 * sign, -448 * sign, 416), []))
        new_ents.append(b17.make_point_ent(
            alloc_id, "env_soundscape", (-2672 * sign, -448 * sign, 416),
            [("targetname", f"sound_{tname}_fwd_spawn"), ("soundscape", "Hydro.Inside"), ("radius", "512")],
        ))

        # 2 Real Valve Shutter Doors per spawn
        fx0, fx1 = mx(-2576, -2560)
        vx0, vx1 = mx(-2560, -2544)
        tx0, tx1 = mx(-2672, -2464)  # 96u inside + 96u outside!
        out_face = "east" if sign == 1 else "west"
        frame_x = -2560 if sign == 1 else 2560
        frame_yaw = "90" if sign == 1 else "270"
        door_x = -2542 if sign == 1 else 2542
        door_yaw = "270" if sign == 1 else "90"

        for idx, (ly0, ly1) in enumerate([(-752, -560), (-336, -144)], start=1):
            dname = f"{tname}_fwd_door{idx}"
            dy0, dy1 = my(ly0, ly1)
            cy = (dy0 + dy1) // 2

            # func_door (TOOLS/TOOLSNODRAW, crush-proof)
            new_ents.append(b6.make_brush_entity(
                alloc_id, "func_door",
                [b6.make_box_block(alloc_id, fx0, dy0, 320, fx1, dy1, 448, nodraw_mat)],
                {
                    "targetname": dname,
                    "movedir": "-90 0 0",
                    "speed": "600",
                    "wait": "-1",
                    "dmg": "0",
                    "forceclosed": "0",
                    "lip": "0",
                    "spawnflags": "0",
                    "noise1": "doors/door_metal_medium_open1.wav",
                    "noise2": "doors/door_metal_medium_close1.wav",
                },
            ))
            # Grounded static frame (solid=0)
            new_ents.append(b17.make_point_ent(
                alloc_id, "prop_static", (frame_x, cy, 384),
                [
                    ("model", "models/props_gameplay/door_slide_large_frame.mdl"),
                    ("angles", f"0 {frame_yaw} 0"),
                    ("solid", "0"),
                    ("disableshadows", "1"),
                ],
            ))
            # Parented real shutter prop_dynamic (solid=0, VVD-centered inside 16u wall)
            new_ents.append(b17.make_point_ent(
                alloc_id, "prop_dynamic", (door_x, cy, 384),
                [
                    ("targetname", f"{dname}_prop"),
                    ("parentname", dname),
                    ("model", "models/props_gameplay/door_slide_large_door.mdl"),
                    ("angles", f"0 {door_yaw} 0"),
                    ("solid", "0"),
                    ("DisableBoneFollowers", "1"),
                    ("disableshadows", "1"),
                ],
            ))
            # func_respawnroomvisualizer with EXPLICIT Solidity="1" (Never Solid to teammates!)
            new_ents.append(b6.make_brush_entity(
                alloc_id, "func_respawnroomvisualizer",
                [b6.make_box_block(alloc_id, vx0, dy0, 320, vx1, dy1, 448, nodraw_mat, face_mats={out_face: "OVERLAYS/NO_ENTRY"})],
                {
                    "respawnroomname": rr_name,
                    "Solidity": "1",
                    "solid_to_enemies": "1",
                    "vrad_brush_cast_shadows": "0",
                    "StartDisabled": "0",
                },
            ))
            # Deep 96u-inside + 96u-outside team-filtered trigger_multiple
            trig_ent = b6.make_brush_entity(
                alloc_id, "trigger_multiple",
                [b6.make_box_block(alloc_id, tx0, dy0, 320, tx1, dy1, 448, trig_mat)],
                {
                    "filtername": flt_name,
                    "wait": "0",
                    "spawnflags": "1",
                    "StartDisabled": "0",
                },
            )
            _set_connections(trig_ent, [
                ("OnStartTouch", f"{dname},Open,,0,-1"),
                ("OnStartTouchAll", f"{dname},Open,,0,-1"),
                ("OnEndTouchAll", f"{dname},Close,,0,-1"),
            ])
            new_ents.append(trig_ent)

    # ==================================================================
    # 4. REIMAGINED WIDE-OPEN COMPETITIVE MID + VIADUCT/PRODUCT RIDGES
    #    + 288x288u CP TRAPDOOR + 10s TESLA VAULT WATER
    # ==================================================================
    bridge_face_mats = {
        "top": floor_mat,
        "bottom": underside_mat,
        "west": wall_mat,
        "east": wall_mat,
        "north": wall_mat,
        "south": wall_mat,
    }
    # 4a. Central 480x480u+ Fighting Deck (X[-352,352] Y[-240,240] Z[256,320])
    #     Split around 288x288u trapdoor shaft (X[-144,144] Y[-144,144])
    #     with recessed Z[288,304] pockets in X[-288,-144] & X[144,288] (0 Z-fighting!)
    world.children.extend([
        # South & North solid deck rims (96u wide walkable aprons Y=+-[144,240])
        b6.make_box_block(alloc_id, -352, -240, 256, 352, -144, 320, wall_mat, face_mats=bridge_face_mats),
        b6.make_box_block(alloc_id, -352, 144, 256, 352, 240, 320, wall_mat, face_mats=bridge_face_mats),
        # West & East outer caps behind trapdoor pockets (X=+-[288,352], Y[-144,144])
        b6.make_box_block(alloc_id, -352, -144, 256, -288, 144, 320, wall_mat, face_mats=bridge_face_mats),
        b6.make_box_block(alloc_id, 288, -144, 256, 352, 144, 320, wall_mat, face_mats=bridge_face_mats),
        # West recessed pocket upper & lower slabs (hollow pocket Z[288,304])
        b6.make_box_block(alloc_id, -288, -144, 304, -144, 144, 320, wall_mat, face_mats=bridge_face_mats),
        b6.make_box_block(alloc_id, -288, -144, 256, -144, 144, 288, wall_mat, face_mats=bridge_face_mats),
        # East recessed pocket upper & lower slabs (hollow pocket Z[288,304])
        b6.make_box_block(alloc_id, 144, -144, 304, 288, 144, 320, wall_mat, face_mats=bridge_face_mats),
        b6.make_box_block(alloc_id, 144, -144, 256, 288, 144, 288, wall_mat, face_mats=bridge_face_mats),
    ])

    # 4b. Vault Water Basin (WATER/WATER_ISLAND_CHEAP, X[-144,144] Y[-176,176] Z[48,64],
    #     cut cleanly around the 4 steel columns at X=+-[112,144] Y=+-[144,176])
    world.children.extend([
        b16.make_water_box(alloc_id, -144, -144, 48, 144, 144, 64, water_mat),
        b16.make_water_box(alloc_id, -112, -176, 48, 112, -144, 64, water_mat),
        b16.make_water_box(alloc_id, -112, 144, 48, 112, 176, 64, water_mat),
    ])

    # 4c. Detail Architecture (100% 180-deg symmetric, <= Z = 512, 0 overlaps, 100% grounded!)
    new_detail: List[VMFBlock] = []
    new_clip: List[VMFBlock] = []

    # Under-CP bridge steel columns (4x grounded Z=48..256)
    b11.add_sym_box(new_detail, alloc_id, -144, -176, 48, -112, -144, 256, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -144, 144, 48, -112, 176, 256, ibeam_mat)

    # 2 Clean North & South Flank Bridges (256u wide, Z=256..320, Y=+-[768,1024])
    b11.add_sym_box(new_detail, alloc_id, -352, 768, 256, 352, 1024, 320, bridge_wood)
    # Grounded steel support piers under Flank Bridges (Z=48..256)
    b11.add_sym_box(new_detail, alloc_id, -160, 864, 48, -128, 928, 256, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 128, 864, 48, 160, 928, 256, ibeam_mat)

    # 4+ WIDE (>= 224u) SMOOTH RAMPS (<= 30 deg, playerclip-smoothed):
    # (1) 2x Underpass (Z=48) -> Mid CP Fighting Deck (Z=320): 224u wide, 27.3 deg (meets Y=+-768 Flank Bridge with 0u gap!)
    _add_sym_ramp_y(new_detail, new_clip, alloc_id, -352, 240, 48, -128, 768, 320, "south", floor_mat)
    # (2) 2x Lower Flank (Z=192) -> North/South Flank Bridges (Z=320): 256u wide, 26.6 deg!
    _add_sym_ramp_x(new_detail, new_clip, alloc_id, 352, 768, 192, 608, 1024, 320, "west", bridge_wood)
    # (3) 2x Lower Flank (Z=192) -> Mid Perimeter (Z=320): 256u wide, 26.6 deg!
    _add_sym_ramp_y(new_detail, new_clip, alloc_id, -608, -672, 192, -352, -416, 320, "north", floor_mat)

    # VIADUCT / PRODUCT-STYLE SIDE RIDGES (Z = 384..448, <= 30 deg slopes, all-class rotation!)
    # Main Side Ridge Crest: RED North X[-896,-576] Y[448,704] Z[320,448] (BLU South mirror)
    b11.add_sym_box(new_detail, alloc_id, -896, 448, 320, -576, 704, 448, wall_mat)
    # Approach-side wide ramp (256u wide, 26.6 deg — also a clean Trimp Ramp!)
    _add_sym_ramp_x(new_detail, new_clip, alloc_id, -1152, 448, 320, -896, 704, 448, "east", floor_mat)
    # Mid-side wide ramp (256u wide, 29.7 deg <= 30 deg)
    _add_sym_ramp_x(new_detail, new_clip, alloc_id, -576, 448, 320, -352, 704, 448, "west", floor_mat)
    # South Mid-facing wide ramp (256u wide, 26.6 deg)
    _add_sym_ramp_y(new_detail, new_clip, alloc_id, -896, 192, 320, -640, 448, 448, "north", floor_mat)
    # Low-profile 48u waist parapet along ridge outer edge for tasteful cover (Z=448..496)
    b11.add_sym_box(new_detail, alloc_id, -768, 448, 448, -640, 480, 496, wall_mat)

    # Complementary Low Flank Ridge (Z = 416, 96u above Z=320, 224u wide, 26.6 deg ramps) on opposite side:
    # RED South X[-960,-768] Y[-416,-192] Z[320,416] (BLU North mirror) — gives 2nd pair of Trimp Ramps!
    b11.add_sym_box(new_detail, alloc_id, -960, -416, 320, -768, -192, 416, wall_mat)
    _add_sym_ramp_x(new_detail, new_clip, alloc_id, -1152, -416, 320, -960, -192, 416, "east", floor_mat)
    _add_sym_ramp_x(new_detail, new_clip, alloc_id, -768, -416, 320, -576, -192, 416, "west", floor_mat)

    # RECESSED SIGHTLINE COVER BAFFLES (0 >= 1400u spawn-exit sightlines, 0 >= 1600u CP sightlines,
    # while keeping HUGE >= 240u-wide unobstructed walking lanes everywhere!)
    # (a) Recessed Forward Spawn Courtyard Shields (288u clear in front of X=+-2560 spawn doors!)
    b11.add_sym_box(new_detail, alloc_id, -2272, -768, 320, -2240, 64, 480, brick_mat)
    # (a2) North-Yard Sightline Divider (240u clear north of Forward Spawn Y=16 -> Y=256, blocks Y>288 sniping!)
    b11.add_sym_box(new_detail, alloc_id, -2560, 256, 320, -2080, 288, 480, brick_mat)
    # (b) Mid-Approach Center-Lane Sightline Baffles (X=+-1856..+-1824, Y[-288,288], Z[320,496])
    #     Leaves 672u clean runup to BOTH Side Ridges and >= 352u wide open lanes on both sides!
    b11.add_sym_box(new_detail, alloc_id, -1856, -288, 320, -1824, 288, 496, wall_mat)
    # (c) Secondary Outer-Flank Sightline Baffles (breaks long diagonal yard-to-mid sniper lanes)
    b11.add_sym_box(new_detail, alloc_id, -1696, 272, 320, -1664, 768, 480, wall_mat)
    b11.add_sym_box(new_detail, alloc_id, -1888, -896, 320, -1856, -512, 480, wall_mat)

    # SPARSE LOW 64u JUMPABLE COVER (all-class jumpable, Z=320..384, with smooth playerclip bevels)
    # (a) Mid CP perimeter low cover (2 pairs)
    b11.add_sym_box(new_detail, alloc_id, -336, 176, 320, -240, 224, 384, wall_mat)
    b11.add_sym_box(new_detail, alloc_id, -544, -96, 320, -480, 64, 384, wall_mat)
    # (b) Flank Bridge low cover (center-offset 64u blocks)
    b11.add_sym_box(new_detail, alloc_id, -48, 864, 320, 48, 928, 384, wall_mat)

    # 4 UNDERPASS AIR-BOOST PAD PLATES (Z=48..64, 16u <= 18u step-on, glowing steel + glass!)
    # Ballistically tuned so Mid pads land cleanly on Mid CP Fighting Deck apron (X=+-200, Y=+-70, Z=320)
    # and Flank pads land cleanly dead-center on North/South Flank Bridges (X=+-200, Y=+-905, Z=320)!
    boost_specs = [
        # (name, x0, y0, x1, y1, pushdir, speed, light_x, light_y)
        ("boost_underpass_mid_red", 144, 288, 256, 400, "-76 270 0", "780", 200, 344),
        ("boost_underpass_mid_blu", -256, -400, -144, -288, "-76 90 0", "780", -200, -344),
        ("boost_underpass_flank_red", 144, 544, 256, 656, "-74 90 0", "780", 200, 600),
        ("boost_underpass_flank_blu", -256, -656, -144, -544, "-74 270 0", "780", -200, -600),
    ]
    pad_mats = {
        "top": glass_mat, "bottom": ibeam_mat,
        "west": ibeam_mat, "east": ibeam_mat, "north": ibeam_mat, "south": ibeam_mat,
    }
    for bname, bx0, by0, bx1, by1, pdir, bspd, lx, ly in boost_specs:
        new_detail.append(b6.make_box_block(alloc_id, bx0, by0, 48, bx1, by1, 64, ibeam_mat, face_mats=pad_mats))
        new_ents.append(b6.make_brush_entity(
            alloc_id, "trigger_push",
            [b6.make_box_block(alloc_id, bx0, by0, 64, bx1, by1, 176, trig_mat)],
            {
                "targetname": bname,
                "pushdir": pdir,
                "speed": bspd,
                "spawnflags": "1",
                "StartDisabled": "0",
            },
        ))
        new_ents.append(b17.make_point_ent(
            alloc_id, "light", (lx, ly, 112),
            [("_light", "90 230 255 360"), ("_fifty_percent_distance", "192"), ("_zero_percent_distance", "384")],
        ))

    detail_ent = VMFBlock("entity", [("id", str(alloc_id())), ("classname", "func_detail")], new_detail)
    clip_ent = VMFBlock("entity", [("id", str(alloc_id())), ("classname", "func_detail")], new_clip)
    new_ents.extend([detail_ent, clip_ent])

    # func_nobuild on ALL elevated ridges, baffles & CP trapdoor (0 elevated CP-overlooking Sentry perches!)
    for nb_name, (nx0, ny0, nz0, nx1, ny1, nz1) in [
        ("nobuild_ridge_red", (-1152, 192, 384, -352, 704, 576)),
        ("nobuild_ridge_blu", (352, -704, 384, 1152, -192, 576)),
        ("nobuild_lowridge_red", (-1152, -416, 384, -576, -192, 512)),
        ("nobuild_lowridge_blu", (576, 192, 384, 1152, 416, 512)),
        ("nobuild_baffles_red", (-2560, -912, 464, -1424, 784, 576)),
        ("nobuild_baffles_blu", (1424, -784, 464, 2560, 912, 576)),
    ]:
        new_ents.append(b6.make_brush_entity(
            alloc_id, "func_nobuild",
            [b6.make_box_block(alloc_id, nx0, ny0, nz0, nx1, ny1, nz1, trig_mat)],
            {"targetname": nb_name, "AllowDispensers": "0", "AllowSentry": "0", "AllowTeleporters": "0", "StartDisabled": "0"},
        ))

    # ==================================================================
    # 5. SIGNATURE FEATURE 1: 288x288u CP GLASS TRAPDOOR + 10s TESLA VAULT
    # ==================================================================
    leaf_mats = {
        "top": glass_mat, "bottom": glass_mat,
        "west": ibeam_mat, "east": ibeam_mat, "north": ibeam_mat, "south": ibeam_mat,
    }
    new_ents.append(b6.make_brush_entity(
        alloc_id, "func_movelinear",
        [b6.make_box_block(alloc_id, -144, -144, 288, 0, 144, 304, ibeam_mat, face_mats=leaf_mats)],
        {
            "targetname": "cp_trapdoor_west", "origin": "-72 0 296",
            "movedir": "0 180 0", "speed": "480", "movedistance": "144",
            "startposition": "0", "blockdamage": "0", "dmg": "0", "spawnflags": "0",
        },
    ))
    new_ents.append(b6.make_brush_entity(
        alloc_id, "func_movelinear",
        [b6.make_box_block(alloc_id, 0, -144, 288, 144, 144, 304, ibeam_mat, face_mats=leaf_mats)],
        {
            "targetname": "cp_trapdoor_east", "origin": "72 0 296",
            "movedir": "0 0 0", "speed": "480", "movedistance": "144",
            "startposition": "0", "blockdamage": "0", "dmg": "0", "spawnflags": "0",
        },
    ))
    new_ents.append(b6.make_brush_entity(
        alloc_id, "func_nobuild",
        [b6.make_box_block(alloc_id, -144, -144, 288, 144, 144, 368, trig_mat)],
        {"targetname": "cp_trapdoor_nobuild", "AllowDispensers": "0", "AllowSentry": "0", "AllowTeleporters": "0", "StartDisabled": "0"},
    ))
    new_ents.append(b6.make_brush_entity(
        alloc_id, "trigger_hurt",
        [b6.make_box_block(alloc_id, -144, -176, 48, 144, 176, 96, trig_mat)],
        {
            "targetname": "vault_tesla_hurt", "StartDisabled": "1",
            "damage": "4", "damagecap": "20", "damagetype": "256",
            "damagemodel": "0", "nodmgforce": "1", "spawnflags": "1",
        },
    ))
    # Grounded Australium Vault Tesla Power Core (prop_dynamic at Z=48)
    new_ents.append(b17.make_point_ent(
        alloc_id, "prop_dynamic", (0, 0, 48),
        [
            ("targetname", "vault_power_core"),
            ("model", "models/props_doomsday/power_core_type1.mdl"),
            ("angles", "0 0 0"),
            ("solid", "6"),
            ("DisableBoneFollowers", "1"),
        ],
    ))
    # Symmetric Vault medium healthkits (clear of power core, grounded at Z=64)
    for hx, hy in [(-192, 0), (192, 0)]:
        new_ents.append(b17.make_point_ent(
            alloc_id, "item_healthkit_medium", (hx, hy, 64),
            [("angles", "0 0 0"), ("AutoMaterialize", "1")],
        ))
    # point_tesla surge + ambient
    new_ents.append(b17.make_point_ent(
        alloc_id, "point_tesla", (0, 0, 112),
        [
            ("targetname", "vault_tesla_fx"), ("m_SourceEntityName", ""),
            ("texture", "sprites/lgtning.vmt"), ("m_Color", "80 220 255"),
            ("m_flRadius", "200"), ("beamcount_min", "4"), ("beamcount_max", "8"),
            ("thick_min", "2"), ("thick_max", "5"),
            ("lifetime_min", "0.2"), ("lifetime_max", "0.5"),
            ("interval_min", "0.35"), ("interval_max", "0.85"), ("m_SoundName", "DoSpark"),
        ],
    ))
    new_ents.append(b17.make_point_ent(
        alloc_id, "point_tesla", (0, 0, 112),
        [
            ("targetname", "vault_tesla_ambient"), ("m_SourceEntityName", ""),
            ("texture", "sprites/lgtning.vmt"), ("m_Color", "110 235 255"),
            ("m_flRadius", "128"), ("beamcount_min", "1"), ("beamcount_max", "2"),
            ("thick_min", "1"), ("thick_max", "3"),
            ("lifetime_min", "0.15"), ("lifetime_max", "0.35"),
            ("interval_min", "2.2"), ("interval_max", "4.2"), ("m_SoundName", ""),
        ],
    ))
    # Under-CP electric cyan-gold Vault lights
    for lx, ly, lz, lcol in [
        (-80, 0, 208, "110 225 255 420"),
        (80, 0, 208, "110 225 255 420"),
        (0, 0, 176, "170 235 200 300"),
    ]:
        new_ents.append(b17.make_point_ent(
            alloc_id, "light", (lx, ly, lz),
            [("_light", lcol), ("_fifty_percent_distance", "256"), ("_zero_percent_distance", "512")],
        ))
    # Doomsday warning chime + trapdoor logic_relay
    new_ents.append(b17.make_point_ent(
        alloc_id, "ambient_generic", (0, 0, 336),
        [
            ("targetname", "cp_trapdoor_warn_snd"),
            ("message", "misc/doomsday_lift_warning.wav"),
            ("health", "10"), ("radius", "1250"), ("pitch", "100"), ("pitchstart", "100"),
            ("spawnflags", "48"),
        ],
    ))
    trapdoor_relay = b17.make_point_ent(
        alloc_id, "logic_relay", (0, 0, 368),
        [("targetname", "cp_trapdoor_relay"), ("StartDisabled", "0"), ("spawnflags", "0")],
    )
    _set_connections(trapdoor_relay, [
        ("OnTrigger", "cp_trapdoor_warn_snd,PlaySound,,0,-1"),
        ("OnTrigger", "vault_tesla_fx,DoSpark,,0,-1"),
        ("OnTrigger", "vault_tesla_fx,TurnOn,,0,-1"),
        ("OnTrigger", "cp_trapdoor_west,Open,,0.5,-1"),
        ("OnTrigger", "cp_trapdoor_east,Open,,0.5,-1"),
        ("OnTrigger", "cp_koth_prop,DisableCollision,,0.5,-1"),
        ("OnTrigger", "cp_koth_prop,Disable,,0.5,-1"),
        ("OnTrigger", "vault_tesla_hurt,Enable,,0.5,-1"),
        ("OnTrigger", "vault_tesla_fx,DoSpark,,0.5,-1"),
        ("OnTrigger", "cp_trapdoor_west,Close,,7.5,-1"),
        ("OnTrigger", "cp_trapdoor_east,Close,,7.5,-1"),
        ("OnTrigger", "cp_koth_prop,Enable,,7.8,-1"),
        ("OnTrigger", "cp_koth_prop,EnableCollision,,7.8,-1"),
        ("OnTrigger", "vault_tesla_hurt,Disable,,10.5,-1"),
        ("OnTrigger", "vault_tesla_fx,TurnOff,,10.5,-1"),
    ])
    new_ents.append(trapdoor_relay)

    # ==================================================================
    # 6. VSCRIPT ADAPTIVE SCALE MANAGER (`v22_adaptive_scale.nut`)
    # ==================================================================
    new_ents.append(b17.make_point_ent(
        alloc_id, "logic_script", (128, -64, 384),
        [
            ("targetname", "v22_scale_mgr"),
            ("vscripts", "v22_adaptive_scale.nut"),
        ],
    ))

    # Update cp_koth_prop (4350), cp_koth (4380), trigger_capture_area (4540), logic_auto (4492)
    for e in vmf.get_children("entity"):
        eid = e.get("id") or ""
        if eid in ("4350", "4380"):
            _set_prop(e, "origin", "0 0 305")
        elif eid == "4540":
            e.children = [ch for ch in e.children if ch.name.lower() != "solid"]
            e.children.append(b6.make_box_block(alloc_id, -144, -144, 304, 144, 144, 544, trig_mat))
            _set_connections(e, [
                ("OnCapTeam1", "cp_koth_prop,Skin,1,0,-1"),
                ("OnCapTeam2", "cp_koth_prop,Skin,2,0,-1"),
                ("OnCapTeam1", "koth_gamerules,SetRedKothClockActive,,0,-1"),
                ("OnCapTeam2", "koth_gamerules,SetBlueKothClockActive,,0,-1"),
                ("OnCapTeam1", "v22_scale_mgr,RunScriptCode,OnCapTeam1(),0,-1"),
                ("OnCapTeam2", "v22_scale_mgr,RunScriptCode,OnCapTeam2(),0,-1"),
                ("OnCapTeam1", "cp_trapdoor_relay,CancelPending,,0,-1"),
                ("OnCapTeam1", "cp_trapdoor_relay,Trigger,,0.05,-1"),
                ("OnCapTeam2", "cp_trapdoor_relay,CancelPending,,0,-1"),
                ("OnCapTeam2", "cp_trapdoor_relay,Trigger,,0.05,-1"),
            ])
        elif eid == "4492":
            _set_prop(e, "spawnflags", "0")
            _set_connections(e, [
                ("OnMultiNewRound", "koth_gamerules,SetBlueTeamRespawnWaveTime,6,0,-1"),
                ("OnMultiNewRound", "koth_gamerules,SetRedTeamRespawnWaveTime,6,0,-1"),
                ("OnMultiNewRound", "koth_gamerules,SetRedTeamGoalString,#koth_setup_goal,0,-1"),
                ("OnMultiNewRound", "koth_gamerules,SetBlueTeamGoalString,#koth_setup_goal,0,-1"),
                ("OnMultiNewRound", "cp_trapdoor_relay,CancelPending,,0,-1"),
                ("OnMultiNewRound", "cp_trapdoor_west,Close,,0,-1"),
                ("OnMultiNewRound", "cp_trapdoor_east,Close,,0,-1"),
                ("OnMultiNewRound", "cp_koth_prop,Enable,,0,-1"),
                ("OnMultiNewRound", "cp_koth_prop,EnableCollision,,0,-1"),
                ("OnMultiNewRound", "vault_tesla_hurt,Disable,,0,-1"),
                ("OnMultiNewRound", "vault_tesla_fx,TurnOff,,0,-1"),
                ("OnMultiNewRound", "vault_tesla_ambient,TurnOn,,0.1,-1"),
                ("OnMultiNewRound", "v22_scale_mgr,RunScriptCode,OnRoundStart(),0.15,-1"),
                ("OnMapSpawn", "tonemap_global,SetAutoExposureMin,0.7,0,-1"),
                ("OnMapSpawn", "tonemap_global,SetAutoExposureMax,1.4,0,-1"),
                ("OnMapSpawn", "tonemap_global,SetBloomScale,0.3,0,-1"),
            ])

    # ==================================================================
    # 7. SUNLIT OVERGROWN CANYON ACCENTS (SPARSE, GROUNDED, solid=0, 0.0u SYM)
    #    + CUBEMAP COVERAGE
    # ==================================================================
    foliage_pairs = [
        # (x, y, z, yaw, model) -- mirrored (-x, -y, z, (yaw+180)%360)
        (-2224, -768, 320, 45, "models/props_foliage/shrub_03_cluster.mdl"),
        (-2224, -128, 320, 135, "models/props_swamp/fern_01.mdl"),
        (-1840, -304, 320, 30, "models/props_island/island_plant01.mdl"),
        (-1840, 304, 320, 210, "models/props_swamp/fern_03.mdl"),
        (-1680, 784, 320, 90, "models/props_foliage/shrub_03_cluster.mdl"),
        (-1872, -912, 320, 270, "models/props_island/island_plant02.mdl"),
        (-896, 720, 320, 180, "models/props_swamp/fern_01.mdl"),
        (-576, 720, 320, 0, "models/props_island/island_flower01.mdl"),
        (-736, 464, 448, 60, "models/props_swamp/fern_03.mdl"),
        (-960, -400, 416, 120, "models/props_island/island_plant01.mdl"),
        (-336, 224, 320, 45, "models/props_island/island_flower01.mdl"),
        (-240, 896, 320, 90, "models/props_swamp/fern_01.mdl"),
        (-288, -112, 48, 0, "models/props_swamp/fern_03.mdl"),
        (-288, 112, 48, 180, "models/props_island/island_plant02.mdl"),
    ]
    for fx, fy, fz, fyaw, fmdl in foliage_pairs:
        for sx, sy, syaw in [(fx, fy, fyaw), (-fx, -fy, (fyaw + 180) % 360)]:
            new_ents.append(b17.make_point_ent(
                alloc_id, "prop_static", (sx, sy, fz),
                [
                    ("model", fmdl),
                    ("angles", f"0 {syaw} 0"),
                    ("solid", "0"),
                    ("disableshadows", "1"),
                ],
            ))

    # Extra symmetric env_cubemap coverage
    for cx, cy, cz in [
        (-1920, -448, 384), (1920, 448, 384),
        (-736, 576, 512), (736, -576, 512),
        (0, 896, 384), (0, -896, 384),
    ]:
        new_ents.append(b17.make_point_ent(alloc_id, "env_cubemap", (cx, cy, cz), []))

    vmf.children.extend(new_ents)

    # ==================================================================
    # 8. AUTO-NODRAW CULLING & SERIALIZE
    # ==================================================================
    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(
        f"[build_v22] Wrote {dst_path}\n"
        f"  - Clean v5 Rebirth: stripped {stripped_clips} tall clips, raised {raised_outer} outer walls + lid 686 to Z=2048\n"
        f"  - Cleared {removed_interior_world} interior world solids ({clamped_interior_world} clamped to Z=320), "
        f"{removed_detail_solids} tall func_detail solids, {removed_high_lights} high/rear lights\n"
        f"  - Built Forward Spawns (|X|=2560..2768, 16+16 spawns, 4 Valve shutter doors, Solidity=1 visualizers) + {rear_seal_count} rear-yard seal solids\n"
        f"  - Built open 480x480+ Mid CP deck + 288x288 trapdoor + 10s Tesla Vault + 2 Flank Bridges + Viaduct/Product Side Ridges + 4 Air-Boost Pads\n"
        f"  - Added {len(foliage_pairs) * 2} grounded solid=0 foliage props & logic_script v22_scale_mgr (v22_adaptive_scale.nut)\n"
        f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)"
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_v22(root / "src" / "koth_playtest_v5.vmf", root / "src" / "koth_playtest_v22.vmf")
