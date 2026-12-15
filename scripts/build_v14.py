#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v14.vmf` from `src/koth_playtest_v13.vmf`
(leaving v13 and all earlier versions untouched).

`v14` Pipe Elevation, Dual "Skeet Shoot" Ski-Jump Ramps, Skylight Air-Tubes,
Anti-Sniper Guardrails & Sheltered Under-Pipe Basement Access:
  1. Fix Floating `hyperboost_pipe_roof_red/blu` (25333/25341) + Internal Skylight Air-Tubes:
     - Removes floating `hyperboost_pipe_roof_red/blu` (and orphan lights 25331/25332).
     - Removes 2 symmetric pairs of pre-cut skylight grates (23763/23826/24022/24085 at
       X=±[960,1088]) and installs 4 `128x128` Glowing Glass Vertical Air-Tubes
       (Z=320 -> 544) straight through the existing ceiling holes (0 world-brush splits,
       flush grate rim caps on leftover 48u slots, smooth walk-in angled base booster).
  2. Upward Elevation (Z=672 Cantilevered Overlook Lofts + Z=752 Roof-House Perches)
     + Anti-Sniper Guardrails:
     - Raises center gateway headers (24663/24677) and flank gateway headers (22564/22536)
       to Z=896, and widens the center gateway (22487/22578) cleanly for Off-Center Skeet.
     - Adds symmetric Z=672 Cantilevered Overlook Lofts (Y=±[1376,1536], CP dist ~1,498u < 1,550u,
       48u waist cover + smooth 29.7-deg ramp from Z=544 pipe roof).
     - Adds symmetric Z=752 Roof-House Perches on top of the pipes (accessible via 26.6-deg
       ramp from Z=672, with 48u waist cover + roof-house canopy).
     - Extends pipe-roof `func_nobuild` (25489/25497) to Z=960 covering all perches & balconies.
     - Adds Z=[704,832] Rocket Fairing upper cap (X=[-32,32], Y=[-288,288]) blocking 3,168u
       pipe-to-pipe sniper duels, raises `crane_boom` (20849) +128u clear above Z=832, and
       adds 128u Courtyard-end parapets (Z=[544,672]) blocking 741u Wing B spawncamp sightlines.
  3. Dual "Skeet Shoot" Physical Ski-Jump Ramps per Side (4 Total, Symmetric, Z=544 Roofs):
     - Flank Roof Skeet (X=±576): Removes obstructing roof baffles 25377/25384 and builds
       physical 21.8-deg sloped `func_detail` ski-jump ramps + `trigger_push`
       (`skeet_flank_north/south`, pitch=-38, speed=980) + orange signpost lights shooting
       cleanly onto the Middle Ramps (19867/19873 / 20545/20566).
     - Off-Center Roof Skeet (X=±160): Builds physical 21.8-deg sloped `func_detail` ski-jump
       ramps + `trigger_push` (`skeet_mid_north/south`, pitch=-36, speed=1060) + orange
       signpost lights soaring over Sky-Catwalk (Z=592) onto Mid CP Arena (Z=320).
     - Keeps ground `pipe_slingshot_north/south` (Z=320) intact.
  4. Sheltered Indoor Under-Pipe Basement Access (Z=320 <-> Z=48):
     - Splits pipe floors 23623/23630 in baffle-free bays (X=±[192,416], |Y|=[1568,1744]),
       leaving a full 128u bypass walkway (|Y|=[1744,1872]).
     - Encloses the entire under-pipe chamber (Z=[16,288]) in watertight 32u world brushes.
     - Splits canyon walls 22494/22571 (|Y|=[1504,1536]) to punch clean Z=[48,240] doorways
       (X=±[192,352]) into the Z=48 Basement (7133).
     - Installs a smooth sheltered 35.0-deg stairwell/ramp down (0 fall damage) right beside
       a Glowing Glass Return Air-Tube (`airtube_basement_pipe`, Z=48 -> 320).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Set

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v4 as b4  # noqa: E402
import build_v5 as b5  # noqa: E402
import build_v6 as b6  # noqa: E402
import build_v10 as b10  # noqa: E402
import build_v11 as b11  # noqa: E402
import build_v12 as b12  # noqa: E402
import build_v13 as b13  # noqa: E402

VMFBlock = am.VMFBlock


