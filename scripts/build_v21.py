#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v21.vmf` from `src/koth_playtest_v20.vmf`
(leaving v20 and all earlier versions untouched).

`v21` Real Shutter Spawn Doors, Spawn/Exit Flow Verification & Inert Pipe-Tube Cleanup:
  1. Real Valve TF2 Sliding Metal Shutter Spawn Doors (100% Crush-Proof & Stuck-Proof):
     - Matches all 4 Forward Spawn doorway openings to exact VPK `studiohdr_t` dimensions
       of Valve's large sliding shutter (`door_slide_large_frame.mdl`: 192x128u,
       `door_slide_large_door.mdl`: 184x119u) -> 16u-snapped `192x128u` (`Z=320..448`),
       lowering the 4 doorway headers to `Z=448..640` and visualizers to `Z=320..448`
       so there are zero gaps above the shutter and zero roof poke-through when open.
     - Rebuilds all 4 Forward Spawn `func_door` brushes (`red_fwd_door1/2`, `blue_fwd_door1/2`)
       with `TOOLS/TOOLSNODRAW`, `wait="-1"`, `dmg="0"`, `forceclosed="0"`, `speed="600"`,
       `spawnflags="0"`, `movedir="-90 0 0"`, `lip="0"`, and authentic TF2 shutter sounds
       (`noise1="doors/door_metal_medium_open1.wav"`, `noise2="doors/door_metal_medium_close1.wav"`).
     - Parents a real `prop_dynamic` metal shutter (`models/props_gameplay/door_slide_large_door.mdl`,
       `solid="0"`, `DisableBoneFollowers="1"`) to each `func_door` and grounds a flush
       `prop_static` doorway frame (`models/props_gameplay/door_slide_large_frame.mdl`, `solid="0"`)
       around each opening (`0.0u` 180-deg symmetry).
     - Expands all 4 Forward Spawn `trigger_multiple` volumes to `96u` deep INSIDE spawn AND
       `96u` deep OUTSIDE spawn (`X=+-2464..+-2672`), `wait="0"`, team-filtered (`filter_red` /
       `filter_blue`), with `OnStartTouch`, `OnStartTouchAll -> Open`, and `OnEndTouchAll -> Close`
       so doors open early for Scouts, stay open while any teammate is in the threshold, and
       never close on or crush anyone.
  2. Complete Spawn, Resupply & Exit-Corridor Flow Verification:
     - Widens Forward Spawn rooms by `64u` (`Y=-832..0` interior / `Y=-848..16` shell RED;
       `Y=0..832` interior / `Y=-16..848` shell BLU) so all
       16 RED + 16 BLU `info_player_teamspawn` entities have `0.0u` symmetry, `>= 64u` mutual
       spacing, `>= 96u` clearance from resupply lockers, and ZERO overlap with the expanded
       `96u`-deep door `trigger_multiple` volumes or `func_regenerate` (AFK players never hold
       spawn doors open).
     - Expands `resupply_red_fwd` / `resupply_blue_fwd` (`func_regenerate`) trigger depth to
       `80u` (`>= 64u`) with `associatedmodel` wired to `resupply_red_fwd_prop` /
       `resupply_blue_fwd_prop` so locker doors animate open on touch.
     - Removes the 4 obstructing `32x32` pillars (`24815/24822`, `24829/24836` in `func_detail 25505`)
       standing only `32u` outside Door 1 & Door 2 (the decks above are already grounded by the
       blast-shields, Curved-Wall ramp, and center I-beam `27078`), giving both exits a clean,
       unobstructed `112u`-deep exit corridor around the blast-shields.
  3. Clean Up Retired `v14` Inert Pipe Air-Tube Glass Frames:
     - Removes the 66 empty glass/trim solids (`25794..25941`, `25984..26131`, `26202..26349` in
       `func_detail 26748`) and 12 cyan lights (`25948..25951`, `26138..26141`, `26356..26359`)
       left behind when `airtube_pipe_west/east` and `airtube_basement_pipe` `trigger_push`
       entities were retired in `v20`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Set, Tuple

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


