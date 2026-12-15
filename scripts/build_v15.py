#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v15.vmf` from `src/koth_playtest_v14.vmf`
(leaving v14 and all earlier versions untouched).

`v15` Architectural Grounding & Zero-Floating-Geometry Overhaul:
  1. Delete All Floating Sharp Wedges, Floating Vent Boxes, Jutting Cubes & Floating Parkour Bars
     (+ Ground Useful `v11` Pillars/Pads):
     - Removes screenshot wrong-Z trio: floating concrete wedges (23291/23297),
       floating metal/grate vent boxes (23317..23366), cantilevered stepping cubes (23303/23310).
     - Removes edge-graze grate pads (22925/22932), wall-glued/hanging sharp concrete wedges
       (21092, 21098, 21104, 21110, 10509, 10998), and all 26 floating/wall-glued parkour bars
       & thin 8x8 beams (21116..21249, 21304..21339), while preserving grounded v8 dirt trimp
       curves (21256, 21262, 21280, 21286 + clips).
     - Extends useful v11 mid-choke pillars (23017/23024) cleanly down to the Z=48 pit floor,
       and extends step-up pads (23153/23160) cleanly down to the Z=192 solid concrete floor.
  2. Ground & Connect Every Legitimate Overhead Structure:
     - Runs vertical steel I-beam columns down to solid floors/walls from the 3 dangling crane
       rail posts (20864, 20911, 20918), anchors overhead crane truss 19658 down to the Z=832
       Rocket Fairing cap + up via central pivot spindle to `crane_boom`, and anchors floating
       sky I-beams 19880/19918 down onto pillars 23017/23024 & walls 20021/20014.
     - Adds overhead steel I-beam rails anchored at both ends above `gondola_north`/`gondola_south`
       (Z=[752,784], clear of standing riders) + twin vertical steel guide tracks & header frame
       beside `yard_hoist_red`/`yard_hoist_blu` (Z=[320,592]).
  3. Structurally Ground All Cantilevered Floors, Lofts, Sightline Walls & Flank Decks:
     - Supports v14 Overlook Loft assemblies (26410..26505): extends brackets 26438..26459 to
       Z=320 grate walkway, adds corner steel columns under pipe-side landing decks 26466/26473
       and upper ramps 26498/26505 down to Z=544 pipe roof.
     - Supports v12 Flank concrete decks & ramps (24752, 24759, 24772..24793, 24794, 24801, 24808)
       with corner & midpoint steel columns down to Z=320 floor (walkways unobstructed).
     - Supports v11 Maintenance alcove roofs (23387, 23394, 23429, 23436) with rear corner posts.
     - Supports high I-beams (20709..20744), high grate decks/ramps (20503/20517/20531/20538),
       coplanar roof slabs (16135/16197), and 75%-cantilevered v10 high sightline walls
       (22219/22226) with vertical steel columns down to solid roofs/floors.
  4. Ground Floating Props & Central Pit Pickups:
     - Drops floating BLU Central Pit flatcar cargo props (8503, 8507, 8511, 8548) by -16u so
       they sit flush on train_flatcar_bed 8515 (Z=96.1) matching RED symmetry (while keeping
       all 16 already-grounded flatcar cargo props flush on 7098/8515 without sinking into them).
     - Drops all 4 Central Pit pickups (4988, 5015, 5087, 5091) from Z=80 to Z=64 (floor+16u).
     - Snaps all 4 catwalk hanging vines (20296..20299) flush up against catwalk I-beams
       19820/19848 (Y=±304, Z=480).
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

VMFBlock = am.VMFBlock