def add_sym_skeet_ramp(
    detail_dst: List[VMFBlock],
    ents_dst: List[VMFBlock],
    ids: b4.IDAllocator,
    name_north: str,
    name_south: str,
    x0: int,
    x1: int,
    y_exit: int,
    y_back: int,
    z_floor: int,
    z_crest: int,
    pitch: int,
    speed: int,
    trig_top: int = 688,
) -> None:
    """
    Build a symmetric pair of physical sloped `func_detail` ski-jump ramps +
    grounded `trigger_push` + warm orange signpost lights on the North (Y>0)
    and South (Y<0) pipe roofs.
    """
    alloc_id = ids.alloc
    ramp_mat = "METAL/METALFLOOR001A"
    # North ramp rises toward -Y (from y_back at z_floor up to y_exit at z_crest)
    # Use a 144u physical ski-jump ramp (24.0 deg for 64u rise) inside the 160u trigger envelope
    ramp_back = y_exit + 144
    b13.add_sym_wedge(
        detail_dst, ids,
        x0, y_exit, x1, ramp_back,
        z_floor, z_floor, z_crest, "-Y", ramp_mat,
    )
    # Grounded trigger_push sitting flush on z_floor over the ski-jump ramp
    ents_dst.append(
        b11.make_trigger_push(
            alloc_id, name_north,
            x0, y_exit, z_floor, x1, y_back, trig_top,
            f"{pitch} 270 0", speed,
        )
    )
    ents_dst.append(
        b11.make_trigger_push(
            alloc_id, name_south,
            -x1, -y_back, z_floor, -x0, -y_exit, trig_top,
            f"{pitch} 90 0", speed,
        )
    )
    # Warm orange signpost lights above each ski-jump crest
    cx = (x0 + x1) // 2
    cy = (y_exit + y_back) // 2
    ents_dst.append(b13.make_light(alloc_id, cx, cy, z_crest + 64, "255 165 55 300"))
    ents_dst.append(b13.make_light(alloc_id, -cx, -cy, z_crest + 64, "255 165 55 300"))


