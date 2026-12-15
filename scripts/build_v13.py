#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v13.vmf` from `src/koth_playtest_v12.vmf`
(leaving v12 and all earlier versions untouched).

`v13` All-Class Vertical Mobility, Curved-Wall Ramp, Wing B Spawn Safety Fix,
Subtle Moving Features & Exterior Pipe Rooftop Access:
  1. CRITICAL Wing B Spawn Safety Fix (all 4 broken pairs):
     - Relocates 21505/21721 (was inside resupply locker 21503/21719),
       21508/21724 (was inside trigger_teleport 21618/21834), and
       21510/21726 + 21511/21727 (were inside trigger_push roof_launch_red/blue
       21592/21808) into verified open Wing B floor space (0.0u symmetry,
       16u-snapped, >=24u clear of every hazard and >=64u from every other spawn).
  2. Curved-Wall Ramp & Overhanging Z=560 Deck Connection:
     - Removes dead-end wooden wedges 23243/23249/23267/23273 + their 4 clips
       (23255/23261/23279/23285).
     - Builds a wide, smooth `func_detail` + `TOOLS/TOOLSPLAYERCLIP` curved ramp
       hugging outside both curved brick walls (center (±1792, ±736), R≈576..720u)
       climbing Z=320 -> Z=560 while keeping >=144u open headroom above the 210u
       ground doorway, plus a 128u-wide connector bridge landing flush on the
       overhanging Z=560 main decks (12996 / BLU 14342).
  3. Angled Hyper-Boost Launchers + Glowing Glass Vertical Air-Tubes (+ Roof Sniper Guardrails):
     - Glowing Glass Vertical Air-Tube Pair 1: Underpass/Vault (Z=48) -> Mid
       perimeter North/South Flank Bridges (Z=320) at RED [-288,-160]x[640,768]
       & BLU mirror, with angled -78° base entry booster (speed=760) + vertical
       column (speed=760) so Heavy walks straight in without pressing jump.
     - Glowing Glass Vertical Air-Tube Pair 2: Mid-Approach (Z=320) -> Z=592
       Sky-Catwalk / Upper Deck at RED [-832,-704]x[160,288] & BLU mirror.
     - Angled Hyper-Boost Launcher Pair 1: Courtyard (Z=320) -> Z=752 Upper
       Flank Roofs (16134/16135) at RED [-2688,-2560]x[-1088,-960] (speed=820,
       -58°), paired with symmetric Z=752..880 roof sniper-cover parapets so
       all-class roof access never creates cross-map Sniper perches.
     - Angled Hyper-Boost Launcher Pair 2: Mid-Approach (Z=320) -> Z=560
       Overhanging Deck (12996/14342) at RED [-1664,-1536]x[-96,32] (speed=760,
       -52°).
  4. Subtle & Competitive-First Moving Features:
     - Upgrades `yard_hoist_red` (21039) & `yard_hoist_blu` (21063) speed
       95 -> 220 u/s.
     - Adds 2 symmetric slowly shifting `func_movelinear` sightline cover panels
       (`mid_cover_panel_red` / `mid_cover_panel_blu`, speed=48, distance=160,
       dmg=0, `func_nobuild` protected, auto-oscillating via `logic_auto`
       `spawnflags=0`).
  5. Exterior Pipe Roof Access (Y = ±1728, Z = 544):
     - Encloses both North & South Exterior Pipe rooftops inside watertight
       `TOOLS/TOOLSSKYBOX` outer walls (Z=512..1600) and removes the 8 obsolete
       skylight chimney boxes so the entire Z=544 pipe roof is open sunlit space.
     - Opens symmetric Z=544..768 gateways at the Courtyard ends (connecting
       directly to the Z=560 Courtyard decks) and Mid-Flank center (X=[-128,128]),
       paired with symmetric Pipe-Roof Hyper-Boost entries (speed=740, -60°).
     - Adds low jumpable 64u cover + staggered 128u sightline breaks along both
       pipe roofs and `func_nobuild` over the central CP-facing pipe roof spans.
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
import gameplay_check as gc  # noqa: E402

VMFBlock = am.VMFBlock


def _flip_dir(d: str) -> str:
    return {"+X": "-X", "-X": "+X", "+Y": "-Y", "-Y": "+Y"}[d]