def build_v15(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    world = vmf.get_children("world")[0]

    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    # ------------------------------------------------------------------
    # 1. Remove floating sharp wedges, floating vent boxes, jutting cubes,
    #    edge-graze grate pads, wall-glued wedges, all 26 floating/wall-glued
    #    parkour bars & 8x8 beams, plus 23017/23024 & 23153/23160 (replaced
    #    below with grounded full-height versions).
    #    NOTE: Grounded v8 dirt trimp curves 21256, 21262, 21280, 21286
    #    (and world clips 21268, 21274, 21292, 21298) are intentionally KEPT.
    # ------------------------------------------------------------------
    remove_detail_ids: Set[str] = {
        # Screenshot wrong-Z trio: wedges, stepping cubes, vent boxes
        "23291", "23297",
        "23303", "23310",
        "23317", "23324", "23331", "23338", "23345", "23352", "23359", "23366",
        # Edge-graze grate pads
        "22925", "22932",
        # Wall-glued / hanging sharp concrete wedges
        "21092", "21098", "21104", "21110", "10509", "10998",
        # All 26 floating / wall-glued parkour bars & thin 8x8 beams
        "21116", "21123", "21130", "21137", "21144", "21151", "21158", "21165",
        "21172", "21179", "21186", "21193", "21200", "21207", "21214", "21221",
        "21228", "21235", "21242", "21249",
        "21304", "21311",
        "21318", "21325", "21332", "21339",
        # Useful v11 pillars & step-up pads (rebuilt grounded to real floors below)
        "23017", "23024",
        "23153", "23160",
        # Overhanging v14 Overlook Loft brackets over pipe_slingshot_north/south
        # (rebuilt seated cleanly on Z=544 concrete lintel 24656/mirror below)
        "26438", "26445", "26452", "26459",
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
    # 2. Ground floating BLU flatcar cargo props, Central Pit pickups,
    #    and catwalk hanging vines (20296..20299)
    # ------------------------------------------------------------------
    # BLU flatcar cargo props (8503, 8507, 8511, 8548) were hovering +16u above
    # train_flatcar_bed 8515 (top Z=96.1), asymmetric with RED (8361/8395/8386/8375).
    prop_z_overrides: Dict[str, float] = {
        "8511": 96.0,   # concrete_block001.mdl: zbot=95.8 on flatcar top 96.1 (matches RED 8361)
        "8507": 120.0,  # mannco_case_large.mdl: zbot=96.7 on flatcar top 96.1 (matches RED 8395)
        "8503": 150.0,  # cardboard_box_set_02.mdl: rests on 8511 top 177.6 (matches RED 8386)
        "8548": 172.0,  # urban_crate002.mdl: rests on 8511 top 177.6 (matches RED 8375)
    }
    # Central Pit pickups: drop from Z=80 to Z=64 (Z=48 floor + 16u)
    pickup_ids_drop_to_64: Set[str] = {"4988", "5015", "5087", "5091"}
    # Catwalk hanging vines: snap flush against catwalk I-beams 19820/19848 (Y=±[288,304], Z=[560,576])
    vine_origin_overrides: Dict[str, str] = {
        "20296": "-240 304 480",
        "20297": "240 -304 480",
        "20298": "-240 -304 480",
        "20299": "240 304 480",
    }

    grounded_props = 0
    grounded_pickups = 0
    snapped_vines = 0

    for e in vmf.get_children("entity"):
        eid = e.get("id") or ""
        if eid in prop_z_overrides:
            ox, oy, _ = [float(v) for v in (e.get("origin") or "0 0 0").split()]
            nz = prop_z_overrides[eid]
            b5.set_prop(e, "origin", f"{ox:g} {oy:g} {nz:g}")
            grounded_props += 1
        elif eid in pickup_ids_drop_to_64:
            ox, oy, _ = [float(v) for v in (e.get("origin") or "0 0 0").split()]
            b5.set_prop(e, "origin", f"{ox:g} {oy:g} 64")
            grounded_pickups += 1
        elif eid in vine_origin_overrides:
            b5.set_prop(e, "origin", vine_origin_overrides[eid])
            snapped_vines += 1

    # ------------------------------------------------------------------
    # 3. Build grounded replacements & architectural steel/concrete supports
    #    (All 16u-grid snapped, 0.0u rotational symmetry, 0 brush overlaps)
    # ------------------------------------------------------------------
    new_detail: List[VMFBlock] = []

    wall_mat = "CONCRETE/CONCRETEWALL002C"
    deck_mat = "CONCRETE/CONCRETEFLOOR002"
    ibeam_mat = "METAL/IBEAM001B"

    # 3a. Grounded v11 useful mid-choke pillars (replaces 23017/23024 -> down to Z=48 pit floor 7133):
    #     - Upper pillar stays above Z=240.6 train_boxcar_noladder roof (7371/7382)
    #     - Grounded lower pier (X=±[320,352]) runs to Z=48 clear of boxcar (X=±312.7)
    #     - Concrete footing tie-block bridges the 48u player-wedging gap cleanly into world 196/65
    b11.add_sym_box(new_detail, alloc_id, -352, 480, 256, -288, 672, 480, wall_mat)
    b11.add_sym_box(new_detail, alloc_id, -352, 480, 48, -320, 672, 256, wall_mat)
    b11.add_sym_box(new_detail, alloc_id, -400, 512, 48, -352, 592, 112, wall_mat)

    # 3b. Grounded v11 step-up pads (replaces 23153/23160 -> down to Z=192 concrete floor 18289/11221)
    #     + 16u backer pier flush against world 693/721 (eliminates 16u gap & supports 23139/23146 overhang)
    b11.add_sym_box(new_detail, alloc_id, -1024, -480, 192, -896, -432, 352, deck_mat)
    b11.add_sym_box(new_detail, alloc_id, -1024, -432, 192, -896, -416, 320, deck_mat)

    # 3c. Ground 3 dangling crane rail posts (20864, 20911, 20918):
    #     - 20864 & 20911: vertical steel I-beam columns down to Z=192 floor (11221/18289),
    #       placed at Y=±[496,512] clear of v11 step-up playerclip bevels 23173/23167 (Y=±[480,496])
    b11.add_sym_box(new_detail, alloc_id, 928, 496, 192, 960, 512, 752, ibeam_mat)
    #     - 20918: vertical steel I-beam column down to Z=608 parapet 19501 (mirror 20857 already on Z=752 roof)
    new_detail.append(b6.make_box_block(alloc_id, 928, -512, 608, 960, -480, 752, ibeam_mat))

    # 3d. Anchor overhead crane truss 19658 (Z=912..944) to Z=832 Rocket Fairing cap + crane_boom pivot spindle
    new_detail.append(b6.make_box_block(alloc_id, -32, -16, 832, 32, 16, 912, ibeam_mat))
    new_detail.append(b6.make_box_block(alloc_id, -16, -16, 944, 16, 16, 1040, ibeam_mat))

    # 3e. Ground floating sky I-beams 19880/19918 + overhead steel rails above gondola_north/south:
    #     - Pillar-side vertical columns down to grounded mid-choke pillars (Z=480)
    b11.add_sym_box(new_detail, alloc_id, -352, 624, 480, -320, 656, 976, ibeam_mat)
    #     - Opposite-end vertical columns down to walls 20021/20014 (Z=464)
    b11.add_sym_box(new_detail, alloc_id, 336, 624, 464, 352, 656, 976, ibeam_mat)
    #     - Overhead steel I-beam rails anchored at both ends above gondola_north/gondola_south
    #       (Z=[752,784] gives >=28u headroom above standing riders at Z=724)
    b11.add_sym_box(new_detail, alloc_id, -320, 624, 752, 336, 656, 784, ibeam_mat)

    # 3f. Vertical steel guide tracks & header frame beside yard_hoist_red/yard_hoist_blu
    #     (Clear of moving platform [-2752,-2624]x[352,480], Z=320..560, flush against Y=480 wall)
    b11.add_sym_box(new_detail, alloc_id, -2768, 464, 320, -2752, 480, 576, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2624, 464, 320, -2608, 480, 576, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2768, 464, 576, -2608, 480, 592, ibeam_mat)

    # 3g. Support v14 Overlook Loft assemblies (26410..26505):
    #     - Replace overhanging brackets 26438..26459 with steel columns seated directly on top of
    #       the Z=544 solid concrete lintel (24656/mirror) at Y=±[1504,1520], keeping
    #       pipe_slingshot_north/south (trigger_push at Z=320..480) 100% unobstructed
    b11.add_sym_box(new_detail, alloc_id, -96, 1504, 544, -80, 1520, 656, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 112, 1504, 544, 128, 1520, 656, ibeam_mat)
    #     - Support pipe-side landing decks 26466/26473 down to Z=544 pipe roof
    b11.add_sym_box(new_detail, alloc_id, -96, 1536, 544, -80, 1552, 656, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -96, 1824, 544, -80, 1840, 656, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 112, 1824, 544, 128, 1840, 656, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 112, 1536, 544, 128, 1552, 656, ibeam_mat)
    #     - Support upper ramps 26498/26505 down to Z=544 pipe roof (underside at Z=656)
    b11.add_sym_box(new_detail, alloc_id, 272, 1712, 544, 288, 1728, 656, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, 272, 1824, 544, 288, 1840, 656, ibeam_mat)

    # 3h. Support v12 Flank concrete decks & ramps (24752, 24759, 24772..24793, 24794, 24801, 24808):
    #     - Corner steel columns under 24752/24759 down to Z=320 floor
    b11.add_sym_box(new_detail, alloc_id, -2368, -448, 320, -2352, -432, 480, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2368, -64, 320, -2352, -48, 480, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2528, -448, 320, -2512, -432, 480, ibeam_mat)
    #     - Midpoint steel columns under ramps 24786/24793 (X=-2144..-2128, clear of 96u under-ramp walkway)
    b11.add_sym_box(new_detail, alloc_id, -2144, -176, 320, -2128, -160, 512, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2144, -64, 320, -2128, -48, 512, ibeam_mat)
    #     - Corner steel columns under upper decks 24794/24801/24808 down to Z=320 floor
    b11.add_sym_box(new_detail, alloc_id, -1920, -176, 320, -1904, -160, 544, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1920, 112, 320, -1904, 128, 544, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1808, -176, 320, -1792, -160, 544, ibeam_mat)

    # 3i. Support v11 Maintenance alcove roofs (23387, 23394, 23429, 23436) with rear corner posts
    #     (East rear of 23387/23394 is already supported by siloroom_scaffolding_sm.mdl 20374/20375)
    b11.add_sym_box(new_detail, alloc_id, -1792, 880, 320, -1776, 896, 448, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2304, -896, 320, -2288, -880, 448, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2192, -896, 320, -2176, -880, 448, ibeam_mat)

    # 3j. Support high I-beams 20709..20744 down to solid floors/roofs
    b11.add_sym_box(new_detail, alloc_id, -2240, -720, 320, -2224, -704, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2240, -224, 320, -2224, -208, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -2080, -720, 320, -2064, -704, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1920, -720, 544, -1904, -704, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1920, -224, 320, -1904, -208, 736, ibeam_mat)

    # 3k. Support high grate decks 20503/20517 & high grate ramps 20531/20538
    #     (SW column at Y=±[416,432] lands on 23139/mirror Z=384, clear of playerclip bevels 23179/23185)
    b11.add_sym_box(new_detail, alloc_id, -928, -432, 384, -912, -416, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -784, -448, 192, -768, -432, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1920, 464, 560, -1904, 480, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1920, 576, 560, -1904, 592, 736, ibeam_mat)

    # 3l. Support coplanar roof slabs 16135/16197 unsupported corners
    b11.add_sym_box(new_detail, alloc_id, -1792, -736, 544, -1776, -720, 736, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1792, -208, 320, -1776, -192, 736, ibeam_mat)

    # 3m. Support 75%-cantilevered v10 high sightline walls 22219/22226 onto solid roofs/decks
    #     (Preserves full Z=752..912 anti-sniper screen while eliminating all overhanging walls)
    b11.add_sym_box(new_detail, alloc_id, -1504, 352, 560, -1472, 384, 752, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1504, 128, 560, -1472, 160, 752, ibeam_mat)
    b11.add_sym_box(new_detail, alloc_id, -1504, -192, 576, -1472, -176, 752, ibeam_mat)

    # ------------------------------------------------------------------
    # Append new func_detail solids + auto-NODRAW culling
    # ------------------------------------------------------------------
    detail_ent = VMFBlock("entity")
    detail_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    detail_ent.children.extend(new_detail)
    vmf.children.append(detail_ent)

    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v15] Wrote {dst_path}")
    print(f"  - Removed floating wedges/vents/cubes/grates/parkour bars (+ 4 rebuilt pillars/pads): {removed_detail}")
    print(f"  - Grounded BLU flatcar cargo props: {grounded_props} | pickups: {grounded_pickups} | vines: {snapped_vines}")
    print(f"  - Added v15 grounded pillars, rails, tracks & structural steel supports: {len(new_detail)}")
    print(f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    build_v15(
        root / "src" / "koth_playtest_v14.vmf",
        root / "src" / "koth_playtest_v15.vmf",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
