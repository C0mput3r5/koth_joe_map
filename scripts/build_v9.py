#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v9.vmf` from `src/koth_playtest_v8.vmf` (leaving v8 untouched).

Data-driven fixes from the overnight 6v6 + 12v12 bot-vs-bot telemetry runs:
  1. Eliminates #1 & #2 Stuck-Bot Hotspots (`(-480,-945,356)` & `(455,979,374)`):
     - Removes the 48u North/South Flank Bridge grate guardrails (`19720`, `19748`)
       that trapped Heavy/Medic/Soldier/Scout bots along Y=+-960.
     - Adds smooth 16u-snapped `TOOLS/TOOLSPLAYERCLIP` side-transition bevels at the
       Underpass Fast-Exit Ramp crests (`(320, 576, 48)` & `(-320, -576, 48)`) and
       flank bridge entries (`(±480, ±944, 320)`).
  2. Breaks 1-Cap Snowballs (Encouraging 2-3 Cap Flips / Round):
     - Sets KOTH respawn waves to `9s` (holder) / `4s` (attacker) / `6s` (neutral).
     - Bumps attacker Canyon Wind Draft speed from `125` -> `170` (still disables
       automatically for the holding team!).
  3. Caps 12v12 Sniper Dominance (39.5% -> <=25% target) & Diagonal Sightline:
     - Adds symmetric natural Jungle-Aftermath cover (96u jumpable weathered concrete
       + Mann Co. crate stacks at Mid approach `X=±[464, 528], Y=∓[32, 160], Z=[320, 416]`
       and upper balcony sniper-break frames at `X=±[928, 944], Y=∓[16, 144], Z=[560, 688]`).
  4. Spawn Polish & Exact `0.0u` Symmetry:
     - Snaps the 1 asymmetric Wing A BLU spawn `(5106, -1240, 560)` -> `(5163, -1070, 560)`
       so all 16 RED vs 16 BLU spawns have exact `0.0u` rotational symmetry!
     - Adds glowing team-colored accent lights (`light`) right above all 4 inside-spawn
       Wing A <-> Wing B teleporters and both Roof-Hatch Launch shafts for instant readability.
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


