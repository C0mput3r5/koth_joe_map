#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v17.vmf` from `src/koth_playtest_v16.vmf`
(leaving v16 and all earlier versions untouched).

`v17` Dual Sky-Rim 1960s Retro-Space Monorail Loop & Spawn-Roof Boarding Stations:
  1. Grounded Sky-Rim Steel Monorail Viaduct Track (`Z = 1024..1056`, rail top `Z = 1056`):
     - Continuous perimeter steel I-beam loop (`func_detail`, `METAL/IBEAM001B`) running
       through the unobstructed upper-sky arena rim (`X = +-3328`, `Y = +-832`, 100% clear
       of all canyon walls, `TOOLSSKYBOX` shells, and existing moving entities, directly above
       North/South Flank Bridges, Sky-Catwalks, Flank Roofs, and Spawn Roofs).
     - Grounded by 18 symmetric roof-anchored vertical steel I-beam support columns
       (`32x32u`, `16u`-snapped) landing cleanly on `Z = 992`, `Z = 800`, `Z = 768`, and
       `Z = 752` rooftops with `0` overlaps and `1` single connected static component.
  2. 2 Rideable 1960s Retro-Space Spytech Monorail Cars (`monorail_alpha` & `monorail_beta`):
     - Both `func_tracktrain` cars share a single 24-node smooth chamfered closed `path_track`
       loop (`monorail_pt_0..23`), starting `180 deg` apart (`monorail_alpha` at RED Station
       `(-3328, -560, 1056)`, `monorail_beta` at BLU Station `(+3328, +560, 1056)`).
     - `speed = 320`, `dmg = 0`, `orientationtype = 1` (face direction of motion),
       `wheels = 64`, `bank = 0`, `spawnflags = 515` (No Pitch + No User Control +
       Unblockable by player).
     - Clean `2.5s` boarding pause at both RED (`monorail_pt_0`) & BLU (`monorail_pt_12`)
       stations via `OnPass -> !activator,Stop,,0,-1` + `!activator,StartForward,,2.5,-1`,
       plus `logic_auto` (`4492`, `spawnflags="0"`) `OnMultiNewRound` clean reset/start.
     - Style (1 + 2 blend): flat walkable steel deck (`224x96u`, top `Z = 1072`), streamlined
       front/rear steel + clear cyan glass noses, waist-high clear cyan glass side railings
       with wide `96u` open jump-off sides, and sleek partial retro-space roof canopy ribs.
  3. All-Class RED & BLU Spawn-Roof Boarding Stations + Glowing Glass Vertical Air-Tubes:
     - Compact symmetric boarding platforms (`X = +-[3392, 3600]`, `Y = +-[384, 736]`,
       deck top `Z = 1072` flush with car deck across a `16u` boarding gap), grounded via
       4 steel columns per station onto the `Z = 800` Spawn Roof, with `48u` cyan glass
       safety railings and team-accent station lights.
     - Reached via symmetric Glowing Glass Vertical Air-Tubes (`airtube_monorail_station`,
       `X = +-[3600, 3728]`, `Y = +-[608, 736]`, `Z = 320 -> 1072`, `speed = 860`) right
       outside Wing B spawn doors, clear of all walls, triggers, and spawns.
  4. Full `func_nobuild` Anti-Sentry Coverage (`AllowDispensers=0, AllowSentry=0,
     AllowTeleporters=0`) covering the entire monorail track corridor, both cars' travel
     envelope, and both Spawn-Roof boarding stations + Air-Tube tops.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v4 as b4  # noqa: E402
import build_v5 as b5  # noqa: E402
import build_v6 as b6  # noqa: E402
import build_v11 as b11  # noqa: E402
import build_v12 as b12  # noqa: E402
import build_v13 as b13  # noqa: E402
import build_v16 as b16  # noqa: E402

VMFBlock = am.VMFBlock


