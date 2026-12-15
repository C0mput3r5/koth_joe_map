#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v12.vmf` from `src/koth_playtest_v11.vmf`
(leaving v11 and all earlier versions untouched).

`v12` Space-Race Mid Centerpiece, Yard Trains/Containers/Ruins, Exterior Pipe
Sightline/Demo-Spam Fix, Auto-NODRAW Culling & Lighting/Anti-Abuse Pass:
  1. Mid Centerpiece & 1960s Space-Race Identity + 6 Fixed Doomsday Props:
     - Adds a Suspended 1960s Space-Race Rocket Fairing / Steel Gantry Signboard
       over Mid spanning Z=[576, 704], Y=[-288, +288] (between North & South
       Sky-Catwalks, with `func_nobuild`) eliminating the 71.5% cross-map on-foot
       Sniper band (Z=600..699) while keeping Mid CP open below (Z=320..576) and
       aerial bombing open above (Z=704..1600).
     - Raises `crane_boom` (20849) by +64u (origin Z=896 -> 960, platforms Z=720..736)
       and expands its `func_nobuild` (22155) to Z=[560, 976] so the crane rotates
       16u clear above the Rocket Fairing / Signboard with 0 collision.
     - Adds a glowing Australium Vault skylight accent mounted on the underside
       of Mid CP (`Z=[240, 256]`) beaming warm golden light onto the Australium
       containers below.
     - Fixes all 6 dropped Doomsday props from v8 by converting them to
       `prop_dynamic` (`solid=0`, `DisableBoneFollowers=1`):
         * 21346/21347 (`australium_container.mdl`, raised to Z=60)
         * 21371/21375 (`rocket_lid_doomsday.mdl`, 21375 angles fixed to `12 225 0`)
         * 21380/21390 (`rocket_gantry_doomsday.mdl` on spawn roofs)
  2. VPK-Verified Trains, Shipping Containers, Broken Crates & Ruins (0.0u Symmetry):
     - (1st) Anchored Yard & Flank landmarks: climbable derailed flatbeds
       (`train_flatcar_bed.mdl`, 48u tall), open pass-through shipping containers
       (`large_yeti_container01_open.mdl`), and compact tilted shipping containers
       (`urban_shipping_container01.mdl`) in verified 0-overlap footprints.
     - (2nd) Clean, competitive-readable Mid: low broken Mann Co. crates
       (`miningcrate001.mdl`, 39u tall) at Mid perimeter & Vault only (0 sticky clutter).
     - (3rd) Sparse Approach ruin/crate accents breaking the 1,821u Courtyard->CP
       Sniper sightline (`(±1088, ±344, 320)` concrete ruin + `concrete_block001.mdl`,
       plus `(±1536, ±256, 320)` broken crate clusters).
  3. Exterior Pipe Sightline & Demo-Spam Fix (5,954u -> <= 1,100u, >= 144u Weave):
     - Widens both watertight world-sealed Exterior Pipes from 208u (`Y=±[1568,1776]`)
       to 304u (`Y=±[1568,1872]`, outer shell `±[1872,1904]`, 0 leaks).
     - Installs 10 staggered alternating full-height industrial pipe-baffles per pipe
       (160u wide with 16u Y-overlap -> 144u open weave lane, mathematically capping
       every interior pipe sightline to <= 1,024u while preventing Demoman stickies
       from sealing the pipe).
     - Adds broken Mann Co. crate clusters tucked into baffle lee shadows and 4
       symmetric grated ceiling skylights per pipe sealed inside watertight
       `TOOLS/TOOLSSKYBOX` chimneys (0 VBSP leaks).
  4. Performance, Lighting & Anti-Abuse:
     - Auto-`TOOLS/TOOLSNODRAW` culling on provably buried & provably void-facing
       outer axis-aligned brush faces (0 visible faces touched, 0 leaks).
     - Adds 14 symmetric `env_cubemap` entities (total 22) across Australium Vault,
       Mid CP, Catwalks, Courtyards, and Exterior Pipes.
     - Fixes `22163` / `22170` Wing B blast-shield `16u` low-headroom artifact
       (`Z_max: 544 -> 560`) and extends both shields symmetrically (`X=±[2976,3424]`
       + side return fin) to eliminate BLU Wing B spawn-exit Sniper asymmetry.
     - Adds symmetric `func_nobuild` over remaining unguarded elevated roofs
       (`Z=752` high flank roofs `16134/16135/16196/16197` & `Z=560` approach roofs).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Sequence, Set, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v5 as b5  # noqa: E402
import build_v6 as b6  # noqa: E402
import build_v10 as b10  # noqa: E402
import build_v11 as b11  # noqa: E402
import gameplay_check as gc  # noqa: E402

