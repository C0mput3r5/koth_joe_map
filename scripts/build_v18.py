#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v18.vmf` from `src/koth_playtest_v17.vmf`
(leaving v17 and all earlier versions untouched).

`v18` Grounded Shattered Glass Biodome Canopy & Jungle Greenhouse Biome Pass:
  1. Grounded Shattered Glass Biodome Canopy Overhead (`Z = 1,216..1,488`):
     - Cleanly ABOVE the `v17` Monorail car sweep (`Z <= 1,184`, `32u` air gap) and BELOW
       the `Z = 1,600` skybox (`112u` headroom above the apex).
     - Grounded by 10 symmetric roof-anchored vertical steel I-beam columns (`32x32u`,
       `16u`-snapped, `Z = 752/768 -> 1,216`) + 2 symmetric canyon-cliff steel buttresses
       (`Z = 1,216..1,248`, `Y = +-768..+-960`), all 100% clear of the rotated monorail
       OBB sweep (`|Y| in [784, 880], Z in [1056, 1184]`), preserving `1` single connected
       static-solid component and `0` overlaps.
     - 3 walkable terraced broken-glass dome tiers (`GLASS/GLASSWINDOW001A`, `16u`-thick
       solid slabs at `Z = 1,248`, `1,328`, `1,408`) framed by `METAL/IBEAM001B` geodesic
       ring beams & crown arch ribs (`Z = 1,408..1,488`), connected by smooth `26.6 deg`
       walkable glass ramps between tiers so players who jump/boost up from the monorail
       or roofs can walk and fight across the broken glass canopy.
     - Wide jagged shattered open holes over Mid CP (`X[-320,+320] Y[-192,+192]`) and
       flanks so high bombs, Skeet-Shoot arcs, and golden greenhouse sunlight pour through.
     - Full `func_nobuild` (`AllowDispensers=0, AllowSentry=0, AllowTeleporters=0`)
       covering the entire walkable biodome canopy (`Z = 1,216..1,568`).
  2. Jungle Greenhouse Biome Pass (100% VPK-Verified Stock TF2 `STATIC_PROP=True` Foliage,
     `solid = 0`, `0.0u` 180-deg rotational symmetry, `0` floating props):
     - Lush hanging jungle vines (`hanging_vine02`, `island_hanging_vine03_shorter`) draped
       along the biodome steel arches, ring beams, and perimeter columns.
     - Overgrown botanical clusters (`island_plant01..06`, `palm_fronds`, `island_flower01`,
       `props_swamp/fern_01/03/05`, `props_foliage/shrub_03_cluster`) nestled along the
       broken glass dome ledges, Mid CP terraces, Vault floor rim, Flank bridges, Roofs,
       Sky-Catwalks, and Courtyard planters, paired with warm golden greenhouse sunbeams
       and soft botanical accent lights.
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
import build_v7 as b7  # noqa: E402
import build_v11 as b11  # noqa: E402
import build_v12 as b12  # noqa: E402
import build_v13 as b13  # noqa: E402

VMFBlock = am.VMFBlock