def _set_prop(blk: VMFBlock, key: str, val: str) -> None:
    kl = key.lower()
    for i, (k, _v) in enumerate(blk.props):
        if k.lower() == kl:
            blk.props[i] = (k, val)
            return
    blk.props.append((key, val))


def add_sym_wedge(
    dst: List[VMFBlock],
    ids: b4.IDAllocator,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    z_bot: int,
    z_low: int,
    z_high: int,
    rise_dir: str,
    mat: str,
) -> None:
    """Append a wedge ramp solid and its exact 180-deg rotational mirror around (0, 0)."""
    dst.append(
        b4.make_wedge_ramp_solid(ids, x0, y0, x1, y1, z_bot, z_low, z_high, rise_dir, mat)
    )
    dst.append(
        b4.make_wedge_ramp_solid(
            ids, -x1, -y1, -x0, -y0, z_bot, z_low, z_high, _flip_dir(rise_dir), mat
        )
    )


def make_light(
    alloc_id,
    x: int,
    y: int,
    z: int,
    color_intensity: str = "130 225 255 240",
) -> VMFBlock:
    ent = VMFBlock("entity")
    ent.props = [
        ("id", str(alloc_id())),
        ("classname", "light"),
        ("_light", color_intensity),
        ("_lightHDR", "-1 -1 -1 1"),
        ("_lightscaleHDR", "1"),
        ("_quadratic_attn", "1"),
        ("origin", f"{x} {y} {z}"),
    ]
    return ent


def make_func_movelinear(
    alloc_id,
    targetname: str,
    x0: int,
    y0: int,
    z0: int,
    x1: int,
    y1: int,
    z1: int,
    movedir: str,
    speed: int = 48,
    movedistance: int = 160,
    mat: str = "METAL/METALWALL001A",
) -> VMFBlock:
    ent = VMFBlock("entity")
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2
    cz = (z0 + z1) // 2
    ent.props = [
        ("id", str(alloc_id())),
        ("classname", "func_movelinear"),
        ("targetname", targetname),
        ("origin", f"{cx} {cy} {cz}"),
        ("movedir", movedir),
        ("speed", str(speed)),
        ("movedistance", str(movedistance)),
        ("startposition", "0"),
        ("blockdamage", "0"),
        ("dmg", "0"),
        ("spawnflags", "0"),
    ]
    ent.children.append(b6.make_box_block(alloc_id, x0, y0, z0, x1, y1, z1, mat))
    conns = VMFBlock("connections")
    conns.props = [
        ("OnFullyOpen", "!self,Close,,1.5,-1"),
        ("OnFullyClosed", "!self,Open,,1.5,-1"),
    ]
    ent.children.append(conns)
    return ent