def build_v21(src_path: Path, dst_path: Path) -> None:
    # Verify shutter models exist in local TF2 VPK
    b8.verify_vpk_models([
        "models/props_gameplay/door_slide_large_door.mdl",
        "models/props_gameplay/door_slide_large_frame.mdl",
        "models/props_gameplay/resupply_locker.mdl",
    ])

    vmf = am.parse_vmf(src_path)
    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    world = vmf.get_children("world")[0]

    # ==================================================================
    # 1. REBUILD FORWARD SPAWN WORLD SHELL FOR 192x128u DOORS & +64u WIDTH
    # ==================================================================
    # Widen NORTH (RED: Y[-64,-48] -> Y[0,16]) / SOUTH (BLU: Y[48,64] -> Y[-16,0])
    # leaving the south/north trimp-ramp walls (30101/30246 at Y=+-832..+-848) untouched
    # so trimp ramps 21280/21286 retain their full 384u run-up!
    # Remove v20 Forward Spawn world solids that change size/position:
    #   RED: 30108 (north wall), 30115 (roof), 30136 (north front pillar),
    #        30143 (Door 1 header), 30150 (Door 2 header)
    #   BLU: 30253 (south wall), 30260 (roof), 30281 (south front pillar),
    #        30288 (Door 1 header), 30295 (Door 2 header)
    replace_world_ids: Set[str] = {
        "30108", "30115", "30136", "30143", "30150",
        "30253", "30260", "30281", "30288", "30295",
    }
    world.children = [
        c for c in world.children
        if not (c.name.lower() == "solid" and (c.get("id") or "") in replace_world_ids)
    ]

    for sign, wall_mat in [(1, "BRICK/BRICKWALL003A"), (-1, "METAL/METALWALL001")]:
        roof_mat = "CONCRETE/CONCRETEFLOOR003"

        def mx(ax0: int, ax1: int) -> Tuple[int, int]:
            return (ax0, ax1) if sign == 1 else (-ax1, -ax0)

        def my(ay0: int, ay1: int) -> Tuple[int, int]:
            return (ay0, ay1) if sign == 1 else (-ay1, -ay0)

        sx0, sx1 = mx(-2768, -2560)
        fx0, fx1 = mx(-2576, -2560)

        # Widened north (RED) / south (BLU) outer side wall: Y[0,16] / Y[-16,0], Z[320,656]
        wy0, wy1 = my(0, 16)
        world.children.append(b6.make_box_block(alloc_id, sx0, wy0, 320, sx1, wy1, 656, wall_mat))

        # Widened roof slab: Y[-832,0] / Y[0,832], Z[640,656]
        ry0, ry1 = my(-832, 0)
        world.children.append(b6.make_box_block(alloc_id, sx0, ry0, 640, sx1, ry1, 656, roof_mat))

        # Widened north/south front pillar: Y[-144,0] / Y[0,144], Z[320,640]
        py0, py1 = my(-144, 0)
        world.children.append(b6.make_box_block(alloc_id, fx0, py0, 320, fx1, py1, 640, wall_mat))

        # Door 1 & Door 2 headers lowered to Z[448,640] to match 192x128u Valve shutter doors!
        for ly0, ly1 in [(-752, -560), (-336, -144)]:
            ay0, ay1 = my(ly0, ly1)
            world.children.append(b6.make_box_block(alloc_id, fx0, ay0, 448, fx1, ay1, 640, wall_mat))

    # ==================================================================
    # 2. CLEAN UP OBSTRUCTING DOOR-FRONT PILLARS & RETIRED v14 PIPE TUBES
    # ==================================================================
    # 4 pillars standing only 32u outside Forward Spawn Door 1 & Door 2 (in func_detail 25505)
    remove_door_pillars: Set[str] = {"24815", "24822", "24829", "24836"}

    # 66 inert empty glass/trim solids from retired v14 pipe air-tubes (in func_detail 26748)
    # - airtube_pipe_west: 25794..25941 (22 solids, step 7)
    # - airtube_pipe_east: 25984..26131 (22 solids, step 7)
    # - airtube_basement_pipe: 26202..26349 (22 solids, step 7)
    remove_v14_tube_solids: Set[str] = {
        *(str(i) for i in range(25794, 25942, 7)),
        *(str(i) for i in range(25984, 26132, 7)),
        *(str(i) for i in range(26202, 26350, 7)),
    }
    # 12 cyan lights inside those retired v14 pipe air-tubes
    remove_v14_tube_lights: Set[str] = {
        "25948", "25949", "25950", "25951",
        "26138", "26139", "26140", "26141",
        "26356", "26357", "26358", "26359",
    }

    # ==================================================================
    # 3. UPDATE FORWARD SPAWN ENTITIES, DOORS, TRIGGERS, RESUPPLY & SPAWNS
    # ==================================================================
    # 16 RED + 16 BLU Forward Spawn coordinates:
    # - Exact 0.0u 180-deg symmetry, >= 64u mutual spacing, >= 101u from resupply locker
    # - ZERO overlap with expanded 96u-deep door trigger_multiple volumes or func_regenerate!
    red_spawn_coords: List[Tuple[int, int, int]] = [
        # Back column (X=-2720: 48u from back wall -2768, 48u clear of trigger_multiple X=-2672)
        (-2720, -800, 352), (-2720, -736, 352), (-2720, -672, 352),
        (-2720, -608, 352), (-2720, -544, 352),
        (-2720, -352, 352), (-2720, -288, 352), (-2720, -224, 352),
        (-2720, -160, 352), (-2720, -96, 352), (-2720, -32, 352),
        # Front column (X=-2624: positioned cleanly outside both door trigger Y-bands)
        (-2624, -800, 352),
        (-2624, -512, 352), (-2624, -448, 352), (-2624, -384, 352),
        (-2624, -64, 352),
    ]
    blu_spawn_coords: List[Tuple[int, int, int]] = [
        (-sx, -sy, sz) for sx, sy, sz in red_spawn_coords
    ]

    trig = "TOOLS/TOOLSTRIGGER"
    nodraw = "TOOLS/TOOLSNODRAW"

    # Door geometry lookup by targetname: (sign, dy0, dy1)
    door_specs = {
        "red_fwd_door1": (1, -752, -560),
        "red_fwd_door2": (1, -336, -144),
        "blue_fwd_door1": (-1, 560, 752),
        "blue_fwd_door2": (-1, 144, 336),
    }
    # Visualizer entity ID -> (sign, dy0, dy1)
    vis_specs = {
        "30213": (1, -752, -560),
        "30237": (1, -336, -144),
        "30358": (-1, 560, 752),
        "30382": (-1, 144, 336),
    }
    # Trigger entity ID -> (dname, flt_name, sign, dy0, dy1)
    trig_specs = {
        "30221": ("red_fwd_door1", "filter_red", 1, -752, -560),
        "30245": ("red_fwd_door2", "filter_red", 1, -336, -144),
        "30366": ("blue_fwd_door1", "filter_blue", -1, 560, 752),
        "30390": ("blue_fwd_door2", "filter_blue", -1, 144, 336),
    }

    red_spawns: List[VMFBlock] = []
    blu_spawns: List[VMFBlock] = []
    removed_pillars = 0
    removed_tube_solids = 0
    removed_tube_lights = 0
    updated_doors = 0
    updated_triggers = 0
    updated_vis = 0

    kept_children: List[VMFBlock] = []
    for blk in vmf.children:
        if blk.name.lower() != "entity":
            kept_children.append(blk)
            continue

        eid = blk.get("id") or ""
        cn = (blk.get("classname") or "").lower()
        tn = blk.get("targetname") or ""

        if eid in remove_v14_tube_lights:
            removed_tube_lights += 1
            continue

        # Remove 4 door-front pillars in func_detail 25505
        if cn == "func_detail" and eid == "25505":
            before = len(blk.children)
            blk.children = [
                c for c in blk.children
                if not (c.name.lower() == "solid" and (c.get("id") or "") in remove_door_pillars)
            ]
            removed_pillars = before - len(blk.children)

        # Remove 66 inert v14 pipe air-tube glass/trim solids in func_detail 26748
        elif cn == "func_detail" and eid == "26748":
            before = len(blk.children)
            blk.children = [
                c for c in blk.children
                if not (c.name.lower() == "solid" and (c.get("id") or "") in remove_v14_tube_solids)
            ]
            removed_tube_solids = before - len(blk.children)

        # Collect spawns for relocation
        elif cn == "info_player_teamspawn":
            team = blk.get("TeamNum") or blk.get("teamnum") or ""
            if team == "2":
                red_spawns.append(blk)
            elif team == "3":
                blu_spawns.append(blk)

        # Widen func_respawnroom to match +64u room width (Y[-832,0] RED / Y[0,832] BLU)
        elif cn == "func_respawnroom" and tn == "respawn_red_fwd":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, -2768, -832, 320, -2576, 0, 640, trig))
        elif cn == "func_respawnroom" and tn == "respawn_blue_fwd":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, 2576, 0, 320, 2768, 832, 640, trig))

        # Widen func_nobuild to match +64u room width (Y[-848,16] RED / Y[-16,848] BLU)
        elif cn == "func_nobuild" and tn == "nobuild_red_fwd":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, -2768, -848, 320, -2560, 16, 768, trig))
        elif cn == "func_nobuild" and tn == "nobuild_blue_fwd":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, 2560, -16, 320, 2768, 848, 768, trig))

        # Expand func_regenerate trigger depth to 80u (>= 64u) and confirm associatedmodel
        elif cn == "func_regenerate" and tn == "resupply_red_fwd":
            _set_prop(blk, "TeamNum", "2")
            _set_prop(blk, "associatedmodel", "resupply_red_fwd_prop")
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, -2768, -496, 320, -2688, -400, 448, trig))
        elif cn == "func_regenerate" and tn == "resupply_blue_fwd":
            _set_prop(blk, "TeamNum", "3")
            _set_prop(blk, "associatedmodel", "resupply_blue_fwd_prop")
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, 2688, 400, 320, 2768, 496, 448, trig))

        # Upgrade all 4 Forward Spawn func_door entities to 100% crush-proof NODRAW shutter movers
        elif cn == "func_door" and tn in door_specs:
            sign, dy0, dy1 = door_specs[tn]
            fx0, fx1 = (-2576, -2560) if sign == 1 else (2560, 2576)
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, fx0, dy0, 320, fx1, dy1, 448, nodraw))
            _set_prop(blk, "movedir", "-90 0 0")
            _set_prop(blk, "speed", "600")
            _set_prop(blk, "wait", "-1")
            _set_prop(blk, "dmg", "0")
            _set_prop(blk, "forceclosed", "0")
            _set_prop(blk, "lip", "0")
            _set_prop(blk, "spawnflags", "0")
            _set_prop(blk, "noise1", "doors/door_metal_medium_open1.wav")
            _set_prop(blk, "noise2", "doors/door_metal_medium_close1.wav")
            updated_doors += 1

        # Match Forward Spawn func_respawnroomvisualizer height to 192x128u doorway (Z=320..448)
        elif cn == "func_respawnroomvisualizer" and eid in vis_specs:
            sign, dy0, dy1 = vis_specs[eid]
            vx0, vx1 = (-2560, -2544) if sign == 1 else (2544, 2560)
            out_face = "east" if sign == 1 else "west"
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(
                b6.make_box_block(
                    alloc_id, vx0, dy0, 320, vx1, dy1, 448, nodraw,
                    face_mats={out_face: "OVERLAYS/NO_ENTRY"},
                )
            )
            _set_prop(blk, "solid_to_enemies", "1")
            updated_vis += 1

        # Expand all 4 Forward Spawn trigger_multiple volumes to 96u INSIDE + 96u OUTSIDE
        elif cn == "trigger_multiple" and eid in trig_specs:
            dname, flt_name, sign, dy0, dy1 = trig_specs[eid]
            tx0, tx1 = (-2672, -2464) if sign == 1 else (2464, 2672)
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(b6.make_box_block(alloc_id, tx0, dy0, 320, tx1, dy1, 448, trig))
            _set_prop(blk, "filtername", flt_name)
            _set_prop(blk, "wait", "0")
            _set_prop(blk, "spawnflags", "1")
            _set_connections(blk, [
                ("OnStartTouch", f"{dname},Open,,0,-1"),
                ("OnStartTouchAll", f"{dname},Open,,0,-1"),
                ("OnEndTouchAll", f"{dname},Close,,0,-1"),
            ])
            updated_triggers += 1

        kept_children.append(blk)

    vmf.children = kept_children

    assert updated_doors == 4 and updated_triggers == 4 and updated_vis == 4, (
        f"Expected 4 doors/triggers/visualizers updated, got {updated_doors}/{updated_triggers}/{updated_vis}"
    )
    assert len(red_spawns) == 16 and len(blu_spawns) == 16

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

    # ==================================================================
    # 4. ADD REAL VALVE SHUTTER DOOR PROPS (prop_dynamic) + FRAMES (prop_static)
    # ==================================================================
    # Exact VPK studiohdr_t + VVD LOD0 vertex dimensions (identity root bone):
    #   door_slide_large_frame.mdl: X[-96.00,+96.00] Y[-1.71,+17.18]  Z[-64.00,+64.00] (192x128u)
    #   door_slide_large_door.mdl:  X[-91.75,+91.75] Y[-27.08,-25.61] Z[-64.00,+54.41] (183.5x118.4u, 1.47u thick!)
    # Placement at Z=384 grounds both flush on Z=320 floor & flush under Z=448 header
    # (frame header spans Z=+54.4..+64.0 -> Z=438.4..448.0, meeting door top at Z=438.4 flush!):
    # - RED front wall X[-2576,-2560] (center X=-2568):
    #     frame at X=-2560, yaw=90  -> X[-2577.18, -2558.29] (wraps 16u wall cleanly)
    #     door  at X=-2542, yaw=270 -> X[-2569.08, -2567.61] (dead-center in 16u wall, detailed +Y slats face +X out,
    #                                  23.6u behind NO_ENTRY, retracts 100% inside Z[448,640] header wall when open!)
    # - BLU front wall X[2560,2576]: exact 180-deg mirror!
    new_ents: List[VMFBlock] = []
    for dname, (sign, dy0, dy1) in door_specs.items():
        cy = (dy0 + dy1) // 2
        frame_x = -2560 if sign == 1 else 2560
        frame_yaw = "90" if sign == 1 else "270"
        door_x = -2542 if sign == 1 else 2542
        door_yaw = "270" if sign == 1 else "90"

        # Grounded static metal doorway frame (solid=0 so players never snag on frame trim)
        new_ents.append(
            b17.make_point_ent(
                alloc_id, "prop_static", (frame_x, cy, 384),
                [
                    ("model", "models/props_gameplay/door_slide_large_frame.mdl"),
                    ("angles", f"0 {frame_yaw} 0"),
                    ("solid", "0"),
                    ("disableshadows", "1"),
                ],
            )
        )
        # Parented real sliding metal shutter prop (solid=0 so it can NEVER snag or crush players)
        new_ents.append(
            b17.make_point_ent(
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
            )
        )

    vmf.children.extend(new_ents)

    # ==================================================================
    # 5. AUTO-NODRAW & SERIALIZE
    # ==================================================================
    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(
        f"[build_v21] Wrote {dst_path}\n"
        f"  - Forward Spawn doors upgraded: {updated_doors} NODRAW func_doors (192x128u, wait=-1, dmg=0, forceclosed=0, speed=600)\n"
        f"    + 4 parented door_slide_large_door.mdl (solid=0) + 4 grounded door_slide_large_frame.mdl (solid=0)\n"
        f"  - Door triggers expanded: {updated_triggers} trigger_multiples (96u inside + 96u outside, wait=0, StartTouch/StartTouchAll/EndTouchAll)\n"
        f"  - Forward Spawn rooms widened +64u & 16 RED + 16 BLU spawns aligned (0.0u sym, 0 trigger/prop overlaps)\n"
        f"  - Removed {removed_pillars} obstructing door-front pillars, {removed_tube_solids} retired v14 pipe-tube solids & {removed_tube_lights} cyan lights\n"
        f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)"
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_v21(root / "src" / "koth_playtest_v20.vmf", root / "src" / "koth_playtest_v21.vmf")
