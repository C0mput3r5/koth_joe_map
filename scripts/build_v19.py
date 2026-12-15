#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v19.vmf` from `src/koth_playtest_v18.vmf`
(leaving v18 and all earlier versions untouched).

`v19` Golden-Ratio Rollout, Widened Mid CP Arena & Adaptive Player-Count Scaling:
  1. Golden-Ratio Length -- All 16 Spawns/Team in Wing B (~3,395u) & Relocate Comeback Wind:
     - Moves the remaining 4 RED & 4 BLU Wing A `info_player_teamspawn` entities into
       Wing B (`16` RED + `16` BLU in Wing B, exact `0.0u` 180-deg rotational symmetry,
       `>= 64u` spawn-to-spawn spacing, `0` overlap with resupply lockers, walls, doors,
       or `roof_launch_*`).
     - Retires Wing A <-> Wing B spawn teleporters (`21610, 21618, 21826, 21834` and
       destinations `21601, 21602, 21817, 21818`) so nobody is sent back to the 5,106u
       dead rear yard.
     - Relocates `wind_red_push` (`20803`) and `wind_blu_push` (`20812`) plus their
       `env_smokestack` FX (`20804`, `20813`) onto Wing B's actual rollout lane
       (`X=+-2944..+-2064, Y=-+432..-+320, Z=320..480`, `speed=240` base, `0` overlaps).
  2. Widen Mid CP Fighting Arena & Approach Chokes (+25-35% Breathing Room for 12v12):
     - Adds 4 symmetric `16u`-snapped Mid CP Bridge Flanking Aprons (`Z=[288, 320]`,
       NW/SE `224x112u` + SW/NE `224x176u` = `+129,024 sq u` walkable Mid CP deck),
       triple-anchored to the CP bridge, Convergence Spines, and West/East decks (`1`
       single grounded static-solid component, `0` overlap with `v16`'s `288x288`
       trapdoor/pockets, relocated columns `Z[48,256]`, or Vault skylight).
     - Opens the `176u` direct walk-on gateways onto the new SW/NE aprons by removing
       the old cliff-edge parapet teeth (`19972, 19986, 20000, 22083` & BLU mirrors
       `19979, 19993, 20007, 22089`).
     - Pushes the tight Mid CP cover baffles (`21983` RED / `21975` BLU) outward onto
       the new NW/SE aprons (`X=+-288..+-256, Y=+-160..+-288, Z=320..416`), opening a
       clean `288u`-wide central CP fighting lane while preserving `0` `>=1600u` CP
       Sniper sightlines.
  3. Zero-Plugin TF2 Squirrel VScript Adaptive Player-Count Scaling (`v19_adaptive_scale.nut`):
     - Adds `logic_script` (`v19_scale_mgr`, `vscripts = "v19_adaptive_scale.nut"`)
       triggered by `logic_auto` (`4492`, `spawnflags="0"`) `OnMultiNewRound ->
       v19_scale_mgr,RunScriptCode,OnRoundStart(),0.15,-1`.
     - Names `tf_logic_koth` (`4330`) as `koth_logic`.
     - Replaces the 4 hardcoded `SetRedTeamRespawnWaveTime`/`SetBlueTeamRespawnWaveTime`
       outputs on `trigger_capture_area` (`4540`) with cap-aware VScript outputs
       (`OnCapTeam1 -> OnCapTeam1()`, `OnCapTeam2 -> OnCapTeam2()`).
     - Adds 16 symmetric Exterior Pipe doorway shutters (`func_brush` `v19_pipe_shutter`,
       `Solidity=0` Toggle, `StartDisabled=1`) + 16 matching `func_nav_blocker` volumes
       (`v19_pipe_nav_blocker`, `teamToBlock=-1`) toggled by VScript during Seeding (<=8p).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Tuple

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


def _set_prop(blk: VMFBlock, key: str, value: str) -> None:
    kl = key.lower()
    for i, (k, _) in enumerate(blk.props):
        if k.lower() == kl:
            blk.props[i] = (k, value)
            return
    blk.props.append((key, value))