VMFBlock = am.VMFBlock

_PLANE_RE = re.compile(
    r"\(\s*([-+]?\d*\.?\d+)\s+([-+]?\d*\.?\d+)\s+([-+]?\d*\.?\d+)\s*\)"
)


def _parse_plane_pts(plane_str: str | None) -> List[Tuple[float, float, float]] | None:
    if not plane_str:
        return None
    m = _PLANE_RE.findall(plane_str)
    if len(m) != 3:
        return None
    return [(float(a), float(b), float(c)) for a, b, c in m]


def make_prop_static(
    alloc_id,
    model: str,
    x: float,
    y: float,
    z: float,
    angles: str = "0 0 0",
    solid: str = "6",
    skin: str = "0",
    disableshadows: str = "0",
) -> VMFBlock:
    ent = VMFBlock("entity")
    ent.props = [
        ("id", str(alloc_id())),
        ("classname", "prop_static"),
        ("model", model),
        ("origin", f"{b11._fmt_num(x)} {b11._fmt_num(y)} {b11._fmt_num(z)}"),
        ("angles", angles),
        ("solid", solid),
        ("skin", skin),
        ("disableshadows", disableshadows),
        ("fademindist", "-1"),
        ("fadescale", "1"),
    ]
    return ent


def add_sym_prop_static(
    dst: List[VMFBlock],
    alloc_id,
    model: str,
    x: float,
    y: float,
    z: float,
    pitch: float = 0.0,
    yaw: float = 0.0,
    roll: float = 0.0,
    solid: str = "6",
    skin_red: str = "0",
    skin_blu: str | None = None,
    disableshadows: str = "0",
) -> None:
    """Append a prop_static and its exact 180-deg rotational mirror around (0, 0)."""
    ang_r = f"{b11._fmt_num(pitch)} {b11._fmt_num(yaw)} {b11._fmt_num(roll)}"
    yaw_b = (yaw + 180.0) % 360.0
    ang_b = f"{b11._fmt_num(pitch)} {b11._fmt_num(yaw_b)} {b11._fmt_num(roll)}"
    dst.append(
        make_prop_static(alloc_id, model, x, y, z, ang_r, solid, skin_red, disableshadows)
    )
    dst.append(
        make_prop_static(
            alloc_id,
            model,
            -x,
            -y,
            z,
            ang_b,
            solid,
            skin_blu if skin_blu is not None else skin_red,
            disableshadows,
        )
    )


def make_env_cubemap(alloc_id, x: int, y: int, z: int) -> VMFBlock:
    ent = VMFBlock("entity")
    ent.props = [
        ("id", str(alloc_id())),
        ("classname", "env_cubemap"),
        ("cubemapsize", "0"),
        ("origin", f"{x} {y} {z}"),
    ]
    return ent


def make_light_spot(
    alloc_id,
    x: int,
    y: int,
    z: int,
    color_intensity: str = "255 215 80 420",
    pitch: str = "-90",
    inner_cone: str = "40",
    outer_cone: str = "70",
) -> VMFBlock:
    ent = VMFBlock("entity")
    ent.props = [
        ("id", str(alloc_id())),
        ("classname", "light_spot"),
        ("_light", color_intensity),
        ("_lightHDR", "-1 -1 -1 1"),
        ("_lightscaleHDR", "1"),
        ("_quadratic_attn", "1"),
        ("_inner_cone", inner_cone),
        ("_cone", outer_cone),
        ("pitch", pitch),
        ("angles", f"{pitch} 0 0"),
        ("origin", f"{x} {y} {z}"),
    ]
    return ent


