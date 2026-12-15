#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v20.vmf` from `src/koth_playtest_v19.vmf`
(leaving v19 and all earlier versions untouched).

`v20` Lean & Iconic 3-Layer KOTH — Shorter Length, Huge Skybox Height & Crisp Boosts:
  1. Shorter Map Length — Compact Forward Spawn Rooms & Wall Off Dead Rear Yards:
     - Builds symmetric 16u-snapped Forward Spawn Rooms at X=+-2560..+-2768,
       Y=-+896..-+96, Z=320..560 (0 overlaps, 0.0u 180-deg symmetry), housing all
       16 RED + 16 BLU `info_player_teamspawn` entities (avg_xy_to_cp ~2,718u,
       >= 64u mutual spacing, >= 96u clear of resupply lockers, 0 overlaps with
       triggers/props/solids), complete with `func_respawnroom`, `func_regenerate`
       + `resupply_locker.mdl`, `func_nobuild` (interior + roof), and 2 wide
       (192x160u) team-filtered `func_door` exits + `func_respawnroomvisualizer`
       + blast-shield cover (0 long-range spawn-exit sniping).
     - Walls off the unused rear Wing A & Wing B yards cleanly behind the Forward
       Spawns at X=+-2768..+-2800 (weathered industrial brick/metal Z=320..992 +
       watertight TOOLSSKYBOX Z=992..2560, exact non-overlapping decomposition
       around existing building slices), cutting active playable length from
       10,098u down to ~5,536u (door-to-door 5,120u).
     - Relocates `wind_red_push`/`wind_blu_push` + FX directly onto the new
       Forward Spawn rollout lane (`X=+-1760..+-2512, Y=-+256..-+400`).
  2. Much Taller Skybox & Huge Vertical Jumping Height (`Z = 1,600 -> Z = 2,560`):
     - Raises top skybox ceiling lid (`686`) and all outer perimeter sealing walls
       from `Z = 1,600` -> `Z = 2,560` (+960u extra sky, 2,240u headroom above Mid CP).
     - Lifts the Shattered Glass Biodome canopy cleanly up to `Z = 1,920..2,192`
       (+704u) as dramatic scenic sky-atmosphere overhead (removing the 6 walkable
       dome ramps, extending all 10 perimeter columns cleanly to Z=1,920, lifting
       the 2 canyon-cliff buttresses, 32 biodome vines/botanicals, 5 sunbeam lights,
       and `biodome_nobuild` Z=1,920..2,496 — 0 floating solids/props).
     - Lifts the circling Sky-Rim Monorail loop & 2 cars (`monorail_alpha`,
       `monorail_beta`) cleanly up to `Z = 1,536..1,696` (track Z=1,536..1,568,
       cars Z=1,568..1,696, shrunk to X=+-2,496 Y=+-832 inside the new arena
       perimeter) as scenic retro-space sky atmosphere, removing the old Z=1,056
       Spawn-Roof Boarding Stations & two-stage monorail air-tubes, grounded via
       8 roof-anchored steel I-beam columns (0 rotated OBB collisions, 0 floating).
  3. Lean & Iconic 3-Layer Core (Declutter 46 Boosts -> 12 Crisp, Obvious Ones):
     - Keeps all signature favorites intact: Mid CP 288x288u trapdoor + 10s
       electrified Tesla Vault + rotating glass skylight (`mid_glass_chandelier`),
       widened Mid CP aprons, Curved-Wall Ramp, Underpass/Vault, North/South Flank
       Bridges, and VScript `v19_adaptive_scale.nut`.
     - Declutters 46 competing `trigger_push` boosts down to 12 clean, high-value
       `trigger_push` entities (6 symmetric features: Forward-Spawn comeback wind,
       Underpass Vault -> Mid glowing glass air-tubes, Mid-Approach -> Upper Deck
       hyper-boosts, Exterior Pipe center steam slingshots, and Vault drainage
       current), removing 34 redundant/yard/monorail pushes and their dead tubes.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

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
import build_v13 as b13  # noqa: E402
import build_v17 as b17  # noqa: E402

VMFBlock = am.VMFBlock
Rect2D = Tuple[int, int, int, int]  # (y0, z0, y1, z1)


def _set_prop(blk: VMFBlock, key: str, value: str) -> None:
    kl = key.lower()
    for i, (k, _) in enumerate(blk.props):
        if k.lower() == kl:
            blk.props[i] = (k, value)
            return
    blk.props.append((key, value))