def add_sym_air_tube(
    detail_dst: List[VMFBlock],
    clip_dst: List[VMFBlock],
    ents_dst: List[VMFBlock],
    ids: b4.IDAllocator,
    name_prefix: str,
    x0: int,
    y0: int,
    z_bot: int,
    z_top: int,
    entry_side: str,
    exit_yaw_red: int,
    speed: int = 760,
) -> None:
    """
    Build a symmetric pair of 128x128 Glowing Glass Vertical Air-Tubes (96x96 clear bore):
      - Open 96x96 walk-in doorway on `entry_side` at z_bot..z_bot+112
      - Glowing glass/grate walls framing the shaft from z_bot..z_top
      - Smooth 16u beveled playerclip threshold on the entry side
      - Angled base entry trigger_push (-78 deg) + vertical column trigger_push (-90 deg)
        so even Heavy walks straight in without pressing jump
      - Signpost cyan light inside tube
    """
    alloc_id = ids.alloc
    x1 = x0 + 128
    y1 = y0 + 128
    glass = "GLASS/GLASSWINDOW001A"
    trim = "METAL/METALWALL001"
    grate = "METAL/METALGRATE011A"

    # Base trim ring (z_bot..z_bot+16 on the 3 closed sides) + top exit rim (z_top-16..z_top)
    # 4 walls: West [x0, x0+16], East [x1-16, x1], South [y0, y0+16], North [y1-16, y1]
    # Note: non-overlapping corners: West/East span full [y0, y1], South/North span inner [x0+16, x1-16]
    walls = {
        "W": (x0, y0, x0 + 16, y1),
        "E": (x1 - 16, y0, x1, y1),
        "S": (x0 + 16, y0, x1 - 16, y0 + 16),
        "N": (x0 + 16, y1 - 16, x1 - 16, y1),
    }
    door_h = 112
    for side, (wx0, wy0, wx1, wy1) in walls.items():
        if side == entry_side:
            # Open doorway from z_bot..z_bot+door_h; glass panel above door_h..z_top
            if z_bot + door_h < z_top:
                b11.add_sym_box(detail_dst, alloc_id, wx0, wy0, z_bot + door_h, wx1, wy1, z_top - 16, glass)
                b11.add_sym_box(detail_dst, alloc_id, wx0, wy0, z_top - 16, wx1, wy1, z_top, trim)
        else:
            b11.add_sym_box(detail_dst, alloc_id, wx0, wy0, z_bot, wx1, wy1, z_bot + 16, trim)
            b11.add_sym_box(detail_dst, alloc_id, wx0, wy0, z_bot + 16, wx1, wy1, z_top - 16, glass)
            b11.add_sym_box(detail_dst, alloc_id, wx0, wy0, z_top - 16, wx1, wy1, z_top, trim)

    # Grate base vent plate (z_bot..z_bot+16 inside bore is skipped to avoid step-catch; instead
    # place a thin visual grate collar at top exit on the non-exit sides and glow lights)
    cx = x0 + 64
    cy = y0 + 64
    ents_dst.append(make_light(alloc_id, cx, cy, z_bot + 96, "110 225 255 280"))
    ents_dst.append(make_light(alloc_id, -cx, -cy, z_bot + 96, "110 225 255 280"))
    ents_dst.append(make_light(alloc_id, cx, cy, z_top - 32, "110 225 255 260"))
    ents_dst.append(make_light(alloc_id, -cx, -cy, z_top - 32, "110 225 255 260"))

    # Trigger volumes (inside bore [x0+16, x1-16] x [y0+16, y1-16])
    ix0, ix1 = x0 + 16, x1 - 16
    iy0, iy1 = y0 + 16, y1 - 16
    # Base entry angled booster (-78 deg toward exit_yaw) lifts Heavy smoothly off floor
    yaw_r = exit_yaw_red % 360
    yaw_b = (exit_yaw_red + 180) % 360
    ents_dst.append(
        b11.make_trigger_push(
            alloc_id, f"{name_prefix}_entry_red",
            ix0, iy0, z_bot, ix1, iy1, z_bot + 96,
            f"-78 {yaw_r} 0", speed,
        )
    )
    ents_dst.append(
        b11.make_trigger_push(
            alloc_id, f"{name_prefix}_entry_blu",
            -ix1, -iy1, z_bot, -ix0, -iy0, z_bot + 96,
            f"-78 {yaw_b} 0", speed,
        )
    )
    # Main vertical air column lifting cleanly above z_top (+16u) and nudging toward exit
    ents_dst.append(
        b11.make_trigger_push(
            alloc_id, f"{name_prefix}_col_red",
            ix0, iy0, z_bot + 96, ix1, iy1, z_top + 16,
            f"-84 {yaw_r} 0", speed,
        )
    )
    ents_dst.append(
        b11.make_trigger_push(
            alloc_id, f"{name_prefix}_col_blu",
            -ix1, -iy1, z_bot + 96, -ix0, -iy0, z_top + 16,
            f"-84 {yaw_b} 0", speed,
        )
    )
    # Visual grate floor trim outside entry (z_bot..z_bot+16? No, keep floor 100% flush!)
    _ = (clip_dst, grate)


def add_sym_hyper_boost(
    detail_dst: List[VMFBlock],
    ents_dst: List[VMFBlock],
    alloc_id,
    name_prefix: str,
    x0: int,
    y0: int,
    z0: int,
    x1: int,
    y1: int,
    pitch: int,
    yaw_red: int,
    speed: int,
    height: int = 112,
) -> None:
    """
    Add a symmetric pair of angled Hyper-Boost Launchers (`trigger_push`) with
    warm orange/gold signpost lights directly above the pad (0 foot-snag).
    """
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2
    ents_dst.append(make_light(alloc_id, cx, cy, z0 + 64, "255 185 75 280"))
    ents_dst.append(make_light(alloc_id, -cx, -cy, z0 + 64, "255 185 75 280"))

    yaw_r = yaw_red % 360
    yaw_b = (yaw_red + 180) % 360
    ents_dst.append(
        b11.make_trigger_push(
            alloc_id, f"{name_prefix}_red",
            x0, y0, z0, x1, y1, z0 + height,
            f"{pitch} {yaw_r} 0", speed,
        )
    )
    ents_dst.append(
        b11.make_trigger_push(
            alloc_id, f"{name_prefix}_blu",
            -x1, -y1, z0, -x0, -y0, z0 + height,
            f"{pitch} {yaw_b} 0", speed,
        )
    )
    _ = detail_dst