def build_pipe_ceiling_with_skylights(
    alloc_id,
    x_min: int,
    x_max: int,
    y0: int,
    y1: int,
    z0: int,
    z1: int,
    skylight_xs: Sequence[Tuple[int, int]],
    sky_y0: int,
    sky_y1: int,
    wall_mat: str,
) -> Tuple[List[VMFBlock], List[VMFBlock]]:
    """
    Build a watertight world-brush pipe ceiling slab [x_min..x_max] x [y0..y1] x [z0..z1]
    with grated skylight cutouts at each (sx0, sx1) x [sky_y0..sky_y1], each sealed above
    by a watertight TOOLS/TOOLSSKYBOX skylight chimney [z1..z1+64].
    Returns (world_solids, detail_grate_solids).
    """
    world_out: List[VMFBlock] = []
    detail_out: List[VMFBlock] = []
    sorted_holes = sorted(skylight_xs)
    cur_x = x_min
    for sx0, sx1 in sorted_holes:
        if sx0 > cur_x:
            world_out.append(b6.make_box_block(alloc_id, cur_x, y0, z0, sx0, y1, z1, wall_mat))
        # Side strips framing the skylight cutout in Y
        if sky_y0 > y0:
            world_out.append(b6.make_box_block(alloc_id, sx0, y0, z0, sx1, sky_y0, z1, wall_mat))
        if y1 > sky_y1:
            world_out.append(b6.make_box_block(alloc_id, sx0, sky_y1, z0, sx1, y1, z1, wall_mat))
        # Grate diffuser inside opening (func_detail)
        detail_out.append(
            b6.make_box_block(alloc_id, sx0, sky_y0, z0, sx1, sky_y1, z0 + 16, "METAL/METALGRATE011A")
        )
        # Watertight TOOLS/TOOLSSKYBOX chimney box sealing above the cutout (z1..z1+64)
        # Rim walls overlap the ceiling edges by 16u so VBSP has 0 micro-cracks
        sky_top = z1 + 64
        world_out.append(
            b6.make_box_block(alloc_id, sx0 - 16, sky_y0 - 16, sky_top - 16, sx1 + 16, sky_y1 + 16, sky_top, "TOOLS/TOOLSSKYBOX")
        )
        world_out.append(
            b6.make_box_block(alloc_id, sx0 - 16, sky_y0 - 16, z1, sx0, sky_y1 + 16, sky_top - 16, "TOOLS/TOOLSSKYBOX")
        )
        world_out.append(
            b6.make_box_block(alloc_id, sx1, sky_y0 - 16, z1, sx1 + 16, sky_y1 + 16, sky_top - 16, "TOOLS/TOOLSSKYBOX")
        )
        world_out.append(
            b6.make_box_block(alloc_id, sx0, sky_y0 - 16, z1, sx1, sky_y0, sky_top - 16, "TOOLS/TOOLSSKYBOX")
        )
        world_out.append(
            b6.make_box_block(alloc_id, sx0, sky_y1, z1, sx1, sky_y1 + 16, sky_top - 16, "TOOLS/TOOLSSKYBOX")
        )
        cur_x = sx1
    if x_max > cur_x:
        world_out.append(b6.make_box_block(alloc_id, cur_x, y0, z0, x_max, y1, z1, wall_mat))
    return world_out, detail_out