def build_v18(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    ibeam = "METAL/IBEAM001B"
    glass = "GLASS/GLASSWINDOW001A"
    trig = "TOOLS/TOOLSTRIGGER"

    new_detail: List[VMFBlock] = []
    new_ents: List[VMFBlock] = []

    # ==================================================================
    # 1. GROUNDED PERIMETER COLUMNS (Z=752/768 -> 1216) & CLIFF BUTTRESSES
    # ==================================================================
    # All 10 vertical columns sit inside |Y| <= 768 (16u clear of monorail car inner edge |Y|=784)
    # and land flush on verified flat Z=752 / Z=768 rooftops with 0 overlaps.
    col_specs: List[Tuple[int, int, int, int, int]] = [
        # (x0, y0, x1, y1, z_bot) on RED side -> mirrored 180 deg to BLU via add_sym_box
        (-1280, -768, -1248, -736, 752),  # W(16134) / W(16196) outer SW/NE flank roof
        (-640, -768, -608, -736, 768),    # W(13927) / W(13944) mid-flank high roof
        (-400, -768, -368, -736, 768),    # W(13927) / W(13944) inner mid-flank high roof
        (-1280, -320, -1248, -288, 752),  # W(16135) / W(16197) outer west/east flank roof
        (-1280, -16, -1248, 16, 752),     # W(16136) / W(16201) center west/east roof
    ]
    for x0, y0, x1, y1, z_bot in col_specs:
        b11.add_sym_box(new_detail, alloc_id, x0, y0, z_bot, x1, y1, 1216, ibeam)

    # 2 symmetric canyon-cliff steel buttress beams spanning cleanly 32u ABOVE the monorail
    # (Z = 1216..1248 vs monorail car top Z = 1184) into world cliffs 12876 / 14351 at Y = +-960
    b11.add_sym_box(new_detail, alloc_id, -1280, 768, 1216, -1248, 960, 1248, ibeam)

    # ==================================================================
    # 2. TIER 1 — OUTER PERIMETER RING (Z=1216..1248) & BROKEN GLASS (Z=1232..1248)
    # ==================================================================
    # Continuous outer steel ring beam (X in [-1280, 1280], Y in [-768, 768], Z=1216..1248)
    new_detail.extend([
        b6.make_box_block(alloc_id, -1280, 736, 1216, 1280, 768, 1248, ibeam),    # North ring
        b6.make_box_block(alloc_id, -1280, -768, 1216, 1280, -736, 1248, ibeam),  # South ring
        b6.make_box_block(alloc_id, -1280, -736, 1216, -1248, 736, 1248, ibeam),  # West ring
        b6.make_box_block(alloc_id, 1248, -736, 1216, 1280, 736, 1248, ibeam),    # East ring
    ])

    # Inner Tier-1 support frame (Z=1216..1232) supporting both Tier-1 glass & Tier-2 risers
    new_detail.extend([
        b6.make_box_block(alloc_id, -992, -736, 1216, -960, 736, 1232, ibeam),    # West inner rib
        b6.make_box_block(alloc_id, 960, -736, 1216, 992, 736, 1232, ibeam),      # East inner rib
        b6.make_box_block(alloc_id, -960, 544, 1216, 960, 576, 1232, ibeam),      # North inner rib
        b6.make_box_block(alloc_id, -960, -576, 1216, 960, -544, 1232, ibeam),    # South inner rib
    ])
    # Transverse tie ribs connecting Tier-1 inner frame to outer ring (Z=1216..1232, 0 overlaps)
    b11.add_sym_box(new_detail, alloc_id, -400, -736, 1216, -368, -576, 1232, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -400, 576, 1216, -368, 736, 1232, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -16, -736, 1216, 16, -576, 1232, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -1248, -16, 1216, -992, 16, 1232, ibeam)

    # Tier-1 Walkable Intact & Jagged Broken Glass Panes (Z=1232..1248, solid 16u slabs)
    # West/East bays (X in [-1248, -992] & [992, 1248]; X in [-992, -960] reserved for Tier-2 risers/glass edge)
    tier1_glass_sym = [
        # West/East outer walkable landing decks + jagged broken fingers
        (-1248, -736, -992, -288),   # Intact SW/NE corner deck
        (-1248, -288, -1088, -128),  # Jagged broken finger North
        (-1248, -128, -1152, 32),    # Narrower jagged broken shard
        # (Open shattered skylight breach at X[-1088,-992] Y[-288,128] & X[-1248,-992] Y[32,224])
        (-1248, 224, -992, 736),     # Intact NW/SE corner deck
        (-1120, 128, -992, 224),     # Jagged glass tooth poking South into the breach
        # North/South perimeter walkable glass galleries (Y in [-736, -576] & [576, 736])
        (-960, -736, -384, -576),    # Intact South-West / North-East gallery
        (-384, -736, -192, -608),    # Stepped jagged broken edge
        (-192, -736, -64, -656),     # Narrow broken glass ledge
        # (Open shattered breach at X[-64, 192] Y[-736, -576] over Flank Bridges!)
        (192, -736, 448, -624),      # Broken glass shard across breach
        (448, -736, 960, -576),      # Intact South-East / North-West gallery (hosts Tier 1->2 ramp!)
    ]
    for x0, y0, x1, y1 in tier1_glass_sym:
        b11.add_sym_box(new_detail, alloc_id, x0, y0, 1232, x1, y1, 1248, glass)

    # ==================================================================
    # 3. TIER 1 -> TIER 2 RISERS, WALKABLE RAMPS & TIER-2 RING (Z=1232..1328)
    # ==================================================================
    # 8 vertical steel risers (4 symmetric pairs) rising from Tier-1 inner frame (Z=1232) to Tier-2 ring (Z=1312)
    b11.add_sym_box(new_detail, alloc_id, -992, -576, 1232, -960, -544, 1312, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -992, 544, 1232, -960, 576, 1312, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -400, -576, 1232, -368, -544, 1312, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -400, 544, 1232, -368, 576, 1312, ibeam)

    # Tier-2 Steel Ring Beam (X in [-992, 992], Y in [-576, 576], Z=1312..1328)
    new_detail.extend([
        b6.make_box_block(alloc_id, -992, 544, 1312, 992, 576, 1328, ibeam),    # North
        b6.make_box_block(alloc_id, -992, -576, 1312, 992, -544, 1328, ibeam),  # South
        b6.make_box_block(alloc_id, -992, -544, 1312, -960, 544, 1328, ibeam),  # West
        b6.make_box_block(alloc_id, 960, -544, 1312, 992, 544, 1328, ibeam),    # East
    ])

    # Symmetric Walkable 26.6 deg Glass Ramps from Tier 1 (Z=1248) up to Tier 2 (Z=1328)
    # West/East ramps (160u run, 80u rise, 128u wide)
    new_detail.append(b6.make_wedge_x_block(alloc_id, -1152, -544, 1248, -992, -416, 1328, "east", glass))
    new_detail.append(b6.make_wedge_x_block(alloc_id, 992, 416, 1248, 1152, 544, 1328, "west", glass))
    # South/North ramps (160u run, 80u rise, 128u wide; X=[448,576] / [-576,-448] land 100% on Tier-2 glass!)
    new_detail.append(b7.make_wedge_y_block(alloc_id, 448, -736, 1248, 576, -576, 1328, "north", glass))
    new_detail.append(b7.make_wedge_y_block(alloc_id, -576, 576, 1248, -448, 736, 1328, "south", glass))

    # ==================================================================
    # 4. TIER 2 — MID-SLOPE FRAME & WALKABLE BROKEN GLASS TERRACES (Z=1296..1328)
    # ==================================================================
    # Inner Tier-2 steel frame (Z=1296..1312) anchored face-to-face under Tier-2 outer ring
    new_detail.extend([
        b6.make_box_block(alloc_id, -608, 320, 1296, 608, 352, 1312, ibeam),    # North inner
        b6.make_box_block(alloc_id, -608, -352, 1296, 608, -320, 1312, ibeam),  # South inner
        b6.make_box_block(alloc_id, -608, -320, 1296, -576, 320, 1312, ibeam),  # West inner
        b6.make_box_block(alloc_id, 576, -320, 1296, 608, 320, 1312, ibeam),    # East inner
    ])
    # Radial tie ribs connecting inner frame cleanly under Tier-2 outer ring (Z=1296..1312)
    b11.add_sym_box(new_detail, alloc_id, -992, -352, 1296, -608, -320, 1312, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -992, 320, 1296, -608, 352, 1312, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -608, -576, 1296, -576, -352, 1312, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -608, 352, 1296, -576, 576, 1312, ibeam)

    # Tier-2 Walkable Broken Glass Terraces (Z=1312..1328, clear of X[-608,-576] risers!)
    tier2_glass_sym = [
        # West/East decks (X in [-960, -608], mirrored to [608, 960])
        (-960, -544, -608, -224),   # Intact SW/NE terrace (meets West/East ramp & hosts Tier 2->3 ramp)
        (-960, -224, -768, -64),    # Jagged broken shard extending North
        # (Wide shattered open light shaft at X[-768,-608] Y[-224,256] & X[-960,-768] Y[-64,256])
        (-960, 256, -640, 544),     # Broken NW/SE corner terrace
        # North/South galleries (X in [-576, 576], Y in [-544, -352] & [352, 544])
        (256, -544, 576, -352),     # Intact SE/NW gallery (meets South/North ramp!)
        (64, -544, 256, -416),      # Jagged shard extending West
        # (Wide shattered open hole at X[-256, 64] Y[-544, -352] above Sky-Catwalks!)
        (-576, -544, -256, -384),   # Broken SW/NE ledge
    ]
    for x0, y0, x1, y1 in tier2_glass_sym:
        b11.add_sym_box(new_detail, alloc_id, x0, y0, 1312, x1, y1, 1328, glass)

    # ==================================================================
    # 5. TIER 3 — CROWN SKYLIGHT RING (Z=1392..1408), RAMPS & ARCH RIBS (Z=1408..1488)
    # ==================================================================
    # 4 vertical steel risers (2 symmetric pairs) from Tier-2 inner frame (Z=1312) to Tier-3 ring (Z=1392)
    b11.add_sym_box(new_detail, alloc_id, -608, -352, 1312, -576, -320, 1392, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -608, 320, 1312, -576, 352, 1392, ibeam)

    # Tier-3 Crown Steel Ring Beam (X in [-608, 608], Y in [-352, 352], Z=1392..1408)
    new_detail.extend([
        b6.make_box_block(alloc_id, -608, 320, 1392, 608, 352, 1408, ibeam),    # North crown ring
        b6.make_box_block(alloc_id, -608, -352, 1392, 608, -320, 1408, ibeam),  # South crown ring
        b6.make_box_block(alloc_id, -608, -320, 1392, -576, 320, 1408, ibeam),  # West crown ring
        b6.make_box_block(alloc_id, 576, -320, 1392, 608, 320, 1408, ibeam),    # East crown ring
    ])

    # Symmetric Walkable 26.6 deg Glass Ramps from Tier 2 (Z=1328) up to Tier 3 (Z=1408)
    new_detail.append(b6.make_wedge_x_block(alloc_id, -768, -320, 1328, -608, -224, 1408, "east", glass))
    new_detail.append(b6.make_wedge_x_block(alloc_id, 608, 224, 1328, 768, 320, 1408, "west", glass))

    # Tier-3 Walkable Broken Glass Skylight Rim (Z=1392..1408)
    # Leaves a huge 640x384u shattered central oculus (X[-320,+320] Y[-192,+192]) 100% OPEN over Mid CP!
    tier3_glass_sym = [
        (-576, -320, -320, 64),     # Walkable West/East crown broken glass terrace
        (-320, -320, -128, -192),   # Jagged SW/NE crown glass shard
        (192, -320, 576, -192),     # Jagged SE/NW crown glass shard
    ]
    for x0, y0, x1, y1 in tier3_glass_sym:
        b11.add_sym_box(new_detail, alloc_id, x0, y0, 1392, x1, y1, 1408, glass)

    # Stepped Geodesic Crown Steel Arch Ribs (Z=1408..1488, cleanly below Z=1600 skybox)
    # 2 transverse arch ribs at X = -320 & X = +320 spanning Y[-352, +352]
    b11.add_sym_box(new_detail, alloc_id, -336, -352, 1408, -304, -320, 1456, ibeam)  # South-West / North-East post
    b11.add_sym_box(new_detail, alloc_id, -336, 320, 1408, -304, 352, 1456, ibeam)    # North-West / South-East post
    b11.add_sym_box(new_detail, alloc_id, -336, -352, 1456, -304, 352, 1488, ibeam)   # Arch cross-span
    # Longitudinal crown ridge spine (Z=1456..1488) anchored to Tier-3 West/East rings via end posts
    new_detail.append(b6.make_box_block(alloc_id, -304, -16, 1456, 304, 16, 1488, ibeam))
    b11.add_sym_box(new_detail, alloc_id, -608, -16, 1408, -576, 16, 1456, ibeam)
    b11.add_sym_box(new_detail, alloc_id, -608, -16, 1456, -336, 16, 1488, ibeam)

    # ==================================================================
    # 6. `func_nobuild` COVERING THE ENTIRE WALKABLE BIODOME CANOPY (Z=1216..1568)
    # ==================================================================
    new_ents.append(
        b6.make_brush_entity(
            alloc_id,
            "func_nobuild",
            [b6.make_box_block(alloc_id, -1312, -976, 1216, 1312, 976, 1568, trig)],
            {
                "targetname": "biodome_nobuild",
                "AllowDispensers": "0",
                "AllowSentry": "0",
                "AllowTeleporters": "0",
                "StartDisabled": "0",
            },
        )
    )

    # ==================================================================
    # 7. JUNGLE GREENHOUSE BIOME PASS (VPK-Verified `STATIC_PROP=True`, `solid=0`)
    # ==================================================================
    # Every prop is placed symmetrically via `b7.add_symmetric_prop` (`solid=0`) and
    # grounded flush against a real static solid (within <= 4u) so 0 props float.
    VINE_SM = "models/props_island/hanging_vine02.mdl"                  # z=[-88, 95]
    VINE_TALL = "models/props_island/island_hanging_vine03_shorter.mdl" # z=[-146, 146]
    PLANT_01 = "models/props_island/island_plant01.mdl"                 # z=[-7, 50]
    PLANT_02 = "models/props_island/island_plant02.mdl"                 # z=[-8, 50]
    PLANT_03 = "models/props_island/island_plant03.mdl"                 # z=[-7, 53]
    PLANT_04 = "models/props_island/island_plant04.mdl"                 # z=[-3, 63]
    PLANT_05 = "models/props_island/island_plant05.mdl"                 # z=[0, 46]
    PLANT_06 = "models/props_island/island_plant06.mdl"                 # z=[-4, 43]
    FLOWER_01 = "models/props_island/island_flower01.mdl"               # z=[-1, 73]
    PALM_FROND = "models/props_island/palm_fronds.mdl"                  # z=[-27, 27]
    FERN_01 = "models/props_swamp/fern_01.mdl"                          # z=[-1, 30]
    FERN_03 = "models/props_swamp/fern_03.mdl"                          # z=[-1, 46]
    FERN_05 = "models/props_swamp/fern_05.mdl"                          # z=[-1, 46]
    SHRUB_CL = "models/props_foliage/shrub_03_cluster.mdl"              # z=[-4, 54]

    biome_props_sym: List[Tuple[str, Tuple[float, float, float], Tuple[float, float, float]]] = [
        # --- A. Hanging Vines draped cleanly UNDER Biodome Steel Rings & Columns ---
        # Top of each vine (origin_z + hmax_z) is anchored inside its supporting beam/column
        # and kept 100% clear of the monorail car OBB sweep (|Y| in [784,880], Z in [1056,1184]).
        (VINE_SM, (-320.0, -336.0, 1312.0), (0.0, 90.0, 0.0)),    # Tier-3 crown ring south (bb_z=[1224,1407])
        (VINE_SM, (-320.0, 336.0, 1312.0), (0.0, 270.0, 0.0)),    # Tier-3 crown ring north (bb_z=[1224,1407])
        (VINE_SM, (-592.0, -160.0, 1312.0), (0.0, 0.0, 0.0)),     # Tier-3 west ring beam (bb_z=[1224,1407])
        (VINE_SM, (-976.0, -336.0, 1232.0), (0.0, 0.0, 0.0)),     # Tier-2 west ring beam (bb_z=[1144,1327])
        (VINE_SM, (-976.0, 336.0, 1232.0), (0.0, 0.0, 0.0)),      # Tier-2 NW ring beam (bb_z=[1144,1327])
        (VINE_SM, (-384.0, -560.0, 1232.0), (0.0, 90.0, 0.0)),    # Tier-2 south ring beam (bb_z=[1144,1327])
        (VINE_SM, (-624.0, -560.0, 1136.0), (0.0, 90.0, 0.0)),    # Tier-1 south inner rib (bb_z=[1048,1231], >170u clear of monorail)
        (VINE_SM, (-1264.0, -160.0, 1152.0), (0.0, 0.0, 0.0)),    # Tier-1 west ring beam (bb_z=[1064,1247])
        (VINE_TALL, (-1264.0, 0.0, 1088.0), (0.0, 45.0, 0.0)),    # West/East center perimeter column (bb_z=[942,1234])
        (VINE_TALL, (-1264.0, -304.0, 1088.0), (0.0, 135.0, 0.0)), # West/East mid-flank perimeter column (bb_z=[942,1234])

        # --- B. Botanical Clusters nestled on the Walkable Broken Glass Biodome Ledges ---
        (PLANT_01, (-1216.0, -688.0, 1248.0), (0.0, 35.0, 0.0)),   # Tier-1 SW/NE glass deck corner
        (PLANT_06, (-1184.0, 672.0, 1248.0), (0.0, 140.0, 0.0)),   # Tier-1 NW/SE glass deck corner
        (PALM_FROND, (-928.0, -512.0, 1344.0), (0.0, 25.0, 0.0)),  # Tier-2 SW/NE glass corner
        (PLANT_03, (-912.0, 480.0, 1328.0), (0.0, 120.0, 0.0)),    # Tier-2 NW/SE broken glass terrace
        (PLANT_06, (-544.0, -288.0, 1408.0), (0.0, 60.0, 0.0)),    # Tier-3 crown glass terrace corner
        (FLOWER_01, (-512.0, -256.0, 1408.0), (0.0, 15.0, 0.0)),   # Crown exotic flower accent

        # --- C. Overgrown Greenhouse Pockets around Mid Terraces, Vault Rim & Flanks ---
        (FERN_01, (-256.0, -160.0, 320.0), (0.0, 40.0, 0.0)),      # Mid CP bridge SW/NE edge
        (PLANT_06, (-256.0, 160.0, 320.0), (0.0, 135.0, 0.0)),     # Mid CP bridge NW/SE edge
        (FERN_03, (-224.0, -224.0, 48.0), (0.0, 20.0, 0.0)),       # Vault floor corner planter
        (PLANT_04, (-304.0, 240.0, 48.0), (0.0, 110.0, 0.0)),      # Vault floor lush fern/plant
        (FERN_05, (-192.0, -576.0, 48.0), (0.0, 75.0, 0.0)),       # Underpass botanical edge
        (PLANT_02, (-304.0, 928.0, 320.0), (0.0, 180.0, 0.0)),     # North/South Flank bridge rim
        (PLANT_05, (-576.0, -704.0, 768.0), (0.0, 30.0, 0.0)),     # Mid-Flank high roof greenhouse pocket
        (SHRUB_CL, (-1216.0, -640.0, 752.0), (0.0, 50.0, 0.0)),    # Upper Flank roof overgrown shrub
        (FERN_01, (-320.0, 384.0, 592.0), (0.0, 160.0, 0.0)),      # Sky-Catwalk edge fern
        (PLANT_01, (-1536.0, 768.0, 320.0), (0.0, 90.0, 0.0)),     # Courtyard flank planter
        (SHRUB_CL, (-1856.0, -512.0, 320.0), (0.0, 15.0, 0.0)),    # Courtyard approach planter
        (FLOWER_01, (-1520.0, 736.0, 320.0), (0.0, 45.0, 0.0)),    # Courtyard flower accent
    ]
    for mdl, org, ang in biome_props_sym:
        b7.add_symmetric_prop(vmf, alloc_id, mdl, org, ang, solid=0)

    # Subtle warm greenhouse sunlight & botanical accent lighting
    greenhouse_lights: List[Tuple[int, int, int, str]] = [
        # Warm golden-sunlight beams pouring through the shattered biodome canopy
        (0, 0, 1344, "255 242 195 360"),
        (-640, -320, 1296, "255 238 185 260"),
        (640, 320, 1296, "255 238 185 260"),
        (-960, 448, 1296, "245 248 205 220"),
        (960, -448, 1296, "245 248 205 220"),
        # Soft warm-green botanical greenhouse accents on Mid/Flank terraces
        (-576, -704, 832, "205 255 185 180"),
        (576, 704, 832, "205 255 185 180"),
        (-1536, 768, 384, "210 255 190 160"),
        (1536, -768, 384, "210 255 190 160"),
    ]
    for lx, ly, lz, col in greenhouse_lights:
        new_ents.append(b13.make_light(alloc_id, lx, ly, lz, col))

    # ==================================================================
    # 8. APPEND NEW `func_detail` & ENTITIES, AUTO-NODRAW & SERIALIZE
    # ==================================================================
    if new_detail:
        vmf.children.append(b6.make_brush_entity(alloc_id, "func_detail", new_detail, {}))
    vmf.children.extend(new_ents)

    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v18] Wrote {dst_path} (+{len(new_detail)} detail brushes, +{len(biome_props_sym) * 2} biome foliage props, +{len(new_ents)} entities)")
    print(f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_v18(root / "src" / "koth_playtest_v17.vmf", root / "src" / "koth_playtest_v18.vmf")
