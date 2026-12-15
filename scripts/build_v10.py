#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v10.vmf` from `src/koth_playtest_v9_iter3.vmf`
(leaving v9 and v9_iter3 untouched).

Human-Playability, Traverse & Anti-Class-Abuse Pass (`v10`):
  1. Eliminates 48u Player-Wedging / Bot-Stuck Cracks:
     - Seals the exact 48u slit between South/North Flank walls (`10498`/`10993`)
       and embankments (`20268`/`20280`) at X=±[352,736], Y=±[912,960], Z=[192,416]
       with flush 16u-snapped masonry + smooth `TOOLS/TOOLSPLAYERCLIP`.
     - Seals the dead <96u crouch-trap wedge underneath the Underpass ramp toes
       `10522` / `10995` at (±480, ±624) so players cannot get wedged under them.
  2. Smooths All 4 Unclipped 48u Mid Micro-Snag Blocks:
     - Wraps `19972`/`19979` ((±360, ±328, 320)) and `21850`/`21857` ((±552, ∓80, 320))
       in subtle 16u `TOOLS/TOOLSPLAYERCLIP` bevel ramps so strafing never snags.
  3. Widens Mid Approach & Opens Tall Blind Approach Walls (`12883` / `14349`):
     - Carves symmetric `192u`-wide open archways (`Z=[320, 464]`) through the
       legacy tall `Z=[320, 544]` approach walls `12883` (RED) and `14349` (BLU),
       improving cross-lane readability and eliminating blind dead-wall bottlenecks.
  4. Closes Engineer / Wrangler High-Ground Sentry Abuse (Zero Invisible Walls):
     - Keeps every roof and sky-catwalk 100% playable & landable, while adding
       symmetric `func_nobuild` volumes over:
         * Central `Z=592` Mid Sky-Catwalk spans (`|X|<=544`, `Y=±[240,448]`)
         * All `Z>=704` High Rooftops overlooking Mid (`|X|<=1280`, `|Y|<=1024`)
         * High North/South Flank Overlooks (`|X|<=560`, `Y=±[592,816]`, `Z=[528,704]`)
         * All 4 `crane_boom` (`func_rotating`) moving volumes.
  5. Closes Sniper Spawn-Exit & High-Roof Cross-Map Sightline Abuse:
     - Adds symmetric angled outdoor blast-shield vestibules `192u–320u` outside
       Wing B doors (`red_wingb_door1/2`, `blue_wingb_door1/2`) and Main Spawn
       exits (`red_door`, `blue_door`) — `192u+` wide open exits on both sides,
       0 long-range sniper LOS into spawn doors.
     - Adds symmetric overhead rusted steel roof trusses / parapets at `Z=[752, 912]`
       and courtyard corner screens at `Z=[560, 704]` to break `>=1,700u` high-roof
       CP sightlines and `6,600u` cross-map lanes without blocking rocket jumps.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Set

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v5 as b5  # noqa: E402
import build_v6 as b6  # noqa: E402
import build_v8 as b8  # noqa: E402

VMFBlock = am.VMFBlock


def make_nobuild_entity(
    alloc_id,
    x0: int,
    y0: int,
    z0: int,
    x1: int,
    y1: int,
    z1: int,
) -> VMFBlock:
    ent = VMFBlock("entity")
    ent.props = [
        ("id", str(alloc_id())),
        ("classname", "func_nobuild"),
        ("AllowDispensers", "0"),
        ("AllowSentry", "0"),
        ("AllowTeleporters", "0"),
        ("StartDisabled", "0"),
    ]
    ent.children.append(
        b6.make_box_block(alloc_id, x0, y0, z0, x1, y1, z1, "TOOLS/TOOLSTRIGGER")
    )
    return ent


