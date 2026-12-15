#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v16.vmf` from `src/koth_playtest_v15.vmf`
(leaving v15 and all earlier versions untouched).

`v16` Rotating Glass Skylight Chandelier, Full 288x288u Capture-Triggered CP
Trapdoor & Capture-Surge Electrified Tesla Coil Vault Water:
  1. Wide Rotating Glass Skylight Iris/Dome Overhead in Mid (Z = 464..576, R <= 256u):
     - Clear cyan glass petals (`GLASS/GLASSWINDOW001A`) + dark steel radial ribs
       (`METAL/IBEAM001B`) inside a `func_rotating` (`mid_glass_chandelier`,
       `spawnflags = 65` = Start ON + Not Solid so rockets/pills/jumpers never snag,
       `maxspeed = 24`, no hanging lamps so sightlines stay crisp).
     - Physically anchored via a central grounded steel spindle (`X[-16,16] Y[-16,16]
       Z[544,576]`) to the underside of overhead Rocket Fairing girder `23466` (`Z=576`),
       and reset cleanly via `logic_auto` (`4492`) `OnMultiNewRound -> Stop/Start`.
  2. Full 288x288u Capture-Triggered Glass/Grate CP Trapdoor (`X[-144,144] Y[-144,144]`):
     - Splits world CP bridge `1495` (`X[-352,352] Y[-176,176] Z[256,320]`) around the
       `288x288u` shaft, carving a recessed `Z=[288,304]` pocket inside both bridge flanks
       (`X[-288,-144]` & `X[144,288]`) between upper slab `Z=[304,320]` and lower slab
       `Z=[256,288]`.
     - Installs two symmetric `func_movelinear` glass/steel trapdoor leaves
       (`cp_trapdoor_west`, `cp_trapdoor_east`, `Z=[288,304]`, `16u <= 18u` TF2
       `sv_stepsize`, `0` Z-fighting, `dmg=0`, `blockdamage=0`, `movedistance=144`,
       `speed=480`) plus dedicated `func_nobuild` (`cp_trapdoor_nobuild`) over the
       `288x288u` shaft.
     - Drops `cp_koth_prop` (`4350`) and `cp_koth` (`4380`) to `Z=305` flush on the closed
       trapdoor (`Z=304`), and lowers `trigger_capture_area` (`4540`) bottom to `Z=304`.
     - Removes old narrow under-CP grate/frame (`23551`, `23523`, `23530`, `23537`, `23544`)
       and relocates the 4 under-bridge columns (`20391..20412`) to the verified
       0-prop-collision positions `X=+-[112,144] Y=+-[144,176] Z[48,256]`.
     - Nudges adjacent cover blocks `23045/23052` and `23101/23108` plus all 4 companion
       playerclip bevels `23115/23121/23127/23133` cleanly `16u` outward along X (with
       `23115`/`23121` trimmed clear of `21983`/`21975` so zero overlaps occur and zero
       invisible clip ledges protrude over the `288x288u` shaft).
     - Wires `trigger_capture_area` (`4540`) `OnCapTeam1` & `OnCapTeam2` through
       `logic_relay` (`cp_trapdoor_relay`) with `CancelPending` + `Trigger`:
         * 0.0s: Warning chime (`cp_trapdoor_warn_snd`) + `vault_tesla_fx` `DoSpark`/`TurnOn`
         * 0.5s: Open both trapdoor leaves + disable collision & hide `cp_koth_prop` +
                 enable `vault_tesla_hurt`
         * 7.5s: Close both trapdoor leaves + restore `cp_koth_prop`
         * 10.5s: Disable `vault_tesla_hurt` + turn off `vault_tesla_fx` surge
       and resets all states cleanly in `logic_auto` (`4492`) `OnMultiNewRound`.
  3. Capture-Surge Electrified Tesla Coil Vault Water (`Z=48..64`, 10s surge on capture):
     - Widens the central Vault water basin with non-overlapping `WATER/WATER_ISLAND_CHEAP`
       side-wing brushes covering `X[-144,-96]` & `X[96,144]` (cleanly cut around the 4
       relocated columns at `X=+-[112,144] Y=+-[144,176]`, `0` overlaps).
     - Enhances existing `21348` (`power_core_type1.mdl` at `(0,0,48)`) with native
       `point_tesla` (`vault_tesla_fx` surge + `vault_tesla_ambient` gentle trickle,
       `texture=sprites/lgtning.vmt`, cyan electric beams) and shifts under-CP lights
       `23558/23559/23560` to an electric cyan-gold Vault glow.
     - Adds `trigger_hurt` (`vault_tesla_hurt`, `X[-144,144] Y[-176,176] Z[48,96]`,
       `StartDisabled=1`, `damage=4` = 4 HP/sec, `damagetype=256` `DMG_SHOCK`,
       `nodmgforce=1`, `spawnflags=1` Clients).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Set

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v4 as b4  # noqa: E402
import build_v5 as b5  # noqa: E402
import build_v6 as b6  # noqa: E402
import build_v11 as b11  # noqa: E402
import build_v12 as b12  # noqa: E402
import generate_v3 as g3  # noqa: E402