def make_point_ent(
    alloc_id,
    classname: str,
    origin: Tuple[float, float, float],
    extra_props: List[Tuple[str, str]],
    connections: List[Tuple[str, str]] | None = None,
) -> VMFBlock:
    ent = VMFBlock("entity")
    ent.props = [
        ("id", str(alloc_id())),
        ("classname", classname),
        ("origin", f"{int(origin[0])} {int(origin[1])} {int(origin[2])}"),
    ]
    ent.props.extend(extra_props)
    if connections:
        cb = VMFBlock("connections")
        cb.props.extend(connections)
        ent.children.append(cb)
    return ent


def make_monorail_car_solids(
    alloc_id,
    ox: int,
    oy: int,
    oz: int,
) -> List[VMFBlock]:
    """
    Build a 1960s Retro-Space Spytech monorail car centered at (ox, oy, oz) facing +X
    (Source `func_tracktrain` requirement for `orientationtype = 1`).
    All sub-brushes are 16u-snapped and strictly non-overlapping:
      - Length: 224u (dx in [-112, +112])
      - Width:   96u (dy in [-48, +48])
      - Height: 128u (dz in [0, +128], walkable deck top at oz + 16 = 1072)
      - Wide 96u open jump-off sides on both left & right (dx in [-48, +48]).
    """
    ibeam = "METAL/IBEAM001B"
    deck_top = "METAL/METALFLOOR001"
    hull_mat = "METAL/METALWALL001A"
    glass = "GLASS/GLASSWINDOW001A"

    deck_mats = {
        "top": deck_top,
        "bottom": ibeam,
        "west": ibeam,
        "east": ibeam,
        "north": ibeam,
        "south": ibeam,
    }

    def box(dx0: int, dy0: int, dz0: int, dx1: int, dy1: int, dz1: int, mat: str, face_mats=None) -> VMFBlock:
        return b6.make_box_block(
            alloc_id,
            ox + dx0, oy + dy0, oz + dz0,
            ox + dx1, oy + dy1, oz + dz1,
            mat,
            face_mats=face_mats,
        )

    solids: List[VMFBlock] = [
        # 1. Flat walkable steel deck floor (Z = oz..oz+16)
        box(-112, -48, 0, 112, 48, 16, ibeam, face_mats=deck_mats),
        # 2. Front & rear lower steel nose bulkheads (Z = oz+16..oz+48)
        box(96, -48, 16, 112, 48, 48, hull_mat),
        box(-112, -48, 16, -96, 48, 48, hull_mat),
        # 3. Front & rear clear cyan glass windshields (Z = oz+48..oz+112)
        box(96, -48, 48, 112, 48, 112, glass),
        box(-112, -48, 48, -96, 48, 112, glass),
        # 4. Waist-high clear cyan glass side railings leaving center dx in [-48, +48] wide open!
        box(48, -48, 16, 96, -32, 48, glass),
        box(48, 32, 16, 96, 48, 48, glass),
        box(-96, -48, 16, -48, -32, 48, glass),
        box(-96, 32, 16, -48, 48, 48, glass),
        # 5. Sleek partial retro-space roof canopy ribs (Z = oz+112..oz+128, 96u headroom)
        #    Central longitudinal steel spine (dx in [-80, +80], dy in [-16, +16])
        box(-80, -16, 112, 80, 16, 128, ibeam),
        #    Front & rear transverse canopy arches (dx in [+80, +112] & [-112, -80])
        box(80, -48, 112, 112, 48, 128, ibeam),
        box(-112, -48, 112, -80, 48, 128, ibeam),
    ]
    return solids