def build_v14(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    world = vmf.get_children("world")[0]
    ents = vmf.get_children("entity")

    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    # ------------------------------------------------------------------
    # 1. Entity cleanups & updates:
    #    - Remove floating hyperboost_pipe_roof_red/blu (25333/25341) + lights (25331/25332)
    #    - Raise crane_boom (20849) +128u clear of Z=[704,832] Rocket Fairing upper cap
    #    - Expand crane_boom nobuild (22155), Rocket Fairing nobuild (23515),
    #      and Pipe-Roof nobuilds (25489/25497) to Z=960 covering all perches & balconies
    # ------------------------------------------------------------------
    remove_ent_ids: Set[str] = {"25333", "25341", "25331", "25332"}
    removed_ents = 0
    raised_crane = 0
    updated_nobuilds = 0

    kept_vmf_children = []
    for ch in vmf.children:
        if ch.name != "entity":
            kept_vmf_children.append(ch)
            continue
        eid = ch.get("id") or ""
        tn = (ch.get("targetname") or "").lower()
        if eid in remove_ent_ids or tn in ("hyperboost_pipe_roof_red", "hyperboost_pipe_roof_blu"):
            removed_ents += 1
            continue
        if tn == "crane_boom":
            b5.set_prop(ch, "origin", "0 0 1088")
            for sb in ch.get_children("solid"):
                b11.translate_solid(sb, 0.0, 0.0, 128.0)
            raised_crane += 1
        elif eid == "22155":
            ch.children = [
                b6.make_box_block(alloc_id, -320, -256, 560, 320, 256, 1104, "TOOLS/TOOLSTRIGGER")
            ]
            updated_nobuilds += 1
        elif eid == "23515":
            ch.children = [
                b6.make_box_block(alloc_id, -64, -304, 560, 64, 304, 960, "TOOLS/TOOLSTRIGGER")
            ]
            updated_nobuilds += 1
        elif eid == "25489":
            # North Pipe-Roof + Cantilevered Loft + Roof-House Perch func_nobuild up to Z=960
            ch.children = [
                b6.make_box_block(alloc_id, -1280, 1360, 544, 1280, 1904, 960, "TOOLS/TOOLSTRIGGER")
            ]
            updated_nobuilds += 1
        elif eid == "25497":
            # South Pipe-Roof + Cantilevered Loft + Roof-House Perch func_nobuild up to Z=960
            ch.children = [
                b6.make_box_block(alloc_id, -1280, -1904, 544, 1280, -1360, 960, "TOOLS/TOOLSTRIGGER")
            ]
            updated_nobuilds += 1
        kept_vmf_children.append(ch)
    vmf.children = kept_vmf_children

    # ------------------------------------------------------------------
    # 2. Remove 4 pre-cut skylight grates (23763/23826/24022/24085) and
    #    2 obstructing Flank Roof Skeet baffles (25377/25384) from func_detail
    # ------------------------------------------------------------------
    remove_detail_ids: Set[str] = {
        "23763", "23826", "24022", "24085",  # skylight grates at X=±[960,1088]
        "25377", "25384",                     # obstructing roof baffles at X=±640
        "25461", "25468",                     # legacy cover crates blocking Z=544->672 ramp entrance
    }
    removed_detail = 0
    for e in vmf.get_children("entity"):
        if (e.get("classname") or "").lower() == "func_detail":
            before = len(e.children)
            e.children = [
                ch for ch in e.children
                if not (ch.name == "solid" and (ch.get("id") or "") in remove_detail_ids)
            ]
            removed_detail += before - len(e.children)

    # ------------------------------------------------------------------
    # 3. World brush splits (all watertight, 16u-snapped, 0.0u symmetry):
    #    - 24663/24677: Raise center gateway headers Z=768 -> Z=896
    #    - 22487/22578: Widen center gateway (X=[-256,-128] / [128,256] open Z=[544,896])
    #    - 22564/22536: Open flank gateway (X=[-736,-528] / [528,736] open Z=[544,896])
    #    - 23623/23630: Split pipe floors for under-pipe basement chamber (X=±[192,416], |Y|=[1568,1744])
    #    - 22494/22571: Punch clean Z=[48,240] basement doorways (X=±[192,352])
    # ------------------------------------------------------------------
    split_world_ids: Set[str] = {
        "24663", "24677",
        "22487", "22578",
        "22564", "22536",
        "23623", "23630",
        "22494", "22571",
    }
    removed_world = 0
    kept_world = []
    for ch in world.children:
        if ch.name == "solid" and (ch.get("id") or "") in split_world_ids:
            removed_world += 1
            continue
        kept_world.append(ch)
    world.children = kept_world

    new_world: List[VMFBlock] = []
    new_detail: List[VMFBlock] = []
    new_clips: List[VMFBlock] = []
    new_ents: List[VMFBlock] = []

    wall_mat = "CONCRETE/CONCRETEWALL002C"
    brick_mat = "BRICK/BRICKWALL003A"
    floor_mat = "METAL/METALFLOOR001A"
    deck_mat = "CONCRETE/CONCRETEFLOOR002"
    metal_mat = "METAL/METALWALL001A"
    ibeam_mat = "METAL/IBEAM001B"

    # 3a. Center gateway headers raised to Z=896 (replaces 24663 & 24677)
    b11.add_sym_box(new_world, alloc_id, -128, 1504, 896, 128, 1536, 1600, wall_mat)

    # 3b. Widened center gateway side walls (replaces 22487 [-512,-128] & mirror 22578 [128,512])
    # North pillar starts at -496 (cleanly abutting legacy 22550 [-528,-496] with 0 overlap);
    # South pillar splits cleanly around legacy world(79) [400,-1536,0]..[768,-944,112].
    new_world.append(b6.make_box_block(alloc_id, -496, 1504, 0, -256, 1536, 1600, wall_mat))
    new_world.append(b6.make_box_block(alloc_id, 256, -1536, 0, 400, -1504, 1600, wall_mat))
    new_world.append(b6.make_box_block(alloc_id, 400, -1536, 112, 512, -1504, 1600, wall_mat))
    b11.add_sym_box(new_world, alloc_id, -256, 1504, 0, -128, 1536, 544, wall_mat)
    b11.add_sym_box(new_world, alloc_id, -256, 1504, 896, -128, 1536, 1600, wall_mat)

    # 3c. Flank gateway headers raised to Z=896 (replaces 22564 [-736,-528] & mirror 22536 [528,736])
    # Lower lintel [512,544] flush with pipe roof + upper header [896,1600]
    b11.add_sym_box(new_world, alloc_id, -736, 1504, 512, -528, 1536, 544, brick_mat)
    b11.add_sym_box(new_world, alloc_id, -736, 1504, 896, -528, 1536, 1600, brick_mat)

    # 3d. Split pipe floors (replaces 23623 & mirror 23630) around X=[192,416], Y=[1568,1744]
    # Leaves full 128u bypass walkway along Y=[1744,1872] and solid strip under wall 22697 at Y=[1536,1568]
    b11.add_sym_box(new_world, alloc_id, -2800, 1536, 288, 192, 1904, 320, floor_mat)
    b11.add_sym_box(new_world, alloc_id, 416, 1536, 288, 2800, 1904, 320, floor_mat)
    b11.add_sym_box(new_world, alloc_id, 192, 1536, 288, 416, 1568, 320, floor_mat)
    b11.add_sym_box(new_world, alloc_id, 192, 1744, 288, 416, 1904, 320, floor_mat)

    # 3e. Split canyon walls (replaces 22494 [128,640] & mirror 22571 [-640,-128])
    # Punches clean Z=[48,240] basement doorway at X=[192,352] (160u wide x 192u tall),
    # AND opens a Z=[752,896] panoramic sniper window across X=[128,352] for the Z=752 Roof-House Perch.
    # Note: X=±[352,640] is already sealed full-height by legacy world cliffs 23/1306 & 16/392.
    b11.add_sym_box(new_world, alloc_id, 128, 1504, 0, 192, 1536, 752, wall_mat)
    b11.add_sym_box(new_world, alloc_id, 192, 1504, 0, 352, 1536, 48, wall_mat)
    b11.add_sym_box(new_world, alloc_id, 192, 1504, 240, 352, 1536, 752, wall_mat)
    b11.add_sym_box(new_world, alloc_id, 128, 1504, 896, 352, 1536, 1600, wall_mat)

    # 3f. Watertight 32u world enclosure for Under-Pipe Basement Chambers (Z=[16,288])
    # Floor (Z=16..48), North back wall (Y=1744..1776), West/East side walls (X=160..192, 416..448)
    b11.add_sym_box(new_world, alloc_id, 160, 1536, 16, 448, 1776, 48, wall_mat)
    b11.add_sym_box(new_world, alloc_id, 160, 1744, 48, 448, 1776, 288, wall_mat)
    b11.add_sym_box(new_world, alloc_id, 160, 1536, 48, 192, 1744, 288, wall_mat)
    b11.add_sym_box(new_world, alloc_id, 416, 1536, 48, 448, 1744, 288, wall_mat)

    # ------------------------------------------------------------------
    # 4. Internal Skylight Glowing Glass Vertical Air-Tubes (Z=320 -> 544)
    #    4 tubes (2 symmetric pairs) straight through pre-cut skylight holes X=±[960,1088]
    # ------------------------------------------------------------------
    # Pair A: North-West [-1088,-960]x[1632,1760] & South-East mirror [960,1088]x[-1760,-1632]
    b13.add_sym_air_tube(
        new_detail, new_clips, new_ents, ids,
        "airtube_pipe_west",
        x0=-1088, y0=1632, z_bot=320, z_top=544,
        entry_side="W", exit_yaw_red=0, speed=740,
    )
    # Pair B: North-East [960,1088]x[1632,1760] & South-West mirror [-1088,-960]x[-1760,-1632]
    b13.add_sym_air_tube(
        new_detail, new_clips, new_ents, ids,
        "airtube_pipe_east",
        x0=960, y0=1632, z_bot=320, z_top=544,
        entry_side="E", exit_yaw_red=180, speed=740,
    )
    # Flush 48u grate rim caps sealing the leftover Y=±[1760,1808] skylight slots at Z=[528,544]
    b11.add_sym_box(new_detail, alloc_id, -1088, 1760, 528, -960, 1808, 544, "METAL/METALGRATE011A")
    b11.add_sym_box(new_detail, alloc_id, 960, 1760, 528, 1088, 1808, 544, "METAL/METALGRATE011A")

    # ------------------------------------------------------------------
    # 5. Sheltered Under-Pipe Basement Stairwell/Ramp Down + Return Air-Tube (Z=48 -> 320)
    # ------------------------------------------------------------------
    # Glowing Glass Return Air-Tube (Z=48 -> 320) right inside chamber: X=[192,320], Y=[1616,1744]
    # Walk in from South (S, basement doorway at Y=1536), exit North (+Y, yaw=90) onto 128u bypass
    b13.add_sym_air_tube(
        new_detail, new_clips, new_ents, ids,
        "airtube_basement_pipe",
        x0=192, y0=1616, z_bot=48, z_top=320,
        entry_side="S", exit_yaw_red=90, speed=760,
    )
    # Smooth sheltered 37.9-deg ramp down (X=[320,416], Y=[1600,1744], Z=320 -> 208, Z_bot=192)
    # Ramp ends at Y=1600 (32u clear of Y=1568 ceiling lip, 64u clear drop shaft to Y=1536 cliff;
    # 160u drop onto Z=48 floor -> 0 fall damage; TF2 fall dmg starts at >264u)
    b13.add_sym_wedge(
        new_detail, ids,
        320, 1600, 416, 1744,
        192, 208, 320, "+Y", floor_mat,
    )
    # Warm lighting inside under-pipe stairwell/basement entry chamber
    new_ents.append(b13.make_light(alloc_id, 368, 1600, 240, "255 215 160 260"))
    new_ents.append(b13.make_light(alloc_id, -368, -1600, 240, "255 215 160 260"))
    new_ents.append(b13.make_light(alloc_id, 272, 1568, 160, "255 215 160 240"))
    new_ents.append(b13.make_light(alloc_id, -272, -1568, 160, "255 215 160 240"))

    # ------------------------------------------------------------------
    # 6. Upward Elevation: Z=672 Cantilevered Overlook Lofts + Z=752 Roof-House Perches
    # ------------------------------------------------------------------
    # 6a. Z=672 Cantilevered Overlook Loft (X=[-96,128], Y=[1376,1536], CP dist ~1,498u < 1,550u)
    b11.add_sym_box(new_detail, alloc_id, -96, 1376, 656, 128, 1536, 672, deck_mat)
    # 48u waist-high cover along cantilevered front edge (Z=672..720)
    b11.add_sym_box(new_detail, alloc_id, -96, 1376, 672, 128, 1392, 720, metal_mat)
    # Structural steel support brackets under cantilever (flush against canyon wall Y=1504)
    b11.add_sym_box(new_detail, alloc_id, -96, 1488, 544, -80, 1504, 656, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 112, 1488, 544, 128, 1504, 656, ibeam_mat)
    # Pipe-side Z=672 landing deck connecting cantilever to both ramps (X=[-96,128], Y=[1536,1840])
    b11.add_sym_box(new_detail, alloc_id, -96, 1536, 656, 128, 1840, 672, deck_mat)
    # Smooth 29.7-deg ramp climbing Z=544 -> 672 from Pipe Roof onto Z=672 landing
    b13.add_sym_wedge(
        new_detail, ids,
        128, 1568, 352, 1696,
        544, 544, 672, "-X", deck_mat,
    )

    # 6b. Z=752 Roof-House Perch on top of the pipes (X=[288,544], Y=[1568,1872], 192u headroom below)
    # Smooth 26.6-deg ramp climbing Z=672 -> 752 from Z=672 landing
    b13.add_sym_wedge(
        new_detail, ids,
        128, 1712, 288, 1840,
        656, 672, 752, "+X", deck_mat,
    )
    # Roof-House floor deck (Z=736..752)
    b11.add_sym_box(new_detail, alloc_id, 288, 1568, 736, 544, 1872, 752, deck_mat)
    # 48u waist-high sniper cover along Mid-facing West edge (X=288..304, Y=1568..1712, clear of ramp entry Y=1712..1840)
    b11.add_sym_box(new_detail, alloc_id, 288, 1568, 752, 304, 1712, 800, metal_mat)
    # 48u waist-high parapet along South edge (Y=1568..1584, X=304..544)
    b11.add_sym_box(new_detail, alloc_id, 304, 1568, 752, 544, 1584, 800, metal_mat)
    # Roof-House corner posts (Z=752..880) + overhead industrial canopy (Z=880..896)
    b11.add_sym_box(new_detail, alloc_id, 288, 1856, 752, 304, 1872, 880, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 528, 1856, 752, 544, 1872, 880, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 528, 1584, 752, 544, 1600, 880, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 288, 1568, 880, 544, 1872, 896, metal_mat)
    # Support struts under Roof-House outer corners (Z=544..736, clear of Z=544 walkway & cover)
    b11.add_sym_box(new_detail, alloc_id, 528, 1568, 544, 544, 1584, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 528, 1856, 544, 544, 1872, 736, ibeam_mat)

    # ------------------------------------------------------------------
    # 7. Anti-Sniper Guardrails:
    #    - Z=[704,832] Rocket Fairing upper cap (X=[-32,32], Y=[-288,288])
    #    - 128u Courtyard-end parapets blocking 741u Wing B spawncamp sightlines
    # ------------------------------------------------------------------
    # Rocket Fairing upper cap (cleanly abutting v12 fairing top at Z=704, 0 overlap)
    new_detail.append(b6.make_box_block(alloc_id, -32, -288, 816, 32, 288, 832, ibeam_mat))
    b11.add_sym_box(new_detail, alloc_id, -32, 272, 704, 32, 288, 816, ibeam_mat)
    new_detail.append(b6.make_box_block(alloc_id, -16, -272, 704, 16, 272, 816, metal_mat))
    new_detail.append(b6.make_box_block(alloc_id, -32, -192, 720, -16, 192, 800, "METAL/METALWALL001"))
    new_detail.append(b6.make_box_block(alloc_id, 16, -192, 720, 32, 192, 800, "METAL/METALWALL001"))

    # 128u Courtyard-end parapets (North-East X=[2560,2768], Y=[1504,1520] & South-West mirror)
    # Blocks 741u pipe-roof spawncamp sightlines onto blue_wingb_door1 / red_wingb_door1
    b11.add_sym_box(new_detail, alloc_id, 2560, 1504, 544, 2768, 1520, 672, metal_mat)

    # ------------------------------------------------------------------
    # 8. Dual "Skeet Shoot" Physical Ski-Jump Ramps per Side (4 Total, Symmetric)
    # ------------------------------------------------------------------
    # Flank Roof Skeet (X=±608): shoots straight onto Middle Ramps (19867/19873 / 20545/20566)
    # Shifted 32u clear of gateway pillar 22550/22515 (X=±528) so full ramp width clears cleanly
    add_sym_skeet_ramp(
        new_detail, new_ents, ids,
        "skeet_flank_north", "skeet_flank_south",
        x0=-656, x1=-560, y_exit=1568, y_back=1728,
        z_floor=544, z_crest=608,
        pitch=-38, speed=980, trig_top=688,
    )
    # Off-Center Roof Skeet (X=±160): soars over Sky-Catwalk (Z=592) onto Mid CP Arena (Z=320)
    add_sym_skeet_ramp(
        new_detail, new_ents, ids,
        "skeet_mid_north", "skeet_mid_south",
        x0=-208, x1=-112, y_exit=1632, y_back=1792,
        z_floor=544, z_crest=608,
        pitch=-36, speed=1060, trig_top=688,
    )

    # ------------------------------------------------------------------
    # Append new world solids, func_detail, and entities + auto-NODRAW
    # ------------------------------------------------------------------
    world.children.extend(new_world)

    detail_ent = VMFBlock("entity")
    detail_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    detail_ent.children.extend(new_detail)
    vmf.children.append(detail_ent)

    if new_clips:
        clip_ent = VMFBlock("entity")
        clip_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
        clip_ent.children.extend(new_clips)
        vmf.children.append(clip_ent)

    vmf.children.extend(new_ents)

    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v14] Wrote {dst_path}")
    print(f"  - Removed floating pipe hyper-boosts & lights: {removed_ents}")
    print(f"  - Raised crane_boom (+128u clear of Z=832 Rocket Fairing cap): {raised_crane} (nobuilds updated: {updated_nobuilds})")
    print(f"  - Removed skylight grates (4) & obstructing roof baffles (2): {removed_detail}")
    print(f"  - Split world brushes (gateways, pipe floors, basement doorways): {removed_world} -> {len(new_world)} new world solids")
    print(f"  - Added v14 detail solids (air-tubes, lofts, roof-houses, guardrails, skeet ramps, stairwell): {len(new_detail)}")
    print(f"  - Added v14 entities (air-tube pushes, skeet pushes, lights): {len(new_ents)}")
    print(f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    build_v14(
        root / "src" / "koth_playtest_v13.vmf",
        root / "src" / "koth_playtest_v14.vmf",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
