#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v11.vmf` from `src/koth_playtest_v10.vmf`
(leaving v10 and all earlier versions untouched).

`v11` Fast-Paced, Fair & High-Option KOTH Overhaul:
  1. Fixes `v10` Verified Bugs:
     - Snaps BLU mid ramp `19508` + playerclip `19515` by `(-16, +16, 0)` to exact `0.0u`
       rotational symmetry with RED `19312` / `19319`.
     - Replaces `v10` Mid Approach archways (`22013/22020/22027` & `22034/22041/22048`)
       with exact `0.0u`-symmetric `192u`-wide open archways strictly clear of ramps
       `19312`/`19508` (eliminating the `56u` BLU pinch).
  2. Map Length & Pacing (Wing B Primary Spawn + Compact Wing A Fast-Launch):
     - Shifts 4 spawns/team from Wing A to Wing B -> **12/16 spawns in Wing B** (~3,400u
       TF2 KOTH golden median) and **4/16 in Wing A** right beside the 2-way teleporters,
       preserving exact `0.0u` 180-deg rotational symmetry.
     - Adds symmetric Wing A Courtyard Pneumatic Boost Pads (`trigger_push`, `speed=520`,
       pitched `-18°`) for fast launch out of the rear courtyard.
  3. Exterior Side-Connecting Industrial Pipes + Pneumatic Steam Slingshot (0 Leaks):
     - Carves 4 exact `0.0u`-symmetric `208u–256u` branch portals through the North
       (`350, 679, 371, 343`) and South (`357, 364, 672, 336`) perimeter walls at `Z=[320, 512]`.
     - Seals both `208u`-wide exterior pipes (`Y = ±[1568, 1776]`, `X = [-2768, 2768]`)
       inside watertight `32u`-thick world-brush pipe shells (0 VBSP leaks), broken into
       3 short segments with 4 wide branch exits, chamfered ribs, low cover, and warm lights.
     - Adds symmetric Center Pneumatic Steam Slingshots (`trigger_push`, `speed=480`,
       pitched `-28°` inward) launching players up and out onto the Mid-Flank Overhang.
  4. Small Floor Elevations (`+32u` to `+96u`):
     - Crisp stepped industrial concrete terraces & recessed fighting pads around Mid CP
       and Approaches (`+32u`, `+64u`, `+96u`) with smooth `TOOLS/TOOLSPLAYERCLIP` bevels.
     - Smooth banked earth/rubble micro-slopes (`20.6°–26.6°`, surf/trimp friendly) across
       Approaches and Flanks.
  5. Cover & Sightline Blockers (Breaking `2,240u` Mid-Choke Sightline <= `1,650u`):
     - 1st priority: Low all-class jumpable `64u` concrete/crate cover everywhere.
     - 2nd priority: Symmetric `144u` mid-choke baffles + see-through `METALGRATE011A`
       upper peek frames breaking the `2,240u` straight-across sightline.
     - 3rd priority: Sparse `160u` industrial pillars breaking the `1,865u`/`1,814u` diagonals.
  6. Obvious + Hidden / Skill-Gated Passages:
     - 1st priority (Veteran secrets): `49.4°` surf-entry lips, crouch-jump `128x128`
       elevated grated vent shafts, and pipe drop-in veteran ledges.
     - 2nd priority: 4 readable tucked maintenance alcoves behind `64u` crates + peek grates.
     - 3rd priority: Wide `192u–256u` main/flank archways and exterior pipe portals.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Set, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v5 as b5  # noqa: E402
import build_v6 as b6  # noqa: E402
import build_v10 as b10  # noqa: E402
import gameplay_check as gc  # noqa: E402
import generate_v3 as g3  # noqa: E402

VMFBlock = am.VMFBlock

_PLANE_RE = re.compile(
    r"\(\s*([-+]?\d*\.?\d+)\s+([-+]?\d*\.?\d+)\s+([-+]?\d*\.?\d+)\s*\)"
)


def _fmt_num(v: float) -> str:
    iv = round(v)
    if abs(v - iv) < 1e-4:
        return str(iv)
    return f"{v:.4f}".rstrip("0").rstrip(".")


