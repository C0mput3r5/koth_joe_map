#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v5.vmf` from `src/koth_playtest_v4.vmf` (leaving v4 untouched).

Patches applied:
  1. Ramp Headroom & Walkway Width Fixes (16u-snapped):
     - Raises bottom Z of overhead beams `13409` and `14764` from Z=592 -> Z=672,
       increasing crest headroom above courtyard ramps `19354` & `19571` from 64u -> 144u.
     - Widens mid-upper ramps `18974` (-Y) and `19074` (+Y) symmetrically from 112u -> 160u
       (expanding inward toward Y=0: `18974` Y=[-288, -128], `19074` Y=[128, 288]).
  2. Outdoor Rail-Yard / Timber-Dam Theme & Atmosphere Pass:
     - Adds `env_sun` (aligned to light_environment pitch=-37, yaw=51),
       `env_fog_controller` (warm sunlit haze matching `sky_hydro_01`), and
       6 `env_soundscape` zones (`Granary.Outside` exteriors, `Granary.Inside` interiors).
     - Replaces all `DEV/*` and `CUSTOMDEV/*` placeholder materials with verified stock
       TF2 outdoor Rail-Yard / Timber-Dam textures (preserving all `TOOLS/*`, grate, and
       I-beam faces, and enforcing 0.25 UV scale).