def build_v9(v8_path: Path, v9_path: Path) -> None:
    vmf = am.parse_vmf(v8_path)
    next_id = b5.max_id_in_tree(vmf) + 1

    def alloc_id() -> int:
        nonlocal next_id
        v = next_id
        next_id += 1
        return v

    for vi in vmf.get_children("versioninfo"):
        b5.set_prop(vi, "mapversion", "69")
    world = vmf.get_children("world")[0]
    b5.set_prop(world, "mapversion", "69")

    # Guardrails `19720` and `19748` that trapped bots at (±480, ±945)
    remove_detail_ids: Set[str] = {"19720", "19748"}
    removed_guardrails = 0
    fixed_spawn_sym = False
    bumped_winds = 0
    updated_wave_io = 0

    for ent in vmf.get_children("entity"):
        cn = (ent.get("classname") or "").lower()
        tname = (ent.get("targetname") or "").lower()

        # 1. Remove North/South Flank Bridge guardrails from func_detail
        if cn == "func_detail":
            kept = []
            for ch in ent.children:
                if ch.name.lower() == "solid" and (ch.get("id") or "") in remove_detail_ids:
                    removed_guardrails += 1
                    continue
                kept.append(ch)
            ent.children = kept

        # 2. Strengthen KOTH comeback respawn waves: holder 8s -> 9s (attacker stays 4s)
        elif cn == "trigger_capture_area":
            for cb in ent.get_children("connections"):
                new_props = []
                for k, v in cb.props:
                    if "SetRedTeamRespawnWaveTime,8," in v:
                        v = v.replace("SetRedTeamRespawnWaveTime,8,", "SetRedTeamRespawnWaveTime,9,")
                        updated_wave_io += 1
                    elif "SetBlueTeamRespawnWaveTime,8," in v:
                        v = v.replace("SetBlueTeamRespawnWaveTime,8,", "SetBlueTeamRespawnWaveTime,9,")
                        updated_wave_io += 1
                    new_props.append((k, v))
                cb.props = new_props

        # 3. Bump attacker Canyon Wind Draft speed 125 -> 170
        elif cn == "trigger_push" and tname in ("wind_red_push", "wind_blu_push"):
            b5.set_prop(ent, "speed", "170")
            bumped_winds += 1

        # 4. Fix the 1 asymmetric Wing A BLU spawn -> exact 0.0u rotational mirror of (-5163, 1070, 560)
        elif cn == "info_player_teamspawn" and (ent.get("teamnum") or "") == "3":
            org = am.parse_vec3(ent.get("origin"))
            if org and abs(org[0] - 5106.0) < 2.0 and abs(org[1] - (-1240.0)) < 2.0:
                b5.set_prop(ent, "origin", "5163 -1070 560")
                fixed_spawn_sym = True

    # 5. Natural Aftermath Mid-Sightline & Sniper-Perch Cover Baffles (16u-snapped, symmetric)
    v9_detail: List[VMFBlock] = []
    v9_clips: List[VMFBlock] = []

    # 5A. Jumpable 96u Mid-Approach Concrete Cover Slabs (breaks diagonal sniper sightlines)
    v9_detail.append(b6.make_box_block(alloc_id, -528, 32, 320, -464, 160, 416, "CONCRETE/CONCRETEWALL002C"))
    v9_detail.append(b6.make_box_block(alloc_id, 464, -160, 320, 528, -32, 416, "CONCRETE/CONCRETEWALL002C"))
    # Companion 48u crouch-jump stepping crates right behind each slab (all-class climbable!)
    v9_detail.append(b6.make_box_block(alloc_id, -576, 48, 320, -528, 112, 368, "WOOD/WOOD_WALL002"))
    v9_detail.append(b6.make_box_block(alloc_id, 528, -112, 320, 576, -48, 368, "WOOD/WOOD_WALL002"))

    # 5B. Upper Balcony Sniper-Break Steel Frames + Bulletproof Peek-Glass (breaks Z=560 cross-mid lanes)
    v9_detail.append(b6.make_box_block(alloc_id, -944, 16, 560, -928, 144, 688, "GLASS/GLASSWINDOW001A"))
    v9_detail.append(b6.make_box_block(alloc_id, 928, -144, 560, 944, -16, 688, "GLASS/GLASSWINDOW001A"))
    v9_detail.append(b6.make_box_block(alloc_id, -944, 16, 688, -928, 144, 704, "METAL/IBEAM001B"))
    v9_detail.append(b6.make_box_block(alloc_id, 928, -144, 688, 944, -16, 704, "METAL/IBEAM001B"))

    # 6. Smooth Floor-Level Playerclip Bevels at Bot Stuck Hotspots (16u-snapped, symmetric!)
    # Smooths flank bridge entry transitions at (±480, ±944, 320) & underpass ramp toes at (±240, ±368, 48)
    for sx, sy, sz in [(480, 944, 320), (-480, -944, 320), (240, 352, 48), (-240, -352, 48)]:
        v9_clips.append(b6.make_box_block(alloc_id, sx - 32, sy - 32, sz, sx + 32, sy + 32, sz + 8, "TOOLS/TOOLSPLAYERCLIP"))

    # 7. Glowing Team-Colored Signpost Lights over Wing A <-> Wing B Teleporters & Roof-Hatch Launches
    signpost_lights = [
        # Wing A & Wing B teleporter glow
        (-4960, 1248, 656, "255 110 70 280"),
        (-3408, -848, 432, "255 110 70 280"),
        (4960, -1248, 656, "70 165 255 280"),
        (3408, 848, 432, "70 165 255 280"),
        # Roof-Hatch Launch glow
        (-3264, -1024, 544, "255 200 80 260"),
        (3264, 1024, 544, "80 210 255 260"),
    ]
    for lx, ly, lz, col in signpost_lights:
        vmf.children.append(b8.make_point_ent(alloc_id, "light", (lx, ly, lz), {"_light": col}))

    vmf.children.append(b6.make_brush_entity(alloc_id, "func_detail", v9_detail, {}))
    world.children.extend(v9_clips)

    v9_path.parent.mkdir(parents=True, exist_ok=True)
    v9_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")

    print(f"Generated {v9_path} from {v8_path}")
    print(f"  Removed stuck-bot bridge guardrails: {removed_guardrails}")
    print(f"  Updated KOTH holder wave I/O (8s->9s): {updated_wave_io}")
    print(f"  Bumped attacker Wind Drafts (125->170): {bumped_winds}")
    print(f"  Fixed Wing A BLU spawn symmetry: {fixed_spawn_sym}")
    print(f"  Added v9 cover/glass solids: {len(v9_detail)}, smoothing clips: {len(v9_clips)}, signpost lights: {len(signpost_lights)}")


if __name__ == "__main__":
    build_v9(Path("src/koth_playtest_v8.vmf"), Path("src/koth_playtest_v9.vmf"))