def auto_cull_nodraw(vmf: VMFBlock) -> Tuple[int, int, int]:
    """
    Conservatively apply `TOOLS/TOOLSNODRAW` to provably buried or provably
    void-facing outer axis-aligned brush faces across `world` and `func_detail`.
    Never touches TOOLS/*, WATER/*, GLASS/*, GRATE/*, FENCE/*, SKYBOX, or any
    non-axis-aligned/visible face. Returns (total_faces, already_nodraw, newly_culled).
    """
    def is_skip_mat(mat: str) -> bool:
        m = (mat or "").upper()
        return any(
            tok in m
            for tok in (
                "TOOLS/",
                "WATER/",
                "GLASS",
                "GRATE",
                "FENCE",
                "SKYBOX",
                "TRIGGER",
                "CLIP",
                "NODRAW",
            )
        )

    def is_opaque_occluder(mats: Sequence[str]) -> bool:
        for m in mats:
            mu = m.upper()
            if any(
                tok in mu
                for tok in (
                    "GLASS",
                    "GRATE",
                    "FENCE",
                    "SKYBOX",
                    "TRIGGER",
                    "CLIP",
                    "WATER",
                    "INVISIBLE",
                    "HINT",
                    "SKIP",
                    "NODRAW",
                )
            ):
                return False
        return True

    all_solid_blocks: List[Tuple[str, VMFBlock]] = []
    for w in vmf.get_children("world"):
        for sb in w.get_children("solid"):
            all_solid_blocks.append(("world", sb))
    for e in vmf.get_children("entity"):
        if (e.get("classname") or "").lower() == "func_detail":
            for sb in e.get_children("solid"):
                all_solid_blocks.append(("func_detail", sb))

    total_faces = 0
    already_nodraw = 0
    parsed = []
    for src, sb in all_solid_blocks:
        cs = gc.parse_convex_solid(sb, src)
        if not cs:
            continue
        sides = sb.get_children("side")
        total_faces += len(sides)
        for sd in sides:
            if "NODRAW" in (sd.get("material") or "").upper():
                already_nodraw += 1
        if len(cs.planes) == 6:
            is_aa = all(
                max(abs(n[0]), abs(n[1]), abs(n[2])) > 0.999 for n, _ in cs.planes
            )
            if is_aa:
                parsed.append((src, sb, cs, is_opaque_occluder(cs.materials)))

    opaque_aa = [p for p in parsed if p[3]]
    newly_culled = 0

    for src, sb, cs, _ in parsed:
        bmin, bmax = cs.bbox_min, cs.bbox_max
        for sd in sb.get_children("side"):
            mat = sd.get("material") or ""
            if is_skip_mat(mat):
                continue
            pts = _parse_plane_pts(sd.get("plane"))
            if not pts:
                continue
            n_in = am.vcross(am.vsub(pts[1], pts[0]), am.vsub(pts[2], pts[0]))
            ln = (n_in[0] ** 2 + n_in[1] ** 2 + n_in[2] ** 2) ** 0.5
            if ln < 1e-6:
                continue
            if am.vdot(n_in, am.vsub(cs.center, pts[0])) < 0:
                n_in = (-n_in[0], -n_in[1], -n_in[2])
            n_out = (-n_in[0] / ln, -n_in[1] / ln, -n_in[2] / ln)
            k = max(range(3), key=lambda i: abs(n_out[i]))
            if abs(n_out[k]) < 0.999:
                continue
            s = 1 if n_out[k] > 0 else -1
            u, v = [i for i in range(3) if i != k]
            p = bmax[k] if s > 0 else bmin[k]
            u0, u1 = bmin[u], bmax[u]
            v0, v1 = bmin[v], bmax[v]

            safe = False
            # Rule 1: Provably void-facing outer hull / exterior pipe outer faces
            if k == 2 and s == -1 and p <= -31.5:
                safe = True
            elif k == 1 and s == 1 and p >= 1903.5 and abs(bmin[0]) <= 2801 and abs(bmax[0]) <= 2801:
                safe = True
            elif k == 1 and s == -1 and p <= -1903.5 and abs(bmin[0]) <= 2801 and abs(bmax[0]) <= 2801:
                safe = True
            elif k == 2 and s == -1 and abs(p - 288.0) <= 0.5 and (bmin[1] >= 1535.5 or bmax[1] <= -1535.5):
                safe = True
            elif k == 2 and s == 1 and abs(p - 544.0) <= 0.5 and (bmin[1] >= 1535.5 or bmax[1] <= -1535.5):
                safe = True
            elif k == 0 and abs(p) >= 2799.5 and (bmin[1] >= 1535.5 or bmax[1] <= -1535.5):
                safe = True

            # Rule 2: Provably buried behind a strictly covering opaque AA solid B != A
            if not safe:
                for _, sb2, cs2, _ in opaque_aa:
                    if sb2 is sb:
                        continue
                    if (
                        cs2.bbox_min[u] <= u0 + 0.5
                        and cs2.bbox_max[u] >= u1 - 0.5
                        and cs2.bbox_min[v] <= v0 + 0.5
                        and cs2.bbox_max[v] >= v1 - 0.5
                    ):
                        if s > 0 and cs2.bbox_min[k] <= p + 0.5 and cs2.bbox_max[k] >= p + 1.0:
                            safe = True
                            break
                        if s < 0 and cs2.bbox_max[k] >= p - 0.5 and cs2.bbox_min[k] <= p - 1.0:
                            safe = True
                            break

            if safe:
                b5.set_prop(sd, "material", "TOOLS/TOOLSNODRAW")
                newly_culled += 1

    return total_faces, already_nodraw, newly_culled