"""

from __future__ import annotations

import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import gameplay_check as gc  # noqa: E402

VMFBlock = am.VMFBlock
Vec3 = am.Vec3

_PLANE_RE = re.compile(
    r"\(\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+"
    r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+"
    r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*\)"
)
_AXIS_SCALE_RE = re.compile(r"(\[[^\]]+\])\s+([-+]?\d*\.?\d+)")


def fmt_num(v: float) -> str:
    if abs(v - round(v)) < 1e-4:
        return str(int(round(v)))
    return f"{v:.3f}".rstrip("0").rstrip(".")


def format_plane(pts: List[Vec3]) -> str:
    return " ".join(f"({fmt_num(p[0])} {fmt_num(p[1])} {fmt_num(p[2])})" for p in pts)


def parse_plane(plane_str: str) -> List[Vec3]:
    return [
        (float(m.group(1)), float(m.group(2)), float(m.group(3)))
        for m in _PLANE_RE.finditer(plane_str)
    ]


def set_prop(blk: VMFBlock, key: str, value: str) -> None:
    kl = key.lower()
    for i, (k, _) in enumerate(blk.props):
        if k.lower() == kl:
            blk.props[i] = (k, value)
            return
    blk.props.append((key, value))


def max_id_in_tree(blk: VMFBlock) -> int:
    best = 0
    raw_id = blk.get("id")
    if raw_id and raw_id.isdigit():
        best = max(best, int(raw_id))
    for ch in blk.children:
        best = max(best, max_id_in_tree(ch))
    return best


def serialize_vmf(root: VMFBlock) -> str:
    out: List[str] = []

    def emit(blk: VMFBlock, indent: int) -> None:
        pad = "\t" * indent
        out.append(f"{pad}{blk.name}")
        out.append(f"{pad}{{")
        for k, v in blk.props:
            out.append(f'{pad}\t"{k}" "{v}"')
        for ch in blk.children:
            emit(ch, indent + 1)
        out.append(f"{pad}}}")

    for ch in root.children:
        emit(ch, 0)
    return "\n".join(out) + "\n"


def normalize_uv_scale(axis_val: Optional[str], target_scale: str = "0.25") -> Optional[str]:
    if not axis_val:
        return axis_val
    m = _AXIS_SCALE_RE.match(axis_val.strip())
    if not m:
        return axis_val
    return f"{m.group(1)} {target_scale}"


def is_dev_material(mat: str) -> bool:
    mu = mat.upper()
    if mu.startswith("TOOLS/"):
        return False
    return "DEV/" in mu or "CUSTOMDEV/" in mu


def choose_outdoor_material(
    orig_mat: str,
    n_in: Vec3,
    solid_z_max: float,
    solid_z_min: float,
    is_ramp: bool,
) -> str:
    """Map a DEV/CUSTOMDEV face to a verified stock TF2 outdoor Rail-Yard / Timber-Dam texture."""
    mu = orig_mat.upper()
    nz = n_in[2]  # Inward normal: top face has nz <= -0.95, bottom has nz >= 0.95, sloped ramp has -0.95 < nz < -0.05

    is_top = nz <= -0.95
    is_bottom = nz >= 0.95
    is_sloped_up = -0.95 < nz < -0.05

    if "RED" in mu:
        if is_sloped_up or (is_ramp and is_top):
            return "WOOD/WOOD_BRIDGE001"
        if is_top:
            return "WOOD/WOOD_FLOOR002"
        if is_bottom:
            return "CONCRETE/CONCRETEFLOOR002"
        # Vertical RED wall: brick for lower/heavy foundations, warm timber for upper walls
        return "BRICK/BRICKWALL003A" if (solid_z_max - solid_z_min) >= 320.0 else "WOOD/WOOD_WALL002"

    if "BLU" in mu:
        if is_sloped_up or (is_ramp and is_top):
            return "WOOD/WOOD_BRIDGE001"
        if is_top:
            return "CONCRETE/CONCRETEFLOOR002"
        if is_bottom:
            return "CONCRETE/CONCRETEFLOOR002"
        return "METAL/METALWALL001"

    # Neutral DEV faces (terrain, mid decks, central structures)
    if is_sloped_up or (is_ramp and is_top):
        return "WOOD/WOOD_BRIDGE001"
    if is_top:
        if solid_z_max <= 128.0:
            return "NATURE/DIRTGROUND001"
        return "CONCRETE/CONCRETEFLOOR003"
    if is_bottom:
        return "CONCRETE/CONCRETEFLOOR002"
    return "CONCRETE/CONCRETEWALL002"


def raise_solid_z_min(solid_blk: VMFBlock, old_z: float, new_z: float) -> bool:
    """Shift any plane vertex at Z == old_z up to new_z (for axis-aligned overhead beams)."""
    changed = False
    for side in solid_blk.get_children("side"):
        pstr = side.get("plane")
        if not pstr:
            continue
        pts = parse_plane(pstr)
        if len(pts) < 3:
            continue
        new_pts: List[Vec3] = []
        side_changed = False
        for x, y, z in pts:
            if abs(z - old_z) < 0.5:
                new_pts.append((x, y, new_z))
                side_changed = True
            else:
                new_pts.append((x, y, z))
        if side_changed:
            set_prop(side, "plane", format_plane(new_pts))
            changed = True
    return changed


def widen_solid_y(solid_blk: VMFBlock, old_y: float, new_y: float) -> bool:
    """Shift any plane vertex at Y == old_y to new_y (widening an X-travel ramp cleanly)."""
    changed = False
    for side in solid_blk.get_children("side"):
        pstr = side.get("plane")
        if not pstr:
            continue
        pts = parse_plane(pstr)
        if len(pts) < 3:
            continue
        new_pts: List[Vec3] = []
        side_changed = False
        for x, y, z in pts:
            if abs(y - old_y) < 0.5:
                new_pts.append((x, new_y, z))
                side_changed = True
            else:
                new_pts.append((x, y, z))
        if side_changed:
            set_prop(side, "plane", format_plane(new_pts))
            changed = True
    return changed


def make_point_entity(eid: int, classname: str, origin: str, props: Dict[str, str]) -> VMFBlock:
    blk = VMFBlock("entity")
    blk.props.append(("id", str(eid)))
    blk.props.append(("classname", classname))
    blk.props.append(("origin", origin))
    for k, v in props.items():
        blk.props.append((k, v))
    return blk


def build_v5(v4_path: Path, v5_path: Path) -> None:
    vmf = am.parse_vmf(v4_path)
    next_id = max_id_in_tree(vmf) + 1

    def alloc_id() -> int:
        nonlocal next_id
        val = next_id
        next_id += 1
        return val

    # Bump mapversion in versioninfo & world
    for vi in vmf.get_children("versioninfo"):
        set_prop(vi, "mapversion", "65")
    world = vmf.get_children("world")[0]
    set_prop(world, "mapversion", "65")

    entities = vmf.get_children("entity")

    # Collect all solid blocks from world + brush entities (for geometry fixes & material pass)
    all_solid_blks: List[Tuple[str, VMFBlock]] = []
    for sb in world.get_children("solid"):
        all_solid_blks.append(("world", sb))
    for ent in entities:
        cn = (ent.get("classname") or "").lower()
        for sb in ent.get_children("solid"):
            all_solid_blks.append((cn, sb))

    # -------------------------------------------------------------------------
    # 1. Ramp Headroom & Walkway Width Fixes
    # -------------------------------------------------------------------------
    fixed_headroom = []
    fixed_width = []
    for owner, sb in all_solid_blks:
        sid = sb.get("id") or ""
        if sid in ("13409", "14764"):
            if raise_solid_z_min(sb, old_z=592.0, new_z=672.0):
                fixed_headroom.append(sid)
        elif sid == "18974":
            if widen_solid_y(sb, old_y=-176.0, new_y=-128.0):
                fixed_width.append(sid)
        elif sid == "19074":
            if widen_solid_y(sb, old_y=176.0, new_y=128.0):
                fixed_width.append(sid)

    # -------------------------------------------------------------------------
    # 2. Outdoor Rail-Yard / Timber-Dam Material Pass
    # -------------------------------------------------------------------------
    replaced_counts: Counter[str] = Counter()
    total_replaced = 0
    for owner, sb in all_solid_blks:
        cs = gc.parse_convex_solid(sb, owner)
        if cs is None:
            continue
        is_ramp = cs.has_upward_slope and not cs.is_non_vis_tool
        z_min, z_max = cs.bbox_min[2], cs.bbox_max[2]

        for side in sb.get_children("side"):
            mat = side.get("material") or ""
            if not is_dev_material(mat):
                continue
            pts = parse_plane(side.get("plane") or "")
            if len(pts) < 3:
                continue
            n_in = am.vnorm(am.vcross(am.vsub(pts[1], pts[0]), am.vsub(pts[2], pts[0])))
            new_mat = choose_outdoor_material(mat, n_in, z_max, z_min, is_ramp)
            set_prop(side, "material", new_mat)
            # Enforce crisp 0.25 UV scale (16u alignment)
            u_new = normalize_uv_scale(side.get("uaxis"), "0.25")
            v_new = normalize_uv_scale(side.get("vaxis"), "0.25")
            if u_new:
                set_prop(side, "uaxis", u_new)
            if v_new:
                set_prop(side, "vaxis", v_new)
            replaced_counts[new_mat] += 1
            total_replaced += 1

    # -------------------------------------------------------------------------
    # 3. Outdoor Atmosphere Entities: env_sun, env_fog_controller, env_soundscape
    # -------------------------------------------------------------------------
    existing_classes = {(e.get("classname") or "").lower() for e in entities}

    added_ents: List[str] = []
    if "env_sun" not in existing_classes:
        vmf.children.append(
            make_point_entity(
                alloc_id(),
                "env_sun",
                "0 0 1344",
                {
                    "angles": "0 51 0",
                    "pitch": "-37",
                    "use_angles": "1",
                    "rendercolor": "255 232 195",
                    "overlaycolor": "255 215 160",
                    "size": "16",
                    "overlaysize": "32",
                    "material": "sprites/light_glow02_add_noz",
                    "overlaymaterial": "sprites/light_glow02_add_noz",
                    "HDRColorScale": "1.0",
                },
            )
        )
        added_ents.append("env_sun")

    if "env_fog_controller" not in existing_classes:
        vmf.children.append(
            make_point_entity(
                alloc_id(),
                "env_fog_controller",
                "0 64 1344",
                {
                    "targetname": "fog_outdoor",
                    "fogenable": "1",
                    "fogblend": "0",
                    "use_angles": "0",
                    "fogcolor": "216 204 188",
                    "fogcolor2": "216 204 188",
                    "fogstart": "1500",
                    "fogend": "6800",
                    "fogmaxdensity": "0.55",
                    "farz": "-1",
                },
            )
        )
        added_ents.append("env_fog_controller")

    if "env_soundscape" not in existing_classes:
        soundscapes = [
            ("sound_mid_outdoor", "0 0 448", "Granary.Outside", "1600"),
            ("sound_red_yard", "-2400 512 512", "Granary.Outside", "1600"),
            ("sound_blu_yard", "2400 -512 512", "Granary.Outside", "1600"),
            ("sound_underpass", "0 0 160", "Granary.Inside", "640"),
            ("sound_red_spawn", "-5088 1120 640", "Granary.Inside", "768"),
            ("sound_blu_spawn", "5088 -1120 640", "Granary.Inside", "768"),
        ]
        for tname, org, sc_name, rad in soundscapes:
            vmf.children.append(
                make_point_entity(
                    alloc_id(),
                    "env_soundscape",
                    org,
                    {
                        "targetname": tname,
                        "soundscape": sc_name,
                        "radius": rad,
                        "StartDisabled": "0",
                    },
                )
            )
        added_ents.append(f"env_soundscape (x{len(soundscapes)})")

    v5_path.parent.mkdir(parents=True, exist_ok=True)
    v5_path.write_text(serialize_vmf(vmf), encoding="utf-8")

    print(f"Generated {v5_path} from {v4_path}")
    print(f"  Headroom raised (Z_min 592->672): {fixed_headroom}")
    print(f"  Ramps widened (112u->160u):       {fixed_width}")
    print(f"  DEV faces themed:                 {total_replaced}")
    for mat, cnt in replaced_counts.most_common():
        print(f"    {mat:30s}: {cnt}")
    print(f"  Atmosphere entities added:        {', '.join(added_ents)}")


if __name__ == "__main__":
    build_v5(Path("src/koth_playtest_v4.vmf"), Path("src/koth_playtest_v5.vmf"))