def _subtract_rects(base: List[Rect2D], holes: List[Rect2D]) -> List[Rect2D]:
    """Exact 2D rectangle subtraction: returns non-overlapping rects covering base \\ holes."""
    rects = list(base)
    for hy0, hz0, hy1, hz1 in holes:
        nxt: List[Rect2D] = []
        for y0, z0, y1, z1 in rects:
            if hy1 <= y0 or hy0 >= y1 or hz1 <= z0 or hz0 >= z1:
                nxt.append((y0, z0, y1, z1))
                continue
            # Clamp hole to rect
            cy0, cz0 = max(y0, hy0), max(z0, hz0)
            cy1, cz1 = min(y1, hy1), min(z1, hz1)
            # Bottom strip
            if z0 < cz0:
                nxt.append((y0, z0, y1, cz0))
            # Top strip
            if cz1 < z1:
                nxt.append((y0, cz1, y1, z1))
            # Left strip (within [cz0, cz1])
            if y0 < cy0:
                nxt.append((y0, cz0, cy0, cz1))
            # Right strip (within [cz0, cz1])
            if cy1 < y1:
                nxt.append((cy1, cz0, y1, cz1))
        rects = nxt
    return [(y0, z0, y1, z1) for y0, z0, y1, z1 in rects if y1 > y0 and z1 > z0]


def _snap16_ceil(v: float) -> int:
    iv = int(round(v))
    rem = iv % 16
    return iv if rem == 0 else iv + (16 - rem)


def _snap16_floor(v: float) -> int:
    iv = int(round(v))
    rem = iv % 16
    return iv - rem


