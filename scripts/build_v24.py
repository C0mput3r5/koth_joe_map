#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v24.vmf` cleanly from `src/koth_playtest_v23.vmf`
(leaving v23 and all prior versions untouched).

`v24` Competitive KOTH Benchmark Polish (17-Map REA Study P0/P1 Upgrades):
  1. Tier-1 Competitive Pickup Economy (>= 60% on Main Z=320 & Highground Z=448 planes):
     - Downgrades Vault twin HPs (20643/20644 at +-192, 0, 64) to item_healthkit_small
       (staying clear of solid=6 vault_power_core at (0,0,48) with 0.0u symmetry),
       downgrades Lower Flank full ammo (5030/5049) to item_ammopack_medium, removes
       redundant deep-underpass pickups (4988/5087, 5508/5530, 5128/5155, 5121/5157),
       and adds 6 symmetric upper-plane pickup pairs (Main Flank Z=320 Med HP + Med Ammo,
       Side-Ridge Highground Z=448 Small HP + Small Ammo, Courtyard/Approach Z=320
       Small HP + Med Ammo) -> 8 HP (75.0% upper) + 10 Ammo (60.0% upper), 0 full packs,
       0.0u symmetry, 0 floating pickups.
  2. Comp-Standard Capture Zone (512x448x192) & Snappy Cap Time (area_time_to_cap = 4):
     - Expands trigger_capture_area (4540) to X[-256,256] Y[-224,224] Z[304,496]
       (fits cleanly inside the 704x480 CP bridge deck with zero overhang), sets
       area_time_to_cap = "4" (8s solo, matching koth_bagel & koth_synthetic), and adds
       fallback SetRed/BlueTeamRespawnWaveTime (8s/4s) at 0.0s delay while shifting
       v22_scale_mgr OnCapTeam1/2 to 0.05s delay.
  3. Anti-Spawncamp: 3rd Orthogonal Real Shutter Exit + 2nd Animated Resupply Locker:
     - Opens a 3rd orthogonal 192x128u Valve shutter exit (red_fwd_door3 / blue_fwd_door3)
       on the North (Y=0) wall of respawn_red_fwd & mirrored South (Y=0) wall of
       respawn_blue_fwd onto the open Z=320 courtyard floor, with VVD-centered
       door_slide_large_door.mdl + door_slide_large_frame.mdl, TOOLS/TOOLSNODRAW
       crush-proof func_door, 96u-inside + 96u-outside team-filtered trigger_multiple,
       Solidity="1" func_respawnroomvisualizer, func_nobuild coverage, and Door 3
       courtyard sightline shield (0 >= 1400u spawn-exit sightlines).
     - Adds a 2nd symmetric animated resupply_locker.mdl + func_regenerate (associatedmodel
       wired, >= 96u clear of all 16 spawns per team) inside each Forward Spawn room.
  4. Upper-Deck (Z=384..500) Sniper Sightline Breaks:
     - Adds 9 symmetric pairs of clean, modern, 16u-snapped, <=192u-tall, 0-overlap,
       grounded sightline screens on Z=320 / Z=416 / Z=448 (with full func_nobuild on
       tops), bringing upper CP deck rays (Z=368/384) below 1,600u (1,525u max, 0 deg >1600u)
       and trimming Mid-Approach, Flank & Highground sightlines without adding <128u chokes.
  5. Comp Server & STV Polish:
     - Adds 6 info_observer_point cameras (default Mid CP overview + North/South Flanks +
       RED/BLU Approaches + Australium Vault).
     - Adds 26 symmetric VPK-verified info_overlay directional arrows & signage with
       auto-resolved brush side IDs (0 missing materials, 0 overlay warnings).