VMFBlock = am.VMFBlock


def make_wedge_y_block(
    alloc_id,
    x0: float, y0: float, z0: float,
    x1: float, y1: float, z1: float,
    high_end: str,
    material: str,
) -> VMFBlock:
    """Create a 5-face triangular prism wedge sloping along Y (high_end='north' or 'south')."""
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
            ((x1, y1, z1), (x0, y1, z1), (x0, y1, z0)),  # north vertical
            ((x0, y0, z0), (x0, y1, z0), (x0, y1, z1)),  # west triangle
            ((x1, y0, z0), (x1, y1, z1), (x1, y1, z0)),  # east triangle
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z1)),  # sloped top
        ]
    else:
        c = (0.5 * (x0 + x1), y0 + 0.33 * (y1 - y0), z0 + 0.33 * (z1 - z0))
        faces = [
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),  # bottom
            ((x0, y0, z1), (x1, y0, z1), (x1, y0, z0)),  # south vertical
            ((x0, y0, z0), (x0, y1, z0), (x0, y0, z1)),  # west triangle
            ((x1, y0, z0), (x1, y0, z1), (x1, y1, z0)),  # east triangle
            ((x0, y0, z1), (x0, y1, z0), (x1, y1, z0)),  # sloped top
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


def make_water_box(
    alloc_id,
    x0: float, y0: float, z0: float,
    x1: float, y1: float, z1: float,
    water_mat: str = "WATER/WATER_ISLAND_CHEAP",
) -> VMFBlock:
    """Create a Source water brush: water material on top face only, NODRAW on bottom & 4 sides."""
    return b6.make_box_block(
        alloc_id, x0, y0, z0, x1, y1, z1,
        "TOOLS/TOOLSNODRAW",
        face_mats={"top": water_mat},
    )


def append_connection(ent: VMFBlock, output_name: str, value: str) -> None:
    conns = ent.get_children("connections")
    if conns:
        cb = conns[0]
    else:
        cb = VMFBlock("connections")
        ent.children.append(cb)
    cb.props.append((output_name, value))