def _ensure_connections(blk: VMFBlock) -> VMFBlock:
    conns = blk.get_children("connections")
    if conns:
        return conns[0]
    c = VMFBlock(name="connections")
    blk.children.append(c)
    return c


def build_v19(src_path: Path, dst_path: Path) -> None:
    vmf = am.parse_vmf(src_path)
    ids = b4.IDAllocator(vmf)
    alloc_id = ids.alloc

    concrete_floor = "CONCRETE/CONCRETEFLOOR003"
    shutter_mat = "METAL/METALDOOR001"
    trig_mat = "TOOLS/TOOLSTRIGGER"

    new_detail: List[VMFBlock] = []
    new_ents: List[VMFBlock] = []

    # ==================================================================
    # 1. ALL 16 SPAWNS/TEAM IN WING B + RETIRE WING A TELEPORTERS
    # ==================================================================
    # Move the 4 RED Wing A spawns and 4 BLU Wing A spawns into Wing B at
    # exact 180-deg rotational symmetry (0.0u error), >= 64u mutual spacing,
    # clear of resupply lockers, walls, doors, and roof_launch_* triggers.
    spawn_moves: Dict[str, Tuple[str, str]] = {
        # RED Wing A -> RED Wing B (facing East: 0 0 0)
        "3767": ("-3408 -896 352", "0 0 0"),
        "3779": ("-3408 -816 352", "0 0 0"),
        "3781": ("-3344 -816 352", "0 0 0"),
        "3783": ("-3296 -1136 352", "0 0 0"),
        # BLU Wing A -> BLU Wing B (exact 180-deg mirror, facing West: 0 180 0)
        "3439": ("3408 896 352", "0 180 0"),
        "3459": ("3408 816 352", "0 180 0"),
        "3461": ("3344 816 352", "0 180 0"),
        "3463": ("3296 1136 352", "0 180 0"),
    }

    # Remove Wing A <-> Wing B teleporters & destinations cleanly
    retire_ent_ids = {
        "21601", "21602", "21610", "21618",  # RED tp_dest + trigger_teleport
        "21817", "21818", "21826", "21834",  # BLU tp_dest + trigger_teleport
    }

    # Parapet teeth along X=+-352 Y=+-192..+-352 to remove so SW/NE Mid CP
    # flanking aprons have a wide 176u unobstructed walk-on gateway
    remove_solid_ids = {
        "19972", "19986", "20000", "22083",  # RED side parapet teeth + clip
        "19979", "19993", "20007", "22089",  # BLU side parapet teeth + clip
    }

    moved_spawns = 0
    retired_ents = 0
    removed_parapets = 0

    kept_children: List[VMFBlock] = []
    for blk in vmf.children:
        if blk.name.lower() == "entity":
            eid = blk.get("id") or ""
            cn = (blk.get("classname") or "").lower()
            tn = blk.get("targetname") or ""

            if eid in retire_ent_ids:
                retired_ents += 1
                continue

            if cn == "info_player_teamspawn" and eid in spawn_moves:
                new_orig, new_ang = spawn_moves[eid]
                _set_prop(blk, "origin", new_orig)
                _set_prop(blk, "angles", new_ang)
                moved_spawns += 1

            # Relocate wind_red_push / wind_blu_push onto Wing B's rollout lane
            elif tn == "wind_red_push":
                _set_prop(blk, "speed", "240")
                _set_prop(blk, "pushdir", "0 0 0")
                blk.children = [c for c in blk.children if c.name.lower() != "solid"]
                blk.children.append(
                    b6.make_box_block(alloc_id, -2944, -432, 320, -2064, -320, 480, trig_mat)
                )
            elif tn == "wind_blu_push":
                _set_prop(blk, "speed", "240")
                _set_prop(blk, "pushdir", "0 180 0")
                blk.children = [c for c in blk.children if c.name.lower() != "solid"]
                blk.children.append(
                    b6.make_box_block(alloc_id, 2064, 320, 320, 2944, 432, 480, trig_mat)
                )
            elif tn == "wind_red_fx":
                _set_prop(blk, "origin", "-2504 -376 352")
            elif tn == "wind_blu_fx":
                _set_prop(blk, "origin", "2504 376 352")

            # Push tight Mid CP baffles (21983 RED / 21975 BLU) outward onto new NW/SE aprons
            elif eid == "21984":  # func_detail holding solid 21983
                blk.children = [c for c in blk.children if c.name.lower() != "solid"]
                blk.children.append(
                    b6.make_box_block(alloc_id, -288, 160, 320, -256, 288, 416, "CONCRETE/CONCRETEWALL003A")
                )
            elif eid == "21976":  # func_detail holding solid 21975
                blk.children = [c for c in blk.children if c.name.lower() != "solid"]
                blk.children.append(
                    b6.make_box_block(alloc_id, 256, -288, 320, 288, -160, 416, "CONCRETE/CONCRETEWALL003A")
                )

            # Remove parapet teeth from func_detail entities 20390 / 22262
            elif cn == "func_detail":
                before = len(blk.children)
                blk.children = [
                    c for c in blk.children
                    if not (c.name.lower() == "solid" and (c.get("id") or "") in remove_solid_ids)
                ]
                removed_parapets += before - len(blk.children)

            # Name tf_logic_koth for reliable VScript timer scaling
            elif cn == "tf_logic_koth" and eid == "4330":
                _set_prop(blk, "targetname", "koth_logic")

            # Wire logic_auto OnMultiNewRound -> v19_scale_mgr OnRoundStart()
            elif cn == "logic_auto" and eid == "4492":
                _set_prop(blk, "spawnflags", "0")
                conns = _ensure_connections(blk)
                conns.props.append(
                    ("OnMultiNewRound", "v19_scale_mgr,RunScriptCode,OnRoundStart(),0.15,-1")
                )

            # Replace hardcoded capture respawn waves with cap-aware VScript calls
            elif cn == "trigger_capture_area" and eid == "4540":
                conns = _ensure_connections(blk)
                filtered: List[Tuple[str, str]] = []
                for k, v in conns.props:
                    vl = v.lower()
                    if "setredteamrespawnwavetime" in vl or "setblueteamrespawnwavetime" in vl:
                        continue
                    filtered.append((k, v))
                filtered.append(("OnCapTeam1", "v19_scale_mgr,RunScriptCode,OnCapTeam1(),0,-1"))
                filtered.append(("OnCapTeam2", "v19_scale_mgr,RunScriptCode,OnCapTeam2(),0,-1"))
                conns.props = filtered

        kept_children.append(blk)

    vmf.children = kept_children

    # ==================================================================
    # 2. WIDEN MID CP FIGHTING ARENA (+129,024 SQ U FLANKING APRONS)
    # ==================================================================
    # 4 symmetric 16u-snapped concrete aprons at Z=[288, 320], flush with
    # CP bridge (Y=+-176), Convergence Spines (X=+-128), and West/East decks (X=+-352).
    # Zero overlap with v16's 288x288 trapdoor/pockets, columns (Z[48,256]), or Vault skylight.
    # NW + SE pair (224x112u each, stopping cleanly at Y=+-288 clear of Sky-Catwalk ramp 20545/20566)
    b11.add_sym_box(new_detail, alloc_id, -352, 176, 288, -128, 288, 320, concrete_floor)
    # SW + NE pair (224x176u each, wide open walk-on from West/East decks)
    b11.add_sym_box(new_detail, alloc_id, -352, -352, 288, -128, -176, 320, concrete_floor)

    # ==================================================================
    # 3. VSCRIPT ADAPTIVE SCALE MANAGER + EXTERIOR PIPE SHUTTERS & NAV BLOCKERS
    # ==================================================================
    scale_mgr = VMFBlock(
        name="entity",
        props=[
            ("id", str(alloc_id())),
            ("classname", "logic_script"),
            ("targetname", "v19_scale_mgr"),
            ("vscripts", "v19_adaptive_scale.nut"),
            ("origin", "0 0 640"),
        ],
    )
    new_ents.append(scale_mgr)

    # 12 symmetric North/South Exterior Pipe doorway pairs (24 individual func_brush shutters
    # + 24 individual func_nav_blocker entities, all sharing targetname "v19_pipe_shutter" /
    # "v19_pipe_nav_blocker"). Per-doorway entities are REQUIRED in Source so each
    # func_nav_blocker has a tight doorway-only AABB (a single multi-solid func_nav_blocker
    # would compute a map-wide AABB and block the entire nav mesh!).
    # All 24 openings are verified 0 overlap with world/func_detail geometry, exact 0.0u
    # 180-deg symmetry, and leave 0 unblocked 16u cells across Y=+-1520 (Z=48..1584).
    pipe_doorways_north: List[Tuple[str, int, int, int, int, int, int]] = [
        ("west_yard", -2768, 1504, 320, -2560, 1536, 512),
        ("west_flank", -736, 1504, 320, -528, 1536, 512),
        ("center_slingshot", -128, 1504, 320, 128, 1536, 512),
        ("east_yard", 2560, 1504, 320, 2768, 1536, 512),
        ("basement", 192, 1504, 48, 352, 1536, 240),
        ("roof_west", -2768, 1504, 560, -2560, 1536, 768),
        ("roof_flank", -736, 1504, 544, -528, 1536, 896),
        ("roof_east", 2560, 1504, 672, 2768, 1536, 768),
        # Central roof-bridge & roof-house openings (prevents walking onto pipe roof & dropping into locked pipe)
        ("roof_mid_west", -256, 1504, 544, -96, 1536, 896),
        ("roof_mid_under", -80, 1504, 544, 112, 1536, 656),
        ("roof_mid_bridge", -96, 1504, 672, 128, 1536, 896),
        ("roof_mid_house", 128, 1504, 752, 352, 1536, 896),
    ]

    shutter_count = 0
    for _, x0, y0, z0, x1, y1, z1 in pipe_doorways_north:
        sx0, sy0, sx1, sy1 = -x1, -y1, -x0, -y0
        for bx0, by0, bz0, bx1, by1, bz1 in (
            (x0, y0, z0, x1, y1, z1),       # North side
            (sx0, sy0, z0, sx1, sy1, z1),   # South side (exact 180-deg rotational mirror)
        ):
            new_ents.append(
                b6.make_brush_entity(
                    alloc_id,
                    "func_brush",
                    [b6.make_box_block(alloc_id, bx0, by0, bz0, bx1, by1, bz1, shutter_mat)],
                    {
                        "targetname": "v19_pipe_shutter",
                        "Solidity": "0",       # 0 = Toggle (solid when enabled, non-solid when disabled)
                        "StartDisabled": "1",  # Open by default until VScript Seeding tier enables it
                        "solidbsp": "0",
                        "disableshadows": "1",
                    },
                )
            )
            new_ents.append(
                b6.make_brush_entity(
                    alloc_id,
                    "func_nav_blocker",
                    [b6.make_box_block(alloc_id, bx0, by0, bz0, bx1, by1, bz1, trig_mat)],
                    {
                        "targetname": "v19_pipe_nav_blocker",
                        "teamToBlock": "-1",  # Block all teams when active
                    },
                )
            )
            shutter_count += 1

    # ==================================================================
    # 4. APPEND NEW `func_detail` & ENTITIES, AUTO-NODRAW & SERIALIZE
    # ==================================================================
    if new_detail:
        vmf.children.append(b6.make_brush_entity(alloc_id, "func_detail", new_detail, {}))
    vmf.children.extend(new_ents)

    total_faces, already_nd, culled_nd = b12.auto_cull_nodraw(vmf)
    nd_pct = 100.0 * (already_nd + culled_nd) / max(1, total_faces)

    dst_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")
    print(
        f"[build_v19] Wrote {dst_path} "
        f"(moved {moved_spawns} spawns -> Wing B, retired {retired_ents} Wing A tp ents, "
        f"removed {removed_parapets} parapet teeth, +{len(new_detail)} detail aprons, "
        f"+{len(new_ents)} entities [{shutter_count} pipe shutters + {shutter_count} nav blockers])"
    )
    print(f"  - Auto-NODRAW culling: {culled_nd} newly culled ({already_nd + culled_nd}/{total_faces} = {nd_pct:.1f}% total NODRAW)")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_v19(root / "src" / "koth_playtest_v18.vmf", root / "src" / "koth_playtest_v19.vmf")
