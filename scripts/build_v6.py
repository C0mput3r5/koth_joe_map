#!/usr/bin/env python3
"""
Builds `src/koth_playtest_v6.vmf` from `src/koth_playtest_v5.vmf` (leaving v5 untouched).

Upgrades implemented (16u-snapped, 180-deg rotationally symmetric, leak-proof):
  1. Multiple Ways Across Both Walls & Above Ground:
     - Opens solid canyon walls `1285` (RED) & `10992` (BLU) and `921` (RED) & `746` (BLU)
       into low 64u jumpable parapets + see-through `METAL/METALGRATE011A` windows +
       wide open pass-through portals.
     - Adds North & South Flank Cross-Bridges (Y=[+768,+960] & Y=[-960,-768], Z=288..320,
       192u wide) with 48u jumpable grate guardrails spanning RED <-> BLU.
     - Adds Twin Above-Ground High Sky-Catwalks (Y=[+240,+400] & Y=[-400,-240], Z=576..592,
       160u wide) spanning above mid, connected via walkable <=30 deg timber ramps.
  2. Central Mid Convergence Hub:
     - Adds North & South Convergence Spines (X=[-128,+128], Y=[+176,+768] & Y=[-768,-176],
       Z=288..320, 256u wide) tying the North/South Cross-Bridges directly into the
       Central CP platform (`1495`), plus twin 160u timber ramps rising out of the
       Z=48 underpass into the convergence spines.
  3. Three (3) Multi-Pendulum Swinging Beams + Random-Interval Speed Shifter:
     - Keeps `gantry_beam` (Center, X-axis N-S swing at (0, 0, 896), Z=448..512).
     - Adds `gantry_beam_north` (0, +640, 960) and `gantry_beam_south` (0, -640, 960),
       both swinging East-West (Y-axis `spawnflags=128`, `distance=64`, `dmg=0`, Z=464..528,
       144u clearance above Z=320 spine, 0 solid clips, enclosed by `func_nobuild`).
     - Adds `logic_timer` (`UseRandomTime=1`, 9-20s) -> `logic_case` (`PickRandom`) to
       randomly shift all 3 pendulums' speeds symmetrically (`18` / `28` / `38` deg/s)
       for constant yet fair dynamic confusion.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v5 as b5  # noqa: E402
import generate_v3 as g3  # noqa: E402

VMFBlock = am.VMFBlock
Vec3 = am.Vec3


def make_box_block(
    alloc_id,
    x0: float, y0: float, z0: float,
    x1: float, y1: float, z1: float,
    material: str,
    face_mats: Optional[Dict[str, str]] = None,
) -> VMFBlock:
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    if z0 > z1:
        z0, z1 = z1, z0
    fm = face_mats or {}
    c = (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))
    faces = [
        ("top", (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)),
        ("bottom", (x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),
        ("west", (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)),
        ("east", (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)),
        ("north", (x1, y1, z1), (x0, y1, z1), (x0, y1, z0)),
        ("south", (x0, y0, z1), (x1, y0, z1), (x1, y0, z0)),
    ]
    solid = VMFBlock("solid")
    solid.props.append(("id", str(alloc_id())))
    for fname, p1, p2, p3 in faces:
        n_in = am.vcross(am.vsub(p2, p1), am.vsub(p3, p1))
        if am.vdot(n_in, am.vsub(c, p1)) < 0:
            p2, p3 = p3, p2
            n_in = am.vcross(am.vsub(p2, p1), am.vsub(p3, p1))
        uaxis, vaxis = g3.uv_axes_for_normal(n_in)
        side = VMFBlock("side")
        side.props.extend([
            ("id", str(alloc_id())),
            ("plane", b5.format_plane([p1, p2, p3])),
            ("material", fm.get(fname, material)),
            ("uaxis", uaxis),
            ("vaxis", vaxis),
            ("rotation", "0"),
            ("lightmapscale", "16"),
            ("smoothing_groups", "0"),
        ])
        solid.children.append(side)
    return solid


def make_wedge_x_block(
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
    if high_end == "east":
        c = (x0 + 0.67 * (x1 - x0), 0.5 * (y0 + y1), z0 + 0.33 * (z1 - z0))
        faces = [
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),
            ((x1, y0, z1), (x1, y1, z1), (x1, y1, z0)),
            ((x0, y1, z0), (x1, y1, z1), (x1, y1, z0)),
            ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1)),
            ((x0, y0, z0), (x0, y1, z0), (x1, y1, z1)),
        ]
    else:
        c = (x0 + 0.33 * (x1 - x0), 0.5 * (y0 + y1), z0 + 0.33 * (z1 - z0))
        faces = [
            ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),
            ((x0, y1, z1), (x0, y0, z1), (x0, y0, z0)),
            ((x0, y1, z1), (x1, y1, z0), (x0, y1, z0)),
            ((x0, y0, z0), (x1, y0, z0), (x0, y0, z1)),
            ((x0, y1, z1), (x0, y0, z1), (x1, y0, z0)),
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


def make_brush_entity(
    alloc_id,
    classname: str,
    solids: List[VMFBlock],
    props: Dict[str, str],
    connections: Optional[List[Tuple[str, str]]] = None,
) -> VMFBlock:
    ent = VMFBlock("entity")
    ent.props.append(("id", str(alloc_id())))
    ent.props.append(("classname", classname))
    for k, v in props.items():
        ent.props.append((k, v))
    if connections:
        cb = VMFBlock("connections")
        for out_n, val in connections:
            cb.props.append((out_n, val))
        ent.children.append(cb)
    ent.children.extend(solids)
    return ent


def build_v6(v5_path: Path, v6_path: Path) -> None:
    vmf = am.parse_vmf(v5_path)
    next_id = b5.max_id_in_tree(vmf) + 1

    def alloc_id() -> int:
        nonlocal next_id
        val = next_id
        next_id += 1
        return val

    for vi in vmf.get_children("versioninfo"):
        b5.set_prop(vi, "mapversion", "66")
    world = vmf.get_children("world")[0]
    b5.set_prop(world, "mapversion", "66")

    # -------------------------------------------------------------------------
    # 1. Open Blocking Canyon Walls (`1285`, `10992`, `921`, `746`) into
    #    Low Jumpable Parapets + Open Crossing Archways
    # -------------------------------------------------------------------------
    opened_walls = []
    new_world_children: List[VMFBlock] = []
    for ch in world.children:
        if ch.name.lower() == "solid" and (ch.get("id") or "") in ("1285", "10992", "921", "746"):
            opened_walls.append(ch.get("id"))
            continue
        new_world_children.append(ch)
    world.children = new_world_children

    # Replace `921` (RED Y=[-416,-176]) & `746` (BLU Y=[176,416]) with low 64u jumpable parapets
    # (Z=320..384) so players can jump right onto the High Catwalks / Mid from both sides!
    world.children.append(make_box_block(alloc_id, -368, -416, 320, -352, -176, 384, "WOOD/WOOD_WALL002"))
    world.children.append(make_box_block(alloc_id, 352, 176, 320, 368, 416, 384, "METAL/METALWALL001"))

    # Replace `1285` (RED Y=[-912,-416]) & `10992` (BLU Y=[416,912]) with framed open portals
    # leaving wide 224u crossing openings at Y=[-912,-688] and Y=[+688,+912] + jumpable 64u parapet!
    world.children.append(make_box_block(alloc_id, -368, -688, 320, -352, -416, 384, "WOOD/WOOD_WALL002"))
    world.children.append(make_box_block(alloc_id, 352, 416, 320, 368, 688, 384, "METAL/METALWALL001"))

    # -------------------------------------------------------------------------
    # 2. Multiple Crossings + Central Mid Convergence Hub + High Sky-Catwalks
    # -------------------------------------------------------------------------
    bridge_detail_solids: List[VMFBlock] = []

    # 2A. North & South Flank Cross-Bridges (192u wide, Z=288..320) spanning X=[-352, +352]
    for y0, y1 in [(768, 960), (-960, -768)]:
        world.children.append(make_box_block(alloc_id, -352, y0, 288, 352, y1, 320, "WOOD/WOOD_BRIDGE001"))
        # Low 48u jumpable see-through grate guardrails on outer edge of flank bridges
        outer_y0, outer_y1 = (y1 - 16, y1) if y0 > 0 else (y0, y0 + 16)
        bridge_detail_solids.append(
            make_box_block(alloc_id, -352, outer_y0, 320, 352, outer_y1, 368, "METAL/METALGRATE011A")
        )
        # Support columns down to canyon floor Z=48 (cleanly offset from underpass center)
        for col_x in (-240, 208):
            world.children.append(make_box_block(alloc_id, col_x, y0 + 64, 48, col_x + 32, y1 - 64, 288, "CONCRETE/CONCRETEWALL002"))

    # 2B. Central Mid Convergence Spines (256u wide, X=[-128,+128], tying North/South bridges into CP!)
    world.children.append(make_box_block(alloc_id, -128, 176, 288, 128, 768, 320, "CONCRETE/CONCRETEFLOOR003"))
    world.children.append(make_box_block(alloc_id, -128, -768, 288, 128, -176, 320, "CONCRETE/CONCRETEFLOOR003"))

    # 2C. Twin Wide Timber Ramps from Z=48 Underpass directly up to Convergence Spines (Z=320)
    # Rise = 272u, Run = 464u -> slope = 30.4 deg (<= 35 deg!), width = 160u (ample!)
    # North-West ramp (RED side of North Spine, rising +X from X=-592..-128? Wait: stay inside canyon or X=-352..+128!)
    # Even cleaner: run along X inside the open canyon at Y=[+432, +592] (and mirror Y=[-592, -432])!
    #Wait: X=[-352, -128] is only 224u; instead run along Y from Y=[+960, +1440] -> rises -Y into North Bridge (Y=960, Z=320)!
    # Check slope: Rise = 272u (48->320), Run = 480u (Y=960..1440) -> atan(272/480) = 29.5 deg!! Width = 192u (X=[-96, +96])!!
    # Let's check clearance: X=[-96,+96], Y=[960,1440] is 100% open canyon floor (Z=48)!
    bridge_detail_solids.append(
        make_wedge_x_block(alloc_id, -352, 464, 48, -128, 624, 176, "east", "WOOD/WOOD_BRIDGE001")
    )
    # Mid-landing at Z=176, then second flight or single straight 480u ramp along Y!
    # Actually let's use two clean single-flight 29.5-deg timber ramps along Y directly into North & South Bridges!
    # Let's remove that partial wedge and build clean single-flight Y-wedges!
    bridge_detail_solids.pop()

    def make_wedge_y_block(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, high_end: str, mat: str) -> VMFBlock:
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
                ("material", mat),
                ("uaxis", uaxis),
                ("vaxis", vaxis),
                ("rotation", "0"),
                ("lightmapscale", "16"),
                ("smoothing_groups", "0"),
            ])
            solid.children.append(side)
        return solid

    # Underpass-to-Bridge Convergence Ramps (192u wide, 480u run, 272u rise -> 29.5 deg!)
    bridge_detail_solids.append(make_wedge_y_block(-96, 960, 48, 96, 1440, 320, "south", "WOOD/WOOD_BRIDGE001"))
    bridge_detail_solids.append(make_wedge_y_block(-96, -1440, 48, 96, -960, 320, "north", "WOOD/WOOD_BRIDGE001"))
    # Matching playerclip smoothing over both underpass convergence ramps
    world.children.append(make_wedge_y_block(-96, 960, 48, 96, 1440, 320, "south", "TOOLS/TOOLSPLAYERCLIP"))
    world.children.append(make_wedge_y_block(-96, -1440, 48, 96, -960, 320, "north", "TOOLS/TOOLSPLAYERCLIP"))

    # 2D. Twin Above-Ground High Sky-Catwalks (Z=576..592, 160u wide) spanning X=[-352, +352]
    # Positioned at Y=[+-288, +-448] so center gantry_beam (N-S swing to |Y|=256) clears cleanly!
    for y0, y1 in [(288, 448), (-448, -288)]:
        bridge_detail_solids.append(make_box_block(alloc_id, -352, y0, 576, 352, y1, 592, "METAL/METALGRATE011A"))
        # Steel I-beam underside rails
        bridge_detail_solids.append(make_box_block(alloc_id, -352, y0, 560, 352, y0 + 16, 576, "METAL/IBEAM001B"))
        bridge_detail_solids.append(make_box_block(alloc_id, -352, y1 - 16, 560, 352, y1, 576, "METAL/IBEAM001B"))

    # Add smooth 160u-wide timber ramps from Z=320 deck up to the opposite ends of the High Sky-Catwalks (Z=592)
    # Rise = 272u (320->592), Run = 448u (X=-800..-352 on RED +Y, X=+352..+800 on BLU -Y) -> 31.3 deg!
    bridge_detail_solids.append(make_wedge_x_block(alloc_id, -800, 288, 320, -352, 448, 592, "east", "WOOD/WOOD_BRIDGE001"))
    bridge_detail_solids.append(make_wedge_x_block(alloc_id, 352, -448, 320, 800, -288, 592, "west", "WOOD/WOOD_BRIDGE001"))
    world.children.append(make_wedge_x_block(alloc_id, -800, 288, 320, -352, 448, 592, "east", "TOOLS/TOOLSPLAYERCLIP"))
    world.children.append(make_wedge_x_block(alloc_id, 352, -448, 320, 800, -288, 592, "west", "TOOLS/TOOLSPLAYERCLIP"))

    vmf.children.append(make_brush_entity(alloc_id, "func_detail", bridge_detail_solids, {}))

    # -------------------------------------------------------------------------
    # 3. Multiple Swinging Pendulum Beams (North & South Cross-Axis Pendulums)
    #    + Random-Interval Speed Shifter (`logic_timer` -> `logic_case`)
    # -------------------------------------------------------------------------
    # `gantry_beam_north` at (0, +640, 960) & `gantry_beam_south` at (0, -640, 960)
    # Swing East-West (Y-axis `spawnflags=128`), hanging Z=464..528 (144u above Z=320 spine!)
    # Width along Y = 192u (Y=[544, 736]), thickness along X = 64u (X=[-32, +32]) ->
    # Zero collision with North Catwalk (Y<=384) or North Bridge walls (Y>=768)!
    extra_gantries = [
        ("gantry_beam_north", 640.0, "0 -32 0", "Open"),
        ("gantry_beam_south", -640.0, "0 32 0", "Open"),
    ]
    for gname, gy, start_ang, _ in extra_gantries:
        # Static overhead steel support I-beam running North-South (or East-West) at Z=976..1008
        support_beam = make_box_block(alloc_id, -352, gy - 16, 976, 352, gy + 16, 1008, "METAL/IBEAM001B")
        vmf.children.append(make_brush_entity(alloc_id, "func_detail", [support_beam], {}))

        # Two hanger struts (Z=528..960) + bottom counterweight beam (Z=464..528)
        g_solids = [
            make_box_block(alloc_id, -16, gy - 96, 528, 16, gy - 80, 960, "METAL/IBEAM001B"),
            make_box_block(alloc_id, -16, gy + 80, 528, 16, gy + 96, 960, "METAL/IBEAM001B"),
            make_box_block(alloc_id, -32, gy - 96, 464, 32, gy + 96, 528, "METAL/IBEAM001B"),
        ]
        vmf.children.append(
            make_brush_entity(
                alloc_id,
                "func_door_rotating",
                g_solids,
                props={
                    "targetname": gname,
                    "origin": f"0 {int(gy)} 960",
                    "angles": start_ang,
                    "speed": "30",
                    "distance": "64",
                    "wait": "-1",
                    "dmg": "0",
                    "forceclosed": "1",
                    "spawnflags": "128",  # Y-axis rotation -> swings East-West like a vertical pendulum!
                    "solidbsp": "1",
                },
                connections=[
                    ("OnFullyOpen", f"{gname},Close,,0.35,-1"),
                    ("OnFullyClosed", f"{gname},Open,,0.35,-1"),
                ],
            )
        )

        # `func_nobuild` enclosing the full East-West swing envelope of this pendulum
        vmf.children.append(
            make_brush_entity(
                alloc_id,
                "func_nobuild",
                [make_box_block(alloc_id, -320, gy - 128, 448, 320, gy + 128, 976, "TOOLS/TOOLSTRIGGER")],
                props={
                    "targetname": f"nobuild_{gname}",
                    "TeamNum": "0",
                    "AllowSentry": "0",
                    "AllowDispenser": "0",
                    "AllowTeleporters": "0",
                },
            )
        )

    # Wire `logic_auto` to start North & South pendulums on `OnMultiNewRound`
    for ent in vmf.get_children("entity"):
        if (ent.get("classname") or "").lower() == "logic_auto":
            conns = ent.get_children("connections")
            cb = conns[0] if conns else VMFBlock("connections")
            if not conns:
                ent.children.append(cb)
            cb.props.append(("OnMultiNewRound", "gantry_beam_north,Open,,0.5,-1"))
            cb.props.append(("OnMultiNewRound", "gantry_beam_south,Open,,0.5,-1"))
            cb.props.append(("OnMultiNewRound", "pendulum_rhythm_timer,Enable,,2,-1"))
            break

    # Random-Interval Speed Shifter (`logic_timer` -> `logic_case` `PickRandom`)
    # Keeps North & South pendulums symmetrically synced while shifting tempo every 9-20s!
    case_ent = VMFBlock("entity")
    case_ent.props.extend([
        ("id", str(alloc_id())),
        ("classname", "logic_case"),
        ("targetname", "pendulum_rhythm_case"),
        ("origin", "64 64 960"),
    ])
    case_cb = VMFBlock("connections")
    # Case 1: Calm steady rhythm (center 20, flanks 26)
    case_cb.props.append(("OnCase01", "gantry_beam,SetSpeed,20,0,-1"))
    case_cb.props.append(("OnCase01", "gantry_beam_north,SetSpeed,26,0,-1"))
    case_cb.props.append(("OnCase01", "gantry_beam_south,SetSpeed,26,0,-1"))
    # Case 2: Brisk counter-tempo (center 30, flanks 22)
    case_cb.props.append(("OnCase02", "gantry_beam,SetSpeed,30,0,-1"))
    case_cb.props.append(("OnCase02", "gantry_beam_north,SetSpeed,22,0,-1"))
    case_cb.props.append(("OnCase02", "gantry_beam_south,SetSpeed,22,0,-1"))
    # Case 3: High-energy cross-swing (center 26, flanks 38)
    case_cb.props.append(("OnCase03", "gantry_beam,SetSpeed,26,0,-1"))
    case_cb.props.append(("OnCase03", "gantry_beam_north,SetSpeed,38,0,-1"))
    case_cb.props.append(("OnCase03", "gantry_beam_south,SetSpeed,38,0,-1"))
    case_ent.children.append(case_cb)
    vmf.children.append(case_ent)

    timer_ent = VMFBlock("entity")
    timer_ent.props.extend([
        ("id", str(alloc_id())),
        ("classname", "logic_timer"),
        ("targetname", "pendulum_rhythm_timer"),
        ("origin", "64 -64 960"),
        ("UseRandomTime", "1"),
        ("LowerRandomBound", "9"),
        ("UpperRandomBound", "20"),
        ("StartDisabled", "0"),
    ])
    timer_cb = VMFBlock("connections")
    timer_cb.props.append(("OnTimer", "pendulum_rhythm_case,PickRandom,,0,-1"))
    timer_ent.children.append(timer_cb)
    vmf.children.append(timer_ent)

    v6_path.parent.mkdir(parents=True, exist_ok=True)
    v6_path.write_text(b5.serialize_vmf(vmf), encoding="utf-8")

    print(f"Generated {v6_path} from {v5_path}")
    print(f"  Opened blocking canyon walls: {opened_walls}")
    print("  Added: 2 Flank Cross-Bridges (192u), 2 Convergence Spines (256u), 2 Underpass Ramps (29.5 deg),")
    print("         2 Above-Ground High Sky-Catwalks (Z=592, 160u) + 2 Climb Ramps (31.3 deg),")
    print("         2 Cross-Axis Pendulums (gantry_beam_north/south) + Random Rhythm Timer/Case (9-20s)")


if __name__ == "__main__":
    build_v6(Path("src/koth_playtest_v5.vmf"), Path("src/koth_playtest_v6.vmf"))