def build_v16(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    world = vmf.get_children("world")[0]

    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    wall_mat = "CONCRETE/CONCRETEWALL002C"
    floor_mat = "CONCRETE/CONCRETEFLOOR002"
    underside_mat = "CONCRETE/CONCRETEFLOOR003"
    ibeam_mat = "METAL/IBEAM001B"
    glass_mat = "GLASS/GLASSWINDOW001A"
    clip_mat = "TOOLS/TOOLSPLAYERCLIP"
    trig_mat = "TOOLS/TOOLSTRIGGER"
    water_mat = "WATER/WATER_ISLAND_CHEAP"

    bridge_face_mats = {
        "top": floor_mat,
        "bottom": underside_mat,
        "west": wall_mat,
        "east": wall_mat,
        "north": wall_mat,
        "south": wall_mat,
    }

    # ------------------------------------------------------------------
    # 1. Split world CP bridge 1495 (X[-352,352] Y[-176,176] Z[256,320])
    #    around the 288x288u shaft (X[-144,144] Y[-144,144]) with recessed
    #    Z=[288,304] pockets inside the West/East bridge flanks.
    # ------------------------------------------------------------------
    before_world = len(world.children)
    world.children = [
        ch for ch in world.children
        if not (ch.name == "solid" and (ch.get("id") or "") == "1495")
    ]
    assert len(world.children) == before_world - 1, "Expected world solid 1495 in v15"

    new_world_solids: List[VMFBlock] = [
        # South & North full-height rims (X[-288,288], Y=±[144,176], Z[256,320])
        b6.make_box_block(alloc_id, -288, -176, 256, 288, -144, 320, wall_mat, face_mats=bridge_face_mats),
        b6.make_box_block(alloc_id, -288, 144, 256, 288, 176, 320, wall_mat, face_mats=bridge_face_mats),
        # West & East full-height outer caps behind pockets (X=±[288,352], Y[-176,176], Z[256,320])
        b6.make_box_block(alloc_id, -352, -176, 256, -288, 176, 320, wall_mat, face_mats=bridge_face_mats),
        b6.make_box_block(alloc_id, 288, -176, 256, 352, 176, 320, wall_mat, face_mats=bridge_face_mats),
        # West flank pocket upper & lower slabs (hollow pocket X[-288,-144] Y[-144,144] Z[288,304])
        b6.make_box_block(alloc_id, -288, -144, 304, -144, 144, 320, wall_mat, face_mats=bridge_face_mats),
        b6.make_box_block(alloc_id, -288, -144, 256, -144, 144, 288, wall_mat, face_mats=bridge_face_mats),
        # East flank pocket upper & lower slabs (hollow pocket X[144,288] Y[-144,144] Z[288,304])
        b6.make_box_block(alloc_id, 144, -144, 304, 288, 144, 320, wall_mat, face_mats=bridge_face_mats),
        b6.make_box_block(alloc_id, 144, -144, 256, 288, 144, 288, wall_mat, face_mats=bridge_face_mats),
    ]

    # ------------------------------------------------------------------
    # 2. Widen Vault water basin with non-overlapping WATER_ISLAND_CHEAP
    #    side-wings covering X[-144,-96] & X[96,144] (cut cleanly around
    #    the 4 relocated columns at X=±[112,144] Y=±[144,176]).
    # ------------------------------------------------------------------
    new_water_solids: List[VMFBlock] = [
        # West & East main wings under the 288x288u drop shaft (Y[-144,144])
        make_water_box(alloc_id, -144, -144, 48, -96, 144, 64, water_mat),
        make_water_box(alloc_id, 96, -144, 48, 144, 144, 64, water_mat),
        # 4 column-gap fillets completing Y[-176,176] with 0 overlap on columns
        make_water_box(alloc_id, -112, -176, 48, -96, -144, 64, water_mat),
        make_water_box(alloc_id, -112, 144, 48, -96, 176, 64, water_mat),
        make_water_box(alloc_id, 96, -176, 48, 112, -144, 64, water_mat),
        make_water_box(alloc_id, 96, 144, 48, 112, 176, 64, water_mat),
    ]
    world.children.extend(new_world_solids)
    world.children.extend(new_water_solids)

    # ------------------------------------------------------------------
    # 3. Remove old narrow under-CP grate/frame (23551, 23523..23544),
    #    old 4 under-bridge columns (20391..20412), and old cover blocks
    #    + companion playerclip bevels (23045/23052, 23101/23108,
    #    23115/23121/23127/23133) before rebuilding cleanly.
    # ------------------------------------------------------------------
    remove_detail_ids: Set[str] = {
        "23551", "23523", "23530", "23537", "23544",
        "20391", "20398", "20405", "20412",
        "23045", "23052", "23101", "23108",
        "23115", "23121", "23127", "23133",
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
    # 4. Build replacement func_detail solids:
    #    - 4 relocated under-bridge columns at X=±[112,144] Y=±[144,176] Z[48,256]
    #    - Nudged cover blocks & playerclip bevels (16u outward along X)
    #    - Grounded central steel spindle for rotating chandelier (Z[544,576])
    # ------------------------------------------------------------------
    new_detail: List[VMFBlock] = []
    new_clip_detail: List[VMFBlock] = []

    # 4a. Relocated under-bridge steel columns (0 prop collisions, flush on Z=48 floor & Z=256 bridge rims)
    b11.add_sym_box(new_detail, alloc_id, -144, -176, 48, -112, -144, 256, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -144, 144, 48, -112, 176, 256, ibeam_mat)

    # 4b. Nudged CP-adjacent cover blocks (16u outward along X, clear of X[-144,144] shaft)
    b11.add_sym_box(new_detail, alloc_id, -208, -176, 320, -144, -128, 384, wall_mat)
    b11.add_sym_box(new_detail, alloc_id, -240, 128, 320, -144, 224, 352, floor_mat)

    # 4c. Nudged companion playerclip bevels (zero protrusion over X[-144,144], zero overlap with 21983/21975)
    #     - South/North bevels along Y=±[112,128], X=±[144,240]
    new_clip_detail.append(make_wedge_y_block(alloc_id, -240, 112, 320, -144, 128, 352, "north", clip_mat))
    new_clip_detail.append(make_wedge_y_block(alloc_id, 144, -128, 320, 240, -112, 352, "south", clip_mat))
    #     - West/East exposed bevels trimmed clear of 21983 (Y[48,176]) & 21975 (Y[-176,-48])
    new_clip_detail.append(b6.make_wedge_x_block(alloc_id, -256, 176, 320, -240, 224, 352, "east", clip_mat))
    new_clip_detail.append(b6.make_wedge_x_block(alloc_id, 240, -224, 320, 256, -176, 352, "west", clip_mat))

    # 4d. Grounded central steel spindle anchored to underside of overhead Rocket Fairing girder 23466 (Z=576)
    new_detail.append(b6.make_box_block(alloc_id, -16, -16, 544, 16, 16, 576, ibeam_mat))

    detail_ent = VMFBlock("entity")
    detail_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    detail_ent.children.extend(new_detail)
    vmf.children.append(detail_ent)

    clip_detail_ent = VMFBlock("entity")
    clip_detail_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    clip_detail_ent.children.extend(new_clip_detail)
    vmf.children.append(clip_detail_ent)

    # ------------------------------------------------------------------
    # 5. Wide Rotating Glass Skylight Iris/Dome Overhead in Mid
    #    (func_rotating `mid_glass_chandelier`, Z=464..544, R <= 253u <= 256u,
    #     spawnflags=65 = Start ON + Not Solid, maxspeed=24, no hanging lamps)
    # ------------------------------------------------------------------
    chandelier_solids: List[VMFBlock] = [
        # Central dark steel hub + lower finial (abuts static spindle at Z=544)
        b6.make_box_block(alloc_id, -32, -32, 480, 32, 32, 544, ibeam_mat),
        b6.make_box_block(alloc_id, -16, -16, 464, 16, 16, 480, ibeam_mat),
        # 4 Inner cardinal radial steel ribs (Z[496,512], face-joined to hub at +-32)
        b6.make_box_block(alloc_id, -144, -16, 496, -32, 16, 512, ibeam_mat),
        b6.make_box_block(alloc_id, 32, -16, 496, 144, 16, 512, ibeam_mat),
        b6.make_box_block(alloc_id, -16, -144, 496, 16, -32, 512, ibeam_mat),
        b6.make_box_block(alloc_id, -16, 32, 496, 16, 144, 512, ibeam_mat),
        # 4 Outer cardinal radial steel ribs stepped upward like an iris dome (Z[512,528],
        # lap-joined 16u onto inner ribs at +-128..+-144, R <= 241u)
        b6.make_box_block(alloc_id, -240, -16, 512, -128, 16, 528, ibeam_mat),
        b6.make_box_block(alloc_id, 128, -16, 512, 240, 16, 528, ibeam_mat),
        b6.make_box_block(alloc_id, -16, -240, 512, 16, -128, 528, ibeam_mat),
        b6.make_box_block(alloc_id, -16, 128, 512, 16, 240, 528, ibeam_mat),
        # 4 Outer octagonal steel rim bars (Z[528,544], lap-joined onto outer ribs at Z=528,
        # max R = hypot(144,208) = 253.0u <= 256u)
        b6.make_box_block(alloc_id, -144, -208, 528, 144, -192, 544, ibeam_mat),
        b6.make_box_block(alloc_id, -144, 192, 528, 144, 208, 544, ibeam_mat),
        b6.make_box_block(alloc_id, -208, -144, 528, -192, 144, 544, ibeam_mat),
        b6.make_box_block(alloc_id, 192, -144, 528, 208, 144, 544, ibeam_mat),
        # 8 Inner clear cyan glass petals (Z[496,512], framed flush against hub & inner ribs,
        # 0 overlap, 100% face-connected, R = hypot(128,128) = 181.0u)
        b6.make_box_block(alloc_id, 32, 16, 496, 128, 128, 512, glass_mat),
        b6.make_box_block(alloc_id, 16, 32, 496, 32, 128, 512, glass_mat),
        b6.make_box_block(alloc_id, -128, 16, 496, -32, 128, 512, glass_mat),
        b6.make_box_block(alloc_id, -32, 32, 496, -16, 128, 512, glass_mat),
        b6.make_box_block(alloc_id, -128, -128, 496, -32, -16, 512, glass_mat),
        b6.make_box_block(alloc_id, -32, -128, 496, -16, -32, 512, glass_mat),
        b6.make_box_block(alloc_id, 32, -128, 496, 128, -16, 512, glass_mat),
        b6.make_box_block(alloc_id, 16, -128, 496, 32, -32, 512, glass_mat),
        # 8 Outer iris clear cyan glass petals (Z[512,528], framed flush against outer ribs
        # at +-16 and outer rim bars at +-192, max R = hypot(192,144) = 240.0u <= 256u)
        b6.make_box_block(alloc_id, 128, 16, 512, 192, 144, 528, glass_mat),
        b6.make_box_block(alloc_id, 16, 128, 512, 128, 192, 528, glass_mat),
        b6.make_box_block(alloc_id, -192, 16, 512, -128, 144, 528, glass_mat),
        b6.make_box_block(alloc_id, -128, 128, 512, -16, 192, 528, glass_mat),
        b6.make_box_block(alloc_id, -192, -144, 512, -128, -16, 528, glass_mat),
        b6.make_box_block(alloc_id, -128, -192, 512, -16, -128, 528, glass_mat),
        b6.make_box_block(alloc_id, 128, -144, 512, 192, -16, 528, glass_mat),
        b6.make_box_block(alloc_id, 16, -192, 512, 128, -128, 528, glass_mat),
    ]
    chandelier_ent = b6.make_brush_entity(
        alloc_id,
        "func_rotating",
        chandelier_solids,
        {
            "targetname": "mid_glass_chandelier",
            "origin": "0 0 512",
            "maxspeed": "24",
            "fanfriction": "0",
            "dmg": "0",
            "solidbsp": "0",
            "message": "",
            "volume": "0",
            "spawnflags": "65",  # 1 (Start ON) + 64 (Not Solid)
        },
    )
    vmf.children.append(chandelier_ent)

    # ------------------------------------------------------------------
    # 6. Two Symmetric `func_movelinear` Trapdoor Leaves (`Z=[288,304]`,
    #    retracting 144u outward into the recessed bridge pockets)
    #    + `func_nobuild` over the 288x288u trapdoor shaft
    # ------------------------------------------------------------------
    leaf_face_mats = {
        "top": glass_mat,
        "bottom": glass_mat,
        "west": ibeam_mat,
        "east": ibeam_mat,
        "north": ibeam_mat,
        "south": ibeam_mat,
    }
    trapdoor_west = b6.make_brush_entity(
        alloc_id,
        "func_movelinear",
        [b6.make_box_block(alloc_id, -144, -144, 288, 0, 144, 304, ibeam_mat, face_mats=leaf_face_mats)],
        {
            "targetname": "cp_trapdoor_west",
            "origin": "-72 0 296",
            "movedir": "0 180 0",
            "speed": "480",
            "movedistance": "144",
            "startposition": "0",
            "blockdamage": "0",
            "dmg": "0",
            "spawnflags": "0",
        },
    )
    trapdoor_east = b6.make_brush_entity(
        alloc_id,
        "func_movelinear",
        [b6.make_box_block(alloc_id, 0, -144, 288, 144, 144, 304, ibeam_mat, face_mats=leaf_face_mats)],
        {
            "targetname": "cp_trapdoor_east",
            "origin": "72 0 296",
            "movedir": "0 0 0",
            "speed": "480",
            "movedistance": "144",
            "startposition": "0",
            "blockdamage": "0",
            "dmg": "0",
            "spawnflags": "0",
        },
    )
    trapdoor_nobuild = b6.make_brush_entity(
        alloc_id,
        "func_nobuild",
        [b6.make_box_block(alloc_id, -144, -144, 288, 144, 144, 368, trig_mat)],
        {
            "targetname": "cp_trapdoor_nobuild",
            "AllowDispensers": "0",
            "AllowSentry": "0",
            "AllowTeleporters": "0",
            "StartDisabled": "0",
        },
    )
    vmf.children.extend([trapdoor_west, trapdoor_east, trapdoor_nobuild])

    # ------------------------------------------------------------------
    # 7. Capture-Surge Electrified Tesla Coil Vault Entities:
    #    - `trigger_hurt` (`vault_tesla_hurt`, StartDisabled=1, damage=4,
    #      damagetype=256 DMG_SHOCK, nodmgforce=1, spawnflags=1 Clients)
    #    - `point_tesla` (`vault_tesla_fx` surge + `vault_tesla_ambient` trickle)
    #    - `ambient_generic` (`cp_trapdoor_warn_snd`)
    #    - `logic_relay` (`cp_trapdoor_relay`)
    # ------------------------------------------------------------------
    vault_hurt = b6.make_brush_entity(
        alloc_id,
        "trigger_hurt",
        [b6.make_box_block(alloc_id, -144, -176, 48, 144, 176, 96, trig_mat)],
        {
            "targetname": "vault_tesla_hurt",
            "StartDisabled": "1",
            "damage": "4",
            "damagecap": "20",
            "damagetype": "256",
            "damagemodel": "0",
            "nodmgforce": "1",
            "spawnflags": "1",
        },
    )

    vault_tesla_fx = VMFBlock("entity")
    vault_tesla_fx.props = [
        ("id", str(alloc_id())),
        ("classname", "point_tesla"),
        ("targetname", "vault_tesla_fx"),
        ("origin", "0 0 112"),
        ("m_SourceEntityName", ""),
        ("texture", "sprites/lgtning.vmt"),
        ("m_Color", "80 220 255"),
        ("m_flRadius", "200"),
        ("beamcount_min", "4"),
        ("beamcount_max", "8"),
        ("thick_min", "2"),
        ("thick_max", "5"),
        ("lifetime_min", "0.2"),
        ("lifetime_max", "0.5"),
        ("interval_min", "0.35"),
        ("interval_max", "0.85"),
        ("m_SoundName", "DoSpark"),
    ]

    vault_tesla_ambient = VMFBlock("entity")
    vault_tesla_ambient.props = [
        ("id", str(alloc_id())),
        ("classname", "point_tesla"),
        ("targetname", "vault_tesla_ambient"),
        ("origin", "0 0 112"),
        ("m_SourceEntityName", ""),
        ("texture", "sprites/lgtning.vmt"),
        ("m_Color", "110 235 255"),
        ("m_flRadius", "128"),
        ("beamcount_min", "1"),
        ("beamcount_max", "2"),
        ("thick_min", "1"),
        ("thick_max", "3"),
        ("lifetime_min", "0.15"),
        ("lifetime_max", "0.35"),
        ("interval_min", "2.2"),
        ("interval_max", "4.2"),
        ("m_SoundName", ""),
    ]

    warn_snd = VMFBlock("entity")
    warn_snd.props = [
        ("id", str(alloc_id())),
        ("classname", "ambient_generic"),
        ("targetname", "cp_trapdoor_warn_snd"),
        ("origin", "0 0 336"),
        ("message", "misc/doomsday_lift_warning.wav"),
        ("health", "10"),
        ("radius", "1250"),
        ("pitch", "100"),
        ("pitchstart", "100"),
        ("spawnflags", "48"),  # 16 (Start Silent) + 32 (Is NOT Looped)
    ]

    trapdoor_relay = VMFBlock("entity")
    trapdoor_relay.props = [
        ("id", str(alloc_id())),
        ("classname", "logic_relay"),
        ("targetname", "cp_trapdoor_relay"),
        ("origin", "0 0 368"),
        ("StartDisabled", "0"),
        ("spawnflags", "0"),
    ]
    relay_conns = VMFBlock("connections")
    relay_conns.props = [
        # 0.0s: Warning chime + Tesla electric burst
        ("OnTrigger", "cp_trapdoor_warn_snd,PlaySound,,0,-1"),
        ("OnTrigger", "vault_tesla_fx,DoSpark,,0,-1"),
        ("OnTrigger", "vault_tesla_fx,TurnOn,,0,-1"),
        # 0.5s: Open trapdoor leaves + disable/hide cp_koth_prop + enable Vault shock
        ("OnTrigger", "cp_trapdoor_west,Open,,0.5,-1"),
        ("OnTrigger", "cp_trapdoor_east,Open,,0.5,-1"),
        ("OnTrigger", "cp_koth_prop,DisableCollision,,0.5,-1"),
        ("OnTrigger", "cp_koth_prop,Disable,,0.5,-1"),
        ("OnTrigger", "vault_tesla_hurt,Enable,,0.5,-1"),
        ("OnTrigger", "vault_tesla_fx,DoSpark,,0.5,-1"),
        # 7.5s (7s open): Close trapdoor leaves (144u / 480 u/s = 0.3s travel)
        # 7.8s (fully closed): Restore cp_koth_prop so it never floats over the closing gap
        ("OnTrigger", "cp_trapdoor_west,Close,,7.5,-1"),
        ("OnTrigger", "cp_trapdoor_east,Close,,7.5,-1"),
        ("OnTrigger", "cp_koth_prop,Enable,,7.8,-1"),
        ("OnTrigger", "cp_koth_prop,EnableCollision,,7.8,-1"),
        # 10.5s (10s capture surge): Disable Vault shock + turn off surge arcs
        ("OnTrigger", "vault_tesla_hurt,Disable,,10.5,-1"),
        ("OnTrigger", "vault_tesla_fx,TurnOff,,10.5,-1"),
    ]
    trapdoor_relay.children.append(relay_conns)

    vmf.children.extend([vault_hurt, vault_tesla_fx, vault_tesla_ambient, warn_snd, trapdoor_relay])

    # ------------------------------------------------------------------
    # 8. Update existing entities:
    #    - 4350 (cp_koth_prop) & 4380 (cp_koth): Z -> 305.0 flush on Z=304 trapdoor
    #    - 4540 (trigger_capture_area): lower solid bottom Z=320->304 + wire relay
    #    - 4492 (logic_auto, spawnflags=0): OnMultiNewRound reset
    #    - 23558/23559/23560: electric cyan-gold Vault lighting
    # ------------------------------------------------------------------
    updated_flags: Dict[str, bool] = {}
    for e in vmf.get_children("entity"):
        eid = e.get("id") or ""
        if eid in ("4350", "4380"):
            b5.set_prop(e, "origin", "0 0 305")
            updated_flags[eid] = True
        elif eid == "4540":
            # Replace capture trigger brush with Z=[304,544] matching recessed trapdoor
            e.children = [ch for ch in e.children if ch.name != "solid"]
            e.children.append(b6.make_box_block(alloc_id, -144, -144, 304, 144, 144, 544, trig_mat))
            append_connection(e, "OnCapTeam1", "cp_trapdoor_relay,CancelPending,,0,-1")
            append_connection(e, "OnCapTeam1", "cp_trapdoor_relay,Trigger,,0.05,-1")
            append_connection(e, "OnCapTeam2", "cp_trapdoor_relay,CancelPending,,0,-1")
            append_connection(e, "OnCapTeam2", "cp_trapdoor_relay,Trigger,,0.05,-1")
            updated_flags[eid] = True
        elif eid == "4492":
            b5.set_prop(e, "spawnflags", "0")
            append_connection(e, "OnMultiNewRound", "cp_trapdoor_relay,CancelPending,,0,-1")
            append_connection(e, "OnMultiNewRound", "cp_trapdoor_west,Close,,0,-1")
            append_connection(e, "OnMultiNewRound", "cp_trapdoor_east,Close,,0,-1")
            append_connection(e, "OnMultiNewRound", "cp_koth_prop,Enable,,0,-1")
            append_connection(e, "OnMultiNewRound", "cp_koth_prop,EnableCollision,,0,-1")
            append_connection(e, "OnMultiNewRound", "vault_tesla_hurt,Disable,,0,-1")
            append_connection(e, "OnMultiNewRound", "vault_tesla_fx,TurnOff,,0,-1")
            append_connection(e, "OnMultiNewRound", "vault_tesla_ambient,TurnOn,,0.1,-1")
            append_connection(e, "OnMultiNewRound", "mid_glass_chandelier,Stop,,0,-1")
            append_connection(e, "OnMultiNewRound", "mid_glass_chandelier,Start,,0.05,-1")
            updated_flags[eid] = True
        elif eid in ("23558", "23559"):
            b5.set_prop(e, "_light", "110 225 255 460")
            updated_flags[eid] = True
        elif eid == "23560":
            b5.set_prop(e, "_light", "170 235 200 300")
            updated_flags[eid] = True

    missing_ents = {"4350", "4380", "4540", "4492", "23558", "23559", "23560"} - set(updated_flags)
    assert not missing_ents, f"Missing expected v15 entities: {sorted(missing_ents)}"

    # ------------------------------------------------------------------
    # Auto-NODRAW culling on provably buried/void static faces
    # ------------------------------------------------------------------
    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v16] Wrote {dst_path}")
    print(f"  - Split CP bridge 1495 into {len(new_world_solids)} world solids (288x288u shaft + recessed Z=[288,304] pockets)")
    print(f"  - Widened Vault water basin with {len(new_water_solids)} non-overlapping WATER_ISLAND_CHEAP brushes")
    print(f"  - Removed {removed_detail} old under-CP grate/column/cover/clip solids; rebuilt {len(new_detail)} detail + {len(new_clip_detail)} clip solids")
    print(f"  - Added rotating chandelier ({len(chandelier_solids)} brushes, spawnflags=65, R<=253u), 2x func_movelinear trapdoors, trigger_hurt + 2x point_tesla + logic_relay")
    print(f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    build_v16(
        root / "src" / "koth_playtest_v15.vmf",
        root / "src" / "koth_playtest_v16.vmf",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