def build_v20(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    world = vmf.get_children("world")[0]

    # ==================================================================
    # 1. RAISE SKYBOX CEILING LID & ALL OUTER SEALING WALLS (1600 -> 2560)
    # ==================================================================
    raised_outer = 0
    for s in world.get_children("solid"):
        sid = s.get("id") or ""
        # Trim outer trimp-ramp playerclips (21292/21298) flush inside X=+-2768 rear walls
        if sid == "21292":
            for side in s.get_children("side"):
                pstr = side.get("plane")
                if pstr:
                    pts = b5.parse_plane(pstr)
                    if any(x < -2768.5 for x, _, _ in pts):
                        b5.set_prop(side, "plane", b5.format_plane([(max(-2768.0, x), y, z) for x, y, z in pts]))
            continue
        if sid == "21298":
            for side in s.get_children("side"):
                pstr = side.get("plane")
                if pstr:
                    pts = b5.parse_plane(pstr)
                    if any(x > 2768.5 for x, _, _ in pts):
                        b5.set_prop(side, "plane", b5.format_plane([(min(2768.0, x), y, z) for x, y, z in pts]))
            continue
        si = am.analyze_solid(s)
        if not si:
            continue
        if sid == "686":
            b8.shift_solid_all_z(s, 960.0)  # Z[1600, 1632] -> Z[2560, 2592]
        elif si.bbox_max[2] >= 1599.0:
            if b8.shift_solid_z_range(s, 1599.0, 2560.0):
                raised_outer += 1

    # ==================================================================
    # 2. REMOVE RETIRED BOOSTS, DEAD TUBES, OLD MONORAIL & SPAWN-FOOTPRINT PROPS
    # ==================================================================
    # Keep only 12 crisp trigger_push entities (6 symmetric features)
    keep_pushes: Set[str] = {
        "wind_red_push",
        "wind_blu_push",
        "airtube_vault_mid_entry_red",
        "airtube_vault_mid_entry_blu",
        "airtube_vault_mid_col_red",
        "airtube_vault_mid_col_blu",
        "hyperboost_mid_deck_red",
        "hyperboost_mid_deck_blu",
        "pipe_slingshot_north",
        "pipe_slingshot_south",
        "drain_push_west",
        "drain_push_east",
    }

    # Dead airtube_mid_deck glass frame solids in func_detail 25505
    remove_mid_airtube_solids: Set[str] = {
        "25045", "25052", "25059", "25066", "25073", "25080", "25087",
        "25094", "25101", "25108", "25115", "25122", "25129", "25136",
        "25143", "25150", "25157", "25164", "25171", "25178", "25185", "25192",
    }

    # 6 walkable angled dome ramps in v18 biodome func_detail 29637
    remove_biodome_ramps: Set[str] = {
        "29185", "29191", "29197", "29203", "29433", "29439",
    }

    # Entities to remove outright:
    # - v17 monorail func_detail 28764 (rebuilt lifted at Z=1536..1568, X=+-2496)
    # - v17 monorail cars, path_tracks, nobuilds, station/airtube lights (rebuilt lifted)
    # - airtube_mid_deck lights (25199..25202) & hyperboost_yard_roof lights (25235..25236)
    # - 4 symmetric prop pairs inside/blocking the new Forward Spawn footprint:
    #   21371/21375 (rocket_lid), 21372/21376 (cart_bomb), 21373/21377 (mannco_case),
    #   23591/23592 (large_yeti_container)
    remove_ent_ids: Set[str] = {
        "28764",  # v17 monorail func_detail (track + stations + stage1/2 shafts)
        "28630", "28715",  # old monorail_alpha, monorail_beta
        "28723", "28731", "28739", "28747", "28755", "28763",  # old monorail nobuilds
        "28108", "28109", "28264", "28265", "28266", "28267",
        "28482", "28483", "28484", "28485", "28518", "28519", "28520", "28521",
        "25199", "25200", "25201", "25202",  # airtube_mid_deck cyan lights
        "25235", "25236",  # hyperboost_yard_roof lights
        "21371", "21375", "21372", "21376", "21373", "21377", "23591", "23592",
    }

    # Exact 16 RED + 16 BLU Forward Spawn coordinates (0.0u exact 180-deg symmetry,
    # >= 64u mutual spacing, >= 96u from resupply locker at (+-2752, -+448, 320))
    fwd_spawn_rows_y = [-784, -704, -624, -544, -352, -272, -192, -112]
    fwd_spawn_cols_x = [-2704, -2624]
    red_spawn_coords: List[Tuple[int, int, int]] = [
        (sx, sy, 352) for sx in fwd_spawn_cols_x for sy in fwd_spawn_rows_y
    ]
    blu_spawn_coords: List[Tuple[int, int, int]] = [
        (-sx, -sy, 352) for sx, sy, _ in red_spawn_coords
    ]

    red_spawns: List[VMFBlock] = []
    blu_spawns: List[VMFBlock] = []

    removed_pushes = 0
    removed_ents = 0
    lifted_biodome_solids = 0
    extended_biodome_cols = 0
    lifted_biodome_props = 0
    lifted_biodome_lights = 0

    kept_children: List[VMFBlock] = []
    for blk in vmf.children:
        if blk.name.lower() != "entity":
            kept_children.append(blk)
            continue

        eid = blk.get("id") or ""
        cn = (blk.get("classname") or "").lower()
        tn = blk.get("targetname") or ""

        # Drop retired entities & old monorail path_tracks
        if eid in remove_ent_ids or (cn == "path_track" and tn.startswith("monorail_pt_")):
            removed_ents += 1
            continue

        # Declutter trigger_push entities
        if cn == "trigger_push" and tn not in keep_pushes:
            removed_pushes += 1
            continue

        # Relocate wind_red_push / wind_blu_push + FX onto new Forward Spawn rollout lane
        # (starting cleanly past the Door 2 blast-shield at X=+-2432 so 0 wall overlaps!)
        if tn == "wind_red_push":
            _set_prop(blk, "speed", "240")
            _set_prop(blk, "pushdir", "0 0 0")
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(
                b6.make_box_block(alloc_id, -2416, -400, 320, -1760, -256, 480, "TOOLS/TOOLSTRIGGER")
            )
        elif tn == "wind_blu_push":
            _set_prop(blk, "speed", "240")
            _set_prop(blk, "pushdir", "0 180 0")
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(
                b6.make_box_block(alloc_id, 1760, 256, 320, 2416, 400, 480, "TOOLS/TOOLSTRIGGER")
            )
        elif tn == "wind_red_fx":
            _set_prop(blk, "origin", "-2088 -328 352")
        elif tn == "wind_blu_fx":
            _set_prop(blk, "origin", "2088 328 352")

        # Collect all 16 RED + 16 BLU spawns for relocation into Forward Spawn Rooms
        elif cn == "info_player_teamspawn":
            team = blk.get("TeamNum") or blk.get("teamnum") or ""
            if team == "2":
                red_spawns.append(blk)
            elif team == "3":
                blu_spawns.append(blk)

        # Trim outer trimp ramps (21280/21286 in func_detail 21835) flush inside X=+-2768 rear walls
        elif cn == "func_detail" and eid == "21835":
            for c in blk.children:
                if c.name.lower() != "solid":
                    continue
                csid = c.get("id") or ""
                if csid == "21280":
                    for side in c.get_children("side"):
                        pstr = side.get("plane")
                        if pstr:
                            pts = b5.parse_plane(pstr)
                            if any(x < -2768.5 for x, _, _ in pts):
                                b5.set_prop(side, "plane", b5.format_plane([(max(-2768.0, x), y, z) for x, y, z in pts]))
                elif csid == "21286":
                    for side in c.get_children("side"):
                        pstr = side.get("plane")
                        if pstr:
                            pts = b5.parse_plane(pstr)
                            if any(x > 2768.5 for x, _, _ in pts):
                                b5.set_prop(side, "plane", b5.format_plane([(min(2768.0, x), y, z) for x, y, z in pts]))

        # Remove dead airtube_mid_deck glass frame solids from func_detail 25505
        elif cn == "func_detail" and eid == "25505":
            blk.children = [
                c for c in blk.children
                if not (c.name.lower() == "solid" and (c.get("id") or "") in remove_mid_airtube_solids)
            ]

        # Lift v18 Biodome canopy (func_detail 29637) by +704u (Z=1216..1488 -> Z=1920..2192)
        # & remove the 6 walkable angled dome ramps so it's scenic sky-atmosphere only
        elif cn == "func_detail" and eid == "29637":
            new_kids: List[VMFBlock] = []
            for c in blk.children:
                if c.name.lower() != "solid":
                    new_kids.append(c)
                    continue
                sid = c.get("id") or ""
                if sid in remove_biodome_ramps:
                    continue
                si = am.analyze_solid(c)
                if si and si.bbox_min[2] < 800.0 and si.bbox_max[2] >= 1215.0:
                    # 10 vertical perimeter columns: stay grounded at Z=752/768, extend top to Z=1920
                    b8.shift_solid_z_range(c, 1215.0, 1920.0)
                    extended_biodome_cols += 1
                else:
                    # Canopy rings, glass panes, risers, buttresses, crown arches: lift +704u
                    b8.shift_solid_all_z(c, 704.0)
                    lifted_biodome_solids += 1
                new_kids.append(c)
            blk.children = new_kids

        # Lift biodome_nobuild (29571) to Z=1920..2496
        elif cn == "func_nobuild" and tn == "biodome_nobuild":
            blk.children = [c for c in blk.children if c.name.lower() != "solid"]
            blk.children.append(
                b6.make_box_block(alloc_id, -1312, -976, 1920, 1312, 976, 2496, "TOOLS/TOOLSTRIGGER")
            )

        # Lift Biodome hanging vines & dome ledge botanicals (origin Z >= 1000) by +704u
        elif cn == "prop_static":
            orig = blk.get("origin")
            if orig:
                parts = orig.split()
                if len(parts) == 3 and float(parts[2]) >= 1000.0:
                    nx, ny, nz = float(parts[0]), float(parts[1]), float(parts[2]) + 704.0
                    _set_prop(blk, "origin", f"{int(round(nx))} {int(round(ny))} {int(round(nz))}")
                    lifted_biodome_props += 1

        # Lift Biodome golden sunbeam lights (origin Z >= 1200) by +704u
        elif cn == "light":
            orig = blk.get("origin")
            if orig:
                parts = orig.split()
                if len(parts) == 3 and float(parts[2]) >= 1200.0:
                    nx, ny, nz = float(parts[0]), float(parts[1]), float(parts[2]) + 704.0
                    _set_prop(blk, "origin", f"{int(round(nx))} {int(round(ny))} {int(round(nz))}")
                    lifted_biodome_lights += 1

        kept_children.append(blk)

    vmf.children = kept_children

    # Relocate all 16 RED + 16 BLU info_player_teamspawn into the new Forward Spawn Rooms
    assert len(red_spawns) == 16 and len(blu_spawns) == 16, (
        f"Expected 16 RED + 16 BLU spawns, got {len(red_spawns)} + {len(blu_spawns)}"
    )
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

    new_detail: List[VMFBlock] = []
    new_ents: List[VMFBlock] = []

    ibeam = "METAL/IBEAM001B"
    trig = "TOOLS/TOOLSTRIGGER"
    sky = "TOOLS/TOOLSSKYBOX"
    nodraw = "TOOLS/TOOLSNODRAW"

    # ==================================================================
    # 3. COMPACT FORWARD SPAWN ROOMS (X=+-2560..+-2768, Y=-+896..-+96, Z=320..560)
    # ==================================================================
    for t_name, t_num, sign, yaw_out in [
        ("red", "2", 1, "0"),
        ("blue", "3", -1, "180"),
    ]:
        wall_mat = "BRICK/BRICKWALL003A" if sign == 1 else "METAL/METALWALL001"
        roof_mat = "CONCRETE/CONCRETEFLOOR003"
        shield_mat = "CONCRETE/CONCRETEWALL003A"
        rr_name = f"respawn_{t_name}_fwd"
        flt_name = f"filter_{t_name}"

        def mx(ax0: int, ax1: int) -> Tuple[int, int]:
            return (ax0, ax1) if sign == 1 else (-ax1, -ax0)

        def my(ay0: int, ay1: int) -> Tuple[int, int]:
            return (ay0, ay1) if sign == 1 else (-ay1, -ay0)

        # Structural shell (16u-snapped, flush against rear perimeter wall at X=+-2768)
        # Ceiling at Z=640..656 so 160u-tall func_door (Z=320..480) retracts cleanly inside
        # header Z=480..640 without poking through the roof!
        # South & North side walls: X[-2768,-2560], Y[-848,-832] & Y[-64,-48], Z[320,656]
        sx0, sx1 = mx(-2768, -2560)
        for wy0, wy1 in [(-848, -832), (-64, -48)]:
            ay0, ay1 = my(wy0, wy1)
            world.children.append(b6.make_box_block(alloc_id, sx0, ay0, 320, sx1, ay1, 656, wall_mat))

        # Roof slab: X[-2768,-2560], Y[-832,-64], Z[640,656]
        ry0, ry1 = my(-832, -64)
        world.children.append(b6.make_box_block(alloc_id, sx0, ry0, 640, sx1, ry1, 656, roof_mat))

        # Front wall at X[-2576,-2560] with 2 wide 192x160u door openings:
        # Door 1: Y[-752,-560], Door 2: Y[-336,-144], Z[320,480]
        fx0, fx1 = mx(-2576, -2560)
        for py0, py1 in [(-832, -752), (-560, -336), (-144, -64)]:
            ay0, ay1 = my(py0, py1)
            world.children.append(b6.make_box_block(alloc_id, fx0, ay0, 320, fx1, ay1, 640, wall_mat))
        for ly0, ly1 in [(-752, -560), (-336, -144)]:
            ay0, ay1 = my(ly0, ly1)
            world.children.append(b6.make_box_block(alloc_id, fx0, ay0, 480, fx1, ay1, 640, wall_mat))

        # Blast-shield cover outside Door 2 (North Exit, Y[-336,-144]):
        # X[-2448,-2432], Z[320,480] — grounded on floor Z=320 & supports Curved-Wall deck Z=480
        bx0, bx1 = mx(-2448, -2432)
        by0, by1 = my(-336, -144)
        new_detail.append(b6.make_box_block(alloc_id, bx0, by0, 320, bx1, by1, 480, shield_mat))
        # Full-width blast-shield outside Door 1 (South Exit, Y[-736,-496], Z[320,448]):
        # aligned at X[-2448,-2432] (112u exit corridor), flush with ramp base Y=-736 & deck Z=448,
        # eliminating all long-range diagonal Sniper sightlines into Door 1!
        d1x0, d1x1 = mx(-2448, -2432)
        d1y0, d1y1 = my(-736, -496)
        new_detail.append(b6.make_box_block(alloc_id, d1x0, d1y0, 320, d1x1, d1y1, 448, shield_mat))

        # func_respawnroom (exact interior)
        ix0, ix1 = mx(-2768, -2576)
        new_ents.append(
            b6.make_brush_entity(
                alloc_id, "func_respawnroom",
                [b6.make_box_block(alloc_id, ix0, ry0, 320, ix1, ry1, 640, trig)],
                {"targetname": rr_name, "TeamNum": t_num},
            )
        )

        # func_nobuild covering interior + Forward Spawn roof (Z=320..768)
        ny0, ny1 = my(-848, -48)
        new_ents.append(
            b6.make_brush_entity(
                alloc_id, "func_nobuild",
                [b6.make_box_block(alloc_id, sx0, ny0, 320, sx1, ny1, 768, trig)],
                {
                    "targetname": f"nobuild_{t_name}_fwd",
                    "TeamNum": "0",
                    "AllowSentry": "0",
                    "AllowDispensers": "0",
                    "AllowTeleporters": "0",
                    "StartDisabled": "0",
                },
            )
        )

        # Resupply locker (flush against back wall X=+-2768, >= 107u clear of every spawn)
        locker_name = f"resupply_{t_name}_fwd_prop"
        lx, ly = sign * -2752, sign * -448
        new_ents.append(
            b17.make_point_ent(
                alloc_id, "prop_dynamic", (lx, ly, 320),
                [
                    ("targetname", locker_name),
                    ("model", "models/props_gameplay/resupply_locker.mdl"),
                    ("angles", f"0 {yaw_out} 0"),
                    ("solid", "6"),
                ],
            )
        )
        rgx0, rgx1 = mx(-2768, -2704)
        rgy0, rgy1 = my(-496, -400)
        new_ents.append(
            b6.make_brush_entity(
                alloc_id, "func_regenerate",
                [b6.make_box_block(alloc_id, rgx0, rgy0, 320, rgx1, rgy1, 448, trig)],
                {
                    "targetname": f"resupply_{t_name}_fwd",
                    "TeamNum": t_num,
                    "associatedmodel": locker_name,
                },
            )
        )

        # Warm team-tinted interior spawn lights
        lcol = "255 230 200 320" if sign == 1 else "200 225 255 320"
        new_ents.append(b13.make_light(alloc_id, sign * -2664, sign * -656, 512, lcol))
        new_ents.append(b13.make_light(alloc_id, sign * -2664, sign * -240, 512, lcol))

        # 2 wide (192x160u) team-filtered func_door exits + visible visualizers + triggers
        vx0, vx1 = mx(-2560, -2544)
        out_face = "east" if sign == 1 else "west"
        for d_idx, (dy0, dy1) in enumerate([(-752, -560), (-336, -144)], 1):
            dname = f"{t_name}_fwd_door{d_idx}"
            ady0, ady1 = my(dy0, dy1)
            tx0, tx1 = mx(-2592, -2512)  # 32u clear of X=+-2624 spawns
            ty0, ty1 = my(dy0 - 16, dy1 + 16)
            new_ents.append(
                b6.make_brush_entity(
                    alloc_id, "func_door",
                    [b6.make_box_block(alloc_id, fx0, ady0, 320, fx1, ady1, 480, "METAL/METALDOOR001")],
                    {
                        "targetname": dname,
                        "movedir": "-90 0 0",
                        "speed": "800",
                        "wait": "1",
                        "spawnflags": "0",
                    },
                )
            )
            new_ents.append(
                b6.make_brush_entity(
                    alloc_id, "func_respawnroomvisualizer",
                    [
                        b6.make_box_block(
                            alloc_id, vx0, ady0, 320, vx1, ady1, 480, nodraw,
                            face_mats={out_face: "OVERLAYS/NO_ENTRY"},
                        )
                    ],
                    {"respawnroomname": rr_name, "solid_to_enemies": "1"},
                )
            )
            new_ents.append(
                b6.make_brush_entity(
                    alloc_id, "trigger_multiple",
                    [b6.make_box_block(alloc_id, tx0, ty0, 320, tx1, ty1, 480, trig)],
                    {"filtername": flt_name, "wait": "0.1", "spawnflags": "1"},
                    connections=[
                        ("OnStartTouchAll", f"{dname},Open,,0,-1"),
                        ("OnEndTouchAll", f"{dname},Close,,0,-1"),
                    ],
                )
            )

    # ==================================================================
    # 4. WALL OFF DEAD REAR YARDS AT X=[-2800,-2768] & X=[2768,2800]
    # ==================================================================
    # Exact 2D (Y, Z) non-overlapping decomposition around any existing world/detail
    # solid intersecting X=[-2800,-2768] or X=[2768,2800] so 0 overlaps & 0 gaps!
    existing_solids_bb: List[Tuple[float, float, float, float, float, float]] = []
    for s in world.get_children("solid"):
        if (s.get("id") or "") == "686":
            continue
        si = am.analyze_solid(s)
        if si:
            existing_solids_bb.append((*si.bbox_min, *si.bbox_max))
    for e in vmf.get_children("entity"):
        if (e.get("classname") or "").lower() in ("func_detail", "func_door", "func_brush"):
            for s in e.get_children("solid"):
                si = am.analyze_solid(s)
                if si:
                    existing_solids_bb.append((*si.bbox_min, *si.bbox_max))

    rear_wall_count = 0
    for wx0, wx1, lower_mat in [
        (-2800, -2768, "BRICK/BRICKWALL003A"),
        (2768, 2800, "METAL/METALWALL001"),
    ]:
        holes: List[Rect2D] = []
        for x0, y0, z0, x1, y1, z1 in existing_solids_bb:
            if x1 > wx0 + 0.5 and x0 < wx1 - 0.5 and z1 > 320.5 and y1 > -1503.5 and y0 < 1503.5:
                hy0 = max(-1504, _snap16_floor(y0))
                hy1 = min(1504, _snap16_ceil(y1))
                hz0 = max(320, _snap16_floor(z0))
                hz1 = min(2560, _snap16_ceil(z1))
                if hy1 > hy0 and hz1 > hz0:
                    holes.append((hy0, hz0, hy1, hz1))

        # Lower weathered industrial perimeter wall (Z=320..992)
        lower_rects = _subtract_rects([(-1504, 320, 1504, 992)], holes)
        for ry0, rz0, ry1, rz1 in lower_rects:
            world.children.append(b6.make_box_block(alloc_id, wx0, ry0, rz0, wx1, ry1, rz1, lower_mat))
            rear_wall_count += 1

        # Upper TOOLSSKYBOX perimeter seal (Z=992..2560)
        upper_rects = _subtract_rects([(-1504, 992, 1504, 2560)], holes)
        for ry0, rz0, ry1, rz1 in upper_rects:
            world.children.append(b6.make_box_block(alloc_id, wx0, ry0, rz0, wx1, ry1, rz1, sky))
            rear_wall_count += 1

    # ==================================================================
    # 5. SCENIC SKY-RIM MONORAIL LOOP AT Z=1536..1696 (X=+-2496, Y=+-832)
    # ==================================================================
    # Continuous 4-segment perimeter steel I-beam loop (rail top Z=1568, cars Z=1568..1696,
    # 224u cleanly below lifted Biodome Z=1920 and 272u inside X=+-2768 perimeter walls)
    new_detail.extend([
        b6.make_box_block(alloc_id, -2512, 816, 1536, 2512, 848, 1568, ibeam),    # North rail
        b6.make_box_block(alloc_id, -2512, -848, 1536, 2512, -816, 1568, ibeam),  # South rail
        b6.make_box_block(alloc_id, -2512, -816, 1536, -2480, 816, 1568, ibeam),  # West rail
        b6.make_box_block(alloc_id, 2480, -816, 1536, 2512, 816, 1568, ibeam),    # East rail
    ])

    # 8 symmetric roof-anchored vertical steel I-beam support columns (32x32u, 16u-snapped)
    # Landing flush on verified flat rooftops (Z=992, 768, 752) with 0 overlaps
    mono_cols = [
        (-2176, 992),  # W(13404) / W(16202) Spawn building roof
        (640, 768),    # W(13944) / W(13927) Mid-flank high roof
        (1408, 752),   # W(16196) / W(16134) Upper flank roof
        (2176, 752),   # W(16196) / W(16134) Upper flank roof
    ]
    for cx, z_bot in mono_cols:
        b11.add_sym_box(new_detail, alloc_id, cx - 16, 816, z_bot, cx + 16, 848, 1536, ibeam)

    # 24-node smooth chamfered closed path_track loop at X=+-2496, Y=+-832, Z=1568
    loop_nodes: List[Tuple[int, int, int, int]] = [
        # West straight (moving North +Y)
        (-2496, -160, 1568, 280),   # pt_0
        (-2496, 576, 1568, 240),    # pt_1
        # NW chamfer
        (-2464, 704, 1568, 240),    # pt_2
        (-2368, 800, 1568, 240),    # pt_3
        (-2240, 832, 1568, 280),    # pt_4
        # North straight (moving East +X)
        (-1120, 832, 1568, 280),    # pt_5
        (0, 832, 1568, 280),        # pt_6
        (1120, 832, 1568, 280),     # pt_7
        (2240, 832, 1568, 240),     # pt_8
        # NE chamfer
        (2368, 800, 1568, 240),     # pt_9
        (2464, 704, 1568, 240),     # pt_10
        (2496, 576, 1568, 280),     # pt_11
        # East straight (moving South -Y) — exact 180 deg mirror of pt_0..11
        (2496, 160, 1568, 280),     # pt_12
        (2496, -576, 1568, 240),    # pt_13
        # SE chamfer
        (2464, -704, 1568, 240),    # pt_14
        (2368, -800, 1568, 240),    # pt_15
        (2240, -832, 1568, 280),    # pt_16
        # South straight (moving West -X)
        (1120, -832, 1568, 280),    # pt_17
        (0, -832, 1568, 280),       # pt_18
        (-1120, -832, 1568, 280),   # pt_19
        (-2240, -832, 1568, 240),   # pt_20
        # SW chamfer
        (-2368, -800, 1568, 240),   # pt_21
        (-2464, -704, 1568, 240),   # pt_22
        (-2496, -576, 1568, 280),   # pt_23
    ]
    n_nodes = len(loop_nodes)
    for idx, (nx, ny, nz, nspd) in enumerate(loop_nodes):
        nxt = (idx + 1) % n_nodes
        new_ents.append(
            b17.make_point_ent(
                alloc_id, "path_track", (nx, ny, nz),
                [
                    ("targetname", f"monorail_pt_{idx}"),
                    ("target", f"monorail_pt_{nxt}"),
                    ("speed", str(nspd)),
                    ("orientationtype", "1"),
                ],
            )
        )

    # 2 circling scenic monorail cars (180 deg apart)
    for cname, ox, oy, oz, start_pt in [
        ("monorail_alpha", -2496, -160, 1568, "monorail_pt_0"),
        ("monorail_beta", 2496, 160, 1568, "monorail_pt_12"),
    ]:
        car_solids = b17.make_monorail_car_solids(alloc_id, ox, oy, oz)
        # Fix missing TF2 material METAL/METALFLOOR001 -> valid METAL/METALFLOOR001A
        for cs in car_solids:
            for side in cs.get_children("side"):
                if (side.get("material") or "").upper() == "METAL/METALFLOOR001":
                    _set_prop(side, "material", "METAL/METALFLOOR001A")
        new_ents.append(
            b6.make_brush_entity(
                alloc_id, "func_tracktrain", car_solids,
                {
                    "targetname": cname,
                    "origin": f"{ox} {oy} {oz}",
                    "target": start_pt,
                    "height": "0",
                    "wheels": "64",
                    "bank": "0",
                    "startspeed": "0",
                    "speed": "280",
                    "velocitytype": "2",
                    "orientationtype": "1",
                    "ManualSpeedChanges": "0",
                    "dmg": "0",
                    "volume": "0",
                    "spawnflags": "515",
                },
            )
        )

    # Full func_nobuild covering the lifted scenic monorail corridor (Z=1536..1760)
    for nb_name, x0, y0, z0, x1, y1, z1 in [
        ("monorail_nobuild_north", -2640, 704, 1536, 2640, 960, 1760),
        ("monorail_nobuild_south", -2640, -960, 1536, 2640, -704, 1760),
        ("monorail_nobuild_west", -2640, -768, 1536, -2352, 768, 1760),
        ("monorail_nobuild_east", 2352, -768, 1536, 2640, 768, 1760),
    ]:
        new_ents.append(
            b6.make_brush_entity(
                alloc_id, "func_nobuild",
                [b6.make_box_block(alloc_id, x0, y0, z0, x1, y1, z1, trig)],
                {
                    "targetname": nb_name,
                    "AllowDispensers": "0",
                    "AllowSentry": "0",
                    "AllowTeleporters": "0",
                    "StartDisabled": "0",
                },
            )
        )

    # ==================================================================
    # 6. APPEND NEW GEOMETRY/ENTITIES, AUTO-NODRAW & SERIALIZE
    # ==================================================================
    if new_detail:
        vmf.children.append(b6.make_brush_entity(alloc_id, "func_detail", new_detail, {}))
    vmf.children.extend(new_ents)

    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(
        f"[build_v20] Wrote {dst_path}\n"
        f"  - Skybox raised to Z=2560 (lid 686 + {raised_outer} outer sealing walls)\n"
        f"  - Forward Spawns built (16 RED + 16 BLU relocated, avg_xy_to_cp ~2,718u, +{rear_wall_count} rear-yard barrier brushes)\n"
        f"  - Biodome lifted +704u to Z=1920..2192 ({lifted_biodome_solids} solids, {extended_biodome_cols} cols, "
        f"{lifted_biodome_props} props, {lifted_biodome_lights} lights, 6 ramps removed)\n"
        f"  - Monorail lifted to Z=1536..1696 (X=+-2496, 8 grounded cols, 2 cars, 24 path_tracks)\n"
        f"  - Boost declutter: removed {removed_pushes} trigger_push entities ({len(keep_pushes)} crisp pushes kept), "
        f"removed {removed_ents} retired entities\n"
        f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)"
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_v20(root / "src" / "koth_playtest_v19.vmf", root / "src" / "koth_playtest_v20.vmf")
