#!/usr/bin/env python3
"""
Generator for `src/koth_playtest_v3.vmf` — Competitive TF2 KOTH Redesign.

Implements the `reports/koth_redesign_blueprint.md` specification:
- Strict 16-unit Hammer grid alignment.
- Exact 180-degree rotational symmetry around `cp_koth` (0, 0).
- Compressed competitive rollout (~3,214u door-to-CP XY -> ~3,600u path:
  Sol/Demo 6-8s, Scout ~9.0s, Medic ~11.2s).
- Two-tier Mid: Elevated CP (Z=320) + playable Underpass (Z=64) + 1,344u
  vertical skybox clearance (Z=1664).
- Signature Innovation: Twin-Arm Counterweight Swinging Gantry Beam
  (`func_door_rotating` pivoted at (0, 0, 528), 180-deg symmetric at all ticks,
  self-looping, zero crush damage, protected by `func_nobuild`).
- Staggered sightline baffles capping horizontal mid sightlines <= 1,500u.
- Proper KOTH respawn wave I/O (6s neutral, 8s holder, 4s attacker for both teams),
  team-specific `func_regenerate`, `func_areaportal` in chokes, `func_detail` on
  all interior ramps/angled geometry, `TOOLS/TOOLSPLAYERCLIP` on all ramps/steps,
  `func_nobuild` on all spawn exits + gantry + high ledges, and full lighting/env
  entities (`light_environment`, `env_tonemap_controller`, `shadow_control`, `env_cubemap`).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

Vec3 = Tuple[float, float, float]


# ---------------------------------------------------------------------------
# Vector & VMF Builder Helpers
# ---------------------------------------------------------------------------

def vsub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vcross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def vdot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def fmt_num(v: float) -> str:
    if abs(v - round(v)) < 1e-4:
        return str(int(round(v)))
    return f"{v:.3f}".rstrip("0").rstrip(".")


def uv_axes_for_normal(n: Vec3) -> Tuple[str, str]:
    ax, ay, az = abs(n[0]), abs(n[1]), abs(n[2])
    if az >= ax and az >= ay:
        return ("[1 0 0 0] 0.25", "[0 -1 0 0] 0.25")
    if ax >= ay:
        return ("[0 1 0 0] 0.25", "[0 0 -1 0] 0.25")
    return ("[1 0 0 0] 0.25", "[0 0 -1 0] 0.25")


class VMFBuilder:
    def __init__(self) -> None:
        self._next_id = 1
        self.world_solids: List[str] = []
        self.entities: List[str] = []

    def alloc_id(self) -> int:
        i = self._next_id
        self._next_id += 1
        return i

    def _side_block(self, p1: Vec3, p2: Vec3, p3: Vec3, material: str, centroid: Vec3) -> str:
        # Ensure (p2 - p1) x (p3 - p1) points INWARD toward centroid
        n_in = vcross(vsub(p2, p1), vsub(p3, p1))
        if vdot(n_in, vsub(centroid, p1)) < 0:
            p2, p3 = p3, p2
            n_in = vcross(vsub(p2, p1), vsub(p3, p1))

        uaxis, vaxis = uv_axes_for_normal(n_in)
        sid = self.alloc_id()
        plane_str = (
            f"({fmt_num(p1[0])} {fmt_num(p1[1])} {fmt_num(p1[2])}) "
            f"({fmt_num(p2[0])} {fmt_num(p2[1])} {fmt_num(p2[2])}) "
            f"({fmt_num(p3[0])} {fmt_num(p3[1])} {fmt_num(p3[2])})"
        )
        return (
            f"\t\tside\n"
            f"\t\t{{\n"
            f'\t\t\t"id" "{sid}"\n'
            f'\t\t\t"plane" "{plane_str}"\n'
            f'\t\t\t"material" "{material}"\n'
            f'\t\t\t"uaxis" "{uaxis}"\n'
            f'\t\t\t"vaxis" "{vaxis}"\n'
            f'\t\t\t"rotation" "0"\n'
            f'\t\t\t"lightmapscale" "16"\n'
            f'\t\t\t"smoothing_groups" "0"\n'
            f"\t\t}}"
        )

    def make_box(
        self,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        material: str = "DEV/DEV_MEASUREGENERIC01B",
        face_mats: Optional[Dict[str, str]] = None,
    ) -> str:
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
        sid = self.alloc_id()
        sides_txt = "\n".join(
            self._side_block(p1, p2, p3, fm.get(fname, material), c)
            for fname, p1, p2, p3 in faces
        )
        return f"\tsolid\n\t{{\n\t\t\"id\" \"{sid}\"\n{sides_txt}\n\t}}"

    def make_wedge_x(
        self,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        high_end: str = "east",
        material: str = "DEV/DEV_MEASUREGENERIC01B",
    ) -> str:
        """5-face ramp rising along X toward `high_end` ('east' = x1 high, 'west' = x0 high)."""
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        if high_end == "east":
            # Low at x0 (z0), high at x1 (z1)
            c = (x0 + 0.67 * (x1 - x0), 0.5 * (y0 + y1), z0 + 0.33 * (z1 - z0))
            faces = [
                ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),  # bottom
                ((x1, y0, z1), (x1, y1, z1), (x1, y1, z0)),  # east vertical
                ((x0, y1, z0), (x1, y1, z1), (x1, y1, z0)),  # north
                ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1)),  # south
                ((x0, y0, z0), (x0, y1, z0), (x1, y1, z1)),  # slope
            ]
        else:
            # High at x0 (z1), low at x1 (z0)
            c = (x0 + 0.33 * (x1 - x0), 0.5 * (y0 + y1), z0 + 0.33 * (z1 - z0))
            faces = [
                ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),  # bottom
                ((x0, y1, z1), (x0, y0, z1), (x0, y0, z0)),  # west vertical
                ((x0, y1, z1), (x1, y1, z0), (x0, y1, z0)),  # north
                ((x0, y0, z0), (x1, y0, z0), (x0, y0, z1)),  # south
                ((x0, y1, z1), (x0, y0, z1), (x1, y0, z0)),  # slope
            ]
        sid = self.alloc_id()
        sides_txt = "\n".join(self._side_block(p1, p2, p3, material, c) for p1, p2, p3 in faces)
        return f"\tsolid\n\t{{\n\t\t\"id\" \"{sid}\"\n{sides_txt}\n\t}}"

    def make_wedge_y(
        self,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        high_end: str = "north",
        material: str = "DEV/DEV_MEASUREGENERIC01B",
    ) -> str:
        """5-face ramp rising along Y toward `high_end` ('north' = y1 high, 'south' = y0 high)."""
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
                ((x0, y0, z0), (x0, y1, z1), (x0, y1, z0)),  # west
                ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1)),  # east
                ((x0, y0, z0), (x1, y0, z0), (x1, y1, z1)),  # slope
            ]
        else:
            c = (0.5 * (x0 + x1), y0 + 0.33 * (y1 - y0), z0 + 0.33 * (z1 - z0))
            faces = [
                ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)),  # bottom
                ((x0, y0, z1), (x1, y0, z1), (x1, y0, z0)),  # south vertical
                ((x0, y0, z1), (x0, y1, z0), (x0, y0, z0)),  # west
                ((x1, y0, z0), (x1, y1, z0), (x1, y0, z1)),  # east
                ((x0, y0, z1), (x1, y0, z1), (x1, y1, z0)),  # slope
            ]
        sid = self.alloc_id()
        sides_txt = "\n".join(self._side_block(p1, p2, p3, material, c) for p1, p2, p3 in faces)
        return f"\tsolid\n\t{{\n\t\t\"id\" \"{sid}\"\n{sides_txt}\n\t}}"

    def make_angled_wall_45(
        self,
        cx: float, cy: float, z0: float, z1: float,
        length: float, thickness: float, angle_deg: float,
        material: str = "DEV/DEV_MEASUREWALL01A",
    ) -> str:
        """6-face box rotated by `angle_deg` around Z, centered at (cx, cy)."""
        rad = math.radians(angle_deg)
        ux, uy = math.cos(rad), math.sin(rad)
        vx, vy = -uy, ux
        hl, ht = 0.5 * length, 0.5 * thickness

        def pt(lu: float, lv: float, z: float) -> Vec3:
            return (cx + lu * ux + lv * vx, cy + lu * uy + lv * vy, z)

        c = (cx, cy, 0.5 * (z0 + z1))
        faces = [
            (pt(-hl, ht, z1), pt(hl, ht, z1), pt(hl, -ht, z1)),   # top
            (pt(-hl, -ht, z0), pt(hl, -ht, z0), pt(hl, ht, z0)),  # bottom
            (pt(-hl, ht, z1), pt(-hl, -ht, z1), pt(-hl, -ht, z0)),  # -u
            (pt(hl, -ht, z1), pt(hl, ht, z1), pt(hl, ht, z0)),      # +u
            (pt(hl, ht, z1), pt(-hl, ht, z1), pt(-hl, ht, z0)),     # +v
            (pt(-hl, -ht, z1), pt(hl, -ht, z1), pt(hl, -ht, z0)),   # -v
        ]
        sid = self.alloc_id()
        sides_txt = "\n".join(self._side_block(p1, p2, p3, material, c) for p1, p2, p3 in faces)
        return f"\tsolid\n\t{{\n\t\t\"id\" \"{sid}\"\n{sides_txt}\n\t}}"

    def add_world_box(
        self,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        material: str = "DEV/DEV_MEASUREGENERIC01B",
        face_mats: Optional[Dict[str, str]] = None,
    ) -> None:
        self.world_solids.append(self.make_box(x0, y0, z0, x1, y1, z1, material, face_mats))

    def add_world_box_sym(
        self,
        x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float,
        red_mat: str, blu_mat: str,
    ) -> None:
        """Add a box on RED side and its exact 180-degree rotational mirror on BLU side."""
        self.add_world_box(x0, y0, z0, x1, y1, z1, red_mat)
        self.add_world_box(-x1, -y1, z0, -x0, -y0, z1, blu_mat)

    def add_point_entity(
        self,
        classname: str,
        origin: Vec3,
        props: Optional[Dict[str, str]] = None,
        connections: Optional[List[Tuple[str, str]]] = None,
    ) -> int:
        eid = self.alloc_id()
        lines = [
            "entity",
            "{",
            f'\t"id" "{eid}"',
            f'\t"classname" "{classname}"',
            f'\t"origin" "{fmt_num(origin[0])} {fmt_num(origin[1])} {fmt_num(origin[2])}"',
        ]
        for k, v in (props or {}).items():
            lines.append(f'\t"{k}" "{v}"')
        if connections:
            lines.append("\tconnections")
            lines.append("\t{")
            for out_name, val in connections:
                lines.append(f'\t\t"{out_name}" "{val}"')
            lines.append("\t}")
        lines.append("}")
        self.entities.append("\n".join(lines))
        return eid

    def add_brush_entity(
        self,
        classname: str,
        solids: Sequence[str],
        props: Optional[Dict[str, str]] = None,
        connections: Optional[List[Tuple[str, str]]] = None,
    ) -> int:
        eid = self.alloc_id()
        lines = [
            "entity",
            "{",
            f'\t"id" "{eid}"',
            f'\t"classname" "{classname}"',
        ]
        for k, v in (props or {}).items():
            lines.append(f'\t"{k}" "{v}"')
        if connections:
            lines.append("\tconnections")
            lines.append("\t{")
            for out_name, val in connections:
                lines.append(f'\t\t"{out_name}" "{val}"')
            lines.append("\t}")
        lines.extend(solids)
        lines.append("}")
        self.entities.append("\n".join(lines))
        return eid

    def render(self, skyname: str = "sky_hydro_01") -> str:
        wid = self.alloc_id()
        world_solids_txt = "\n".join(self.world_solids)
        ents_txt = "\n".join(self.entities)
        return (
            "versioninfo\n"
            "{\n"
            '\t"editorversion" "400"\n'
            '\t"editorbuild" "8864"\n'
            '\t"mapversion" "63"\n'
            '\t"formatversion" "100"\n'
            '\t"prefab" "0"\n'
            "}\n"
            "visgroups\n{\n}\n"
            "viewsettings\n"
            "{\n"
            '\t"bSnapToGrid" "1"\n'
            '\t"bShowGrid" "1"\n'
            '\t"bShowLogicalGrid" "0"\n'
            '\t"nGridSpacing" "16"\n'
            "}\n"
            "world\n"
            "{\n"
            f'\t"id" "{wid}"\n'
            '\t"mapversion" "63"\n'
            '\t"classname" "worldspawn"\n'
            f'\t"skyname" "{skyname}"\n'
            '\t"maxpropscreenwidth" "-1"\n'
            '\t"detailvbsp" "detail.vbsp"\n'
            '\t"detailmaterial" "detail/detailsprites"\n'
            f"{world_solids_txt}\n"
            "}\n"
            f"{ents_txt}\n"
            "cameras\n{\n\t\"activecamera\" \"-1\"\n}\n"
            "cordon\n{\n\t\"mins\" \"(-1024 -1024 -1024)\"\n\t\"maxs\" \"(1024 1024 1024)\"\n\t\"active\" \"0\"\n}\n"
        )


# ---------------------------------------------------------------------------
# Map Construction (`koth_playtest_v3`)
# ---------------------------------------------------------------------------

RED_WALL = "DEV/DEV_MEASUREWALL01D"
BLU_WALL = "DEV/DEV_MEASUREWALL01A"
NEUTRAL_FLOOR = "DEV/DEV_MEASUREGENERIC01B"
RED_FLOOR = "DEV/DEV_MEASUREGENERIC01"
BLU_FLOOR = "DEV/DEV_MEASUREGENERIC01B"
SKYBOX = "TOOLS/TOOLSSKYBOX"
PLAYERCLIP = "TOOLS/TOOLSPLAYERCLIP"
TRIGGER = "TOOLS/TOOLSTRIGGER"
AREAPORTAL = "TOOLS/TOOLSAREAPORTAL"
NODRAW = "TOOLS/TOOLSNODRAW"
METAL_BEAM = "METAL/IBEAM001B"


def build_koth_playtest_v3(out_path: Path) -> None:
    b = VMFBuilder()

    # -------------------------------------------------------------------------
    # 1. SEALING OUTER WORLD SHELL (16u-snapped, leak-proof)
    # Playable interior: X=[-3776, 3776], Y=[-1536, 1536], Z=[64, 1664]
    # -------------------------------------------------------------------------
    # Bottom floor slab (Z=-64..64)
    b.add_world_box(-3840, -1600, -64, 3840, 1600, 64, NEUTRAL_FLOOR)
    # Top skybox ceiling (Z=1664..1728) -> 1,344u above CP floor (Z=320)!
    b.add_world_box(-3840, -1600, 1664, 3840, 1600, 1728, SKYBOX)
    # Perimeter sealing skybox/walls
    b.add_world_box(-3840, -1600, 64, -3776, 1600, 1664, SKYBOX)  # West
    b.add_world_box(3776, -1600, 64, 3840, 1600, 1664, SKYBOX)    # East
    b.add_world_box(-3776, 1536, 64, 3776, 1600, 1664, SKYBOX)    # North
    b.add_world_box(-3776, -1600, 64, 3776, -1536, 1664, SKYBOX)  # South

    # -------------------------------------------------------------------------
    # 2. TWO-TIER MID ARENA (Elevated CP at Z=320 + Playable Underpass at Z=64)
    # -------------------------------------------------------------------------
    # Central CP platform slab (384x384, Z=288..320)
    b.add_world_box(-192, -192, 288, 192, 192, 320, NEUTRAL_FLOOR)
    # Four corner support columns beneath CP platform (Z=64..288)
    for sx in (-160, 128):
        for sy in (-160, 128):
            b.add_world_box(sx, sy, 64, sx + 32, sy + 32, 288, NEUTRAL_FLOOR)

    # Mid deck bridges extending RED (-X) and BLU (+X) from CP (Z=288..320)
    # Leaves open underpass drop-down lanes on +Y and -Y
    b.add_world_box_sym(-1024, -256, 288, -192, 256, 320, RED_FLOOR, BLU_FLOOR)

    # Outer mid side-walkways along Y=+-1024..1536 (Z=64..320)
    b.add_world_box(-1024, 1024, 64, 1024, 1536, 320, NEUTRAL_FLOOR)
    b.add_world_box(-1024, -1536, 64, 1024, -1024, 320, NEUTRAL_FLOOR)

    # Mid perimeter walls (Z=320..768) capping North/South sightlines at Y=+-960
    b.add_world_box(-1088, 960, 320, 1088, 1024, 768, NEUTRAL_FLOOR)
    b.add_world_box(-1088, -1024, 320, 1088, -960, 768, NEUTRAL_FLOOR)

    # -------------------------------------------------------------------------
    # 3. YARD-TO-MID DIVIDER WALL (3 STAGGERED LANES) & MID SIGHTLINE BAFFLES
    # Separates Yard from Mid for clean VVIS + caps all mid sightlines <= 1,500u
    # -------------------------------------------------------------------------
    # Full-width Yard-to-Mid Divider Wall at X=[-1088, -1024] (and BLU mirror)
    # Three wide playable openings:
    #   Lane 1 (Main Bridge Choke): Y=[-192, 192], Z=320..512 (384u wide)
    #   Lane 2 (Flank House):       Y=[704, 896],  Z=320..480 (192u wide, areaportal)
    #   Lane 3 (Lower/Side Flank):  Y=[-896, -640], Z=320..512 (256u wide)
    b.add_world_box_sym(-1088, -1536, 320, -1024, -896, 768, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-1088, -640, 320, -1024, -192, 768, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-1088, 192, 320, -1024, 704, 768, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-1088, 896, 320, -1024, 1536, 768, RED_WALL, BLU_WALL)
    # Overhead lintels above Main Choke & Side Flank Choke
    b.add_world_box_sym(-1088, -192, 512, -1024, 192, 768, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-1088, -896, 512, -1024, -640, 768, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-1088, 704, 480, -1024, 896, 768, RED_WALL, BLU_WALL)

    # Staggered Yard Vestibule Baffles behind ALL 3 lanes (blocks yard-to-mid sniper lines)
    b.add_world_box_sym(-1344, -448, 320, -1280, 448, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-1344, -1024, 320, -1280, -512, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-1344, 576, 320, -1280, 1088, 640, RED_WALL, BLU_WALL)

    # Inner mid sightline-breaker pillars & bridge cover (Bagel/Ashville style, Z=64..576)
    # Breaks straight choke-to-choke & diagonal sniper lanes while keeping wide push lanes
    b.add_world_box_sym(-448, -224, 320, -384, 224, 512, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-640, -512, 64, -512, -192, 576, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-640, 192, 64, -512, 448, 576, RED_WALL, BLU_WALL)

    # -------------------------------------------------------------------------
    # 4. FLANK HOUSES ("CHINA") + `func_areaportal` CHOKES
    # RED Flank House: X=[-1024, -512], Y=[640, 960], floor Z=320, roof Z=576
    # -------------------------------------------------------------------------
    # Flank House floor (solid from Z=64..320)
    b.add_world_box_sym(-1024, 640, 64, -512, 960, 320, RED_FLOOR, BLU_FLOOR)
    # Flank House roof (Z=576..608)
    b.add_world_box_sym(-1024, 640, 576, -512, 960, 608, RED_WALL, BLU_WALL)
    # Flank House South wall (facing mid) with 192u doorway at X=[-832, -640]
    b.add_world_box_sym(-1024, 640, 320, -832, 672, 576, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-640, 640, 320, -512, 672, 576, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-832, 640, 480, -640, 672, 576, RED_WALL, BLU_WALL)  # lintel
    # Flank House East wall (facing mid) solid
    b.add_world_box_sym(-544, 672, 320, -512, 960, 576, RED_WALL, BLU_WALL)

    # `func_areaportal` inside both Flank House mid-facing doorways (exact 180° mirror)
    b.add_brush_entity(
        "func_areaportal",
        [b.make_box(-832, 648, 320, -640, 664, 480, AREAPORTAL)],
        {"portalversion": "1", "StartOpen": "1"},
    )
    b.add_brush_entity(
        "func_areaportal",
        [b.make_box(640, -664, 320, 832, -648, 480, AREAPORTAL)],
        {"portalversion": "1", "StartOpen": "1"},
    )

    # -------------------------------------------------------------------------
    # 5. YARDS & 45-DEGREE ANGLED SPAWN COURTYARDS
    # RED Yard floor: X=[-3776, -1024], Y=[-1536, 1536], Z=64..320 (main yard Z=320)
    # Spawn elevation Z=384 (smooth ramp down 64u into yard)
    # -------------------------------------------------------------------------
    b.add_world_box_sym(-3776, -1536, 64, -1024, 1536, 320, RED_FLOOR, BLU_FLOOR)

    # Raised spawn courtyard apron (Z=320..384)
    b.add_world_box_sym(-3776, 384, 320, -2752, 1536, 384, RED_FLOOR, BLU_FLOOR)

    # RED Spawn Room structure: X=[-3568, -3184], Y=[512, 1280], floor Z=384, ceiling Z=640
    # Back wall (-X), side walls (+Y, -Y), roof
    b.add_world_box_sym(-3600, 480, 384, -3568, 1312, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-3568, 1280, 384, -3152, 1312, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-3568, 480, 384, -3152, 512, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-3600, 480, 640, -3152, 1312, 672, RED_WALL, BLU_WALL)
    # Front wall at X=-3184..-3152 with 2 doorways: Y=[608, 800] and Y=[992, 1184], height Z=384..512
    b.add_world_box_sym(-3184, 512, 384, -3152, 608, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-3184, 800, 384, -3152, 992, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-3184, 1184, 384, -3152, 1280, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-3184, 608, 512, -3152, 800, 640, RED_WALL, BLU_WALL)
    b.add_world_box_sym(-3184, 992, 512, -3152, 1184, 640, RED_WALL, BLU_WALL)

    # Yard sightline divider building (breaks spawn-to-mid direct line, Z=320..640)
    b.add_world_box_sym(-2304, 128, 320, -2048, 768, 640, RED_WALL, BLU_WALL)

    # -------------------------------------------------------------------------
    # 6. `func_detail`: INTERIOR RAMPS, 45° COURTYARD BEVELS & TRIMS
    # (Zero angled/complex brushes left in worldspawn!)
    # -------------------------------------------------------------------------
    detail_solids: List[str] = []

    # 45-degree signature courtyard bevel walls (exact 180° mirror, inside func_detail)
    detail_solids.append(b.make_angled_wall_45(-2624, 1408, 384, 640, 384, 32, -45, RED_WALL))
    detail_solids.append(b.make_angled_wall_45(2624, -1408, 384, 640, 384, 32, -45, BLU_WALL))
    detail_solids.append(b.make_angled_wall_45(-2624, 384, 320, 576, 320, 32, 45, RED_WALL))
    detail_solids.append(b.make_angled_wall_45(2624, -384, 320, 576, 320, 32, 45, BLU_WALL))

    # Smooth ramps from Spawn Courtyard (Z=384) down to Main Yard (Z=320)
    detail_solids.append(b.make_wedge_x(-2752, 576, 320, -2560, 832, 384, "west", RED_FLOOR))
    detail_solids.append(b.make_wedge_x(2560, -832, 320, 2752, -576, 384, "east", BLU_FLOOR))
    detail_solids.append(b.make_wedge_x(-2752, 960, 320, -2560, 1216, 384, "west", RED_FLOOR))
    detail_solids.append(b.make_wedge_x(2560, -1216, 320, 2752, -960, 384, "east", BLU_FLOOR))

    # Wide ramps from Lower Mid Underpass (Z=64) up to Mid Deck (Z=320)
    detail_solids.append(b.make_wedge_y(-512, 256, 64, -256, 640, 320, "south", RED_FLOOR))
    detail_solids.append(b.make_wedge_y(256, -640, 64, 512, -256, 320, "north", BLU_FLOOR))
    # Secondary underpass-to-flank ramps (Z=64 -> Z=320)
    detail_solids.append(b.make_wedge_y(-192, -1024, 64, 64, -640, 320, "south", NEUTRAL_FLOOR))
    detail_solids.append(b.make_wedge_y(-64, 640, 64, 192, 1024, 320, "north", NEUTRAL_FLOOR))

    b.add_brush_entity("func_detail", detail_solids)

    # -------------------------------------------------------------------------
    # 7. SYMMETRIC `TOOLS/TOOLSPLAYERCLIP` COVERAGE (Exact 180° mirrors)
    # -------------------------------------------------------------------------
    # Smooth playerclip overlays on all ramps + high roof clips to prevent exploits
    clip_boxes = [
        # Spawn apron ramp clips
        (-2752, 576, 320, -2560, 832, 384),
        (-2752, 960, 320, -2560, 1216, 384),
        # Underpass ramp clips
        (-512, 256, 64, -256, 640, 320),
        (-192, -1024, 64, 64, -640, 320),
        # High roof/pillar anti-perch clips
        (-640, -512, 576, -512, -192, 1664),
        (-640, 192, 576, -512, 448, 1664),
        (-1344, -448, 640, -1280, 448, 1664),
        (-1344, -1024, 640, -1280, -512, 1664),
        (-1344, 576, 640, -1280, 1088, 1664),
        (-2304, 128, 640, -2048, 768, 1664),
    ]
    for x0, y0, z0, x1, y1, z1 in clip_boxes:
        b.add_world_box(x0, y0, z0, x1, y1, z1, PLAYERCLIP)
        b.add_world_box(-x1, -y1, z0, -x0, -y0, z1, PLAYERCLIP)

    # -------------------------------------------------------------------------
    # 8. SIGNATURE INNOVATION: TWIN-ARM COUNTERWEIGHT SWINGING GANTRY BEAM
    # Pivoted at exact center (0, 0, 528), 180° symmetric at every tick!
    # Built with `func_door_rotating` (zero crush dmg, self-looping).
    # -------------------------------------------------------------------------
    gantry_solids = [
        # Main twin-arm horizontal catwalk beam (704u span along X, 64u wide, Z=512..544)
        b.make_box(-352, -32, 512, 352, 32, 544, METAL_BEAM),
        # Symmetric counterweight sightline baffles hanging from each tip (Z=416..512)
        b.make_box(-352, -48, 416, -288, 48, 512, RED_WALL),
        b.make_box(288, -48, 416, 352, 48, 512, BLU_WALL),
        # Central pivot hub housing (Z=496..576)
        b.make_box(-48, -48, 496, 48, 48, 576, METAL_BEAM),
    ]
    b.add_brush_entity(
        "func_door_rotating",
        gantry_solids,
        props={
            "targetname": "gantry_beam",
            "origin": "0 0 528",
            "speed": "18",
            "distance": "90",
            "wait": "-1",
            "dmg": "0",
            "forceclosed": "1",
            "spawnflags": "32",  # Toggle / non-touch
            "solidbsp": "1",
            "angles": "0 0 0",
        },
        connections=[
            ("OnFullyOpen", "gantry_beam,Close,,0.5,-1"),
            ("OnFullyClosed", "gantry_beam,Open,,0.5,-1"),
        ],
    )

    # `func_nobuild` over the entire swinging gantry sweep zone (no sentry exploits!)
    b.add_brush_entity(
        "func_nobuild",
        [b.make_box(-416, -416, 400, 416, 416, 640, TRIGGER)],
        {
            "targetname": "nobuild_gantry",
            "TeamNum": "0",
            "AllowSentry": "0",
            "AllowDispenser": "0",
            "AllowTeleporters": "0",
        },
    )

    # -------------------------------------------------------------------------
    # 9. CORE KOTH ENTITIES, SPAWNS, DOORS, RESUPPLY & NOBUILD
    # -------------------------------------------------------------------------
    b.add_point_entity("tf_gamerules", (0, 0, 704), {"targetname": "koth_gamerules"})
    b.add_point_entity(
        "tf_logic_koth",
        (0, 64, 704),
        {"timer_length": "180", "unlock_point": "30"},
    )
    b.add_point_entity(
        "team_control_point_master",
        (0, -64, 704),
        {"targetname": "cp_master", "cpm_restrict_team_cap_win": "0"},
    )
    b.add_point_entity(
        "team_control_point",
        (0, 0, 320),
        {
            "targetname": "cp_koth",
            "point_printname": "The Pendulum",
            "point_default_owner": "0",
            "point_index": "0",
            "point_group": "0",
        },
    )
    # `trigger_capture_area` with FIXED, VALID KOTH respawn wave I/O (8s holder / 4s attacker)!
    b.add_brush_entity(
        "trigger_capture_area",
        [b.make_box(-144, -144, 320, 144, 144, 544, TRIGGER)],
        props={
            "area_cap_point": "cp_koth",
            "area_time_to_cap": "12",
            "team_cancap_2": "1",
            "team_cancap_3": "1",
            "team_numcap_2": "1",
            "team_numcap_3": "1",
            "team_spawn_2": "0",
            "team_spawn_3": "0",
            "team_startcap_2": "1",
            "team_startcap_3": "1",
        },
        connections=[
            ("OnCapTeam1", "koth_gamerules,SetRedKothClockActive,,0,-1"),
            ("OnCapTeam1", "koth_gamerules,SetRedTeamRespawnWaveTime,8,0,-1"),
            ("OnCapTeam1", "koth_gamerules,SetBlueTeamRespawnWaveTime,4,0,-1"),
            ("OnCapTeam2", "koth_gamerules,SetBlueKothClockActive,,0,-1"),
            ("OnCapTeam2", "koth_gamerules,SetBlueTeamRespawnWaveTime,8,0,-1"),
            ("OnCapTeam2", "koth_gamerules,SetRedTeamRespawnWaveTime,4,0,-1"),
        ],
    )

    # `logic_auto`: spawnflags=0 so OnMultiNewRound persists across KOTH round restarts!
    b.add_point_entity(
        "logic_auto",
        (64, 0, 704),
        {"spawnflags": "0"},
        connections=[
            ("OnMultiNewRound", "koth_gamerules,SetRedTeamRespawnWaveTime,6,0,-1"),
            ("OnMultiNewRound", "koth_gamerules,SetBlueTeamRespawnWaveTime,6,0,-1"),
            ("OnMultiNewRound", "gantry_beam,Open,,1,-1"),
            ("OnMapSpawn", "tonemap_global,SetAutoExposureMin,0.5,0,-1"),
            ("OnMapSpawn", "tonemap_global,SetAutoExposureMax,1.5,0,-1"),
            ("OnMapSpawn", "tonemap_global,SetBloomScale,0.3,0,-1"),
        ],
    )

    # Respawn rooms, team filters, resupply lockers, doors, visualizers, nobuilds
    for team_name, team_num, sign, yaw in [("red", "2", 1, "0"), ("blue", "3", -1, "180")]:
        x_min, x_max = (-3568, -3184) if sign == 1 else (3184, 3568)
        y_min, y_max = (512, 1280) if sign == 1 else (-1280, -512)
        rr_name = f"respawn_{team_name}"
        flt_name = f"filter_{team_name}"

        b.add_point_entity(
            "filter_activator_tfteam",
            (sign * -3376, sign * 896, 576),
            {"targetname": flt_name, "TeamNum": team_num},
        )
        b.add_brush_entity(
            "func_respawnroom",
            [b.make_box(x_min, y_min, 384, x_max, y_max, 640, TRIGGER)],
            {"targetname": rr_name, "TeamNum": team_num},
        )
        # Resupply trigger (`func_regenerate`) with CORRECT TeamNum!
        rx0, rx1 = (-3536, -3472) if sign == 1 else (3472, 3536)
        ry0, ry1 = (832, 960) if sign == 1 else (-960, -832)
        b.add_brush_entity(
            "func_regenerate",
            [b.make_box(rx0, ry0, 384, rx1, ry1, 512, TRIGGER)],
            {"targetname": f"resupply_{team_name}", "TeamNum": team_num},
        )

        # 16 Spawns in exact 4x4 16u-snapped grid (180° rotational mirrors)
        for ix in range(4):
            for iy in range(4):
                sx = sign * (-3504 + ix * 80)
                sy = sign * (656 + iy * 160)
                b.add_point_entity(
                    "info_player_teamspawn",
                    (sx, sy, 384),
                    {"TeamNum": team_num, "angles": f"0 {yaw} 0", "StartDisabled": "0"},
                )

        # 2 Spawn Doors + Visualizers + Trigger Multiples + `func_nobuild` on every exit
        door_ys = [(608, 800, "1"), (992, 1184, "2")]
        for dy0, dy1, idx_s in door_ys:
            dx0, dx1 = (-3184, -3152) if sign == 1 else (3152, 3184)
            y0_d, y1_d = (dy0, dy1) if sign == 1 else (-dy1, -dy0)
            dname = f"{team_name}_door{idx_s}"

            b.add_brush_entity(
                "func_door",
                [b.make_box(dx0, y0_d, 384, dx1, y1_d, 512, RED_WALL if sign == 1 else BLU_WALL)],
                {
                    "targetname": dname,
                    "movedir": "-90 0 0",
                    "speed": "400",
                    "wait": "1",
                    "spawnflags": "0",
                },
            )
            b.add_brush_entity(
                "func_respawnroomvisualizer",
                [b.make_box(dx0, y0_d, 384, dx1, y1_d, 512, NODRAW)],
                {"respawnroomname": rr_name, "solid_to_enemies": "1"},
            )
            # Trigger volume opening the door for matching team
            tx0, tx1 = (-3248, -3088) if sign == 1 else (3088, 3248)
            b.add_brush_entity(
                "trigger_multiple",
                [b.make_box(tx0, y0_d - 16, 384, tx1, y1_d + 16, 512, TRIGGER)],
                {"filtername": flt_name, "wait": "0.1", "spawnflags": "1"},
                connections=[
                    ("OnStartTouchAll", f"{dname},Open,,0,-1"),
                    ("OnEndTouchAll", f"{dname},Close,,0,-1"),
                ],
            )
            # `func_nobuild` covering each spawn exit + apron
            b.add_brush_entity(
                "func_nobuild",
                [b.make_box(tx0, y0_d - 32, 384, tx1, y1_d + 32, 544, TRIGGER)],
                {
                    "targetname": f"nobuild_{dname}",
                    "TeamNum": "0",
                    "AllowSentry": "0",
                    "AllowDispenser": "0",
                    "AllowTeleporters": "0",
                },
            )

    # Additional `func_nobuild` under CP bridge & Flank House roofs (no cheese sentries)
    b.add_brush_entity(
        "func_nobuild",
        [b.make_box(-192, -192, 64, 192, 192, 288, TRIGGER)],
        {"targetname": "nobuild_under_cp", "TeamNum": "0", "AllowSentry": "0", "AllowDispenser": "0", "AllowTeleporters": "0"},
    )
    for sign in (1, -1):
        fx0, fx1 = (-1024, -512) if sign == 1 else (512, 1024)
        fy0, fy1 = (640, 1280) if sign == 1 else (-1280, -640)
        b.add_brush_entity(
            "func_nobuild",
            [b.make_box(fx0, fy0, 608, fx1, fy1, 768, TRIGGER)],
            {"targetname": f"nobuild_flank_roof_{'red' if sign == 1 else 'blu'}", "TeamNum": "0", "AllowSentry": "0", "AllowDispenser": "0", "AllowTeleporters": "0"},
        )

    # -------------------------------------------------------------------------
    # 10. COMPETITIVE PICKUPS (14 total — Exact 180° Symmetry, Zero Full on CP)
    # -------------------------------------------------------------------------
    pickup_pairs = [
        # Forward hold (Flank House): Small HP + Medium Ammo
        ("item_healthkit_small", (-768, 832, 320)),
        ("item_ammopack_medium", (-768, 704, 320)),
        # Lower Mid flank pockets: Small HP + Small Ammo
        ("item_healthkit_small", (-448, -448, 64)),
        ("item_ammopack_small", (-576, -448, 64)),
        # Mid-Yard connector: Medium HP + Medium Ammo
        ("item_healthkit_medium", (-1408, 384, 320)),
        ("item_ammopack_medium", (-1408, 256, 320)),
        # Deep flank (off-point): Full Ammo
        ("item_ammopack_full", (-1792, -768, 320)),
    ]
    for cn, (px, py, pz) in pickup_pairs:
        b.add_point_entity(cn, (px, py, pz))
        b.add_point_entity(cn, (-px, -py, pz))

    # -------------------------------------------------------------------------
    # 11. LIGHTING & ENVIRONMENT (Complete HDR + Cubemap Setup)
    # -------------------------------------------------------------------------
    b.add_point_entity(
        "light_environment",
        (0, 0, 1408),
        {
            "angles": "0 51 0",
            "pitch": "-37",
            "_light": "244 215 193 750",
            "_ambient": "156 178 255 250",
            "SunSpreadAngle": "2",
        },
    )
    b.add_point_entity("env_tonemap_controller", (64, 64, 1408), {"targetname": "tonemap_global"})
    b.add_point_entity(
        "shadow_control",
        (-64, 64, 1408),
        {"angles": "37 51 0", "color": "128 128 128", "distance": "75", "disableallshadows": "0"},
    )
    # Interior lights for Spawn Rooms, Flank Houses, and Underpass
    light_pts = [
        (0, 0, 224, "255 245 220 300"),       # Underpass center
        (-3328, 896, 592, "255 220 200 350"),  # RED spawn
        (3328, -896, 592, "200 220 255 350"),  # BLU spawn
        (-768, 960, 528, "255 235 210 300"),   # RED Flank House
        (768, -960, 528, "210 235 255 300"),   # BLU Flank House
    ]
    for lx, ly, lz, col in light_pts:
        b.add_point_entity("light", (lx, ly, lz), {"_light": col})

    # `env_cubemap` grid (9 cubemaps covering CP, underpass, flank houses, yards, spawns)
    cubemap_pts = [
        (0, 0, 384),
        (0, 0, 128),
        (-768, 832, 384),
        (768, -832, 384),
        (-1600, 0, 384),
        (1600, 0, 384),
        (-2560, 896, 448),
        (2560, -896, 448),
        (0, 768, 384),
    ]
    for cx, cy, cz in cubemap_pts:
        b.add_point_entity("env_cubemap", (cx, cy, cz), {"cubemapsize": "0"})

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(b.render(), encoding="utf-8")
    print(f"Generated {out_path} ({len(b.world_solids)} world solids, {len(b.entities)} entities)")


if __name__ == "__main__":
    build_koth_playtest_v3(Path("src/koth_playtest_v3.vmf"))