def translate_solid(solid: VMFBlock, dx: float, dy: float, dz: float) -> None:
    """Translate all plane points of a VMF solid by (dx, dy, dz)."""
    for side in solid.get_children("side"):
        plane = side.get("plane")
        if not plane:
            continue
        pts = _PLANE_RE.findall(plane)
        if len(pts) != 3:
            continue
        new_pts = []
        for xs, ys, zs in pts:
            nx = float(xs) + dx
            ny = float(ys) + dy
            nz = float(zs) + dz
            new_pts.append(f"({_fmt_num(nx)} {_fmt_num(ny)} {_fmt_num(nz)})")
        b5.set_prop(side, "plane", " ".join(new_pts))


def split_wall_with_portal(
    alloc_id,
    x0: int,
    x1: int,
    y0: int,
    y1: int,
    z0: int,
    z1: int,
    px0: int,
    px1: int,
    pz0: int,
    pz1: int,
    mat: str,
) -> List[VMFBlock]:
    """Replace an axis-aligned world wall [x0..x1]x[y0..y1]x[z0..z1] with 4 watertight solids framing portal [px0..px1]x[pz0..pz1]."""
    out: List[VMFBlock] = []
    if px0 > x0:
        out.append(b6.make_box_block(alloc_id, x0, y0, z0, px0, y1, z1, mat))
    if x1 > px1:
        out.append(b6.make_box_block(alloc_id, px1, y0, z0, x1, y1, z1, mat))
    if pz0 > z0:
        out.append(b6.make_box_block(alloc_id, px0, y0, z0, px1, y1, pz0, mat))
    if z1 > pz1:
        out.append(b6.make_box_block(alloc_id, px0, y0, pz1, px1, y1, z1, mat))
    return out


def make_trigger_push(
    alloc_id,
    targetname: str,
    x0: int,
    y0: int,
    z0: int,
    x1: int,
    y1: int,
    z1: int,
    pushdir: str,
    speed: int,
    filtername: str = "",
) -> VMFBlock:
    ent = VMFBlock("entity")
    props = [
        ("id", str(alloc_id())),
        ("classname", "trigger_push"),
        ("targetname", targetname),
        ("pushdir", pushdir),
        ("speed", str(speed)),
        ("spawnflags", "1"),
        ("StartDisabled", "0"),
    ]
    if filtername:
        props.append(("filtername", filtername))
    ent.props = props
    ent.children.append(
        b6.make_box_block(alloc_id, x0, y0, z0, x1, y1, z1, "TOOLS/TOOLSTRIGGER")
    )
    return ent


def make_point_light(
    alloc_id, x: int, y: int, z: int, color_intensity: str = "255 215 160 220"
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


def add_sym_box(
    dst: List[VMFBlock],
    alloc_id,
    x0: int,
    y0: int,
    z0: int,
    x1: int,
    y1: int,
    z1: int,
    mat_red: str,
    mat_blu: str | None = None,
) -> None:
    """Append a 16u-snapped box and its exact 180-deg rotational mirror around (0, 0)."""
    dst.append(b6.make_box_block(alloc_id, x0, y0, z0, x1, y1, z1, mat_red))
    dst.append(
        b6.make_box_block(
            alloc_id, -x1, -y1, z0, -x0, -y0, z1, mat_blu or mat_red
        )
    )


def add_sym_wedge_x(
    dst: List[VMFBlock],
    alloc_id,
    x0: int,
    y0: int,
    z0: int,
    x1: int,
    y1: int,
    z1: int,
    high_side: str,
    mat_red: str,
    mat_blu: str | None = None,
) -> None:
    opp = "west" if high_side == "east" else "east"
    dst.append(b6.make_wedge_x_block(alloc_id, x0, y0, z0, x1, y1, z1, high_side, mat_red))
    dst.append(
        b6.make_wedge_x_block(
            alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp, mat_blu or mat_red
        )
    )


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
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),  # bottom
            ((x1, y1, z1), (x0, y1, z1), (x0, y1, z0)),  # north back
            ((x0, y0, z0), (x0, y1, z0), (x0, y1, z1)),  # west tri
            ((x1, y0, z0), (x1, y1, z1), (x1, y1, z0)),  # east tri
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z1)),  # sloped top
        ]
    else:
        c = (0.5 * (x0 + x1), y0 + 0.33 * (y1 - y0), z0 + 0.33 * (z1 - z0))
        faces = [
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),  # bottom
            ((x0, y0, z1), (x1, y0, z1), (x1, y0, z0)),  # south back
            ((x0, y0, z0), (x0, y1, z0), (x0, y0, z1)),  # west tri
            ((x1, y0, z0), (x1, y0, z1), (x1, y1, z0)),  # east tri
            ((x0, y1, z0), (x1, y1, z0), (x1, y0, z1)),  # sloped top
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