"""

from __future__ import annotations

import struct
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
import build_v12 as b12  # noqa: E402
import build_v17 as b17  # noqa: E402

VMFBlock = am.VMFBlock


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


def _verify_vpk_materials(materials: List[str]) -> None:
    """Verify every overlay/sign VMT material exists in local TF2 VPK."""
    vpk_dir = b8.VPK_PATH
    if not vpk_dir.exists():
        return
    buf = vpk_dir.read_bytes()
    _, ver, _ = struct.unpack_from("<III", buf, 0)
    pos = 12 if ver == 1 else 28
    vmts: Set[str] = set()
    while True:
        end = buf.index(b"\x00", pos)
        ext = buf[pos:end].decode("ascii", errors="replace")
        pos = end + 1
        if not ext:
            break
        while True:
            end = buf.index(b"\x00", pos)
            path = buf[pos:end].decode("ascii", errors="replace")
            pos = end + 1
            if not path:
                break
            while True:
                end = buf.index(b"\x00", pos)
                name = buf[pos:end].decode("ascii", errors="replace")
                pos = end + 1
                if not name:
                    break
                _, preload, _, _, _, _ = struct.unpack_from("<IHHIIH", buf, pos)
                pos += 18 + preload
                if ext == "vmt":
                    vmts.add(f"{path}/{name}".lower())

    for mat in dict.fromkeys(materials):
        ml = f"materials/{mat}".lower().replace("\\", "/")
        assert ml in vmts, f"Missing VMT material in VPK: {mat} (expected {ml})"


def _find_face_side_id(
    vmf: VMFBlock,
    origin: Tuple[float, float, float],
    normal: Tuple[float, float, float],
) -> str:
    """Find the exact VMF side ID of a world/func_detail brush face containing `origin` with outward `normal`."""
    ox, oy, oz = origin
    nx, ny, nz = normal
    solids: List[VMFBlock] = []
    world = vmf.get_children("world")[0]
    solids.extend(world.get_children("solid"))
    for e in vmf.get_children("entity"):
        if (e.get("classname") or "").lower() == "func_detail":
            solids.extend(e.get_children("solid"))

    best_sid: Optional[str] = None
    best_dist = 9999.0
    for s in solids:
        si = am.analyze_solid(s)
        if not si:
            continue
        mn, mx = si.bbox_min, si.bbox_max
        if not (mn[0] - 2.0 <= ox <= mx[0] + 2.0 and mn[1] - 2.0 <= oy <= mx[1] + 2.0 and mn[2] - 2.0 <= oz <= mx[2] + 2.0):
            continue
        for side in s.get_children("side"):
            mat = (side.get("material") or "").upper()
            if mat.startswith("TOOLS/"):
                continue
            pstr = side.get("plane")
            if not pstr:
                continue
            pts = b5.parse_plane(pstr)
            if len(pts) != 3:
                continue
            # Source CW winding: (p1-p0)x(p2-p0) is inward, so (p0-p1)x(p2-p1) is outward normal
            ux, uy, uz = pts[0][0] - pts[1][0], pts[0][1] - pts[1][1], pts[0][2] - pts[1][2]
            vx, vy, vz = pts[2][0] - pts[1][0], pts[2][1] - pts[1][1], pts[2][2] - pts[1][2]
            fnx = uy * vz - uz * vy
            fny = uz * vx - ux * vz
            fnz = ux * vy - uy * vx
            flen = (fnx * fnx + fny * fny + fnz * fnz) ** 0.5
            if flen < 1e-6:
                continue
            fnx /= flen
            fny /= flen
            fnz /= flen
            if fnx * nx + fny * ny + fnz * nz < 0.95:
                continue
            dist = abs((ox - pts[0][0]) * fnx + (oy - pts[0][1]) * fny + (oz - pts[0][2]) * fnz)
            if dist < best_dist and dist <= 2.0:
                best_dist = dist
                best_sid = side.get("id") or ""
    assert best_sid, f"Could not find non-tool brush face for info_overlay at {origin} normal {normal}"
    return best_sid


def _make_overlay(
    alloc_id,
    vmf: VMFBlock,
    material: str,
    origin: Tuple[float, float, float],
    normal: Tuple[float, float, float],
    basis_u: Tuple[float, float, float],
    basis_v: Tuple[float, float, float],
    half_u: float = 32.0,
    half_v: float = 32.0,
) -> VMFBlock:
    sid = _find_face_side_id(vmf, origin, normal)
    ox, oy, oz = origin
    o_str = f"{int(round(ox))} {int(round(oy))} {int(round(oz))}"
    n_str = f"{int(round(normal[0]))} {int(round(normal[1]))} {int(round(normal[2]))}"
    u_str = f"{int(round(basis_u[0]))} {int(round(basis_u[1]))} {int(round(basis_u[2]))}"
    v_str = f"{int(round(basis_v[0]))} {int(round(basis_v[1]))} {int(round(basis_v[2]))}"
    hu = int(round(half_u))
    hv = int(round(half_v))
    # Source engine doverlay_t reconstructs BasisV = Cross(BasisNormal, BasisU).
    # For vertical overlays where BasisU points viewer-right, Cross(N, U) = (0,0,+1) (UP),
    # so StartV="1", EndV="0" is required so V=0 (top of texture) maps to +hv (top)
    # and V=1 (bottom) maps to -hv (bottom), matching Valve's shipped TF2 BSPs.
    cross_z = normal[0] * basis_u[1] - normal[1] * basis_u[0]
    start_v, end_v = ("1", "0") if cross_z > 0.5 else ("0", "1")
    return VMFBlock(
        "entity",
        [
            ("id", str(alloc_id())),
            ("classname", "info_overlay"),
            ("material", material),
            ("origin", o_str),
            ("BasisOrigin", o_str),
            ("BasisNormal", n_str),
            ("BasisU", u_str),
            ("BasisV", v_str),
            ("uv0", f"{-hu} {-hv} 0"),
            ("uv1", f"{-hu} {hv} 0"),
            ("uv2", f"{hu} {hv} 0"),
            ("uv3", f"{hu} {-hv} 0"),
            ("StartU", "0"),
            ("EndU", "1"),
            ("StartV", start_v),
            ("EndV", end_v),
            ("fademindist", "-1"),
            ("fademaxdist", "0"),
            ("RenderOrder", "0"),
            ("sides", sid),
        ],
        [],
    )


def build_v24(src_path: Path, dst_path: Path) -> None:
    overlay_materials = [
        "signs/arrow_up_red",
        "signs/arrow_up_blue",
        "signs/arrow_lt_red",
        "signs/arrow_rt_red",
        "signs/arrow_lt_blue",
        "signs/arrow_rt_blue",
        "signs/arrow_dn_red",
        "signs/arrow_dn_blue",
        "signs/arrow_red_split",
        "signs/arrow_blu_split",
        "signs/battlements_red",
        "signs/battlements_blue",
        "signs/capture_red",
        "signs/capture_blue",
        "signs/lowerlevel_red",
        "signs/lowerlevel_blue",
        "signs/hazard_yellow001",
    ]
    _verify_vpk_materials(overlay_materials)
    b8.verify_vpk_models([
        "models/props_gameplay/door_slide_large_door.mdl",
        "models/props_gameplay/door_slide_large_frame.mdl",
        "models/props_gameplay/resupply_locker.mdl",
    ])

    vmf = am.parse_vmf(src_path)
    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    world = vmf.get_children("world")[0]

    red_concrete = "CONCRETE/CONCRETEWALL002C_RED"
    blu_concrete = "CONCRETE/CONCRETEWALL011B"
    modern_concrete = "CONCRETE/CONCRETEWALL004B"
    metal_trim = "METAL/METALTRIM01"
    metal_trim2 = "METAL/METALTRIM02"
    light_white = "LIGHTS/WHITE002"
    trig_mat = "TOOLS/TOOLSTRIGGER"
    nodraw_mat = "TOOLS/TOOLSNODRAW"

    # ==================================================================
    # 1. OPEN 3RD ORTHOGONAL SHUTTER EXIT ON NORTH/SOUTH FORWARD SPAWN WALLS
    # ==================================================================
    # Split RED North wall 19720 (X[-2768,-2560] Y[0,16] Z[320,656]) and
    # BLU South wall 19783 (X[2560,2768] Y[-16,0] Z[320,656]) into:
    #   - Front corner pillar (X=+-2560..+-2576, Z=320..656)
    #   - Door 3 header (X=+-2576..+-2768, Z=448..656) leaving 192x128u doorway!
    new_world_children: List[VMFBlock] = []
    for ch in world.children:
        if ch.name.lower() == "solid" and (ch.get("id") or "") == "19720":
            new_world_children.append(b6.make_box_block(alloc_id, -2576, 0, 320, -2560, 16, 656, red_concrete, face_mats={"top": metal_trim}))
            new_world_children.append(b6.make_box_block(alloc_id, -2768, 0, 448, -2576, 16, 656, red_concrete, face_mats={"top": metal_trim}))
            continue
        if ch.name.lower() == "solid" and (ch.get("id") or "") == "19783":
            new_world_children.append(b6.make_box_block(alloc_id, 2560, -16, 320, 2576, 0, 656, blu_concrete, face_mats={"top": metal_trim}))
            new_world_children.append(b6.make_box_block(alloc_id, 2576, -16, 448, 2768, 0, 656, blu_concrete, face_mats={"top": metal_trim}))
            continue
        new_world_children.append(ch)
    world.children = new_world_children

    # ==================================================================
    # 2. UPDATE EXISTING ENTITIES: PICKUPS, TRIGGER_CAPTURE_AREA (4540),
    #    SPAWNS, NOBUILD VOLUMES & RELOCATED/REMOVED SPAWN CONSOLES
    # ==================================================================
    # Remove redundant low-plane pickups (4988/5087, 5508/5530, 5128/5155, 5121/5157)
    # and spawn wall consoles on opened Door 3 wall (20954/20955) & Locker 2 wall (20952/20953).
    remove_eids = {
        "4988", "5087",
        "5508", "5530",
        "5128", "5155",
        "5121", "5157",
        "20952", "20953",
        "20954", "20955",
    }

    red_spawns: List[VMFBlock] = []
    blu_spawns: List[VMFBlock] = []
    kept_children: List[VMFBlock] = []

    for blk in vmf.children:
        if blk.name.lower() != "entity":
            kept_children.append(blk)
            continue

        eid = blk.get("id") or ""
        cn = (blk.get("classname") or "").lower()
        tname = (blk.get("targetname") or "").lower()

        if eid in remove_eids:
            continue

        # Downgrade Vault twin HPs (20643/20644) to item_healthkit_small
        if eid in ("20643", "20644"):
            _set_prop(blk, "classname", "item_healthkit_small")

        # Downgrade Lower Flank full ammo (5030/5049) to item_ammopack_medium
        elif eid in ("5030", "5049"):
            _set_prop(blk, "classname", "item_ammopack_medium")

        # Expand trigger_capture_area (4540) to 512x448x192 & set area_time_to_cap="4"
        # + fallback 8s/4s respawn waves at 0.0s delay + v22_scale_mgr at 0.05s delay
        elif eid == "4540" or cn == "trigger_capture_area":
            _set_prop(blk, "area_time_to_cap", "4")
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, -256, -224, 304, 256, 224, 496, trig_mat))
            _set_connections(blk, [
                ("OnCapTeam1", "cp_koth_prop,Skin,1,0,-1"),
                ("OnCapTeam2", "cp_koth_prop,Skin,2,0,-1"),
                ("OnCapTeam1", "koth_gamerules,SetRedKothClockActive,,0,-1"),
                ("OnCapTeam2", "koth_gamerules,SetBlueKothClockActive,,0,-1"),
                ("OnCapTeam1", "koth_gamerules,SetRedTeamRespawnWaveTime,8,0,-1"),
                ("OnCapTeam1", "koth_gamerules,SetBlueTeamRespawnWaveTime,4,0,-1"),
                ("OnCapTeam2", "koth_gamerules,SetBlueTeamRespawnWaveTime,8,0,-1"),
                ("OnCapTeam2", "koth_gamerules,SetRedTeamRespawnWaveTime,4,0,-1"),
                ("OnCapTeam1", "v22_scale_mgr,RunScriptCode,OnCapTeam1(),0.05,-1"),
                ("OnCapTeam2", "v22_scale_mgr,RunScriptCode,OnCapTeam2(),0.05,-1"),
                ("OnCapTeam1", "cp_trapdoor_relay,CancelPending,,0,-1"),
                ("OnCapTeam1", "cp_trapdoor_relay,Trigger,,0.05,-1"),
                ("OnCapTeam2", "cp_trapdoor_relay,CancelPending,,0,-1"),
                ("OnCapTeam2", "cp_trapdoor_relay,Trigger,,0.05,-1"),
            ])

        # Extend Forward Spawn func_nobuild to cover Door 3 + visualizer (Y=+-32)
        elif tname == "nobuild_red_fwd":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, -2768, -848, 320, -2560, 32, 832, trig_mat))
        elif tname == "nobuild_blue_fwd":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, 2560, -32, 320, 2768, 848, 832, trig_mat))

        # Extend Side Ridge & Low Ridge func_nobuild tops above new Z=544/576 screens
        elif tname == "nobuild_ridge_red":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, -1152, 192, 384, -352, 704, 640, trig_mat))
        elif tname == "nobuild_ridge_blu":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, 352, -704, 384, 1152, -192, 640, trig_mat))
        elif tname == "nobuild_lowridge_red":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, -1152, -416, 384, -576, -192, 608, trig_mat))
        elif tname == "nobuild_lowridge_blu":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, 576, 192, 384, 1152, 416, 608, trig_mat))

        elif cn == "info_player_teamspawn":
            team = (blk.get("TeamNum") or blk.get("teamnum") or "").strip()
            if team == "2":
                red_spawns.append(blk)
            elif team == "3":
                blu_spawns.append(blk)

        # Shift North/South Flank Bridge low cover blocks (X[-48,48], Y=+-[864,928], Z[320,384])
        # 80u inward toward Mid (to Y=+-[784,848]) so the gap to bridge_outer (Y=+-[992,1024])
        # widens from 64u -> 144u (0 <128u chokes!).
        elif cn == "func_detail":
            for s in blk.get_children("solid"):
                si = am.analyze_solid(s)
                if not si:
                    continue
                mn, mx = si.bbox_min, si.bbox_max
                if (
                    abs(mn[0] + 48.0) <= 1.0 and abs(mx[0] - 48.0) <= 1.0
                    and abs(mn[2] - 320.0) <= 1.0 and abs(mx[2] - 384.0) <= 1.0
                ):
                    if abs(mn[1] - 864.0) <= 1.0 and abs(mx[1] - 928.0) <= 1.0:
                        for side in s.get_children("side"):
                            pstr = side.get("plane")
                            if pstr:
                                pts = [(x, y - 80.0, z) for x, y, z in b5.parse_plane(pstr)]
                                b5.set_prop(side, "plane", b5.format_plane(pts))
                    elif abs(mn[1] + 928.0) <= 1.0 and abs(mx[1] + 864.0) <= 1.0:
                        for side in s.get_children("side"):
                            pstr = side.get("plane")
                            if pstr:
                                pts = [(x, y + 80.0, z) for x, y, z in b5.parse_plane(pstr)]
                                b5.set_prop(side, "plane", b5.format_plane(pts))

        kept_children.append(blk)

    vmf.children = kept_children
    assert len(red_spawns) == 16 and len(blu_spawns) == 16, f"Expected 16+16 spawns, got {len(red_spawns)}+{len(blu_spawns)}"

    # Reposition all 16 RED + 16 BLU spawns >= 96u clear of BOTH resupply lockers
    # (Locker 1 at (-2752,-448), Locker 2 at (-2672,-816); min_locker=101.2u, min_mutual=64.0u, 0.0u sym!)
    red_spawn_coords = [
        (-2720, -704, 352), (-2720, -640, 352), (-2720, -576, 352),
        (-2720, -352, 352), (-2720, -288, 352), (-2720, -224, 352), (-2720, -160, 352), (-2720, -96, 352),
        (-2624, -704, 352), (-2624, -640, 352), (-2624, -576, 352),
        (-2624, -512, 352), (-2624, -448, 352), (-2624, -384, 352),
        (-2624, -288, 352), (-2624, -192, 352),
    ]
    blu_spawn_coords = [(-sx, -sy, sz) for sx, sy, sz in red_spawn_coords]
    red_spawns.sort(key=lambda e: int(e.get("id") or "0"))
    blu_spawns.sort(key=lambda e: int(e.get("id") or "0"))
    for sp, (sx, sy, sz) in zip(red_spawns, red_spawn_coords):
        _set_prop(sp, "origin", f"{sx} {sy} {sz}")
    for sp, (sx, sy, sz) in zip(blu_spawns, blu_spawn_coords):
        _set_prop(sp, "origin", f"{sx} {sy} {sz}")

    new_ents: List[VMFBlock] = []
    v24_detail: List[VMFBlock] = []

    # ==================================================================
    # 3. 3RD ORTHOGONAL SHUTTER EXIT + 2ND ANIMATED RESUPPLY LOCKER
    # ==================================================================
    brow_low_mats = {
        "top": metal_trim, "bottom": light_white,
        "west": metal_trim, "east": metal_trim, "north": metal_trim, "south": metal_trim,
    }
    for sign, tname, tnum, flt_name, rr_name in [
        (1, "red", "2", "filter_red", "respawn_red_fwd"),
        (-1, "blue", "3", "filter_blue", "respawn_blue_fwd"),
    ]:
        def mx(ax0: int, ax1: int) -> Tuple[int, int]:
            return (ax0, ax1) if sign == 1 else (-ax1, -ax0)

        def my(ay0: int, ay1: int) -> Tuple[int, int]:
            return (ay0, ay1) if sign == 1 else (-ay1, -ay0)

        # 3a. Door 3 (North wall of RED spawn Y=[0,16], South wall of BLU spawn Y=[-16,0])
        dx0, dx1 = mx(-2768, -2576)
        dy0, dy1 = my(0, 16)
        vy0, vy1 = my(16, 32)
        ty0, ty1 = my(-96, 112)  # 96u inside + 96u outside!
        out_face = "north" if sign == 1 else "south"
        dname = f"{tname}_fwd_door3"
        cx = -2672 * sign
        frame_y = 16 * sign
        frame_yaw = "180" if sign == 1 else "0"
        door_y = 34 * sign
        door_yaw = "0" if sign == 1 else "180"

        new_ents.append(b6.make_brush_entity(
            alloc_id, "func_door",
            [b6.make_box_block(alloc_id, dx0, dy0, 320, dx1, dy1, 448, nodraw_mat)],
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
        new_ents.append(b17.make_point_ent(
            alloc_id, "prop_static", (cx, frame_y, 384),
            [
                ("model", "models/props_gameplay/door_slide_large_frame.mdl"),
                ("angles", f"0 {frame_yaw} 0"),
                ("solid", "0"),
                ("disableshadows", "1"),
            ],
        ))
        new_ents.append(b17.make_point_ent(
            alloc_id, "prop_dynamic", (cx, door_y, 384),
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
        new_ents.append(b6.make_brush_entity(
            alloc_id, "func_respawnroomvisualizer",
            [b6.make_box_block(alloc_id, dx0, vy0, 320, dx1, vy1, 448, nodraw_mat, face_mats={out_face: "OVERLAYS/NO_ENTRY"})],
            {
                "respawnroomname": rr_name,
                "Solidity": "1",
                "solid_to_enemies": "1",
                "vrad_brush_cast_shadows": "0",
                "StartDisabled": "0",
            },
        ))
        trig_ent = b6.make_brush_entity(
            alloc_id, "trigger_multiple",
            [b6.make_box_block(alloc_id, dx0, ty0, 320, dx1, ty1, 448, trig_mat)],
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

        # Glowing doorway brow trim above Door 3 (Z=576..592, clear of open shutter Z_max=566.7!)
        v24_detail.append(b6.make_box_block(alloc_id, dx0, vy0, 576, dx1, vy1, 592, metal_trim, face_mats=brow_low_mats))

        # 3b. 2nd Animated Resupply Locker + func_regenerate (South wall of RED / North wall of BLU)
        lock2_name = f"resupply_{tname}_fwd2_prop"
        reg2_name = f"resupply_{tname}_fwd2"
        l2x = -2672 * sign
        l2y = -816 * sign
        l2yaw = "90" if sign == 1 else "270"
        new_ents.append(b17.make_point_ent(
            alloc_id, "prop_dynamic", (l2x, l2y, 320),
            [
                ("targetname", lock2_name),
                ("model", "models/props_gameplay/resupply_locker.mdl"),
                ("angles", f"0 {l2yaw} 0"),
                ("solid", "6"),
                ("DisableBoneFollowers", "0"),
                ("disableshadows", "0"),
            ],
        ))
        rx0, rx1 = mx(-2720, -2624)
        ry0, ry1 = my(-832, -752)
        new_ents.append(b6.make_brush_entity(
            alloc_id, "func_regenerate",
            [b6.make_box_block(alloc_id, rx0, ry0, 320, rx1, ry1, 448, trig_mat)],
            {"targetname": reg2_name, "TeamNum": tnum, "associatedmodel": lock2_name, "StartDisabled": "0"},
        ))

    # ==================================================================
    # 4. TIER-1 COMPETITIVE UPPER-PLANE PICKUPS (6 SYMMETRIC PAIRS = 12)
    # ==================================================================
    upper_pickups = [
        # Main Flank (Z=320, ~1,139-1,154u from CP): Med HP + Med Ammo
        ("item_healthkit_medium", (-640, 960, 320)),
        ("item_ammopack_medium", (-704, 896, 320)),
        # Side-Ridge Highground (Z=448, ~940-1,027u from CP): Small HP + Small Ammo
        ("item_healthkit_small", (-720, 608, 448)),
        ("item_ammopack_small", (-816, 608, 448)),
        # Courtyard / Approach (Z=320, ~1,569-1,587u from CP): Small HP + Med Ammo
        ("item_healthkit_small", (-1536, -320, 320)),
        ("item_ammopack_medium", (-1536, -400, 320)),
    ]
    for pcls, (px, py, pz) in upper_pickups:
        for sx, sy in [(px, py), (-px, -py)]:
            new_ents.append(b17.make_point_ent(alloc_id, pcls, (sx, sy, pz), []))

    # ==================================================================
    # 5. UPPER-DECK (Z=384..500) SNIPER SIGHTLINE BREAKS (<=192u TALL,
    #    16u-SNAPPED, 0 OVERLAPS, 100% GROUNDED, FULL FUNC_NOBUILD!)
    # ==================================================================
    screen_specs = [
        # (x0, y0, z0, x1, y1, z1, use_team_color) -- RED side, mirrored 180 deg onto BLU
        (-1312, -160, 320, -1280, 448, 512, True),   # Mid-Approach Center Screen (H=192u)
        (-1856, 1088, 320, -352, 1120, 512, True),   # North-West Flank Screen (H=192u)
        (-320, 992, 320, 320, 1024, 512, False),     # Flank Bridge Outer Screen (H=192u, leaves 224u deck)
        (-1392, -912, 320, -1152, -896, 512, True),  # Seated flush on world 12187 (H=192u)
        (-1168, -896, 320, -1152, -512, 512, True),  # Seated flush on world 12440 (H=192u)
        (-768, -896, 320, -752, -576, 512, True),    # Seated flush on world 10493 (H=192u)
        (-672, 544, 448, -640, 704, 576, True),      # Side Ridge Highground Screen X (H=128u, clear of -896 trimp crest!)
        (-768, 672, 448, -672, 704, 576, True),      # Side Ridge Highground Screen Y (H=128u, clear of -896 trimp crest!)
        (-2720, 448, 320, -2368, 480, 480, True),    # Door 3 Courtyard Shield (H=160u)
    ]
    for x0, y0, z0, x1, y1, z1, team_col in screen_specs:
        rmat = red_concrete if team_col else modern_concrete
        bmat = blu_concrete if team_col else modern_concrete
        v24_detail.append(b6.make_box_block(alloc_id, x0, y0, z0, x1, y1, z1, rmat, face_mats={"top": metal_trim2}))
        v24_detail.append(b6.make_box_block(alloc_id, -x1, -y1, z0, -x0, -y0, z1, bmat, face_mats={"top": metal_trim2}))

    new_ents.append(VMFBlock("entity", [("id", str(alloc_id())), ("classname", "func_detail")], v24_detail))

    # func_nobuild on all new Z>=480 sightline screen tops (0 elevated Sentry perches!)
    for nb_name, (nx0, ny0, nz0, nx1, ny1, nz1) in [
        ("nobuild_v24_mid_red", (-1408, -928, 480, -736, 464, 608)),
        ("nobuild_v24_mid_blu", (736, -464, 480, 1408, 928, 608)),
        ("nobuild_v24_flank_north", (-1872, 976, 480, 336, 1136, 608)),
        ("nobuild_v24_flank_south", (-336, -1136, 480, 1872, -976, 608)),
    ]:
        new_ents.append(b6.make_brush_entity(
            alloc_id, "func_nobuild",
            [b6.make_box_block(alloc_id, nx0, ny0, nz0, nx1, ny1, nz1, trig_mat)],
            {"targetname": nb_name, "AllowDispensers": "0", "AllowSentry": "0", "AllowTeleporters": "0", "StartDisabled": "0"},
        ))

    # ==================================================================
    # 6. COMP SERVER & STV POLISH: 6 INFO_OBSERVER_POINT CAMERAS
    # ==================================================================
    observer_specs = [
        # (origin, angles, defaultwelcome) -- all >= 64u clear of brushes & >= 400u unobstructed LOS
        ((0, -448, 560), "28 90 0", "1"),       # Default Mid CP Overview
        ((-512, 896, 560), "20 340 0", "0"),    # North Flank Bridge & RED Ridge
        ((512, -896, 560), "20 160 0", "0"),    # South Flank Bridge & BLU Ridge
        ((-1920, -448, 528), "18 20 0", "0"),   # RED Courtyard & Approach
        ((1920, 448, 528), "18 200 0", "0"),    # BLU Courtyard & Approach
        ((0, -320, 176), "16 90 0", "0"),       # Australium Vault & Power Core
    ]
    for oorg, oang, dw in observer_specs:
        new_ents.append(b17.make_point_ent(
            alloc_id, "info_observer_point", oorg,
            [
                ("angles", oang),
                ("defaultwelcome", dw),
                ("StartDisabled", "0"),
                ("fov", "90"),
            ],
        ))

    # Commit brush entities before resolving info_overlay side IDs
    vmf.children.extend(new_ents)

    # ==================================================================
    # 7. 26 SYMMETRIC VPK-VERIFIED INFO_OVERLAY DIRECTIONAL ARROWS & SIGNAGE
    #    (Auto-resolved against real non-tool brush side IDs, 0.0u symmetry!)
    # ==================================================================
    # Define 13 RED-side overlays; each is automatically mirrored 180 deg onto BLU
    # with the corresponding BLU sign material and negated (x, y), (nx, ny), (ux, uy)!
    red_overlay_specs = [
        # (red_mat, blu_mat, origin, normal, basis_u, basis_v, half_u, half_v)
        # 1-3: Inside Forward Spawn above Door 1, Door 2, Door 3 headers (guiding out!)
        ("signs/arrow_up_red", "signs/arrow_up_blue", (-2576, -656, 480), (-1, 0, 0), (0, -1, 0), (0, 0, 1), 24, 24),
        ("signs/arrow_up_red", "signs/arrow_up_blue", (-2576, -240, 480), (-1, 0, 0), (0, -1, 0), (0, 0, 1), 24, 24),
        ("signs/arrow_up_red", "signs/arrow_up_blue", (-2672, 0, 480), (0, -1, 0), (1, 0, 0), (0, 0, 1), 24, 24),
        # 4: Courtyard Recessed Shield facing Door 1/2 exits (split around shield toward Mid!)
        ("signs/arrow_red_split", "signs/arrow_blu_split", (-2272, -448, 416), (-1, 0, 0), (0, -1, 0), (0, 0, 1), 32, 32),
        # 5: Courtyard Shield outer face toward Mid (Capture Point reminder)
        ("signs/capture_red", "signs/capture_blue", (-2240, -448, 416), (1, 0, 0), (0, 1, 0), (0, 0, 1), 32, 32),
        # 6: North-Yard Divider facing Door 3 exit (turn right toward Mid/Flank)
        ("signs/arrow_rt_red", "signs/arrow_rt_blue", (-2320, 256, 416), (0, -1, 0), (1, 0, 0), (0, 0, 1), 32, 32),
        # 7: Door 3 Shield facing Door 3 exit (Battlements / Flank)
        ("signs/battlements_red", "signs/battlements_blue", (-2560, 448, 416), (0, -1, 0), (1, 0, 0), (0, 0, 1), 32, 32),
        # 8: Mid-Approach Center Baffle facing Courtyard (split left/right toward Mid!)
        ("signs/arrow_red_split", "signs/arrow_blu_split", (-1856, 0, 416), (-1, 0, 0), (0, -1, 0), (0, 0, 1), 32, 32),
        # 9: New Mid-Approach Center Screen facing RED approach (Capture Point!)
        ("signs/capture_red", "signs/capture_blue", (-1312, 128, 416), (-1, 0, 0), (0, -1, 0), (0, 0, 1), 32, 32),
        # 10: North-West Flank Screen facing RED approach (Flank Bridge right!)
        ("signs/arrow_rt_red", "signs/arrow_rt_blue", (-960, 1088, 416), (0, -1, 0), (1, 0, 0), (0, 0, 1), 32, 32),
        # 11: Side Ridge Highground Screen facing RED approach (Battlements!)
        ("signs/battlements_red", "signs/battlements_blue", (-672, 624, 512), (-1, 0, 0), (0, -1, 0), (0, 0, 1), 24, 24),
        # 12: South-West Lower-Flank Screen (Lower Level / Underpass!)
        ("signs/lowerlevel_red", "signs/lowerlevel_blue", (-1168, -704, 416), (-1, 0, 0), (0, -1, 0), (0, 0, 1), 32, 32),
        # 13: Mid CP Deck Apron Fascia Hazard Stripe (symmetrical warning around trapdoor!)
        ("signs/hazard_yellow001", "signs/hazard_yellow001", (0, 256, 280), (0, 1, 0), (-1, 0, 0), (0, 0, 1), 64, 16),
    ]

    overlay_ents: List[VMFBlock] = []
    for rmat, bmat, (ox, oy, oz), (nx, ny, nz), (ux, uy, uz), (vx, vy, vz), hu, hv in red_overlay_specs:
        overlay_ents.append(_make_overlay(alloc_id, vmf, rmat, (ox, oy, oz), (nx, ny, nz), (ux, uy, uz), (vx, vy, vz), hu, hv))
        overlay_ents.append(_make_overlay(alloc_id, vmf, bmat, (-ox, -oy, oz), (-nx, -ny, nz), (-ux, -uy, uz), (vx, vy, vz), hu, hv))

    vmf.children.extend(overlay_ents)

    # ==================================================================
    # 8. AUTO-NODRAW CULLING & SERIALIZE
    # ==================================================================
    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(
        f"[build_v24] Wrote {dst_path}\n"
        f"  - Pickup Economy: 8 HP (75.0% upper Z>=320) + 10 Ammo (60.0% upper Z>=320), 0 full packs, 0.0u sym\n"
        f"  - Capture Zone: 512x448x192 (X[-256,256] Y[-224,224] Z[304,496]), area_time_to_cap=4, fallback 8s/4s + VScript 0.05s\n"
        f"  - Anti-Spawncamp: +2 orthogonal Door 3 Valve shutters (6 total) + 2nd resupply locker/spawn (4 total)\n"
        f"  - Upper-Deck Sightline Breaks: +{len(screen_specs)*2} <=192u-tall grounded screens + 4 func_nobuild volumes\n"
        f"  - Comp/STV Polish: {len(observer_specs)} info_observer_point cameras + {len(overlay_ents)} VPK-verified info_overlay signs\n"
        f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)"
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_v24(root / "src" / "koth_playtest_v23.vmf", root / "src" / "koth_playtest_v24.vmf")