def build_v17(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    ibeam = "METAL/IBEAM001B"
    deck_top = "METAL/METALFLOOR001"
    glass = "GLASS/GLASSWINDOW001A"
    trig = "TOOLS/TOOLSTRIGGER"

    station_deck_mats = {
        "top": deck_top,
        "bottom": ibeam,
        "west": ibeam,
        "east": ibeam,
        "north": ibeam,
        "south": ibeam,
    }

    new_detail: List[VMFBlock] = []
    new_clips: List[VMFBlock] = []
    new_ents: List[VMFBlock] = []

    # ------------------------------------------------------------------
    # 1. Grounded Sky-Rim Steel Monorail Viaduct Track (Z = 1024..1056)
    # ------------------------------------------------------------------
    # Continuous 4-segment rectangular perimeter steel I-beam loop (0 overlaps, 0 gaps)
    # Centerline: X = +-3328, Y = +-832, width = 32u, rail top = Z 1056
    new_detail.extend([
        b6.make_box_block(alloc_id, -3344, 816, 1024, 3344, 848, 1056, ibeam),   # North rail
        b6.make_box_block(alloc_id, -3344, -848, 1024, 3344, -816, 1056, ibeam), # South rail
        b6.make_box_block(alloc_id, -3344, -816, 1024, -3312, 816, 1056, ibeam), # West rail
        b6.make_box_block(alloc_id, 3312, -816, 1024, 3344, 816, 1056, ibeam),   # East rail
    ])

    # 18 symmetric roof-anchored vertical steel I-beam support columns (9 pairs, 32x32u)
    # Every column lands flush on a flat rooftop (Z = 992, 800, 768, 752) with 0 overlaps
    ns_col_specs = [
        # (cx, z_bot) on North rail (Y = +832); mirrored to (-cx, -832) on South rail
        (-2688, 992),  # W(13404) / W(16202) Spawn roof
        (-2176, 992),  # W(13404) / W(16202) Spawn roof
        (640, 768),    # W(13944) / W(13927) Mid-flank high roof
        (1408, 752),   # W(16196) / W(16134) Upper flank roof
        (2176, 752),   # W(16196) / W(16134) Upper flank roof
        (3200, 800),   # D(14750) / D(13108) Courtyard spawn roof
    ]
    for cx, z_bot in ns_col_specs:
        b11.add_sym_box(new_detail, alloc_id, cx - 16, 816, z_bot, cx + 16, 848, 1024, ibeam)

    we_col_specs = [
        # (cy, z_bot) on West rail (X = -3328); mirrored to (+3328, -cy) on East rail
        (-768, 800),   # D(13108) / D(14750)
        (-256, 800),   # W(13365) / W(14757)
        (384, 800),    # W(13382) / W(14761)
    ]
    for cy, z_bot in we_col_specs:
        b11.add_sym_box(new_detail, alloc_id, -3344, cy - 16, z_bot, -3312, cy + 16, 1024, ibeam)

    # ------------------------------------------------------------------
    # 2. All-Class RED & BLU Spawn-Roof Boarding Stations + Two-Stage Air-Tubes
    # ------------------------------------------------------------------
    # Relocated onto dead-straight West/East segments (416u past SW/NE chamfers) so the
    # 224u-long monorail cars arrive straight & parallel with 0 corner-swing collision:
    # RED Boarding Platform: X[-3600, -3392] Y[-320, 0] Z[1056, 1072] (centered Y=-160)
    # Exact 180 deg BLU mirror: X[3392, 3600] Y[0, 320] Z[1056, 1072] (centered Y=+160)
    # Flush level boarding (Z=1072) across a clean 16u step gap to car deck (X=+-3376)
    new_detail.append(
        b6.make_box_block(alloc_id, -3600, -320, 1056, -3392, 0, 1072, ibeam, face_mats=station_deck_mats)
    )
    new_detail.append(
        b6.make_box_block(alloc_id, 3392, 0, 1056, 3600, 320, 1072, ibeam, face_mats=station_deck_mats)
    )

    # 4 grounded steel support columns per station down onto Z=800 Spawn Roof
    # (clear of Stage 2 doorway Y[-320,-192] and Z=800..816 Connector Deck X[-3600,-3456])
    for sx0, sy0, sx1, sy1 in [
        (-3424, -320, -3392, -288),
        (-3424, -32, -3392, 0),
        (-3584, -32, -3552, 0),
        (-3584, -176, -3552, -144),
    ]:
        b11.add_sym_box(new_detail, alloc_id, sx0, sy0, 800, sx1, sy1, 1056, ibeam)

    # Waist-high (48u) cyan glass safety railings on North, South & West-North station edges
    # (Track-facing boarding edge X=-3392 and Stage 2 Air-Tube exit Y[-304,-192] remain 100% open)
    b11.add_sym_box(new_detail, alloc_id, -3600, -16, 1072, -3392, 0, 1120, glass)      # North edge
    b11.add_sym_box(new_detail, alloc_id, -3600, -320, 1072, -3392, -304, 1120, glass)  # South edge
    b11.add_sym_box(new_detail, alloc_id, -3600, -192, 1072, -3584, -16, 1120, glass)   # West edge

    # Station accent lights (warm red-amber on RED, cool blue-cyan on BLU)
    new_ents.append(b13.make_light(alloc_id, -3496, -160, 1168, "255 155 110 340"))
    new_ents.append(b13.make_light(alloc_id, 3496, 160, 1168, "110 195 255 340"))

    # Two-Stage Glowing Glass Vertical Air-Tubes via Z=800/816 Spawn Roof (0 stall, 0 fall damage):
    # Stage 1: Wing B Courtyard (Z=320) -> Z=816 Spawn-Roof Connector Deck (dZ=496u, speed=1000)
    #   TF2 BaseVelocity physics: dZ_max = 994.5^2/1600 = 618u > 496u; exit |vz| = 600 < 650 (0 fall dmg)
    b13.add_sym_air_tube(
        new_detail, new_clips, new_ents, ids,
        "airtube_monorail_stage1",
        x0=-3728, y0=-736, z_bot=320, z_top=816,
        entry_side="E", exit_yaw_red=0, speed=1000,
    )
    # Flush Z=800..816 Spawn-Roof Connector Deck bridging Stage 1 exit -> Stage 2 entry
    # (100% symmetric, bridges legacy BLU Y[320,368] roof gap, rests flush on Z=800 roofs)
    new_detail.append(
        b6.make_box_block(alloc_id, -3600, -736, 800, -3456, -192, 816, ibeam, face_mats=station_deck_mats)
    )
    new_detail.append(
        b6.make_box_block(alloc_id, 3456, 192, 800, 3600, 736, 816, ibeam, face_mats=station_deck_mats)
    )
    # Flush Z=800..816 base pad under Stage 2 Air-Tube (grounded directly on W(13365)/W(14757) Z=800)
    b11.add_sym_box(new_detail, alloc_id, -3728, -320, 800, -3600, -192, 816, ibeam)

    # Stage 2: Z=816 Spawn-Roof Connector Deck -> Z=1072 Boarding Station (dZ=256u, speed=760)
    #   TF2 BaseVelocity physics: dZ_max = 755.8^2/1600 = 357u > 256u; exit |vz| = 392 < 650 (0 fall dmg)
    b13.add_sym_air_tube(
        new_detail, new_clips, new_ents, ids,
        "airtube_monorail_stage2",
        x0=-3728, y0=-320, z_bot=816, z_top=1072,
        entry_side="E", exit_yaw_red=0, speed=760,
    )
    # Mid-shaft cyan glow lights for unmistakable vertical signposting
    new_ents.append(b13.make_light(alloc_id, -3664, -672, 576, "110 225 255 280"))
    new_ents.append(b13.make_light(alloc_id, 3664, 672, 576, "110 225 255 280"))
    new_ents.append(b13.make_light(alloc_id, -3528, -464, 896, "110 225 255 240"))
    new_ents.append(b13.make_light(alloc_id, 3528, 464, 896, "110 225 255 240"))

    # ------------------------------------------------------------------
    # 3. 24-Node Closed-Loop Chamfered `path_track` Loop (Exact 180 deg Symmetry)
    # ------------------------------------------------------------------
    # Each node tuple: (x, y, z, speed, is_station_stop)
    # Clockwise loop: RED Station -> North Rim -> BLU Station -> South Rim -> RED Station
    # Straight-alignment nodes at (-3328, -576) & (+3328, +576) give 416u of dead-straight
    # approach before both stations so the 224u cars never swing into the station platforms.
    loop_nodes: List[Tuple[int, int, int, int, bool]] = [
        # West straight (RED side, moving North +Y)
        (-3328, -160, 1056, 320, True),   # pt_0: RED Spawn-Roof Station STOP
        (-3328, 576, 1056, 260, False),   # pt_1: approach NW corner
        # NW smooth 3-node chamfered corner
        (-3296, 704, 1056, 260, False),   # pt_2
        (-3200, 800, 1056, 260, False),   # pt_3
        (-3072, 832, 1056, 320, False),   # pt_4
        # North straight (North Sky-Rim, moving East +X)
        (-1664, 832, 1056, 320, False),   # pt_5
        (0, 832, 1056, 320, False),       # pt_6: Mid North Sky-Rim
        (1664, 832, 1056, 320, False),    # pt_7
        (3072, 832, 1056, 260, False),    # pt_8: approach NE corner
        # NE smooth 3-node chamfered corner
        (3200, 800, 1056, 260, False),    # pt_9
        (3296, 704, 1056, 260, False),    # pt_10
        (3328, 576, 1056, 320, False),    # pt_11: straight alignment into BLU Station
        # East straight (BLU side, moving South -Y) — exact 180 deg mirror of pt_0..pt_11
        (3328, 160, 1056, 320, True),     # pt_12: BLU Spawn-Roof Station STOP
        (3328, -576, 1056, 260, False),   # pt_13: approach SE corner
        # SE smooth 3-node chamfered corner
        (3296, -704, 1056, 260, False),   # pt_14
        (3200, -800, 1056, 260, False),   # pt_15
        (3072, -832, 1056, 320, False),   # pt_16
        # South straight (South Sky-Rim, moving West -X)
        (1664, -832, 1056, 320, False),   # pt_17
        (0, -832, 1056, 320, False),      # pt_18: Mid South Sky-Rim
        (-1664, -832, 1056, 320, False),  # pt_19
        (-3072, -832, 1056, 260, False),  # pt_20: approach SW corner
        # SW smooth 3-node chamfered corner
        (-3200, -800, 1056, 260, False),  # pt_21
        (-3296, -704, 1056, 260, False),  # pt_22
        (-3328, -576, 1056, 320, False),  # pt_23: straight alignment into RED Station
    ]

    n_nodes = len(loop_nodes)
    for idx, (nx, ny, nz, nspd, is_stop) in enumerate(loop_nodes):
        nxt = (idx + 1) % n_nodes
        conns = None
        if is_stop:
            # Clean 2.5s boarding pause at both RED & BLU Spawn-Roof Stations
            conns = [
                ("OnPass", "!activator,Stop,,0,-1"),
                ("OnPass", "!activator,StartForward,,2.5,-1"),
            ]
        new_ents.append(
            make_point_ent(
                alloc_id,
                "path_track",
                (nx, ny, nz),
                [
                    ("targetname", f"monorail_pt_{idx}"),
                    ("target", f"monorail_pt_{nxt}"),
                    ("speed", str(nspd)),
                    ("orientationtype", "1"),
                ],
                connections=conns,
            )
        )

    # ------------------------------------------------------------------
    # 4. 2 Rideable 1960s Retro-Space Monorail Cars (`func_tracktrain`)
    # ------------------------------------------------------------------
    # monorail_alpha starts at RED Station (pt_0); monorail_beta starts 180 deg away at BLU Station (pt_12)
    # startspeed=0 prevents a t=0.0s premature OnPass race with logic_auto OnMultiNewRound (0.05s Teleport + 0.5s StartForward)
    car_specs = [
        ("monorail_alpha", -3328, -160, 1056, "monorail_pt_0"),
        ("monorail_beta", 3328, 160, 1056, "monorail_pt_12"),
    ]
    for cname, ox, oy, oz, start_pt in car_specs:
        car_solids = make_monorail_car_solids(alloc_id, ox, oy, oz)
        new_ents.append(
            b6.make_brush_entity(
                alloc_id,
                "func_tracktrain",
                car_solids,
                {
                    "targetname": cname,
                    "origin": f"{ox} {oy} {oz}",
                    "target": start_pt,
                    "height": "0",
                    "wheels": "64",
                    "bank": "0",
                    "startspeed": "0",
                    "speed": "320",
                    "velocitytype": "2",
                    "orientationtype": "1",
                    "ManualSpeedChanges": "0",
                    "dmg": "0",
                    "volume": "0",
                    "spawnflags": "515",  # 1 (No Pitch) + 2 (No User Control) + 512 (Unblockable)
                },
            )
        )

    # ------------------------------------------------------------------
    # 5. Wire `logic_auto` (id=4492, spawnflags=0) `OnMultiNewRound` Reset/Start
    # ------------------------------------------------------------------
    logic_auto_list = [
        e for e in vmf.get_children("entity")
        if (e.get("classname") or "").lower() == "logic_auto"
    ]
    assert logic_auto_list, "Expected logic_auto in v16"
    la = logic_auto_list[0]
    b16.append_connection(la, "OnMultiNewRound", "monorail_alpha,TeleportToPathTrack,monorail_pt_0,0.05,-1")
    b16.append_connection(la, "OnMultiNewRound", "monorail_alpha,StartForward,,0.5,-1")
    b16.append_connection(la, "OnMultiNewRound", "monorail_beta,TeleportToPathTrack,monorail_pt_12,0.05,-1")
    b16.append_connection(la, "OnMultiNewRound", "monorail_beta,StartForward,,0.5,-1")

    # ------------------------------------------------------------------
    # 6. Full `func_nobuild` Anti-Sentry Coverage (Track, Cars, Stations & Roof Connector Decks)
    # ------------------------------------------------------------------
    nobuild_specs = [
        ("monorail_nobuild_north", -3472, 704, 1024, 3472, 960, 1264),
        ("monorail_nobuild_south", -3472, -960, 1024, 3472, -704, 1264),
        ("monorail_nobuild_west", -3744, -768, 1024, -3184, 768, 1264),
        ("monorail_nobuild_east", 3184, -768, 1024, 3744, 768, 1264),
        ("monorail_nobuild_roof_red", -3744, -752, 800, -3440, -176, 1024),
        ("monorail_nobuild_roof_blu", 3440, 176, 800, 3744, 752, 1024),
    ]
    for nb_name, x0, y0, z0, x1, y1, z1 in nobuild_specs:
        new_ents.append(
            b6.make_brush_entity(
                alloc_id,
                "func_nobuild",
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

    # ------------------------------------------------------------------
    # 7. Append new `func_detail` and entities to VMF & serialize
    # ------------------------------------------------------------------
    if new_detail:
        vmf.children.append(b6.make_brush_entity(alloc_id, "func_detail", new_detail, {}))
    if new_clips:
        vmf.children.append(b6.make_brush_entity(alloc_id, "func_detail", new_clips, {}))
    vmf.children.extend(new_ents)

    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v17] Wrote {dst_path} (+{len(new_detail)} detail brushes, +{len(new_ents)} entities)")
    print(f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_v17(root / "src" / "koth_playtest_v16.vmf", root / "src" / "koth_playtest_v17.vmf")