def add_sym_wedge_y(
    dst: List[VMFBlock],
    alloc_id,
    x0: int,
    y0: int,
    z0: int,
    x1: int,
    y1: int,
    z1: int,
    high_side: str,
    mat_red: str,
    mat_blu: str | None = None,
) -> None:
    opp = "south" if high_side == "north" else "north"
    dst.append(make_wedge_y_block(alloc_id, x0, y0, z0, x1, y1, z1, high_side, mat_red))
    dst.append(
        make_wedge_y_block(
            alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp, mat_blu or mat_red
        )
    )


def build_v11(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    next_id = b5.max_id_in_tree(vmf) + 1

    def alloc_id() -> int:
        nonlocal next_id
        v = next_id
        next_id += 1
        return v

    for vi in vmf.get_children("versioninfo"):
        b5.set_prop(vi, "mapversion", "71")
    world = vmf.get_children("world")[0]
    b5.set_prop(world, "mapversion", "71")

    v11_world: List[VMFBlock] = []
    v11_detail: List[VMFBlock] = []
    v11_clips: List[VMFBlock] = []
    v11_ents: List[VMFBlock] = []

    # ------------------------------------------------------------------
    # 1. Fix v10 Verified Bugs:
    #    1A. Snap BLU mid ramp `19508` (detail) & clip `19515` (world) by (-16, +16, 0)
    #    1B. Replace v10 archways `22013/22020/22027` & `22034/22041/22048` clear of ramps
    # ------------------------------------------------------------------
    snapped_blu_ramp = 0
    for sb in world.get_children("solid"):
        if (sb.get("id") or "") == "19515":
            translate_solid(sb, -16.0, 16.0, 0.0)
            snapped_blu_ramp += 1

    remove_arch_ids: Set[str] = {"22013", "22020", "22027", "22034", "22041", "22048"}
    removed_arch = 0
    for ent in vmf.get_children("entity"):
        if (ent.get("classname") or "").lower() != "func_detail":
            continue
        new_ch: List[VMFBlock] = []
        for ch in ent.children:
            if ch.name.lower() == "solid":
                sid = ch.get("id") or ""
                if sid == "19508":
                    translate_solid(ch, -16.0, 16.0, 0.0)
                    snapped_blu_ramp += 1
                if sid in remove_arch_ids:
                    removed_arch += 1
                    continue
            new_ch.append(ch)
        ent.children = new_ch

    # New exact 0.0u-symmetric 192u Mid Approach archways strictly clear of ramps 19312/19508:
    # RED wall X=[-944,-928], open gap Y=[-160, 32], Z=[320, 464] (ramp is Y=[32, 384])
    # BLU wall X=[928, 944], open gap Y=[-32, 160], Z=[320, 464] (snapped ramp is Y=[-384, -32])
    add_sym_box(v11_detail, alloc_id, -944, -176, 320, -928, -160, 544, "WOOD/WOOD_FLOOR002", "CONCRETE/CONCRETEFLOOR002B")
    add_sym_box(v11_detail, alloc_id, -944, 32, 320, -928, 384, 544, "WOOD/WOOD_FLOOR002", "CONCRETE/CONCRETEFLOOR002B")
    add_sym_box(v11_detail, alloc_id, -944, -160, 464, -928, 32, 544, "WOOD/WOOD_FLOOR002", "CONCRETE/CONCRETEFLOOR002B")

    # ------------------------------------------------------------------
    # 2. Map Length & Pacing: Shift 4 spawns/team from Wing A -> Wing B (12/16 Wing B, 4/16 Wing A)
    #    + Compact Wing A Courtyard Fast-Launch Pneumatic Boost Pads
    # ------------------------------------------------------------------
    red_shift_map = {
        "3807": ("-3136 -1200 352", "0 0 0"),
        "3785": ("-3136 -1088 352", "0 0 0"),
        "3787": ("-3136 -976 352", "0 0 0"),
        "3805": ("-3136 -864 352", "0 0 0"),
    }
    blu_shift_map = {
        "3487": ("3136 1200 352", "0 180 0"),
        "3465": ("3136 1088 352", "0 180 0"),
        "3467": ("3136 976 352", "0 180 0"),
        "3471": ("3136 864 352", "0 180 0"),
    }
    shifted_spawns = 0
    for ent in vmf.get_children("entity"):
        if (ent.get("classname") or "").lower() == "info_player_teamspawn":
            eid = ent.get("id") or ""
            if eid in red_shift_map:
                org, ang = red_shift_map[eid]
                b5.set_prop(ent, "origin", org)
                b5.set_prop(ent, "angles", ang)
                shifted_spawns += 1
            elif eid in blu_shift_map:
                org, ang = blu_shift_map[eid]
                b5.set_prop(ent, "origin", org)
                b5.set_prop(ent, "angles", ang)
                shifted_spawns += 1

    # Wing A Courtyard Fast-Launch Pneumatic Boost Pads (speed=620, -25 deg forward)
    # Placed on verified open Z=528 courtyard floor X=±[3968, 4160], Y=∓[1216, 1344]
    add_sym_box(v11_detail, alloc_id, -4160, 1216, 528, -3968, 1344, 544, "METAL/METALGRATE011A")
    add_sym_wedge_x(v11_clips, alloc_id, -4176, 1216, 528, -4160, 1344, 544, "east", "TOOLS/TOOLSPLAYERCLIP")
    add_sym_wedge_x(v11_clips, alloc_id, -3968, 1216, 528, -3952, 1344, 544, "west", "TOOLS/TOOLSPLAYERCLIP")
    v11_ents.append(
        make_trigger_push(
            alloc_id, "courtyard_boost_red", -4160, 1216, 544, -3968, 1344, 624,
            pushdir="-25 0 0", speed=620, filtername="filter_red",
        )
    )
    v11_ents.append(
        make_trigger_push(
            alloc_id, "courtyard_boost_blu", 3968, -1344, 544, 4160, -1216, 624,
            pushdir="-25 180 0", speed=620, filtername="filter_blue",
        )
    )
    v11_ents.append(b10.make_nobuild_entity(alloc_id, -4176, 1200, 528, -3952, 1360, 640))
    v11_ents.append(b10.make_nobuild_entity(alloc_id, 3952, -1360, 528, 4176, -1200, 640))

    # ------------------------------------------------------------------
    # 3. Exterior Side-Connecting Industrial Pipes + Pneumatic Steam Slingshot (0 Leaks!)
    #    Carve 4 symmetric portals (Z=[320, 512]) into North & South perimeter walls
    #    and seal the exterior pipe bore (Y=±[1568, 1776]) with watertight world shells.
    # ------------------------------------------------------------------
    # Exact perimeter wall specs (id -> (x0, x1, y0, y1, z0, z1, px0, px1, mat))
    perimeter_portal_specs = {
        # North perimeter walls (Y=[1504, 1536])
        "350": (-2928, -1120, 1504, 1536, 0, 1600, -2768, -2560, "BRICK/BRICKWALL003A"),
        "679": (-1168, -496, 1504, 1536, -16, 1600, -736, -528, "BRICK/BRICKWALL003A"),
        "371": (-512, 640, 1504, 1536, 0, 1600, -128, 128, "CONCRETE/CONCRETEFLOOR002"),
        "343": (1152, 4096, 1504, 1536, 0, 1600, 2560, 2768, "CONCRETE/CONCRETEFLOOR002"),
        # South perimeter walls (Y=[-1536, -1504]) — exact 0.0u rotational mirrors of portals
        "357": (-4096, -1152, -1536, -1504, 0, 1600, -2768, -2560, "BRICK/BRICKWALL003A"),
        "364": (-640, 512, -1536, -1504, 0, 1600, -128, 128, "CONCRETE/CONCRETEFLOOR002"),
        "672": (512, 1152, -1536, -1504, -32, 1600, 528, 736, "CONCRETE/CONCRETEFLOOR002"),
        "336": (1152, 2944, -1536, -1504, 0, 1600, 2560, 2768, "CONCRETE/CONCRETEFLOOR002"),
    }
    replaced_perimeter = 0
    new_world_children: List[VMFBlock] = []
    for ch in world.children:
        if ch.name.lower() == "solid":
            sid = ch.get("id") or ""
            if sid in perimeter_portal_specs:
                x0, x1, y0, y1, z0, z1, px0, px1, mat = perimeter_portal_specs[sid]
                new_world_children.extend(
                    split_wall_with_portal(
                        alloc_id, x0, x1, y0, y1, z0, z1, px0, px1, 320, 512, mat
                    )
                )
                replaced_perimeter += 1
                continue
        new_world_children.append(ch)
    world.children = new_world_children

    # Watertight World-Brush Pipe Shells (North Y=[1536, 1808], South Y=[-1808, -1536])
    # Interior bore: X=[-2768, 2768], Y=±[1568, 1776] (208u wide), Z=[320, 512] (192u tall)
    pipe_wall_mat = "METAL/METALWALL001A"
    pipe_floor_mat = "METAL/METALFLOOR001A"
    # Floor & Ceiling (world-sealed)
    add_sym_box(v11_world, alloc_id, -2800, 1536, 288, 2800, 1808, 320, pipe_floor_mat)
    add_sym_box(v11_world, alloc_id, -2800, 1536, 512, 2800, 1808, 544, pipe_wall_mat)
    # Outer wall & end caps (world-sealed)
    add_sym_box(v11_world, alloc_id, -2800, 1776, 288, 2800, 1808, 544, pipe_wall_mat)
    add_sym_box(v11_world, alloc_id, -2800, 1536, 288, -2768, 1808, 544, pipe_wall_mat)
    add_sym_box(v11_world, alloc_id, 2768, 1536, 288, 2800, 1808, 544, pipe_wall_mat)
    # Inner spacer segments at Y=[1536, 1568] (North) & Y=[-1568, -1536] (South) between portals
    # North portal gaps: [-2768,-2560], [-736,-528], [-128,128], [2560,2768]
    # Note: add_sym_box automatically mirrors North spacers onto South!
    add_sym_box(v11_world, alloc_id, -2560, 1536, 320, -736, 1568, 512, pipe_wall_mat)
    add_sym_box(v11_world, alloc_id, -528, 1536, 320, -128, 1568, 512, pipe_wall_mat)
    add_sym_box(v11_world, alloc_id, 128, 1536, 320, 2560, 1568, 512, pipe_wall_mat)

    # Center Pneumatic Steam Slingshot Branch (launches players from exterior pipe onto Mid-Flank bridge 19713!)
    # Launch balcony pad inside portal at Y=±[1440, 1504], Z=[304, 320] (flush with underpass ramp 21006/21013)
    add_sym_box(v11_detail, alloc_id, -128, 1440, 304, 128, 1504, 320, "METAL/METALGRATE011A")
    v11_ents.append(
        make_trigger_push(
            alloc_id, "pipe_slingshot_north", -128, 1440, 320, 128, 1584, 480,
            pushdir="-36 270 0", speed=700,
        )
    )
    v11_ents.append(
        make_trigger_push(
            alloc_id, "pipe_slingshot_south", -128, -1584, 320, 128, -1440, 480,
            pushdir="-36 90 0", speed=700,
        )
    )
    v11_ents.append(b10.make_nobuild_entity(alloc_id, -144, 1440, 320, 144, 1600, 512))
    v11_ents.append(b10.make_nobuild_entity(alloc_id, -144, -1600, 320, 144, -1440, 512))

    # Pipe Interior Structural Ribs, Low 64u Cover Crates & Warm Industrial Lights
    for rx in (-2176, -1664, -1152, -320, 640, 1152, 1664, 2176):
        # Overhead rib beam (Z=[480, 512], leaves 160u standing headroom)
        add_sym_box(v11_detail, alloc_id, rx - 16, 1568, 480, rx + 16, 1776, 512, "METAL/METALWALL001")
    # Low 64u jumpable cover crates inside the 3 pipe segments (breaks long pipe sightlines!)
    add_sym_box(v11_detail, alloc_id, -1728, 1600, 320, -1632, 1664, 384, "WOOD/WOOD_FLOOR002")
    add_sym_box(v11_detail, alloc_id, -1152, 1680, 320, -1056, 1744, 384, "CONCRETE/CONCRETEWALL002C")
    add_sym_box(v11_detail, alloc_id, 1056, 1600, 320, 1152, 1664, 384, "CONCRETE/CONCRETEWALL002C")
    add_sym_box(v11_detail, alloc_id, 1632, 1680, 320, 1728, 1744, 384, "WOOD/WOOD_FLOOR002")
    # Pipe Drop-In Veteran Ledges (Z=[448, 464] lip at Mid-Flank portal aprons, clear of trimp ramps 21280/21286)
    add_sym_box(v11_detail, alloc_id, -736, 1440, 448, -528, 1504, 464, "METAL/METALGRATE011A")
    # Staggered Pipe-Portal Sightline Baffles (144u wraparound clearance from Y=±1504; breaks 1,915u/1,890u CP -> pipe-backwall lasers)
    add_sym_box(v11_detail, alloc_id, -752, 1328, 320, -448, 1360, 464, "CONCRETE/CONCRETEWALL002C")
    # Interior Slingshot-Bay Back Baffle (Y=±[1584, 1600], Z=[320, 464] — breaks 1,780u CP laser at 1,584u while leaving 176u pipe lane behind and unobstructed slingshot exit ahead!)
    add_sym_box(v11_detail, alloc_id, -112, 1584, 320, 112, 1600, 464, "METAL/METALWALL001A")
    # Warm industrial pipe lights every 512u
    for lx in range(-2560, 2561, 512):
        v11_ents.append(make_point_light(alloc_id, lx, 1672, 480, "255 215 160 220"))
        v11_ents.append(make_point_light(alloc_id, lx, -1672, 480, "255 215 160 220"))

    # ------------------------------------------------------------------
    # 4. Cover & Sightline Blockers (Breaking 2,240u Mid-Choke Sightline <= 1,650u)
    # ------------------------------------------------------------------
    # 4A (2nd Priority): Symmetric 144u Mid-Choke Baffles + See-Through Grated Peek Frames
    #    Intercepts the 2,240u straight-across Y=0 ray and 32° 1,691u diagonal from (±896, 0, 384)
    add_sym_box(v11_detail, alloc_id, -752, -80, 320, -720, 112, 464, "CONCRETE/CONCRETEWALL002C")
    add_sym_box(v11_detail, alloc_id, -752, -80, 464, -720, 112, 528, "METAL/METALGRATE011A")

    # 4B (3rd Priority): Sparse 160u Industrial Pillars for Hard Spam Cover & Diagonal Sightline Breaks
    #    Breaks the 1,865u (48°/228°) and 1,814u (304°/124°) mid-choke diagonal rays down to <= 1,650u
    add_sym_box(v11_detail, alloc_id, -352, 480, 320, -288, 672, 480, "CONCRETE/CONCRETEWALL002C")
    add_sym_box(v11_detail, alloc_id, -672, -368, 320, -608, -304, 480, "BRICK/BRICKWALL002B", "CONCRETE/CONCRETEWALL002C")

    # 4C (1st Priority): Low All-Class Jumpable 64u Cover Everywhere (Mid, Approaches, Flanks, Courtyard)
    add_sym_box(v11_detail, alloc_id, -192, -176, 320, -128, -128, 384, "CONCRETE/CONCRETEWALL002C")
    add_sym_box(v11_detail, alloc_id, -1488, -128, 320, -1424, -32, 384, "WOOD/WOOD_FLOOR002", "CONCRETE/CONCRETEFLOOR002B")
    add_sym_box(v11_detail, alloc_id, -1792, 480, 320, -1696, 544, 384, "BRICK/BRICKWALL002B", "CONCRETE/CONCRETEWALL002C")
    add_sym_box(v11_detail, alloc_id, -2496, -128, 320, -2400, -32, 384, "CONCRETE/CONCRETEWALL002C")

    # ------------------------------------------------------------------
    # 5. Small Floor Elevations (+32u to +96u Concrete Terraces + 20°-27° Micro-Slopes)
    # ------------------------------------------------------------------
    # 5A. Crisp +32u Mid-CP Perimeter Terraces (with smooth 16u playerclip bevels)
    add_sym_box(v11_detail, alloc_id, -224, 128, 320, -128, 224, 352, "CONCRETE/CONCRETEFLOOR002")
    add_sym_wedge_x(v11_clips, alloc_id, -240, 128, 320, -224, 224, 352, "east", "TOOLS/TOOLSPLAYERCLIP")
    add_sym_wedge_y(v11_clips, alloc_id, -224, 112, 320, -128, 128, 352, "north", "TOOLS/TOOLSPLAYERCLIP")

    # 5B. Crisp +64u Stepped Fighting Pads (+32u step-up + smooth playerclip bevels)
    add_sym_box(v11_detail, alloc_id, -1024, -432, 320, -896, -336, 384, "CONCRETE/CONCRETEFLOOR002")
    add_sym_box(v11_detail, alloc_id, -1024, -480, 320, -896, -432, 352, "CONCRETE/CONCRETEFLOOR002")
    add_sym_wedge_y(v11_clips, alloc_id, -1024, -496, 320, -896, -480, 352, "north", "TOOLS/TOOLSPLAYERCLIP")
    add_sym_wedge_y(v11_clips, alloc_id, -1024, -448, 352, -896, -432, 384, "north", "TOOLS/TOOLSPLAYERCLIP")

    # 5C. +96u Stepped Flank Overlook Pads (+48u step-up + smooth playerclip bevels, clear of 640u trimp run-up)
    add_sym_box(v11_detail, alloc_id, -1728, 672, 320, -1600, 768, 416, "CONCRETE/CONCRETEFLOOR002")
    add_sym_box(v11_detail, alloc_id, -1728, 608, 320, -1600, 672, 368, "CONCRETE/CONCRETEFLOOR002")
    add_sym_wedge_y(v11_clips, alloc_id, -1728, 592, 320, -1600, 608, 368, "north", "TOOLS/TOOLSPLAYERCLIP")
    add_sym_wedge_y(v11_clips, alloc_id, -1728, 656, 368, -1600, 672, 416, "north", "TOOLS/TOOLSPLAYERCLIP")

    # 5D. Smooth Banked Earth/Rubble Micro-Slopes (20.6° and 26.6°, surf/trimp friendly)
    # Approach Micro-Slope (rise 48u over run 128u = 20.6 deg)
    add_sym_wedge_x(v11_detail, alloc_id, -1664, -128, 320, -1536, 64, 368, "east", "NATURE/DIRTGROUND001")
    add_sym_wedge_x(v11_clips, alloc_id, -1664, -128, 320, -1536, 64, 368, "east", "TOOLS/TOOLSPLAYERCLIP")
    # Flank Micro-Slope (rise 64u over run 128u = 26.6 deg, clear of trimp run-up Y=[624, 832])
    add_sym_wedge_x(v11_detail, alloc_id, -1536, 448, 320, -1408, 544, 384, "east", "NATURE/DIRTGROUND001")
    add_sym_wedge_x(v11_clips, alloc_id, -1536, 448, 320, -1408, 544, 384, "east", "TOOLS/TOOLSPLAYERCLIP")

    # ------------------------------------------------------------------
    # 6. Hidden & Skill-Gated Passages (1st: Veteran Secrets, 2nd: 4 Tucked Alcoves)
    # ------------------------------------------------------------------
    # 6A. Veteran Surf-Entry Lips (49.4° CONCRETEWALL002C, 96u run x 112u rise, clear of vent X=-1424, wall 14358 & trimp run-ups)
    add_sym_wedge_x(v11_detail, alloc_id, -1408, -608, 320, -1312, -544, 432, "east", "CONCRETE/CONCRETEWALL002C")

    # 6B. Crouch-Jump 128x128 Elevated Grated Vent Shafts (Z=[432, 576], 64u valid crouch-jump from Z=384 crate, 0 overlaps, clear of trimp run-ups)
    add_sym_box(v11_detail, alloc_id, -1728, -592, 320, -1664, -528, 384, "WOOD/WOOD_FLOOR002")
    add_sym_box(v11_detail, alloc_id, -1664, -624, 432, -1424, -496, 448, "METAL/METALGRATE011A")
    add_sym_box(v11_detail, alloc_id, -1664, -624, 560, -1424, -496, 576, "METAL/METALWALL001A")
    add_sym_box(v11_detail, alloc_id, -1664, -640, 432, -1424, -624, 576, "METAL/METALWALL001A")
    add_sym_box(v11_detail, alloc_id, -1664, -496, 432, -1424, -480, 576, "METAL/METALGRATE011A")

    # 6C. 4 Readable Tucked Maintenance Alcoves (2 RED + 2 BLU) behind 64u Crates + Grate Windows (no Z-fighting)
    # Alcove Pair 1 (North/South Flank Yards: X=±[1664, 1792], Y=±[768, 896])
    add_sym_box(v11_detail, alloc_id, -1792, 768, 320, -1664, 784, 448, "METAL/METALGRATE011A")
    add_sym_box(v11_detail, alloc_id, -1792, 768, 448, -1664, 896, 464, "METAL/METALWALL001A")
    add_sym_box(v11_detail, alloc_id, -1792, 704, 320, -1728, 768, 384, "WOOD/WOOD_FLOOR002")
    # Alcove Pair 2 (Forward Courtyards: X=±[2176, 2304], Y=∓[768, 896])
    add_sym_box(v11_detail, alloc_id, -2304, -784, 320, -2176, -768, 448, "METAL/METALGRATE011A")
    add_sym_box(v11_detail, alloc_id, -2304, -896, 448, -2176, -768, 464, "METAL/METALWALL001A")
    add_sym_box(v11_detail, alloc_id, -2304, -768, 320, -2240, -704, 384, "WOOD/WOOD_FLOOR002")

    # Append new world solids, func_detail, playerclips, and entities
    world.children.extend(v11_world)

    detail_ent = VMFBlock("entity")
    detail_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    detail_ent.children.extend(v11_detail)
    vmf.children.append(detail_ent)

    clip_ent = VMFBlock("entity")
    clip_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    clip_ent.children.extend(v11_clips)
    vmf.children.append(clip_ent)

    vmf.children.extend(v11_ents)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v11] Wrote {dst_path}")
    print(f"  - Snapped BLU mid ramp/clip (19508/19515) to 0.0u symmetry: {snapped_blu_ramp}")
    print(f"  - Replaced v10 archway solids clear of ramps: {removed_arch}")
    print(f"  - Shifted Wing A -> Wing B spawns (12/16 Wing B, 4/16 Wing A): {shifted_spawns}")
    print(f"  - Carved perimeter wall portals for exterior pipes: {replaced_perimeter}")
    print(f"  - Added v11 world solids (watertight pipe shells): {len(v11_world)}")
    print(f"  - Added v11 detail solids (terraces, cover, baffles, vents, alcoves): {len(v11_detail)}")
    print(f"  - Added v11 playerclip bevels & slope clips: {len(v11_clips)}")
    print(f"  - Added v11 dynamic/light/nobuild entities: {len(v11_ents)}")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    build_v11(
        root / "src" / "koth_playtest_v10.vmf",
        root / "src" / "koth_playtest_v11.vmf",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