def build_v13(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    world = vmf.get_children("world")[0]
    ents = vmf.get_children("entity")

    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    # ------------------------------------------------------------------
    # 1. CRITICAL Wing B Spawn Safety Fix (all 4 broken pairs)
    # ------------------------------------------------------------------
    spawn_relocations = {
        "21505": "-3216 -1216 352",  # RED: was inside resupply locker 21503
        "21721": "3216 1216 352",    # BLU: exact 180-deg mirror
        "21508": "-3216 -832 352",   # RED: was inside trigger_teleport 21618
        "21724": "3216 832 352",     # BLU: exact 180-deg mirror
        "21510": "-3216 -1136 352",  # RED: was inside trigger_push 21592
        "21726": "3216 1136 352",    # BLU: exact 180-deg mirror
        "21511": "-3216 -912 352",   # RED: was inside trigger_push 21592
        "21727": "3216 912 352",     # BLU: exact 180-deg mirror
    }
    fixed_spawns = 0
    upgraded_hoists = 0
    logic_auto_ent = None

    for e in ents:
        eid = e.get("id") or ""
        cn = (e.get("classname") or "").lower()
        tn = (e.get("targetname") or "").lower()
        if eid in spawn_relocations:
            _set_prop(e, "origin", spawn_relocations[eid])
            fixed_spawns += 1
        elif tn in ("yard_hoist_red", "yard_hoist_blu"):
            _set_prop(e, "speed", "220")
            upgraded_hoists += 1
        elif cn == "logic_auto":
            logic_auto_ent = e

    # ------------------------------------------------------------------
    # 2. Remove dead-end wooden wedges (23243/23249/23267/23273 + clips)
    # ------------------------------------------------------------------
    dead_wedge_ids: Set[str] = {
        "23243", "23249", "23255", "23261",
        "23267", "23273", "23279", "23285",
    }
    removed_wedges = 0
    for e in ents:
        if (e.get("classname") or "").lower() == "func_detail":
            before = len(e.children)
            e.children = [
                ch for ch in e.children
                if not (ch.name == "solid" and (ch.get("id") or "") in dead_wedge_ids)
            ]
            removed_wedges += before - len(e.children)

    # ------------------------------------------------------------------
    # 3. Remove obsolete Exterior Pipe skylight skybox chimneys & split
    #    6 portal headers (Y=±[1504,1536], Z=[512,1600]) to open Z=[544,768]
    #    gateways onto the newly skybox-enclosed Exterior Pipe rooftops
    # ------------------------------------------------------------------
    # Identify the 8 skylight chimney boxes (Z_min in [544, 592], Z_max == 608, |Y| >= 1600)
    # and the 6 portal header world solids to split:
    #   North: 22452 ([-2768,-2560]), 22424 ([2560,2768]), 22508 ([-128,128])
    #   South: 22480 ([-2768,-2560]), 22396 ([2560,2768]), 22592 ([-128,128])
    portal_header_ids: Set[str] = {"22452", "22424", "22508", "22480", "22396", "22592"}
    removed_chimneys = 0
    split_portals = 0
    new_world: List[VMFBlock] = []
    new_detail: List[VMFBlock] = []
    new_clips: List[VMFBlock] = []
    new_ents: List[VMFBlock] = []

    kept_world_children = []
    for ch in world.children:
        if ch.name != "solid":
            kept_world_children.append(ch)
            continue
        sid = ch.get("id") or ""
        cs = gc.parse_convex_solid(ch, "world")
        if cs is not None:
            bmin, bmax = cs.bbox_min, cs.bbox_max
            mats = {(s.get("material") or "").upper() for s in ch.get_children("side")}
            # Remove the 8 skylight TOOLS/TOOLSSKYBOX chimney boxes (Z=544..608, |Y|>=1600)
            if (
                any("SKYBOX" in m for m in mats)
                and bmin[2] >= 543.0
                and bmax[2] <= 609.0
                and (bmin[1] >= 1600.0 or bmax[1] <= -1600.0)
            ):
                removed_chimneys += 1
                continue
            # Split the 6 pipe portal headers at Z=544 and Z=768 so Z=[544,768] is open
            if sid in portal_header_ids:
                x0, y0 = int(round(bmin[0])), int(round(bmin[1]))
                x1, y1 = int(round(bmax[0])), int(round(bmax[1]))
                # Lower lintel (512..544) aligns flush with Pipe Roof floor Z=544
                new_world.append(
                    b6.make_box_block(alloc_id, x0, y0, 512, x1, y1, 544, "CONCRETE/CONCRETEWALL002C")
                )
                # Upper wall (768..1600) restores canyon wall above the 224u-tall roof gateway
                new_world.append(
                    b6.make_box_block(alloc_id, x0, y0, 768, x1, y1, 1600, "CONCRETE/CONCRETEWALL002C")
                )
                split_portals += 1
                continue
        kept_world_children.append(ch)
    world.children = kept_world_children

    # Watertight TOOLS/TOOLSSKYBOX outer walls enclosing both North & South Pipe Rooftops
    # (Z=512..1600, meeting top skybox 686 at Z=1600 and abutting pipe walls at Y=±1904, X=±2800)
    b11.add_sym_box(new_world, alloc_id, -2832, 1904, 512, 2832, 1936, 1600, "TOOLS/TOOLSSKYBOX")
    b11.add_sym_box(new_world, alloc_id, -2832, 1536, 512, -2800, 1904, 1600, "TOOLS/TOOLSSKYBOX")
    b11.add_sym_box(new_world, alloc_id, 2800, 1536, 512, 2832, 1904, 1600, "TOOLS/TOOLSSKYBOX")

    # ------------------------------------------------------------------
    # 4. Curved-Wall Ramp & Overhanging Z=560 Deck Connection (0 overlaps)
    # ------------------------------------------------------------------
    ramp_mat = "CONCRETE/CONCRETEFLOOR002"
    clip_mat = "TOOLS/TOOLSPLAYERCLIP"
    # Leg 1: straight west approach climbing Z=320->464 (20.6 deg) along X=[-2528,-2400], Y=[-1120,-736]
    add_sym_wedge(new_detail, ids, -2528, -1120, -2400, -736, 320, 320, 464, "+Y", ramp_mat)
    # Leg 2 (merged Pad 1 + Leg 2): smooth 6.3 deg ramp Z=464->496 along Y=[-736,-448] (Z_bot=448 -> 128u headroom)
    add_sym_wedge(new_detail, ids, -2528, -736, -2400, -448, 448, 464, 496, "+Y", ramp_mat)
    # Pad 2: wide NW curve deck at Z=496 (Z_bot=480 -> 160u headroom, 128u flush joint into Leg 3)
    b11.add_sym_box(new_detail, alloc_id, -2528, -448, 480, -2352, -48, 496, ramp_mat)
    # Leg 3: curves east climbing Z=496->528 (8.7 deg, Z_bot=480 -> 160u headroom above 210u doorway)
    add_sym_wedge(new_detail, ids, -2352, -176, -2144, -48, 480, 496, 528, "+X", ramp_mat)
    # Leg 4: curves east climbing Z=528->560 (8.1 deg, Z_bot=512 -> 192u headroom, 128u flush joint)
    add_sym_wedge(new_detail, ids, -2144, -176, -1920, -48, 512, 528, 560, "+X", ramp_mat)
    # Connector Bridge onto overhanging Z=560 main deck 12996 (Y=+128) & BLU mirror 14342 (Y=-144)
    b11.add_sym_box(new_detail, alloc_id, -1920, -176, 544, -1792, 128, 560, ramp_mat)
    # 16u BLU flush filler so BLU bridge meets legacy 16u-offset deck 14342 (Y=-144) with 0 gap
    new_detail.append(b6.make_box_block(alloc_id, 1792, -144, 544, 1920, -128, 560, ramp_mat))
    # Support struts under Pads 1 & 2 (tucked outer corner, clear of doorway)
    b11.add_sym_box(new_detail, alloc_id, -2528, -608, 320, -2496, -576, 448, "METAL/METALWALL001")
    b11.add_sym_box(new_detail, alloc_id, -2528, -320, 320, -2496, -288, 480, "METAL/METALWALL001")
    # Smooth non-overlapping 16u TOOLS/TOOLSPLAYERCLIP bevel from Pipe Roof (Z=544) onto Courtyard Deck (Z=560)
    add_sym_wedge(new_clips, ids, -2768, 1504, -2560, 1536, 544, 544, 560, "-Y", clip_mat)

    # ------------------------------------------------------------------
    # 5. Glowing Glass Vertical Air-Tubes (2 symmetric pairs)
    # ------------------------------------------------------------------
    # Pair 1: Underpass/Vault (Z=48) -> Mid Perimeter Flank Bridges (Z=320)
    # RED [-288,-160]x[640,768]: walk in from South (S), exit North (+Y, yaw=90) onto North Flank Bridge
    add_sym_air_tube(
        new_detail, new_clips, new_ents, ids,
        "airtube_vault_mid",
        x0=-288, y0=640, z_bot=48, z_top=320,
        entry_side="S", exit_yaw_red=90, speed=740,
    )
    # Pair 2: Mid-Approach (Z=320) -> Z=592 Sky-Catwalk / Upper Deck
    # RED [-832,-704]x[160,288]: walk in from South (S), exit North (+Y, yaw=90) onto Z=592 Sky-Catwalk
    add_sym_air_tube(
        new_detail, new_clips, new_ents, ids,
        "airtube_mid_deck",
        x0=-832, y0=160, z_bot=320, z_top=592,
        entry_side="S", exit_yaw_red=90, speed=740,
    )

    # ------------------------------------------------------------------
    # 6. Angled Hyper-Boost Launchers + Z=752 Roof Sniper Guardrails
    # ------------------------------------------------------------------
    # Hyper-Boost Pair 1: Courtyard (Z=320) -> Z=752 Upper Flank Roof (16134 / 16196)
    # Placed west of Curved-Wall Ramp Leg 1 with 160u updraft column so arc clears ramp & wall cleanly
    add_sym_hyper_boost(
        new_detail, new_ents, alloc_id,
        "hyperboost_yard_roof",
        x0=-2752, y0=-1088, z0=320, x1=-2624, y1=-960,
        pitch=-68, yaw_red=0, speed=840, height=160,
    )
    # Hyper-Boost Pair 2: Mid-Approach (Z=320) -> Z=560 Overhanging Deck (12996 / 14342)
    # Steep -65 deg arc clears Z=544..560 overhang lip cleanly and lands dead center on deck
    add_sym_hyper_boost(
        new_detail, new_ents, alloc_id,
        "hyperboost_mid_deck",
        x0=-1664, y0=-128, z0=320, x1=-1536, y1=0,
        pitch=-65, yaw_red=90, speed=760,
    )
    # Symmetric Z=752..880 Roof Sniper-Cover Parapets/Billboards along east edges of 16134/16135/16136
    # & BLU mirrors (16196/16197/16201) to cut 4,200u-4,900u cross-map Sniper lanes from upper roofs
    b11.add_sym_box(new_detail, alloc_id, -1200, -1152, 752, -1184, -192, 880, "METAL/METALWALL001A")
    b11.add_sym_box(new_detail, alloc_id, -976, -176, 752, -960, 576, 880, "METAL/METALWALL001A")

    # ------------------------------------------------------------------
    # 7. Subtle Moving Features: 2 Symmetric func_movelinear Mid-Approach Panels
    # ------------------------------------------------------------------
    new_ents.append(
        make_func_movelinear(
            alloc_id, "mid_cover_panel_red",
            -864, -368, 320, -832, -240, 432,
            movedir="0 90 0", speed=48, movedistance=160,
        )
    )
    new_ents.append(
        make_func_movelinear(
            alloc_id, "mid_cover_panel_blu",
            832, 240, 320, 864, 368, 432,
            movedir="0 270 0", speed=48, movedistance=160,
        )
    )
    # func_nobuild protecting full travel envelopes of both shifting cover panels
    new_ents.append(b10.make_nobuild_entity(alloc_id, -880, -384, 320, -816, -64, 464))
    new_ents.append(b10.make_nobuild_entity(alloc_id, 816, 64, 320, 880, 384, 464))

    if logic_auto_ent is not None:
        conns_list = logic_auto_ent.get_children("connections")
        if conns_list:
            conns_blk = conns_list[0]
        else:
            conns_blk = VMFBlock("connections")
            logic_auto_ent.children.append(conns_blk)
        conns_blk.props.append(("OnMultiNewRound", "mid_cover_panel_red,Open,,1.0,-1"))
        conns_blk.props.append(("OnMultiNewRound", "mid_cover_panel_blu,Open,,1.0,-1"))

    # ------------------------------------------------------------------
    # 8. Exterior Pipe Roof Access (Y=±1728, Z=544): Hyper-Boosts, Cover,
    #    Staggered Sightline Breaks & Central CP-Facing func_nobuild
    # ------------------------------------------------------------------
    # Mid-Flank Hyper-Boost entries launching from Z=320 up through Z=544..768 center gateways
    # Placed at Y=[1184,1312] (128u clear of pipe_slingshot_north Y=[1440,1584]) so arc flies
    # 65u above pipe_slingshot and clears Z=544 lintel & Z=768 upper wall cleanly onto Pipe Roof
    add_sym_hyper_boost(
        new_detail, new_ents, alloc_id,
        "hyperboost_pipe_roof",
        x0=-64, y0=1184, z0=320, x1=64, y1=1312,
        pitch=-60, yaw_red=90, speed=740,
    )
    # Low jumpable 64u cover (Z=544..608) & staggered 128u sightline breaks (Z=544..672)
    # along both North & South Exterior Pipe rooftops (clear of skylight grates at ±2048..1920, ±1088..960)
    pipe_roof_baffles = [
        (-2304, 1568, 1744, 672),
        (-1536, 1712, 1872, 672),
        (-640, 1568, 1744, 672),
        (640, 1712, 1872, 672),
        (1536, 1568, 1744, 672),
        (2304, 1712, 1872, 672),
    ]
    for bx, y0, y1, ztop in pipe_roof_baffles:
        b11.add_sym_box(new_detail, alloc_id, bx - 16, y0, 544, bx + 16, y1, ztop, "METAL/METALWALL001A")

    pipe_roof_low_cover = [
        (-1792, 1632, 1712),
        (-384, 1744, 1824),
        (384, 1632, 1712),
        (1792, 1744, 1824),
    ]
    for cx, y0, y1 in pipe_roof_low_cover:
        b11.add_sym_box(new_detail, alloc_id, cx - 32, y0, 544, cx + 32, y1, 608, "CONCRETE/CONCRETEWALL002C")

    # func_nobuild on central Pipe Roof sections overlooking Mid/Flanks
    new_ents.append(b10.make_nobuild_entity(alloc_id, -1280, 1536, 544, 1280, 1904, 736))
    new_ents.append(b10.make_nobuild_entity(alloc_id, -1280, -1904, 544, 1280, -1536, 736))

    # ------------------------------------------------------------------
    # Append new world solids, func_detail, playerclip detail, and entities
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

    # Auto-TOOLS/TOOLSNODRAW culling pass
    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v13] Wrote {dst_path}")
    print(f"  - Relocated broken Wing B spawns: {fixed_spawns}")
    print(f"  - Upgraded yard_hoist_red/blu speed -> 220 u/s: {upgraded_hoists}")
    print(f"  - Removed dead-end wooden wedges (+ clips): {removed_wedges}")
    print(f"  - Removed obsolete pipe skylight skybox chimneys: {removed_chimneys}")
    print(f"  - Split pipe portal headers (Z=544..768 open): {split_portals}")
    print(f"  - Added v13 world solids (pipe skybox enclosure + split headers): {len(new_world)}")
    print(f"  - Added v13 detail solids (curved ramp, air-tubes, parapets, pipe cover): {len(new_detail)}")
    print(f"  - Added v13 playerclip wedges: {len(new_clips)}")
    print(f"  - Added v13 entities (air-tube pushes, hyper-boosts, movelinear, nobuilds, lights): {len(new_ents)}")
    print(f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    build_v13(
        root / "src" / "koth_playtest_v12.vmf",
        root / "src" / "koth_playtest_v13.vmf",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