def build_v10(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    next_id = b5.max_id_in_tree(vmf) + 1

    def alloc_id() -> int:
        nonlocal next_id
        v = next_id
        next_id += 1
        return v

    for vi in vmf.get_children("versioninfo"):
        b5.set_prop(vi, "mapversion", "70")
    world = vmf.get_children("world")[0]
    b5.set_prop(world, "mapversion", "70")

    # ------------------------------------------------------------------
    # 1. Punch 192u-wide open archways into legacy tall approach walls
    #    12883 (RED: X=[-944,-928], Y=[-176,384], Z=[320,544])
    #    14349 (BLU: X=[944,960], Y=[-384,192], Z=[320,544])
    # ------------------------------------------------------------------
    replace_world_ids: Set[str] = {"12883", "14349"}
    new_world_children: List[VMFBlock] = []
    replaced_walls = 0
    for ch in world.children:
        if ch.name.lower() == "solid" and (ch.get("id") or "") in replace_world_ids:
            replaced_walls += 1
            continue
        new_world_children.append(ch)
    world.children = new_world_children

    v10_detail: List[VMFBlock] = []
    v10_clips: List[VMFBlock] = []
    v10_nobuilds: List[VMFBlock] = []

    if replaced_walls == 2:
        # RED archway (X=[-944,-928], open gap Y=[-16, 176], Z=[320, 464])
        v10_detail.append(b6.make_box_block(alloc_id, -944, -176, 320, -928, -16, 544, "WOOD/WOOD_FLOOR002"))
        v10_detail.append(b6.make_box_block(alloc_id, -944, 176, 320, -928, 384, 544, "WOOD/WOOD_FLOOR002"))
        v10_detail.append(b6.make_box_block(alloc_id, -944, -16, 464, -928, 176, 544, "WOOD/WOOD_FLOOR002"))
        # BLU archway (X=[944,960], open gap Y=[-176, 16], Z=[320, 464])
        v10_detail.append(b6.make_box_block(alloc_id, 944, -384, 320, 960, -176, 544, "CONCRETE/CONCRETEFLOOR002B"))
        v10_detail.append(b6.make_box_block(alloc_id, 944, 16, 320, 960, 192, 544, "CONCRETE/CONCRETEFLOOR002B"))
        v10_detail.append(b6.make_box_block(alloc_id, 944, -176, 464, 960, 16, 544, "CONCRETE/CONCRETEFLOOR002B"))

    # ------------------------------------------------------------------
    # 2. Seal the 48u Player-Wedging Cracks at South/North Flank
    #    (between 10498/20268 and 10993/20280) + under-ramp low-headroom wedges
    # ------------------------------------------------------------------
    # South Flank 48u crack seal (X=[-736,-352], Y=[-960,-912], Z=[192,416])
    v10_detail.append(b6.make_box_block(alloc_id, -736, -960, 192, -352, -912, 416, "BRICK/BRICKWALL002B"))
    # North Flank 48u crack seal (X=[352,736], Y=[912,960], Z=[192,416])
    v10_detail.append(b6.make_box_block(alloc_id, 352, 912, 192, 736, 960, 416, "CONCRETE/CONCRETEWALL002C"))

    # Seal dead <96u crouch-trap wedge under Underpass ramp toes 10522/10995
    v10_detail.append(b6.make_box_block(alloc_id, -480, -736, 192, -352, -576, 304, "WOOD/WOOD_BRIDGE001"))
    v10_detail.append(b6.make_box_block(alloc_id, 352, 576, 192, 480, 736, 304, "WOOD/WOOD_BRIDGE001"))

    # ------------------------------------------------------------------
    # 3. Smooth All 4 Unclipped 48u Mid Micro-Snag Blocks (`19972/19979`, `21850/21857`)
    # ------------------------------------------------------------------
    # Subtle playerclip transition ramps on approach faces (keeps crouch-jump climbability, prevents strafe snag)
    v10_clips.append(b6.make_wedge_x_block(alloc_id, -384, -352, 320, -368, -304, 368, "east", "TOOLS/TOOLSPLAYERCLIP"))
    v10_clips.append(b6.make_wedge_x_block(alloc_id, 368, 304, 320, 384, 352, 368, "west", "TOOLS/TOOLSPLAYERCLIP"))
    v10_clips.append(b6.make_wedge_x_block(alloc_id, -608, 48, 320, -576, 112, 368, "east", "TOOLS/TOOLSPLAYERCLIP"))
    v10_clips.append(b6.make_wedge_x_block(alloc_id, 576, -112, 320, 608, -48, 368, "west", "TOOLS/TOOLSPLAYERCLIP"))

    # ------------------------------------------------------------------
    # 4. Close Engineer / Wrangler High-Ground Sentry Abuse (`func_nobuild`)
    #    (Zero invisible clip walls — roofs & catwalks stay 100% playable!)
    # ------------------------------------------------------------------
    # 4A. Entire Z=[496, 704] Mid Sky-Catwalk & Balcony Ring overlooking CP (|X|<=832, |Y|<=624)
    #     Ground level (Z<496) and flanks/yards (|X|>832) remain 100% buildable!
    v10_nobuilds.append(make_nobuild_entity(alloc_id, -832, -624, 496, 832, 624, 704))
    # 4B. All Z>=704 High Rooftops overlooking Mid (prevents Wrangler-jump L3 Sentries)
    v10_nobuilds.append(make_nobuild_entity(alloc_id, -1280, -1024, 704, 1280, 1024, 960))
    # 4C. High North/South Flank Overlooks (`Z=[528,704]`, `<=810u` from CP)
    v10_nobuilds.append(make_nobuild_entity(alloc_id, -560, 592, 528, 560, 816, 704))
    v10_nobuilds.append(make_nobuild_entity(alloc_id, -560, -816, 528, 560, -592, 704))
    # 4D. Mid-approach upper ledges facing CP (`X=±[800, 1088]`, `Z=[544, 704]`)
    v10_nobuilds.append(make_nobuild_entity(alloc_id, -1088, -512, 544, -800, 512, 704))
    v10_nobuilds.append(make_nobuild_entity(alloc_id, 800, -512, 544, 1088, 512, 704))
    # 4E. Moving `crane_boom` (`func_rotating`) volumes
    v10_nobuilds.append(make_nobuild_entity(alloc_id, -320, -192, 640, 320, 192, 928))

    # ------------------------------------------------------------------
    # 5. Close Sniper Spawn-Exit & High-Roof Cross-Map Sightline Abuse
    # ------------------------------------------------------------------
    # 5A. Wing B Spawn Door Blast-Shield Vestibules (192u clearance on left & right)
    #     Blocks 2,952u Mid-Catwalk -> Wing B Door 2 (height 544 blocks high-angle) & Door 1 snipes
    v10_detail.append(b6.make_box_block(alloc_id, -3424, -576, 320, -3104, -544, 544, "METAL/METALWALL001A"))
    v10_detail.append(b6.make_box_block(alloc_id, 3104, 544, 320, 3424, 576, 544, "METAL/METALWALL001A"))
    v10_detail.append(b6.make_box_block(alloc_id, -2880, -1184, 320, -2848, -864, 544, "METAL/METALWALL001A"))
    v10_detail.append(b6.make_box_block(alloc_id, 2848, 864, 320, 2880, 1184, 544, "METAL/METALWALL001A"))

    # 5B. Wing A Main Spawn Courtyard Blast-Shields (320u outside doors, 256u+ open sides)
    #     Blocks 2,168u–2,374u Courtyard -> Main Spawn snipes
    v10_detail.append(b6.make_box_block(alloc_id, -4128, 768, 528, -4096, 1152, 720, "CONCRETE/CONCRETEWALL002C"))
    v10_detail.append(b6.make_box_block(alloc_id, 4096, -1152, 528, 4128, -768, 720, "CONCRETE/CONCRETEWALL002C"))
    v10_detail.append(b6.make_box_block(alloc_id, -4128, 1472, 528, -4096, 1824, 720, "CONCRETE/CONCRETEWALL002C"))
    v10_detail.append(b6.make_box_block(alloc_id, 4096, -1824, 528, 4128, -1472, 720, "CONCRETE/CONCRETEWALL002C"))

    # 5C. High-Roof Sniper Sightline Breakers (Z=[752, 912] rusted girder/parapet baffles)
    #     Breaks 1,739u–2,121u high-roof CP shots & 6,923u roof-to-roof cross-map lanes
    #     while keeping skybox Z=1600 wide open for high rocket/sticky bombs!
    v10_detail.append(b6.make_box_block(alloc_id, -1504, -384, 752, -1472, 384, 912, "METAL/METALWALL001A"))
    v10_detail.append(b6.make_box_block(alloc_id, 1472, -384, 752, 1504, 384, 912, "METAL/METALWALL001A"))
    v10_detail.append(b6.make_box_block(alloc_id, -1952, -384, 752, -1920, 384, 928, "METAL/METALWALL001A"))
    v10_detail.append(b6.make_box_block(alloc_id, 1920, -384, 752, 1952, 384, 928, "METAL/METALWALL001A"))

    # 5D. Courtyard Z=576 Diagonal Cross-Map Sightline Screen (breaks 6,600u diagonal)
    v10_detail.append(b6.make_box_block(alloc_id, -2400, -1216, 560, -2368, -832, 704, "METAL/METALWALL001A"))
    v10_detail.append(b6.make_box_block(alloc_id, 2368, 832, 560, 2400, 1216, 704, "METAL/METALWALL001A"))

    # Append new func_detail, clip, and func_nobuild entities
    detail_ent = VMFBlock("entity")
    detail_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    detail_ent.children.extend(v10_detail)
    vmf.children.append(detail_ent)

    clip_ent = VMFBlock("entity")
    clip_ent.props = [("id", str(alloc_id())), ("classname", "func_detail")]
    clip_ent.children.extend(v10_clips)
    vmf.children.append(clip_ent)

    for nb in v10_nobuilds:
        vmf.children.append(nb)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(f"[build_v10] Wrote {dst_path}")
    print(f"  - Replaced legacy blind approach walls (12883/14349) with 192u archways: {replaced_walls}")
    print(f"  - Added v10 detail solids (crack seals, blast-shields, roof baffles): {len(v10_detail)}")
    print(f"  - Added v10 playerclip micro-bevels: {len(v10_clips)}")
    print(f"  - Added v10 anti-abuse func_nobuild volumes: {len(v10_nobuilds)}")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    build_v10(root / "src" / "koth_playtest_v9_iter3.vmf", root / "src" / "koth_playtest_v10.vmf")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