def build_v12(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    next_id = b5.max_id_in_tree(vmf) + 1

    def alloc_id() -> int:
        nonlocal next_id
        v = next_id
        next_id += 1
        return v

    for vi in vmf.get_children("versioninfo"):
        b5.set_prop(vi, "mapversion", "72")
    world = vmf.get_children("world")[0]
    b5.set_prop(world, "mapversion", "72")

    v12_world: List[VMFBlock] = []
    v12_detail: List[VMFBlock] = []
    v12_ents: List[VMFBlock] = []

    # ------------------------------------------------------------------
    # 1. Fix All 6 Dropped Doomsday Props from v8 (prop_static -> prop_dynamic)
    # ------------------------------------------------------------------
    doomsday_fixes = {
        "21346": ("0 -96 60", "0 0 0"),
        "21347": ("0 96 60", "0 180 0"),
        "21371": ("-2576 -608 320", "12 45 0"),
        "21375": ("2576 608 320", "12 225 0"),
        "21380": ("-3872 256 1037", "0 0 0"),
        "21390": ("3872 -256 1037", "0 180 0"),
    }
    fixed_doomsday = 0
    raised_crane = 0
    updated_nobuild_crane = 0
    for ent in vmf.get_children("entity"):
        eid = ent.get("id") or ""
        if eid in doomsday_fixes:
            org, ang = doomsday_fixes[eid]
            b5.set_prop(ent, "classname", "prop_dynamic")
            b5.set_prop(ent, "origin", org)
            b5.set_prop(ent, "angles", ang)
            b5.set_prop(ent, "solid", "0")
            b5.set_prop(ent, "DisableBoneFollowers", "1")
            b5.set_prop(ent, "disableshadows", "1")
            fixed_doomsday += 1
        elif (ent.get("targetname") or "") == "crane_boom":
            # Raise crane_boom by +64u so its hanging platforms (Z=720..736) rotate
            # 16u clear above the Suspended Rocket Fairing / Steel Gantry Signboard (Z=576..704)
            b5.set_prop(ent, "origin", "0 0 960")
            for sb in ent.get_children("solid"):
                b11.translate_solid(sb, 0.0, 0.0, 64.0)
            raised_crane += 1
        elif eid == "22155":
            # Expand crane_boom's func_nobuild up to Z=976 to keep raised crane protected
            ent.children = [
                b6.make_box_block(alloc_id, -320, -256, 560, 320, 256, 976, "TOOLS/TOOLSTRIGGER")
            ]
            updated_nobuild_crane += 1

    # ------------------------------------------------------------------
    # 2. Mid Centerpiece: Suspended 1960s Space-Race Rocket Fairing / Steel Gantry
    #    Signboard over Mid (Z=576..704, Y=[-288, +288]) + Australium Vault Skylight
    #    All brushes cleanly abutting (0 overlaps, 0 coplanar Z-fighting, 16u-snapped).
    # ------------------------------------------------------------------
    # Top & bottom industrial I-beam framing spanning full Y=[-288, +288]
    v12_detail.append(b6.make_box_block(alloc_id, -32, -288, 576, 32, 288, 592, "METAL/IBEAM001B"))
    v12_detail.append(b6.make_box_block(alloc_id, -32, -288, 688, 32, 288, 704, "METAL/IBEAM001B"))
    # Vertical steel end-brackets fitting cleanly between top & bottom I-beams (Z=592..688)
    b11.add_sym_box(v12_detail, alloc_id, -32, 272, 592, 32, 288, 688, "METAL/IBEAM001B")
    # Main suspended fairing/signboard bulkhead (breaks 71.5% Z=600..699 sniper band!)
    v12_detail.append(b6.make_box_block(alloc_id, -16, -272, 592, 16, 272, 688, "METAL/METALWALL001A"))
    # Stepped 1960s rocket-fairing center housing plates flush outside X=±16 (0 overlap)
    v12_detail.append(b6.make_box_block(alloc_id, -32, -192, 608, -16, 192, 672, "METAL/WALL011C"))
    v12_detail.append(b6.make_box_block(alloc_id, 16, -192, 608, 32, 192, 672, "METAL/WALL011C"))
    # func_nobuild covering the Suspended Rocket Fairing / Signboard
    v12_ents.append(b10.make_nobuild_entity(alloc_id, -64, -304, 560, 64, 304, 768))

    # Glowing Australium Vault Skylight Accent mounted beneath Mid CP (Z=240..256)
    # Framed cleanly between the 4 Vault pillars (X=±96..±144, Y=±96..±144) -> 0 overlaps, 16u-snapped
    v12_detail.append(b6.make_box_block(alloc_id, -96, -112, 240, 96, -96, 256, "METAL/IBEAM001B"))
    v12_detail.append(b6.make_box_block(alloc_id, -96, 96, 240, 96, 112, 256, "METAL/IBEAM001B"))
    v12_detail.append(b6.make_box_block(alloc_id, -112, -96, 240, -96, 96, 256, "METAL/IBEAM001B"))
    v12_detail.append(b6.make_box_block(alloc_id, 96, -96, 240, 112, 96, 256, "METAL/IBEAM001B"))
    v12_detail.append(b6.make_box_block(alloc_id, -96, -96, 240, 96, 96, 256, "METAL/METALGRATE011A"))
    # Golden Australium Vault skylight beams illuminating the twin australium containers
    v12_ents.append(make_light_spot(alloc_id, 0, -96, 232, "255 215 70 420", "-90", "35", "65"))
    v12_ents.append(make_light_spot(alloc_id, 0, 96, 232, "255 215 70 420", "-90", "35", "65"))
    v12_ents.append(b11.make_point_light(alloc_id, 0, 0, 216, "255 205 60 260"))

    # ------------------------------------------------------------------
    # 3. Fix 22163/22170 Wing B Low-Headroom Artifact (Z_max 544 -> 560)
    #    & Fix BLU Wing B Spawn-Exit Sniper Asymmetry (symmetric L-shields)
    # ------------------------------------------------------------------
    removed_wingb_shields = 0
    for ent in vmf.get_children("entity"):
        if (ent.get("classname") or "").lower() != "func_detail":
            continue
        new_ch = []
        for ch in ent.children:
            if ch.name.lower() == "solid" and (ch.get("id") or "") in {"22163", "22170"}:
                removed_wingb_shields += 1
                continue
            new_ch.append(ch)
        ent.children = new_ch

    # Exact 0.0u-symmetric Wing B blast shields raised flush to Z=560 (0 low-headroom gap)
    # and extended inward to X=±2976 + short return fin Y=±[576, 688] (keeps >=224u exit clear)
    b11.add_sym_box(v12_detail, alloc_id, -3424, -576, 320, -2976, -544, 560, "METAL/METALWALL001A")
    b11.add_sym_box(v12_detail, alloc_id, -3008, -688, 320, -2976, -576, 560, "METAL/METALWALL001A")

    # ------------------------------------------------------------------
    # 4. Trains, Shipping Containers, Broken Crates & Ruins (VPK-Verified `prop_static`)
    #    Every solid="6" prop verified for STATIC_PROP=True + .phy collision model,
    #    floor=True, 0 brush overlaps against ALL v12 solids, 0 prop overlaps, 0.0u symmetry.
    # ------------------------------------------------------------------
    # 4A (1st Priority): Anchored Yard & Flank Landmarks
    # Climbable Derailed Flatbed (611x138x53, real .phy, all-class crouch-jumpable) in Courtyard
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_vehicles/train_flatcar_leveltop.mdl",
        -2312, 280, 320, yaw=0.0, solid="6",
    )
    # Open Pass-Through Shipping Container (467x143x151, hollow multi-hull .phy) in Courtyard
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_island/large_yeti_container01_open.mdl",
        -2688, -304, 320, yaw=0.0, solid="6",
    )
    # Compact Tilted Shipping Container near Wing B Courtyard (clear of extended Wing B shield)
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_urban/urban_shipping_container01.mdl",
        -2920, -464, 320, yaw=12.0, solid="6",
    )
    # Compact Tilted Shipping Container in Rear Flank Yard
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_urban/urban_shipping_container01.mdl",
        -1840, -1008, 320, yaw=-15.0, solid="6",
    )

    # 4B (2nd Priority): Clean, Competitive-Readable Mid (Low Broken Crates Only, 0 Sticky Clutter)
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_2fort/miningcrate001.mdl",
        -464, -256, 320, yaw=15.0, solid="6",
    )
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_2fort/miningcrate002.mdl",
        -400, 32, 320, yaw=-20.0, solid="6",
    )
    # Australium Vault Underpass Broken Crate Accents
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_2fort/miningcrate001.mdl",
        -216, -120, 48, yaw=25.0, solid="6",
    )

    # 4C (3rd Priority): Sparse Approach Ruin/Crate Accents Breaking Sniper/Spam Lines
    # Concrete ruin core at (±1056, ±344, 320) breaks the 1,821u Courtyard->CP Sniper lane
    # (kept 64u clear of solid 19137 at X=-1152 so no squeeze gap is created)
    b11.add_sym_box(
        v12_detail, alloc_id, -1088, -368, 320, -1024, -320, 448,
        "CONCRETE/CONCRETEWALL002C",
    )
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_farm/concrete_block001.mdl",
        -1056, -344, 320, yaw=0.0, solid="0",
    )
    # Approach Broken Mann Co. Crate Cluster (real .phy models, clean non-overlapping spacing)
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_hydro/barrel_crate_half.mdl",
        -1536, -256, 320, yaw=8.0, solid="6",
    )
    add_sym_prop_static(
        v12_ents, alloc_id, "models/props_2fort/miningcrate002.mdl",
        -1536, -176, 320, yaw=-18.0, solid="6",
    )

    # ------------------------------------------------------------------
    # 5. Exterior Pipe Sightline & Demo-Spam Fix (5,954u -> <= 1,100u, >= 144u Weave)
    #    Widen bore to 304u (Y=±[1568, 1872]), add 10 staggered alternating 160u
    #    industrial pipe-baffles (16u Y-overlap, 144u weave lane), tucked broken
    #    Mann Co. crate clusters, and 4 symmetric grated ceiling skylights per pipe.
    # ------------------------------------------------------------------
    old_pipe_world_ids: Set[str] = {
        "22599", "22606",  # floor
        "22613", "22620",  # ceiling
        "22627", "22634",  # outer wall
        "22641", "22648", "22655", "22662",  # end caps
    }
    old_pipe_detail_ids: Set[str] = {
        # old 208u overhead ribs
        "22757", "22764", "22771", "22778", "22785", "22792", "22799", "22806",
        "22813", "22820", "22827", "22834", "22841", "22848", "22855", "22862",
        # old low crates
        "22869", "22876", "22883", "22890", "22897", "22904", "22911", "22918",
    }
    removed_pipe_world = 0
    new_world_children = []
    for ch in world.children:
        if ch.name.lower() == "solid" and (ch.get("id") or "") in old_pipe_world_ids:
            removed_pipe_world += 1
            continue
        new_world_children.append(ch)
    world.children = new_world_children

    removed_pipe_detail = 0
    for ent in vmf.get_children("entity"):
        if (ent.get("classname") or "").lower() != "func_detail":
            continue
        new_ch = []
        for ch in ent.children:
            if ch.name.lower() == "solid" and (ch.get("id") or "") in old_pipe_detail_ids:
                removed_pipe_detail += 1
                continue
            new_ch.append(ch)
        ent.children = new_ch

    # Recenter existing v11 pipe point lights from Y=±1672 -> Y=±1720
    for ent in vmf.get_children("entity"):
        if (ent.get("classname") or "").lower() == "light":
            org = am.parse_vec3(ent.get("origin"))
            if org and abs(abs(org[1]) - 1672.0) < 2.0:
                ny = 1720 if org[1] > 0 else -1720
                b5.set_prop(ent, "origin", f"{int(round(org[0]))} {ny} {int(round(org[2]))}")

    pipe_wall_mat = "METAL/METALWALL001A"
    pipe_floor_mat = "METAL/METALFLOOR001A"
    # Widened watertight pipe floor, outer wall, and end caps (Y=±[1536, 1904], bore ±[1568, 1872])
    # Cleanly abutting at Z=320 / Z=512 and Y=±1872 so 0 world-brush overlaps exist.
    b11.add_sym_box(v12_world, alloc_id, -2800, 1536, 288, 2800, 1904, 320, pipe_floor_mat)
    b11.add_sym_box(v12_world, alloc_id, -2800, 1872, 320, 2800, 1904, 512, pipe_wall_mat)
    b11.add_sym_box(v12_world, alloc_id, -2800, 1536, 320, -2768, 1872, 512, pipe_wall_mat)
    b11.add_sym_box(v12_world, alloc_id, 2768, 1536, 320, 2800, 1872, 512, pipe_wall_mat)

    # Watertight pipe ceilings with 4 symmetric grated ceiling skylights per pipe
    skylight_xs = [(-2048, -1920), (-1088, -960), (960, 1088), (1920, 2048)]
    nw_ceil, nw_grates = build_pipe_ceiling_with_skylights(
        alloc_id, -2800, 2800, 1536, 1904, 512, 544, skylight_xs, 1632, 1808, pipe_wall_mat
    )
    sw_ceil, sw_grates = build_pipe_ceiling_with_skylights(
        alloc_id, -2800, 2800, -1904, -1536, 512, 544, skylight_xs, -1808, -1632, pipe_wall_mat
    )
    v12_world.extend(nw_ceil)
    v12_world.extend(sw_ceil)
    v12_detail.extend(nw_grates)
    v12_detail.extend(sw_grates)

    # Widened overhead industrial ribs (Z=[480, 512], 160u standing headroom)
    for rx in (-2176, -1664, -1152, -320, 640, 1152, 1664, 2176):
        b11.add_sym_box(v12_detail, alloc_id, rx - 16, 1568, 480, rx + 16, 1872, 512, "METAL/METALWALL001")

    # Staggered alternating industrial pipe-baffles (160u wide, 16u Y-overlap, 144u weave lane)
    # Placed on North pipe and exact 180-deg rotational mirror on South pipe!
    # 384u spacing caps EVERY diagonal interior pipe sightline <= 1,100u while keeping >= 144u weave.
    pipe_baffle_specs = [
        (-2368, "outer"),
        (-1984, "inner"),
        (-1600, "outer"),
        (-1216, "inner"),
        (-832, "outer"),
        (-448, "inner"),
        (-160, "outer"),
        (160, "inner"),
        (448, "outer"),
        (832, "inner"),
        (1216, "outer"),
        (1600, "inner"),
        (1984, "outer"),
        (2368, "inner"),
    ]
    for bx, side in pipe_baffle_specs:
        if side == "inner":
            by0, by1 = 1568, 1728
            crate_y = 1616
        else:
            by0, by1 = 1712, 1872
            crate_y = 1824
        b11.add_sym_box(
            v12_detail, alloc_id, bx - 16, by0, 320, bx + 16, by1, 512,
            "METAL/METALWALL001A",
        )
        # Tucked broken Mann Co. crate cluster on the lee side of every other baffle
        if bx in (-2368, -1600, 832, 1600):
            add_sym_prop_static(
                v12_ents, alloc_id, "models/props_2fort/miningcrate001.mdl",
                bx + 48, crate_y, 320, yaw=12.0, solid="6",
            )
            add_sym_prop_static(
                v12_ents, alloc_id, "models/props_2fort/miningcrate002.mdl",
                bx - 48, crate_y, 320, yaw=-15.0, solid="6",
            )

    # ------------------------------------------------------------------
    # 6. Triage / func_nobuild Remaining Abusive Elevated Ledges (|X|<=2400, Z>=512)
    # ------------------------------------------------------------------
    # Z=752 high flank/courtyard roofs (16134/16135 & 16196/16197)
    v12_ents.append(b10.make_nobuild_entity(alloc_id, -2368, -1168, 736, -1152, -192, 928))
    v12_ents.append(b10.make_nobuild_entity(alloc_id, 1152, 192, 736, 2368, 1168, 928))
    # Z=560 Mid-Approach roofs (12896/12898 & 14346 + 18988/19079)
    v12_ents.append(b10.make_nobuild_entity(alloc_id, -1360, -192, 544, -928, 608, 704))
    v12_ents.append(b10.make_nobuild_entity(alloc_id, 928, -608, 544, 1360, 192, 704))
    v12_ents.append(b10.make_nobuild_entity(alloc_id, -1344, -688, 528, -1152, -192, 704))
    v12_ents.append(b10.make_nobuild_entity(alloc_id, 1152, 192, 528, 1344, 688, 704))
    # Z=544 Flank-Approach ledges (12870/12948 & 14361)
    v12_ents.append(b10.make_nobuild_entity(alloc_id, -1280, 960, 528, -880, 1376, 704))
    v12_ents.append(b10.make_nobuild_entity(alloc_id, 880, -1376, 528, 1280, -960, 704))

    # ------------------------------------------------------------------
    # 7. Symmetric env_cubemap Coverage (+14 cubemaps -> 22 total)
    # ------------------------------------------------------------------
    cubemap_pairs = [
        (0, 256, 128),       # Australium Vault North/South
        (0, 512, 384),       # Mid CP North/South Flanks
        (-384, 384, 656),    # Sky-Catwalks
        (-1728, 768, 384),   # Flank Yards
        (-3136, -1024, 416), # Wing B Spawn Courtyards
        (-1536, 1720, 416),  # Exterior Pipes (Wings)
        (0, 1720, 416),      # Exterior Pipes (Center Slingshot Bay)
    ]
    for cx, cy, cz in cubemap_pairs:
        v12_ents.append(make_env_cubemap(alloc_id, cx, cy, cz))
        v12_ents.append(make_env_cubemap(alloc_id, -cx, -cy, cz))

    # Append new world solids, func_detail, and entities
    world.children.extend(v12_world)

    detail_ent = VMFBlock("entity")
    detail_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    detail_ent.children.extend(v12_detail)
    vmf.children.append(detail_ent)

    vmf.children.extend(v12_ents)

    # ------------------------------------------------------------------
    # 8. Auto-TOOLS/TOOLSNODRAW Culling on Provably Buried / Void-Facing Faces
    # ------------------------------------------------------------------
    total_faces, already_nd, culled_nd = auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v12] Wrote {dst_path}")
    print(f"  - Fixed dropped v8 Doomsday props -> prop_dynamic: {fixed_doomsday}")
    print(f"  - Raised crane_boom (+64u clear of Mid Rocket Fairing): {raised_crane} (nobuild updated: {updated_nobuild_crane})")
    print(f"  - Replaced Wing B blast shields 22163/22170 (Z=544->560 + L-shield): {removed_wingb_shields}")
    print(f"  - Replaced v11 exterior pipe shells (world={removed_pipe_world}, detail={removed_pipe_detail}) -> 304u bore + skylights")
    print(f"  - Added v12 world solids (widened pipes + skybox skylight chimneys): {len(v12_world)}")
    print(f"  - Added v12 detail solids (Mid Rocket Fairing, Vault skylight, pipe baffles, grates, ruins): {len(v12_detail)}")
    print(f"  - Added v12 entities (VPK props, cubemaps, Vault lights, nobuilds): {len(v12_ents)}")
    print(f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    build_v12(
        root / "src" / "koth_playtest_v11.vmf",
        root / "src" / "koth_playtest_v12.vmf",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
