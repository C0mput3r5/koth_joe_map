#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v7.vmf` from `src/koth_playtest_v6.vmf` (leaving v6 untouched).

Theme & Gameplay Evolution ("Abandoned Overgrown Construction Yard"):
  1. Overgrown Construction Yard Materials Pass (100% VPK-verified stock TF2 textures):
     - Upgrades clean industrial surfaces to weathered brick (`BRICK/BRICKWALL003A`,
       `BRICK/BRICKWALL002B`), stained/rebar concrete (`CONCRETE/CONCRETEWALL002C`,
       `CONCRETE/CONCRETEFLOOR003`, `CONCRETE/CONCRETEFLOOR002B`), rusted corrugated
       metal (`METAL/WALL011C`, `METAL/METALWALL001`), weathered RED timber
       (`WOOD/WOOD_WALL004`), and dirt/gravel terrain (`NATURE/DIRTGROUND001`,
       `NATURE/GRAVELGROUND001`), while preserving clear RED vs. BLU team signposting.
  2. Broken & Fallen-Over Walls (16u-snapped, 0.0u rotational symmetry):
     - Converts the 4 intact canyon parapets (`19685`, `19692`, `19699`, `19706`) into
       crumbling, jagged brick/concrete walls with `16u` stepped notches and exposed
       `METAL/IBEAM001B` rebar caps.
     - Adds 4 symmetric fallen-over wall slabs tilted at `14.0°` and `18.4°` resting on
       the ground (walkable/jumpable cover & perches) wrapped in flush `TOOLS/TOOLSPLAYERCLIP`.
  3. Brick Rubble Micro-Elevations (Snag-Free Movement):
     - Adds 8 symmetric brick/concrete rubble mounds (`16u` subtle step-ups, `48u–64u` core)
       around broken wall bases, yard corners, and underpass edges, each enclosed in smooth
       `26.6°` (`<= 30°`) `TOOLS/TOOLSPLAYERCLIP` bevel ramps so players never snag on lips.
  4. 4 Dedicated Symmetric Trimp-Friendly Ramps (2 RED, 2 BLU):
     - Pair 1 (Yard-to-Mid Launch Slabs, `28.0°`, `208u` wide, `640u` flat run-up, `816u` sky):
       RED `X=[-864,-352], Y=[624,832], Z=[320,592]` (east) & BLU mirror (west).
     - Pair 2 (Flank Fallen-Wall Slabs, `30.3°`, `192u` wide, `416u` flat run-up, `992u` sky):
       RED `X=[-736,-352], Y=[-1152,-960], Z=[192,416]` (east) & BLU mirror (west).
     - Each trimp ramp has `0u` crest lip overhang and a flush `TOOLS/TOOLSPLAYERCLIP` wedge.
  5. Moderate Comp-Readable Natural Foliage (`solid=0`) & Abandoned Construction Props:
     - Verified stock TF2 vines (`hanging_vine02`), ferns (`props_swamp/fern_01/02`),
       shrubs (`shrub_03_cluster`), and grass tufts (`grass_02_cluster01`), all strictly
       `solid=0`, hull-compensated for exact wall/catwalk alignment, and rotationally symmetric.
     - Verified stock TF2 construction props (`pallet001`, `concrete_block001`,
       `concrete_pipe001`, `siloroom_scaffolding_sm`) with exact VPK-hull-derived
       `TOOLS/TOOLSPLAYERCLIP` enclosures, plus `solid=0` exposed rusted pipe stubs (`2pipe_straight_64`).
"""

from __future__ import annotations

import math
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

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


def make_beveled_clip_frustum(
    alloc_id,
    x0: float, y0: float,
    x1: float, y1: float,
    z0: float, z1: float,
    skirt: float = 32.0,
    material: str = "TOOLS/TOOLSPLAYERCLIP",
) -> VMFBlock:
    """
    Create a single convex frustum (truncated pyramid) brush for snag-free playerclip
    smoothing over a rubble mound `[x0..x1, y0..y1, z0..z1]`.
    All 4 sloped sides have run=skirt (32u) and rise=(z1-z0) (16u) -> 26.6 deg (<= 30 deg).
    """
    bx0, bx1 = x0 - skirt, x1 + skirt
    by0, by1 = y0 - skirt, y1 + skirt
    c = (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))
    faces = [
        # Bottom
        ((bx0, by0, z0), (bx1, by0, z0), (bx1, by1, z0)),
        # Top
        ((x0, y1, z1), (x1, y1, z1), (x1, y0, z1)),
        # West slope
        ((bx0, by1, z0), (bx0, by0, z0), (x0, y0, z1)),
        # East slope
        ((bx1, by0, z0), (bx1, by1, z0), (x1, y1, z1)),
        # North slope
        ((bx1, by1, z0), (bx0, by1, z0), (x0, y1, z1)),
        # South slope
        ((bx0, by0, z0), (bx1, by0, z0), (x1, y0, z1)),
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


def make_wedge_x_textured(
    alloc_id,
    x0: float, y0: float, z0: float,
    x1: float, y1: float, z1: float,
    high_end: str,
    top_mat: str,
    side_mat: str,
) -> VMFBlock:
    """X-aligned wedge ramp with distinct top slope material and side masonry/metal material."""
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    if z0 > z1:
        z0, z1 = z1, z0
    if high_end == "east":
        c = (x0 + 0.67 * (x1 - x0), 0.5 * (y0 + y1), z0 + 0.33 * (z1 - z0))
        faces = [
            (side_mat, (x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),
            (side_mat, (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)),
            (side_mat, (x0, y1, z0), (x1, y1, z1), (x1, y1, z0)),
            (side_mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)),
            (top_mat,  (x0, y0, z0), (x0, y1, z0), (x1, y1, z1)),
        ]
    else:
        c = (x0 + 0.33 * (x1 - x0), 0.5 * (y0 + y1), z0 + 0.33 * (z1 - z0))
        faces = [
            (side_mat, (x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),
            (side_mat, (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)),
            (side_mat, (x0, y1, z1), (x1, y1, z0), (x0, y1, z0)),
            (side_mat, (x0, y0, z0), (x1, y0, z0), (x0, y0, z1)),
            (top_mat,  (x0, y1, z1), (x0, y0, z1), (x1, y0, z0)),
        ]
    solid = VMFBlock("solid")
    solid.props.append(("id", str(alloc_id())))
    for mat, p1, p2, p3 in faces:
        n_in = am.vcross(am.vsub(p2, p1), am.vsub(p3, p1))
        if am.vdot(n_in, am.vsub(c, p1)) < 0:
            p2, p3 = p3, p2
            n_in = am.vcross(am.vsub(p2, p1), am.vsub(p3, p1))
        uaxis, vaxis = g3.uv_axes_for_normal(n_in)
        side = VMFBlock("side")
        side.props.extend([
            ("id", str(alloc_id())),
            ("plane", b5.format_plane([p1, p2, p3])),
            ("material", mat),
            ("uaxis", uaxis),
            ("vaxis", vaxis),
            ("rotation", "0"),
            ("lightmapscale", "16"),
            ("smoothing_groups", "0"),
        ])
        solid.children.append(side)
    return solid


def make_prop_static(
    alloc_id,
    model: str,
    origin: Vec3,
    angles: Tuple[float, float, float],
    solid: int = 0,
    skin: int = 0,
) -> VMFBlock:
    props = {
        "model": model,
        "angles": f"{b5.fmt_num(angles[0])} {b5.fmt_num(angles[1])} {b5.fmt_num(angles[2])}",
        "solid": str(solid),
        "skin": str(skin),
        "fademindist": "-1",
        "fademaxdist": "0",
        "fadescale": "1",
        "disableshadows": "1" if solid == 0 else "0",
    }
    org_str = f"{b5.fmt_num(origin[0])} {b5.fmt_num(origin[1])} {b5.fmt_num(origin[2])}"
    return b5.make_point_entity(alloc_id(), "prop_static", org_str, props)


def add_symmetric_prop(
    vmf: VMFBlock,
    alloc_id,
    model: str,
    red_origin: Vec3,
    red_angles: Tuple[float, float, float],
    solid: int = 0,
    skin: int = 0,
) -> None:
    """Place a prop_static on RED and its exact 180-deg rotational mirror on BLU."""
    rx, ry, rz = red_origin
    pitch, yaw, roll = red_angles
    blu_origin = (-rx, -ry, rz)
    blu_angles = (pitch, (yaw + 180.0) % 360.0, roll)
    vmf.children.append(make_prop_static(alloc_id, model, red_origin, red_angles, solid=solid, skin=skin))
    vmf.children.append(make_prop_static(alloc_id, model, blu_origin, blu_angles, solid=solid, skin=skin))


def upgrade_construction_material(
    orig_mat: str,
    n_in: Vec3,
    cs: gc.ConvexSolid,
) -> Optional[str]:
    """
    Evolve clean v6 industrial surfaces into weathered overgrown construction yard
    textures (100% VPK-verified) while keeping strong RED vs. BLU team contrast.
    Returns None if the material should be kept unchanged.
    """
    mu = orig_mat.upper()
    if (
        mu.startswith("TOOLS/")
        or mu.startswith("OVERLAYS/")
        or "METALGRATE" in mu
        or "IBEAM" in mu
        or "METALDOOR" in mu
        or "WOOD_BRIDGE" in mu
    ):
        return None

    nz = n_in[2]
    is_top = nz <= -0.95
    is_bottom = nz >= 0.95
    is_vert = abs(nz) < 0.25
    cx = cs.center[0]

    # Neutral weathered concrete -> stained rebar concrete / gravel
    if mu == "CONCRETE/CONCRETEWALL002":
        if is_top and cs.bbox_max[2] <= 128.0:
            return "NATURE/GRAVELGROUND001"
        if is_top:
            return "CONCRETE/CONCRETEFLOOR003"
        return "CONCRETE/CONCRETEWALL002C"

    # Low dirt floor -> blend dirt/gravel in underpass/yards
    if mu == "NATURE/DIRTGROUND001":
        if abs(cx) > 384.0:
            return "NATURE/GRAVELGROUND001"
        return None

    # RED side weathered brick & dark weathered timber
    if mu == "WOOD/WOOD_WALL002":
        # Lower/ground-contact RED walls become weathered brick; upper walls weathered dark timber
        if is_vert and cs.bbox_min[2] <= 320.0:
            return "BRICK/BRICKWALL003A" if (cs.bbox_max[2] - cs.bbox_min[2]) >= 160.0 else "BRICK/BRICKWALL002B"
        return "WOOD/WOOD_WALL004"

    if mu == "WOOD/WOOD_FLOOR002":
        if is_vert:
            return "BRICK/BRICKWALL002B"
        if is_top and cs.bbox_max[2] <= 400.0:
            return "CONCRETE/CONCRETEFLOOR004"
        return None

    # BLU side faded steel, rusted corrugated sheet metal, stained concrete
    if mu == "METAL/METALWALL001":
        if is_vert and cs.bbox_min[2] <= 320.0 and (cs.bbox_max[2] - cs.bbox_min[2]) < 160.0:
            return "METAL/WALL011C"
        return None

    if mu == "CONCRETE/CONCRETEFLOOR002":
        if is_top and cs.bbox_max[2] <= 192.0:
            return "NATURE/GRAVELGROUND001"
        if is_top:
            return "CONCRETE/CONCRETEFLOOR002B"
        if is_vert:
            return "CONCRETE/CONCRETEWALL002C"
        return None

    return None


def build_v7(v6_path: Path, v7_path: Path) -> None:
    vmf = am.parse_vmf(v6_path)
    next_id = b5.max_id_in_tree(vmf) + 1

    def alloc_id() -> int:
        nonlocal next_id
        val = next_id
        next_id += 1
        return val

    for vi in vmf.get_children("versioninfo"):
        b5.set_prop(vi, "mapversion", "67")
    world = vmf.get_children("world")[0]
    b5.set_prop(world, "mapversion", "67")

    # -------------------------------------------------------------------------
    # 1. Overgrown Construction Yard Material Pass (preserving RED/BLU contrast)
    # -------------------------------------------------------------------------
    mat_upgrades: Counter[str] = Counter()
    all_solids_blks: List[Tuple[str, VMFBlock]] = [("world", sb) for sb in world.get_children("solid")]
    for ent in vmf.get_children("entity"):
        cn = (ent.get("classname") or "").lower()
        for sb in ent.get_children("solid"):
            all_solids_blks.append((cn, sb))

    for owner, sb in all_solids_blks:
        cs = gc.parse_convex_solid(sb, owner)
        if cs is None:
            continue
        for side in sb.get_children("side"):
            orig = side.get("material") or ""
            pts = b5.parse_plane(side.get("plane") or "")
            if len(pts) < 3:
                continue
            n_in = am.vnorm(am.vcross(am.vsub(pts[1], pts[0]), am.vsub(pts[2], pts[0])))
            new_mat = upgrade_construction_material(orig, n_in, cs)
            if new_mat and new_mat != orig:
                b5.set_prop(side, "material", new_mat)
                mat_upgrades[new_mat] += 1

    # -------------------------------------------------------------------------
    # 2. Convert 4 Intact Canyon Parapets into Crumbling Jagged Brick Walls
    #    with 16u Stepped Notches & Exposed Rebar Caps
    # -------------------------------------------------------------------------
    parapet_ids = {"19685", "19692", "19699", "19706"}
    removed_parapets: List[str] = []
    world.children = [
        ch for ch in world.children
        if not (ch.name.lower() == "solid" and (ch.get("id") or "") in parapet_ids and (removed_parapets.append(ch.get("id") or "") or True))
    ]

    v7_detail_solids: List[VMFBlock] = []

    # RED inner parapet segment Y=[-416, -192] -> 4 jagged teeth (16u stepped heights, 48u..80u tall)
    # Ends at Y=-192 so there is ZERO 16u overlap/Z-fighting with world brush 19200 (Y=[-192,-176]).
    # BLU inner parapet segment Y=[+192, +416] -> exact 180-deg rotational mirror
    inner_teeth = [
        (-416, -352, 400, True),
        (-352, -304, 368, False),
        (-304, -240, 400, True),
        (-240, -192, 384, False),
    ]
    for y0, y1, ztop, has_cap in inner_teeth:
        fm = {"top": "METAL/IBEAM001B"} if has_cap else None
        # RED (weathered brick)
        v7_detail_solids.append(
            b6.make_box_block(alloc_id, -368, y0, 320, -352, y1, ztop, "BRICK/BRICKWALL003A", face_mats=fm)
        )
        # BLU mirror (stained concrete / weathered brick)
        v7_detail_solids.append(
            b6.make_box_block(alloc_id, 352, -y1, 320, 368, -y0, ztop, "CONCRETE/CONCRETEWALL002C", face_mats=fm)
        )

    # RED outer parapet segment Y=[-688, -416] -> placed at X=[-352, -336] along the canyon-side lip
    # of ramp 10522 (X=[-480,-352]) so it has ZERO overlap with the ramp, preserves full 128u ramp
    # width, rises with jagged 16u stepped teeth, and blocks the 2248u cross-mid sniper sightline!
    # BLU outer parapet segment X=[+336, +352], Y=[+416, +688] -> exact 180-deg rotational mirror
    outer_teeth = [
        (-688, -624, 464, True),
        (-624, -576, 432, False),
        (-576, -512, 448, True),
        (-512, -464, 400, False),
        (-464, -416, 416, True),
    ]
    for y0, y1, ztop, has_cap in outer_teeth:
        fm = {"top": "METAL/IBEAM001B"} if has_cap else None
        v7_detail_solids.append(
            b6.make_box_block(alloc_id, -352, y0, 304, -336, y1, ztop, "BRICK/BRICKWALL002B", face_mats=fm)
        )
        v7_detail_solids.append(
            b6.make_box_block(alloc_id, 336, -y1, 304, 352, -y0, ztop, "CONCRETE/CONCRETEWALL002C", face_mats=fm)
        )

    # -------------------------------------------------------------------------
    # 3. Fallen-Over Wall Slabs (12 deg - 22 deg Tilted Walkable Cover & Perches)
    #    Every fallen slab wrapped in flush TOOLS/TOOLSPLAYERCLIP!
    # -------------------------------------------------------------------------
    # Pair A: Mid-Approach Fallen Brick/Concrete Cover Slabs (18.4 deg, 160u wide, 144u run, 48u rise)
    # Pair B: Yard Fallen Masonry Perch Slabs (14.0 deg, 128u wide, 192u run, 48u rise)
    fallen_slabs = [
        # (name, x0, y0, z0, x1, y1, z1, red_high_end, red_top, red_side, blu_top, blu_side)
        (
            "fallen_wall_mid_approach",
            -640, -144, 320, -496, 16, 368, "east",
            "CONCRETE/CONCRETEFLOOR003", "BRICK/BRICKWALL003A",
            "CONCRETE/CONCRETEFLOOR003", "CONCRETE/CONCRETEWALL002C",
        ),
        (
            "fallen_wall_yard_perch",
            -1280, 832, 320, -1088, 960, 368, "east",
            "CONCRETE/CONCRETEFLOOR003", "BRICK/BRICKWALL002B",
            "CONCRETE/CONCRETEFLOOR003", "METAL/WALL011C",
        ),
    ]
    for _, x0, y0, z0, x1, y1, z1, high_end, rtop, rside, btop, bside in fallen_slabs:
        opp_end = "west" if high_end == "east" else "east"
        # RED fallen wall slab + flush playerclip
        v7_detail_solids.append(make_wedge_x_textured(alloc_id, x0, y0, z0, x1, y1, z1, high_end, rtop, rside))
        world.children.append(b6.make_wedge_x_block(alloc_id, x0, y0, z0, x1, y1, z1, high_end, "TOOLS/TOOLSPLAYERCLIP"))
        # BLU exact 180-deg rotational mirror + flush playerclip
        v7_detail_solids.append(make_wedge_x_textured(alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp_end, btop, bside))
        world.children.append(b6.make_wedge_x_block(alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp_end, "TOOLS/TOOLSPLAYERCLIP"))

    # -------------------------------------------------------------------------
    # 4. Brick Rubble Micro-Elevations (16u step-ups, 48u-64u core,
    #    each wrapped in smooth 26.6 deg <= 30 deg TOOLS/TOOLSPLAYERCLIP frustum)
    # -------------------------------------------------------------------------
    # 4 symmetric pairs = 8 rubble mounds (strictly clear of trimp runways & pendulums!)
    rubble_mounds = [
        # (x0, y0, x1, y1, z0, z1, red_mat, blu_mat)
        (-464, 192, -400, 256, 320, 336, "BRICK/BRICKWALL002B", "CONCRETE/CONCRETEWALL002C"),
        (-992, 880, -928, 944, 320, 336, "BRICK/BRICKWALL003A", "BRICK/BRICKWALL002B"),
        (-256, 240, -192, 304, 48, 64, "BRICK/BRICKWALL001C", "BRICK/BRICKWALL001C"),
        (-1600, 864, -1536, 928, 320, 336, "BRICK/BRICKWALL002B", "CONCRETE/CONCRETEWALL002C"),
    ]
    for x0, y0, x1, y1, z0, z1, rmat, bmat in rubble_mounds:
        # RED rubble core + smooth 26.6 deg playerclip frustum (32u skirt)
        v7_detail_solids.append(b6.make_box_block(alloc_id, x0, y0, z0, x1, y1, z1, rmat))
        world.children.append(make_beveled_clip_frustum(alloc_id, x0, y0, x1, y1, z0, z1, skirt=32.0))
        # BLU exact 180-deg rotational mirror + smooth playerclip frustum
        v7_detail_solids.append(b6.make_box_block(alloc_id, -x1, -y1, z0, -x0, -y0, z1, bmat))
        world.children.append(make_beveled_clip_frustum(alloc_id, -x1, -y1, -x0, -y0, z0, z1, skirt=32.0))

    # -------------------------------------------------------------------------
    # 5. Four (4) Dedicated Symmetric Trimp-Friendly Ramps (2 RED, 2 BLU)
    #    - Pair 1: Yard-to-Mid Launch Slabs (28.0 deg, 208u wide, 640u run-up, 816u sky)
    #    - Pair 2: Flank Fallen-Wall Slabs (30.3 deg, 192u wide, 416u run-up, 992u sky)
    #    - Zero crest lip overhang (0u), flush TOOLS/TOOLSPLAYERCLIP wedges
    # -------------------------------------------------------------------------
    trimp_pairs = [
        # (name, x0, y0, z0, x1, y1, z1, red_high_end, red_top, red_side, blu_top, blu_side)
        (
            "trimp_yard_to_mid",
            -864, 624, 320, -352, 832, 592, "east",
            "CONCRETE/CONCRETEFLOOR003", "BRICK/BRICKWALL003A",
            "CONCRETE/CONCRETEFLOOR003", "METAL/WALL011C",
        ),
        (
            "trimp_flank_fallen_wall",
            -736, -1152, 192, -352, -960, 416, "east",
            "CONCRETE/CONCRETEFLOOR003", "BRICK/BRICKWALL002B",
            "CONCRETE/CONCRETEFLOOR003", "CONCRETE/CONCRETEWALL002C",
        ),
    ]
    for _, x0, y0, z0, x1, y1, z1, high_end, rtop, rside, btop, bside in trimp_pairs:
        opp_end = "west" if high_end == "east" else "east"
        # RED trimp ramp + flush playerclip
        v7_detail_solids.append(make_wedge_x_textured(alloc_id, x0, y0, z0, x1, y1, z1, high_end, rtop, rside))
        world.children.append(b6.make_wedge_x_block(alloc_id, x0, y0, z0, x1, y1, z1, high_end, "TOOLS/TOOLSPLAYERCLIP"))
        # BLU exact 180-deg rotational mirror + flush playerclip
        v7_detail_solids.append(make_wedge_x_textured(alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp_end, btop, bside))
        world.children.append(b6.make_wedge_x_block(alloc_id, -x1, -y1, z0, -x0, -y0, z1, opp_end, "TOOLS/TOOLSPLAYERCLIP"))

    # -------------------------------------------------------------------------
    # 6. Moderate Comp-Readable Natural Foliage (`solid=0`, 100% VPK-verified)
    #    & Abandoned Construction Yard Props (`solid=6` + playerclip smoothing)
    # -------------------------------------------------------------------------
    # 6A. Hanging vines on crumbling canyon parapets & sky-catwalk supports (`solid=0`)
    # All origins & yaws are compensated for exact VPK MDL hull_min/hull_max:
    #   hanging_vine02.mdl: hull X=[-50..+8], Y=[-65..+86], Z=[-88..+95] (top is +95u above origin,
    #   back face is +X at yaw=0 -> yaw=180 drapes into +X canyon from RED wall X=-352/-336).
    foliage_specs: List[Tuple[str, Vec3, Tuple[float, float, float]]] = [
        # Hanging vines draped cleanly DOWN from broken canyon walls & catwalk undersides
        ("models/props_island/hanging_vine02.mdl", (-352, -304, 288), (0, 180, 0)),
        ("models/props_island/hanging_vine02.mdl", (-336, -544, 336), (0, 180, 0)),
        ("models/props_island/hanging_vine02.mdl", (-240, 368, 464), (0, 90, 0)),
        ("models/props_island/hanging_vine02.mdl", (-240, -368, 464), (0, 270, 0)),
        ("models/props_island/hanging_vine02.mdl", (-352, 864, 224), (0, 180, 0)),
        # Ferns, weeds & grass tufts tucked along rubble bases, broken wall cracks & underpass edges
        ("models/props_swamp/fern_01.mdl", (-432, 224, 320), (0, 30, 0)),
        ("models/props_swamp/fern_02.mdl", (-960, 912, 320), (0, 120, 0)),
        ("models/props_swamp/fern_01.mdl", (-224, 272, 48), (0, 45, 0)),
        ("models/props_swamp/fern_02.mdl", (-1568, 896, 320), (0, 210, 0)),
        ("models/props_foliage/shrub_03_cluster.mdl", (-384, -400, 320), (0, 15, 0)),
        ("models/props_foliage/shrub_03_cluster.mdl", (-1072, 928, 320), (0, 75, 0)),
        ("models/props_foliage/grass_02_cluster01.mdl", (-480, 208, 320), (0, 0, 0)),
        ("models/props_foliage/grass_02_cluster01.mdl", (-656, -128, 320), (0, 60, 0)),
        ("models/props_foliage/grass_02_cluster01.mdl", (-1296, 864, 320), (0, 150, 0)),
        ("models/props_foliage/grass_02_cluster01.mdl", (-272, 256, 48), (0, 90, 0)),
        # Compact exposed rusted pipes/rebar along crumbling parapet tops (`solid=0`, 64u long)
        ("models/props_hydro/2pipe_straight_64.mdl", (-360, -272, 384), (0, 90, 0)),
        ("models/props_hydro/2pipe_straight_64.mdl", (-344, -544, 416), (0, 90, 0)),
    ]
    for mdl, org, ang in foliage_specs:
        add_symmetric_prop(vmf, alloc_id, mdl, org, ang, solid=0)

    # 6B. Abandoned Construction Yard Props (`solid=6` + exact 16u-snapped playerclip enclosures
    #     derived from VPK MDL studiohdr hull_min/hull_max, mirrored by exact 180-deg rotation)
    #   - concrete_pipe001.mdl:        hull [-64..70, -34..34, 0..68]
    #   - pallet001.mdl (yaw=90):      hull [-47..47, -41..42, -5..8] -> beveled clip frustum!
    #   - concrete_block001.mdl:       hull [-76..76, -38..38, 0..82]
    #   - siloroom_scaffolding_sm.mdl: hull [-59..100, 0..134, 0..148]
    construction_props: List[Tuple[str, Vec3, Tuple[float, float, float], Tuple[float, float, float, float, float, float], bool]] = [
        # (model, red_origin, red_angles, red_clip_bbox (x0,y0,z0,x1,y1,z1), use_bevel_frustum)
        ("models/props_farm/concrete_pipe001.mdl", (-1376, 912, 320), (0, 0, 0), (-1440, 864, 320, -1296, 960, 400), False),
        ("models/props_farm/pallet001.mdl", (-512, 528, 325), (0, 90, 0), (-560, 480, 320, -464, 576, 336), True),
        ("models/props_farm/concrete_block001.mdl", (-1072, -960, 192), (0, 0, 0), (-1152, -1008, 192, -992, -912, 288), False),
        ("models/props_badlands/siloroom_scaffolding_sm.mdl", (-1696, 800, 320), (0, 0, 0), (-1760, 800, 320, -1584, 944, 480), False),
    ]
    for mdl, org, ang, (cx0, cy0, cz0, cx1, cy1, cz1), use_bevel in construction_props:
        add_symmetric_prop(vmf, alloc_id, mdl, org, ang, solid=6)
        if use_bevel:
            world.children.append(make_beveled_clip_frustum(alloc_id, cx0, cy0, cx1, cy1, cz0, cz1, skirt=32.0))
            world.children.append(make_beveled_clip_frustum(alloc_id, -cx1, -cy1, -cx0, -cy0, cz0, cz1, skirt=32.0))
        else:
            world.children.append(b6.make_box_block(alloc_id, cx0, cy0, cz0, cx1, cy1, cz1, "TOOLS/TOOLSPLAYERCLIP"))
            world.children.append(b6.make_box_block(alloc_id, -cx1, -cy1, cz0, -cx0, -cy0, cz1, "TOOLS/TOOLSPLAYERCLIP"))

    vmf.children.append(b6.make_brush_entity(alloc_id, "func_detail", v7_detail_solids, {}))

    v7_path.parent.mkdir(parents=True, exist_ok=True)
    v7_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")

    print(f"Generated {v7_path} from {v6_path}")
    print(f"  Converted intact canyon parapets to jagged masonry: {removed_parapets}")
    print(f"  Added v7 func_detail solids: {len(v7_detail_solids)}")
    print(f"  Added symmetric foliage/rebar props (solid=0): {len(foliage_specs) * 2}")
    print(f"  Added symmetric construction props (solid=6 + playerclip): {len(construction_props) * 2}")
    print("  Material upgrades:")
    for mat, cnt in mat_upgrades.most_common():
        print(f"    {mat:32s}: {cnt}")


if __name__ == "__main__":
    build_v7(Path("src/koth_playtest_v6.vmf"), Path("src/koth_playtest_v7.vmf"))
