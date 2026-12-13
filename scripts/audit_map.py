#!/usr/bin/env python3
"""
TF2 KOTH Map Auditor (`audit_map.py`)
Parses a Source Engine VMF file and PRT1 portal file to generate a structured
Markdown audit report covering:
  1. Core KOTH Entities & Balance
  2. Pickups & Cover (Health/Ammo Symmetry & Mid-Fight Sustain)
  3. Optimization & Visleafs (PRT1 + World vs func_detail Brush Analysis)
  4. Lighting & Environment
"""

from __future__ import annotations

import argparse
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# VMF KeyValues Brace Parser
# ---------------------------------------------------------------------------

@dataclass
class VMFBlock:
    name: str
    props: List[Tuple[str, str]] = field(default_factory=list)
    children: List["VMFBlock"] = field(default_factory=list)

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        kl = key.lower()
        for k, v in self.props:
            if k.lower() == kl:
                return v
        return default

    def get_all(self, key: str) -> List[str]:
        kl = key.lower()
        return [v for k, v in self.props if k.lower() == kl]

    def get_children(self, name: str) -> List["VMFBlock"]:
        nl = name.lower()
        return [c for c in self.children if c.name.lower() == nl]

    def props_dict(self) -> Dict[str, str]:
        return {k.lower(): v for k, v in self.props}


_TOKEN_RE = re.compile(
    r'"((?:[^"\\]|\\.)*)"'   # quoted string
    r'|(\{|\})'              # braces
    r'|//[^\n]*'             # line comment
    r'|([^\s\{\}"]+)'        # bare word
)


def parse_vmf(path: Path) -> VMFBlock:
    """Parse a VMF file into a tree of VMFBlock nodes."""
    text = path.read_text(encoding="utf-8", errors="replace")
    root = VMFBlock(name="root")
    stack: List[VMFBlock] = [root]

    tokens: List[Tuple[str, str]] = []  # (kind, value) where kind in {'str','brace','word'}
    for m in _TOKEN_RE.finditer(text):
        if m.group(1) is not None:
            tokens.append(("str", m.group(1)))
        elif m.group(2) is not None:
            tokens.append(("brace", m.group(2)))
        elif m.group(3) is not None:
            tokens.append(("word", m.group(3)))

    i = 0
    n = len(tokens)
    while i < n:
        kind, val = tokens[i]
        if kind == "brace" and val == "}":
            if len(stack) > 1:
                stack.pop()
            i += 1
        elif i + 1 < n and tokens[i + 1] == ("brace", "{"):
            blk = VMFBlock(name=val)
            stack[-1].children.append(blk)
            stack.append(blk)
            i += 2
        elif i + 1 < n and tokens[i + 1][0] in ("str", "word"):
            stack[-1].props.append((val, tokens[i + 1][1]))
            i += 2
        else:
            i += 1

    return root


# ---------------------------------------------------------------------------
# Geometry Utilities
# ---------------------------------------------------------------------------

Vec3 = Tuple[float, float, float]

_PLANE_RE = re.compile(
    r"\(\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+"
    r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+"
    r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*\)"
)


def parse_vec3(s: Optional[str]) -> Optional[Vec3]:
    if not s:
        return None
    parts = s.strip().split()
    if len(parts) < 3:
        return None
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError:
        return None


def vsub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vdot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vcross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def vlen(a: Vec3) -> float:
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def vnorm(a: Vec3) -> Vec3:
    l = vlen(a)
    if l < 1e-9:
        return (0.0, 0.0, 0.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def dist3d(a: Vec3, b: Vec3) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def dist2d(a: Vec3, b: Vec3) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def det3(
    a0: float, a1: float, a2: float,
    b0: float, b1: float, b2: float,
    c0: float, c1: float, c2: float,
) -> float:
    return (
        a0 * (b1 * c2 - b2 * c1)
        - a1 * (b0 * c2 - b2 * c0)
        + a2 * (b0 * c1 - b1 * c0)
    )


def intersect_3_planes(
    p1: Tuple[Vec3, float],
    p2: Tuple[Vec3, float],
    p3: Tuple[Vec3, float],
) -> Optional[Vec3]:
    """Solve n_i . x = d_i for 3 planes using Cramer's rule."""
    n1, d1 = p1
    n2, d2 = p2
    n3, d3 = p3
    D = det3(n1[0], n1[1], n1[2], n2[0], n2[1], n2[2], n3[0], n3[1], n3[2])
    if abs(D) < 1e-6:
        return None
    x = det3(d1, n1[1], n1[2], d2, n2[1], n2[2], d3, n3[1], n3[2]) / D
    y = det3(n1[0], d1, n1[2], n2[0], d2, n2[2], n3[0], d3, n3[2]) / D
    z = det3(n1[0], n1[1], d1, n2[0], n2[1], d2, n3[0], n3[1], d3) / D
    return (x, y, z)


def is_axis_aligned(normal: Vec3, tol: float = 0.999) -> bool:
    return max(abs(normal[0]), abs(normal[1]), abs(normal[2])) >= tol


@dataclass
class SolidInfo:
    solid_id: str
    side_count: int
    angled_sides: int
    has_disp: bool
    materials: List[str]
    bbox_min: Vec3
    bbox_max: Vec3

    @property
    def size(self) -> Vec3:
        return (
            self.bbox_max[0] - self.bbox_min[0],
            self.bbox_max[1] - self.bbox_min[1],
            self.bbox_max[2] - self.bbox_min[2],
        )

    @property
    def center(self) -> Vec3:
        return (
            0.5 * (self.bbox_min[0] + self.bbox_max[0]),
            0.5 * (self.bbox_min[1] + self.bbox_max[1]),
            0.5 * (self.bbox_min[2] + self.bbox_max[2]),
        )

    @property
    def volume(self) -> float:
        sx, sy, sz = self.size
        return max(0.0, sx * sy * sz)

    @property
    def primary_material(self) -> str:
        non_nodraw = [m for m in self.materials if "NODRAW" not in m.upper()]
        if non_nodraw:
            return Counter(non_nodraw).most_common(1)[0][0]
        return self.materials[0] if self.materials else "UNKNOWN"


NON_VIS_TOOL_PREFIXES = (
    "TOOLS/TOOLSCLIP",
    "TOOLS/TOOLSPLAYERCLIP",
    "TOOLS/TOOLSNPCCLIP",
    "TOOLS/TOOLSTRIGGER",
    "TOOLS/TOOLSSKIP",
    "TOOLS/TOOLSHINT",
    "TOOLS/TOOLSAREAPORTAL",
    "TOOLS/TOOLSBLOCKBULLETS",
    "TOOLS/TOOLSBLOCKLIGHT",
    "TOOLS/TOOLSBLOCKLOS",
    "TOOLS/TOOLSINVISIBLE",
    "TOOLS/TOOLSOCCLUDER",
    "TOOLS/TOOLSORIGIN",
    "TOOLS/TOOLSFOG",
)


def is_non_vis_tool_solid(materials: List[str]) -> bool:
    """Return True if all faces of the solid are non-vis-cutting tool textures."""
    if not materials:
        return False
    for m in materials:
        mu = m.upper()
        if mu == "TOOLS/TOOLSNODRAW":
            continue
        if not any(mu.startswith(p) for p in NON_VIS_TOOL_PREFIXES):
            return False
    # If all faces were literally NODRAW, it STILL cuts vis!
    if all(m.upper() == "TOOLS/TOOLSNODRAW" for m in materials):
        return False
    return True


def is_skybox_solid(materials: List[str]) -> bool:
    if not materials:
        return False
    return any("TOOLSSKYBOX" in m.upper() for m in materials)


def analyze_solid(solid_blk: VMFBlock) -> Optional[SolidInfo]:
    sides = solid_blk.get_children("side")
    if not sides:
        return None

    planes: List[Tuple[Vec3, float]] = []
    raw_pts: List[Vec3] = []
    materials: List[str] = []
    has_disp = False
    angled_sides = 0

    for s in sides:
        if s.get_children("dispinfo"):
            has_disp = True
        mat = s.get("material", "UNKNOWN") or "UNKNOWN"
        materials.append(mat)
        plane_str = s.get("plane", "") or ""
        pts = [
            (float(m.group(1)), float(m.group(2)), float(m.group(3)))
            for m in _PLANE_RE.finditer(plane_str)
        ]
        if len(pts) >= 3:
            raw_pts.extend(pts[:3])
            # VMF plane points are clockwise when viewed from outside.
            # (p2 - p1) x (p3 - p1) points INWARD in right-handed coords.
            n_in = vnorm(vcross(vsub(pts[1], pts[0]), vsub(pts[2], pts[0])))
            if vlen(n_in) > 0.5:
                d = vdot(n_in, pts[0])
                planes.append((n_in, d))
                if not is_axis_aligned(n_in):
                    angled_sides += 1

    # Compute exact convex vertices via 3-plane intersections (cap for huge solids)
    verts: List[Vec3] = []
    num_p = len(planes)
    if 4 <= num_p <= 24:
        eps = 0.05
        for i in range(num_p):
            for j in range(i + 1, num_p):
                for k in range(j + 1, num_p):
                    pt = intersect_3_planes(planes[i], planes[j], planes[k])
                    if pt is None:
                        continue
                    # Check if pt is inside all half-spaces: n_in . pt >= d - eps
                    inside = True
                    for n_in, d in planes:
                        if vdot(n_in, pt) < d - eps:
                            inside = False
                            break
                    if inside:
                        verts.append(pt)

    pts_for_bbox = verts if verts else raw_pts
    if not pts_for_bbox:
        return None

    xs = [p[0] for p in pts_for_bbox]
    ys = [p[1] for p in pts_for_bbox]
    zs = [p[2] for p in pts_for_bbox]

    return SolidInfo(
        solid_id=solid_blk.get("id", "?") or "?",
        side_count=len(sides),
        angled_sides=angled_sides,
        has_disp=has_disp,
        materials=materials,
        bbox_min=(min(xs), min(ys), min(zs)),
        bbox_max=(max(xs), max(ys), max(zs)),
    )


def entity_bbox(ent_blk: VMFBlock) -> Optional[Tuple[Vec3, Vec3]]:
    """Compute combined AABB of a brush entity's solids."""
    mins: List[Vec3] = []
    maxs: List[Vec3] = []
    for s in ent_blk.get_children("solid"):
        info = analyze_solid(s)
        if info:
            mins.append(info.bbox_min)
            maxs.append(info.bbox_max)
    if not mins:
        return None
    return (
        (min(p[0] for p in mins), min(p[1] for p in mins), min(p[2] for p in mins)),
        (max(p[0] for p in maxs), max(p[1] for p in maxs), max(p[2] for p in maxs)),
    )


def bbox_center(bmin: Vec3, bmax: Vec3) -> Vec3:
    return (
        0.5 * (bmin[0] + bmax[0]),
        0.5 * (bmin[1] + bmax[1]),
        0.5 * (bmin[2] + bmax[2]),
    )


def bbox_size(bmin: Vec3, bmax: Vec3) -> Vec3:
    return (bmax[0] - bmin[0], bmax[1] - bmin[1], bmax[2] - bmin[2])


def point_in_bbox(pt: Vec3, bmin: Vec3, bmax: Vec3, pad: float = 1.0) -> bool:
    return (
        bmin[0] - pad <= pt[0] <= bmax[0] + pad
        and bmin[1] - pad <= pt[1] <= bmax[1] + pad
        and bmin[2] - pad <= pt[2] <= bmax[2] + pad
    )


# ---------------------------------------------------------------------------
# PRT1 / PRT2 Portal File Parser
# ---------------------------------------------------------------------------

@dataclass
class PRTData:
    version: str
    num_clusters: int
    num_portals: int
    num_leaves: Optional[int]
    leaf_portal_counts: Dict[int, int]
    leaf_centers: Dict[int, Vec3]
    portal_centers: List[Vec3]


def parse_prt(path: Path) -> PRTData:
    """Parse an ASCII PRT1 (or PRT2) portal file."""
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    version = lines[0]
    idx = 1
    num_clusters = int(lines[idx]); idx += 1
    num_portals = int(lines[idx]); idx += 1
    num_leaves: Optional[int] = None
    if version.upper() == "PRT2":
        num_leaves = int(lines[idx]); idx += 1

    leaf_portal_counts: Dict[int, int] = defaultdict(int)
    leaf_vert_sums: Dict[int, List[float]] = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    portal_centers: List[Vec3] = []

    for p_idx in range(num_portals):
        if idx + p_idx >= len(lines):
            break
        line = lines[idx + p_idx]
        # Format: <num_verts> <leaf1> <leaf2> (x y z) (x y z) ...
        paren_pos = line.find("(")
        header = line[:paren_pos].split() if paren_pos != -1 else line.split()
        if len(header) < 3:
            continue
        leaf1 = int(header[1])
        leaf2 = int(header[2])
        leaf_portal_counts[leaf1] += 1
        leaf_portal_counts[leaf2] += 1

        pts = [
            (float(m.group(1)), float(m.group(2)), float(m.group(3)))
            for m in _PLANE_RE.finditer(line)
        ]
        if pts:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            cz = sum(p[2] for p in pts) / len(pts)
            portal_centers.append((cx, cy, cz))
            for lf in (leaf1, leaf2):
                acc = leaf_vert_sums[lf]
                acc[0] += cx
                acc[1] += cy
                acc[2] += cz
                acc[3] += 1.0

    leaf_centers: Dict[int, Vec3] = {}
    for lf, acc in leaf_vert_sums.items():
        if acc[3] > 0:
            leaf_centers[lf] = (acc[0] / acc[3], acc[1] / acc[3], acc[2] / acc[3])

    return PRTData(
        version=version,
        num_clusters=num_clusters,
        num_portals=num_portals,
        num_leaves=num_leaves,
        leaf_portal_counts=dict(leaf_portal_counts),
        leaf_centers=leaf_centers,
        portal_centers=portal_centers,
    )


# ---------------------------------------------------------------------------
# Helpers for Formatting & Analysis
# ---------------------------------------------------------------------------

TEAM_NAMES = {"0": "All/Neutral", "2": "RED", "3": "BLU"}


def fmt_vec(v: Optional[Vec3]) -> str:
    if v is None:
        return "N/A"
    return f"({v[0]:.0f}, {v[1]:.0f}, {v[2]:.0f})"


def fmt_size(v: Vec3) -> str:
    return f"{v[0]:.0f}x{v[1]:.0f}x{v[2]:.0f}"


def mean(vals: List[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


def detect_symmetry(
    red_pts: List[Vec3],
    blu_pts: List[Vec3],
    cp_pos: Vec3,
) -> Tuple[str, Any]:
    """
    Determine whether the map uses X-mirror, Y-mirror, or 180-degree rotational
    symmetry around cp_pos by comparing RED and BLU spawn centroids.
    """
    if not red_pts or not blu_pts:
        return ("rotational_180", lambda p: (2 * cp_pos[0] - p[0], 2 * cp_pos[1] - p[1], p[2]))

    rc = (mean([p[0] for p in red_pts]), mean([p[1] for p in red_pts]), mean([p[2] for p in red_pts]))
    bc = (mean([p[0] for p in blu_pts]), mean([p[1] for p in blu_pts]), mean([p[2] for p in blu_pts]))

    candidates = {
        "mirror_X (across X=cp_x)": (
            lambda p: (2 * cp_pos[0] - p[0], p[1], p[2]),
            dist3d((2 * cp_pos[0] - rc[0], rc[1], rc[2]), bc),
        ),
        "mirror_Y (across Y=cp_y)": (
            lambda p: (p[0], 2 * cp_pos[1] - p[1], p[2]),
            dist3d((rc[0], 2 * cp_pos[1] - rc[1], rc[2]), bc),
        ),
        "rotational_180 (around CP)": (
            lambda p: (2 * cp_pos[0] - p[0], 2 * cp_pos[1] - p[1], p[2]),
            dist3d((2 * cp_pos[0] - rc[0], 2 * cp_pos[1] - rc[1], rc[2]), bc),
        ),
    }
    best_name = min(candidates, key=lambda k: candidates[k][1])
    return (best_name, candidates[best_name][0])


# ---------------------------------------------------------------------------
# Main Audit Logic
# ---------------------------------------------------------------------------

def run_audit(vmf_path: Path, prt_path: Path, report_path: Path) -> str:
    vmf = parse_vmf(vmf_path)
    prt = parse_prt(prt_path)

    world_blks = vmf.get_children("world")
    world = world_blks[0] if world_blks else VMFBlock("world")
    entities = vmf.get_children("entity")

    by_class: Dict[str, List[VMFBlock]] = defaultdict(list)
    for e in entities:
        cn = (e.get("classname", "unknown") or "unknown").lower()
        by_class[cn].append(e)

    lines: List[str] = []
    lines.append(f"# TF2 Map Audit Report: `{vmf_path.name}`")
    lines.append("")
    lines.append(f"- **VMF Source:** `{vmf_path.as_posix()}`")
    lines.append(f"- **PRT Source:** `{prt_path.as_posix()}`")
    lines.append(f"- **Total Entities:** {len(entities)} ({len(by_class)} unique classnames)")
    lines.append(f"- **World Skybox (`skyname`):** `{world.get('skyname', 'UNSET')}`")
    lines.append("")

    # =========================================================================
    # 1. Core KOTH Entities & Balance
    # =========================================================================
    lines.append("## 1. Core KOTH Entities & Balance")
    lines.append("")

    # KOTH logic entities
    koth_logic = by_class.get("tf_logic_koth", [])
    cp_masters = by_class.get("team_control_point_master", [])
    cps = by_class.get("team_control_point", [])
    cap_areas = by_class.get("trigger_capture_area", [])
    gamerules = by_class.get("tf_gamerules", [])

    lines.append("### 1.1 KOTH Game Logic & Control Point")
    lines.append("")
    lines.append(f"| Entity Class | Count | Key Details |")
    lines.append(f"|---|---:|---|")
    koth_detail = (
        ", ".join(
            f"timer={e.get('timer_length', '?')}s, unlock={e.get('unlock_point', '?')}s"
            for e in koth_logic
        )
        if koth_logic
        else "**MISSING**"
    )
    lines.append(f"| `tf_logic_koth` | {len(koth_logic)} | {koth_detail} |")
    lines.append(
        f"| `team_control_point_master` | {len(cp_masters)} | "
        + (", ".join(f"name=`{e.get('targetname', '')}`" for e in cp_masters) if cp_masters else "**MISSING**")
        + " |"
    )
    lines.append(
        f"| `tf_gamerules` | {len(gamerules)} | "
        + (", ".join(f"name=`{e.get('targetname', '')}`" for e in gamerules) if gamerules else "Not placed (optional)")
        + " |"
    )

    cp_pos: Optional[Vec3] = None
    for cp in cps:
        cp_pos = parse_vec3(cp.get("origin"))
        lines.append(
            f"| `team_control_point` | {len(cps)} | "
            f"name=`{cp.get('targetname', '')}`, origin={fmt_vec(cp_pos)}, "
            f"default_owner={TEAM_NAMES.get(cp.get('point_default_owner', '0') or '0', cp.get('point_default_owner', '?'))} |"
        )
    if not cps:
        lines.append("| `team_control_point` | 0 | **MISSING** |")

    cap_center: Optional[Vec3] = None
    cap_bbox: Optional[Tuple[Vec3, Vec3]] = None
    for ca in cap_areas:
        bb = entity_bbox(ca)
        if bb:
            cap_bbox = bb
            cap_center = bbox_center(*bb)
            sz = bbox_size(*bb)
            lines.append(
                f"| `trigger_capture_area` | {len(cap_areas)} | "
                f"cap_point=`{ca.get('area_cap_point', '')}`, time={ca.get('area_time_to_cap', '?')}s, "
                f"center={fmt_vec(cap_center)}, size={fmt_size(sz)}, Z=[{bb[0][2]:.0f}, {bb[1][2]:.0f}] |"
            )
    if not cap_areas:
        lines.append("| `trigger_capture_area` | 0 | **MISSING** |")
    lines.append("")

    ref_cp = cp_pos or cap_center or (0.0, 0.0, 0.0)
    ref_cap = cap_center or ref_cp

    # Spawns
    spawns = by_class.get("info_player_teamspawn", [])
    red_spawns: List[Tuple[VMFBlock, Vec3]] = []
    blu_spawns: List[Tuple[VMFBlock, Vec3]] = []
    other_spawns: List[Tuple[VMFBlock, Vec3]] = []

    for sp in spawns:
        org = parse_vec3(sp.get("origin"))
        if not org:
            continue
        t = (sp.get("teamnum", "0") or "0").strip()
        if t == "2":
            red_spawns.append((sp, org))
        elif t == "3":
            blu_spawns.append((sp, org))
        else:
            other_spawns.append((sp, org))

    # Respawn rooms
    respawn_rooms = by_class.get("func_respawnroom", [])
    rr_info: List[Dict[str, Any]] = []
    for rr in respawn_rooms:
        bb = entity_bbox(rr)
        t = (rr.get("teamnum", "0") or "0").strip()
        rr_info.append({
            "team": t,
            "team_name": TEAM_NAMES.get(t, t),
            "targetname": rr.get("targetname", "") or "",
            "bbox": bb,
            "center": bbox_center(*bb) if bb else None,
            "size": bbox_size(*bb) if bb else None,
        })

    # Check if each spawn is inside a matching respawnroom
    def spawn_in_rr(pt: Vec3, team_num: str) -> bool:
        for r in rr_info:
            if r["team"] == team_num and r["bbox"] is not None:
                if point_in_bbox(pt, r["bbox"][0], r["bbox"][1], pad=2.0):
                    return True
        return False

    red_outside_rr = sum(1 for _, p in red_spawns if not spawn_in_rr(p, "2"))
    blu_outside_rr = sum(1 for _, p in blu_spawns if not spawn_in_rr(p, "3"))

    lines.append("### 1.2 Team Spawns (`info_player_teamspawn`) & Distance to Control Point")
    lines.append("")
    lines.append(
        "| Team | Count | Disabled | Outside `func_respawnroom` | "
        "Avg Dist to CP (3D / XY) | Min–Max XY to CP | Avg Dist to Cap Area (XY) | Spawn Z (Avg / Min–Max) | ΔZ vs CP |"
    )
    lines.append("|---|---:|---:|---:|---|---|---|---|---|")

    for label, tnum, slist, outside in [
        ("RED", "2", red_spawns, red_outside_rr),
        ("BLU", "3", blu_spawns, blu_outside_rr),
    ]:
        if slist:
            d3 = [dist3d(p, ref_cp) for _, p in slist]
            d2 = [dist2d(p, ref_cp) for _, p in slist]
            d2_cap = [dist2d(p, ref_cap) for _, p in slist]
            zs = [p[2] for _, p in slist]
            disabled = sum(1 for e, _ in slist if (e.get("startdisabled", "0") or "0") == "1")
            lines.append(
                f"| **{label}** | {len(slist)} | {disabled} | {outside} | "
                f"{mean(d3):.1f} / {mean(d2):.1f} u | {min(d2):.1f}–{max(d2):.1f} u | "
                f"{mean(d2_cap):.1f} u | {mean(zs):.1f} ({min(zs):.0f}–{max(zs):.0f}) | "
                f"{mean(zs) - ref_cp[2]:+.1f} u |"
            )
        else:
            lines.append(f"| **{label}** | 0 | 0 | 0 | N/A | N/A | N/A | N/A | N/A |")

    if other_spawns:
        lines.append(f"\n> **Warning:** {len(other_spawns)} `info_player_teamspawn` entities have unassigned/other `TeamNum`.")

    # Balance delta
    if red_spawns and blu_spawns:
        red_avg_xy = mean([dist2d(p, ref_cp) for _, p in red_spawns])
        blu_avg_xy = mean([dist2d(p, ref_cp) for _, p in blu_spawns])
        red_avg_z = mean([p[2] for _, p in red_spawns])
        blu_avg_z = mean([p[2] for _, p in blu_spawns])
        lines.append("")
        lines.append(
            f"- **Spawn Count Balance:** RED={len(red_spawns)} vs BLU={len(blu_spawns)} "
            f"({'Balanced' if len(red_spawns) == len(blu_spawns) else '**IMBALANCED**'}; standard TF2 target is 16 per team)."
        )
        lines.append(
            f"- **Spawn-to-CP XY Distance Delta (RED − BLU):** `{red_avg_xy - blu_avg_xy:+.1f}` units "
            f"(Z height delta: `{red_avg_z - blu_avg_z:+.1f}` units)."
        )
    lines.append("")

    # Respawn rooms & support entities
    lines.append("### 1.3 Respawn Rooms, Visualizers, Resupply & Nobuild Zones")
    lines.append("")
    lines.append("#### `func_respawnroom`")
    if rr_info:
        lines.append("| # | Team | Targetname | Center XYZ | Dimensions (WxDxH) | XY Dist to CP |")
        lines.append("|---:|---|---|---|---|---:|")
        for idx_r, r in enumerate(rr_info, 1):
            c = r["center"]
            sz = r["size"]
            dcp = f"{dist2d(c, ref_cp):.1f} u" if c else "N/A"
            lines.append(
                f"| {idx_r} | {r['team_name']} | `{r['targetname']}` | {fmt_vec(c)} | "
                f"{fmt_size(sz) if sz else 'N/A'} | {dcp} |"
            )
    else:
        lines.append("- **MISSING:** No `func_respawnroom` triggers found.")
    lines.append("")

    # Visualizers & Regenerate
    vis_ents = by_class.get("func_respawnroomvisualizer", [])
    regen_ents = by_class.get("func_regenerate", [])
    lines.append(
        f"- **`func_respawnroomvisualizer`:** {len(vis_ents)} total "
        f"(associated respawnrooms: {', '.join(sorted(set(e.get('respawnroomname', '') or '(unset)' for e in vis_ents))) or 'none'})."
    )
    regen_teams = Counter(TEAM_NAMES.get((e.get("teamnum", "0") or "0").strip(), "?") for e in regen_ents)
    lines.append(
        f"- **`func_regenerate` (Resupply):** {len(regen_ents)} total "
        f"({', '.join(f'{k}: {v}' for k, v in sorted(regen_teams.items())) or 'none'})."
    )
    lines.append("")

    # Nobuild zones
    nobuilds = by_class.get("func_nobuild", [])
    lines.append("#### `func_nobuild`")
    if nobuilds:
        lines.append("| # | Team | Targetname | Center XYZ | Dimensions (WxDxH) | XY Dist to CP | Allows (S/D/T) |")
        lines.append("|---:|---|---|---|---|---:|---|")
        for idx_n, nb in enumerate(nobuilds, 1):
            bb = entity_bbox(nb)
            c = bbox_center(*bb) if bb else None
            sz = bbox_size(*bb) if bb else None
            t = TEAM_NAMES.get((nb.get("teamnum", "0") or "0").strip(), "?")
            allows = f"{nb.get('allowsentry', '0')}/{nb.get('allowdispenser', '0')}/{nb.get('allowteleporters', '0')}"
            dcp = f"{dist2d(c, ref_cp):.1f} u" if c else "N/A"
            lines.append(
                f"| {idx_n} | {t} | `{nb.get('targetname', '') or ''}` | {fmt_vec(c)} | "
                f"{fmt_size(sz) if sz else 'N/A'} | {dcp} | {allows} |"
            )
    else:
        lines.append("- **None found:** No `func_nobuild` brushes present (check if spawn rooms or capture area need nobuild protection).")
    lines.append("")

    # =========================================================================
    # 2. Pickups & Cover
    # =========================================================================
    lines.append("## 2. Pickups & Mid-Fight Sustain")
    lines.append("")

    health_classes = ["item_healthkit_small", "item_healthkit_medium", "item_healthkit_full"]
    ammo_classes = ["item_ammopack_small", "item_ammopack_medium", "item_ammopack_full"]

    pickups: List[Dict[str, Any]] = []
    for cn in health_classes + ammo_classes:
        kind = "Health" if "healthkit" in cn else "Ammo"
        size_lbl = cn.split("_")[-1].capitalize()
        for e in by_class.get(cn, []):
            org = parse_vec3(e.get("origin"))
            if org:
                pickups.append({
                    "classname": cn,
                    "kind": kind,
                    "size": size_lbl,
                    "origin": org,
                    "dist_cp_2d": dist2d(org, ref_cp),
                    "dist_cp_3d": dist3d(org, ref_cp),
                    "dz_cp": org[2] - ref_cp[2],
                })

    # Detect map symmetry from RED/BLU spawns
    sym_name, sym_fn = detect_symmetry(
        [p for _, p in red_spawns],
        [p for _, p in blu_spawns],
        ref_cp,
    )

    lines.append(f"- **Detected Map Symmetry (from spawn centroids):** `{sym_name}` around CP `{fmt_vec(ref_cp)}`")
    h_counts = Counter(p["size"] for p in pickups if p["kind"] == "Health")
    a_counts = Counter(p["size"] for p in pickups if p["kind"] == "Ammo")
    lines.append(
        f"- **Total Health Kits:** {sum(h_counts.values())} "
        f"(Small: {h_counts['Small']}, Medium: {h_counts['Medium']}, Full: {h_counts['Full']})"
    )
    lines.append(
        f"- **Total Ammo Packs:** {sum(a_counts.values())} "
        f"(Small: {a_counts['Small']}, Medium: {a_counts['Medium']}, Full: {a_counts['Full']})"
    )
    lines.append("")

    # Match symmetry pairs for pickups
    unmatched_flags: List[str] = []
    used = [False] * len(pickups)
    sym_status: List[str] = [""] * len(pickups)

    for i, p in enumerate(pickups):
        if used[i]:
            continue
        mirror_pt = sym_fn(p["origin"])
        # Check if it's on the symmetry center itself
        if dist3d(p["origin"], mirror_pt) <= 32.0:
            used[i] = True
            sym_status[i] = "Center (self-symmetric)"
            continue
        best_j = -1
        best_d = 1e9
        for j, q in enumerate(pickups):
            if i == j or used[j]:
                continue
            if q["classname"] != p["classname"]:
                continue
            d = dist3d(mirror_pt, q["origin"])
            if d < best_d:
                best_d = d
                best_j = j
        if best_j != -1 and best_d <= 64.0:
            used[i] = True
            used[best_j] = True
            tag = f"Paired (#{best_j + 1}, err={best_d:.1f}u)"
            sym_status[i] = tag
            sym_status[best_j] = f"Paired (#{i + 1}, err={best_d:.1f}u)"
        else:
            used[i] = True
            if best_j != -1:
                sym_status[i] = f"**UNPAIRED** (nearest same-type mirror err={best_d:.1f}u)"
            else:
                sym_status[i] = "**UNPAIRED** (no counterpart)"
            unmatched_flags.append(f"`{p['classname']}` at {fmt_vec(p['origin'])} ({sym_status[i]})")

    if pickups:
        lines.append("| # | Type | Size | Origin (X, Y, Z) | XY Dist to CP | ΔZ vs CP | Symmetry Check |")
        lines.append("|---:|---|---|---|---:|---:|---|")
        for idx_p, p in enumerate(pickups, 1):
            lines.append(
                f"| {idx_p} | {p['kind']} | {p['size']} | {fmt_vec(p['origin'])} | "
                f"{p['dist_cp_2d']:.1f} u | {p['dz_cp']:+.0f} u | {sym_status[idx_p - 1]} |"
            )
    else:
        lines.append("- **No health kits or ammo packs found.**")
    lines.append("")

    # Mid-fight sustain breakdown
    mid_512 = [p for p in pickups if p["dist_cp_2d"] <= 512.0]
    mid_1024 = [p for p in pickups if p["dist_cp_2d"] <= 1024.0]
    lines.append("### 2.1 Mid-Fight Sustain & Symmetry Summary")
    lines.append("")
    lines.append(
        f"- **Within 512u of CP:** {sum(1 for p in mid_512 if p['kind']=='Health')} health kits, "
        f"{sum(1 for p in mid_512 if p['kind']=='Ammo')} ammo packs."
    )
    lines.append(
        f"- **Within 1024u of CP:** {sum(1 for p in mid_1024 if p['kind']=='Health')} health kits, "
        f"{sum(1 for p in mid_1024 if p['kind']=='Ammo')} ammo packs."
    )
    if unmatched_flags:
        lines.append(f"- **Symmetry Warnings ({len(unmatched_flags)}):**")
        for uf in unmatched_flags:
            lines.append(f"  - {uf}")
    else:
        lines.append("- **Symmetry:** All pickups are symmetrically paired (within 64u tolerance) or centered.")
    lines.append("")

    # =========================================================================
    # 3. Optimization & Visleafs (PRT1 + VMF World Brushes)
    # =========================================================================
    lines.append("## 3. Optimization & Visleafs (`PRT1` & Brush Analysis)")
    lines.append("")

    portal_counts = [prt.leaf_portal_counts.get(i, 0) for i in range(prt.num_clusters)]
    avg_portals = (2.0 * prt.num_portals / prt.num_clusters) if prt.num_clusters else 0.0
    max_portals = max(portal_counts) if portal_counts else 0
    sorted_pc = sorted(portal_counts)
    p95_portals = sorted_pc[int(0.95 * len(sorted_pc))] if sorted_pc else 0
    high_degree_leaves = sorted(
        [(cnt, lf) for lf, cnt in prt.leaf_portal_counts.items()],
        reverse=True,
    )

    lines.append("### 3.1 Portal File (`PRT1`) Summary")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---:|")
    lines.append(f"| Format | `{prt.version}` |")
    lines.append(f"| Total Visleaves (Clusters) | {prt.num_clusters:,} |")
    lines.append(f"| Total Portals | {prt.num_portals:,} |")
    lines.append(f"| Avg Portals / Visleaf | {avg_portals:.2f} |")
    lines.append(f"| 95th Percentile Portals / Visleaf | {p95_portals} |")
    lines.append(f"| Max Portals on Single Visleaf | {max_portals} |")
    lines.append(f"| Visleaves with ≥ 20 Portals | {sum(1 for c in portal_counts if c >= 20)} |")
    lines.append(f"| Visleaves with ≥ 30 Portals | {sum(1 for c in portal_counts if c >= 30)} |")
    lines.append("")

    if high_degree_leaves:
        lines.append("#### Top 10 Highest-Portal-Density Visleaves (Hotspots)")
        lines.append("")
        lines.append("| Rank | Visleaf ID | Portal Count | Approx Center (X, Y, Z) | XY Dist to CP |")
        lines.append("|---:|---:|---:|---|---:|")
        for rank, (cnt, lf) in enumerate(high_degree_leaves[:10], 1):
            lc = prt.leaf_centers.get(lf)
            dcp = f"{dist2d(lc, ref_cp):.0f} u" if lc else "N/A"
            lines.append(f"| {rank} | {lf} | {cnt} | {fmt_vec(lc)} | {dcp} |")
        lines.append("")

    # Analyze VMF world solids vs func_detail
    world_solids_raw = world.get_children("solid")
    world_solids: List[SolidInfo] = []
    disp_solids = 0
    non_vis_tool_solids = 0
    skybox_solids = 0

    for s_blk in world_solids_raw:
        info = analyze_solid(s_blk)
        if not info:
            continue
        if info.has_disp:
            disp_solids += 1
            continue
        if is_non_vis_tool_solid(info.materials):
            non_vis_tool_solids += 1
            continue
        if is_skybox_solid(info.materials):
            skybox_solids += 1
            continue
        world_solids.append(info)

    func_details = by_class.get("func_detail", [])
    func_detail_brush_count = sum(len(fd.get_children("solid")) for fd in func_details)

    # Flag complex (>6 sides), angled (angled_sides > 0), and small detail world solids
    complex_solids: List[SolidInfo] = []
    angled_solids: List[SolidInfo] = []
    small_detail_solids: List[SolidInfo] = []

    for s in world_solids:
        dims_sorted = sorted(s.size)  # [smallest, mid, largest]
        is_complex = s.side_count > 6
        is_angled = s.angled_sides > 0
        # Small detail: e.g. trim/pillar/step/crate where 2 dims <= 64u and largest <= 256u, or all 3 <= 96u
        is_small = (dims_sorted[1] <= 64.0 and dims_sorted[2] <= 256.0) or (dims_sorted[2] <= 96.0)

        if is_complex:
            complex_solids.append(s)
        if is_angled:
            angled_solids.append(s)
        if not is_complex and not is_angled and is_small:
            small_detail_solids.append(s)

    flagged_union = {s.solid_id: s for s in complex_solids + angled_solids}

    lines.append("### 3.2 World Solids vs. `func_detail` Audit")
    lines.append("")
    lines.append("| Category | Count |")
    lines.append("|---|---:|")
    lines.append(f"| Total `world` Solids (raw) | {len(world_solids_raw):,} |")
    lines.append(f"| — Displacements (non-vis-cutting) | {disp_solids:,} |")
    lines.append(f"| — Tool Brushes (clip/trigger/skip/hint) | {non_vis_tool_solids:,} |")
    lines.append(f"| — Skybox Brushes | {skybox_solids:,} |")
    lines.append(f"| — **Vis-Cutting Structural World Brushes** | **{len(world_solids):,}** |")
    lines.append(f"| `func_detail` Entities / Brushes | {len(func_details):,} entities ({func_detail_brush_count:,} brushes) |")
    lines.append(f"| **Flagged: Complex World Brushes (> 6 sides)** | **{len(complex_solids):,}** |")
    lines.append(f"| **Flagged: Angled World Brushes (non-axis-aligned faces)** | **{len(angled_solids):,}** |")
    lines.append(f"| **Flagged: Small Axis-Aligned Detail Candidates** | **{len(small_detail_solids):,}** |")
    lines.append("")

    # List complex/angled brushes sorted by side_count desc, then angled_sides desc
    if flagged_union:
        ranked_flagged = sorted(
            flagged_union.values(),
            key=lambda s: (s.side_count > 6, s.side_count, s.angled_sides, -s.volume),
            reverse=True,
        )
        show_n = min(30, len(ranked_flagged))
        lines.append(f"#### Top {show_n} Complex / Angled World Brushes (of {len(ranked_flagged)} total)")
        lines.append("")
        lines.append("| Solid ID | Sides | Angled Faces | Size (WxDxH) | Center (X, Y, Z) | Primary Material |")
        lines.append("|---:|---:|---:|---|---|---|")
        for s in ranked_flagged[:show_n]:
            lines.append(
                f"| `{s.solid_id}` | {s.side_count} | {s.angled_sides} | "
                f"{fmt_size(s.size)} | {fmt_vec(s.center)} | `{s.primary_material}` |"
            )
        if len(ranked_flagged) > show_n:
            lines.append(f"\n*...and {len(ranked_flagged) - show_n} additional angled/complex world brushes.*")
        lines.append("")

        # Group flagged brushes by primary material for quick Hammer selection insight
        mat_counts = Counter(s.primary_material for s in ranked_flagged)
        lines.append("#### Complex / Angled World Brushes by Primary Material (Top 10)")
        lines.append("")
        lines.append("| Material | Count |")
        lines.append("|---|---:|")
        for mat, cnt in mat_counts.most_common(10):
            lines.append(f"| `{mat}` | {cnt} |")
        lines.append("")

    # Also check func_areaportal / func_occluder / hint brushes
    areaportals = by_class.get("func_areaportal", []) + by_class.get("func_areaportalwindow", [])
    occluders = by_class.get("func_occluder", [])
    lines.append(
        f"- **Other Optimization Entities:** `func_areaportal*`: {len(areaportals)}, `func_occluder`: {len(occluders)}."
    )
    lines.append("")

    # =========================================================================
    # 4. Lighting & Environment
    # =========================================================================
    lines.append("## 4. Lighting & Environment")
    lines.append("")

    light_envs = by_class.get("light_environment", [])
    tonemaps = by_class.get("env_tonemap_controller", [])
    shadows = by_class.get("shadow_control", [])
    cubemaps = by_class.get("env_cubemap", [])
    fogs = by_class.get("env_fog_controller", [])
    sky_cams = by_class.get("sky_camera", [])
    lights = by_class.get("light", [])
    light_spots = by_class.get("light_spot", [])
    logic_autos = by_class.get("logic_auto", [])

    # Check if logic_auto drives env_tonemap_controller
    tonemap_names = {e.get("targetname", "") for e in tonemaps if e.get("targetname")}
    tonemap_configured = False
    for la in logic_autos:
        for conn in la.get_children("connections"):
            for _, val in conn.props:
                for tn in tonemap_names:
                    if tn and tn.lower() in val.lower():
                        tonemap_configured = True

    lines.append("| Entity | Count | Status & Key Settings |")
    lines.append("|---|---:|---|")

    if light_envs:
        le_strs = []
        for le in light_envs:
            le_strs.append(
                f"angles=`{le.get('angles', '?')}`, pitch=`{le.get('pitch', '?')}`, "
                f"`_light`=`{le.get('_light', '?')}`, `_ambient`=`{le.get('_ambient', '?')}`, "
                f"SunSpread=`{le.get('sunspreadangle', '0')}`"
            )
        lines.append(f"| `light_environment` | {len(light_envs)} | Present — {'; '.join(le_strs)} |")
    else:
        lines.append("| `light_environment` | 0 | **MISSING** |")

    if tonemaps:
        tm_str = f"Present (names: {', '.join(f'`{n}`' for n in sorted(tonemap_names)) or 'unnamed'}; "
        tm_str += "driven by `logic_auto`" if tonemap_configured else "**NOT driven by `logic_auto`**)"
        lines.append(f"| `env_tonemap_controller` | {len(tonemaps)} | {tm_str} |")
    else:
        lines.append("| `env_tonemap_controller` | 0 | **MISSING** (recommended for HDR exposure control) |")

    if shadows:
        sc_strs = [
            f"angles=`{sc.get('angles', '?')}`, color=`{sc.get('color', '?')}`, dist=`{sc.get('distance', '?')}`"
            for sc in shadows
        ]
        lines.append(f"| `shadow_control` | {len(shadows)} | Present — {'; '.join(sc_strs)} |")
    else:
        lines.append("| `shadow_control` | 0 | **MISSING** (recommended to match sun shadow angle/color) |")

    if cubemaps:
        lines.append(f"| `env_cubemap` | {len(cubemaps)} | Present ({len(cubemaps)} placed; run `buildcubemaps` after final compile) |")
    else:
        lines.append("| `env_cubemap` | 0 | **MISSING** (reflective surfaces/scopes will show missing reflections) |")

    lines.append(f"| `env_fog_controller` | {len(fogs)} | {'Present' if fogs else 'Not placed'} |")
    lines.append(f"| `sky_camera` (3D Skybox) | {len(sky_cams)} | {'Present' if sky_cams else 'Not placed'} |")
    lines.append(f"| `light` / `light_spot` | {len(lights)} / {len(light_spots)} | Local interior/accent lights |")
    lines.append("")

    # Entity inventory summary (top 15 classnames)
    lines.append("## 5. Entity Classname Inventory (Top 20)")
    lines.append("")
    lines.append("| Classname | Count |")
    lines.append("|---|---:|")
    for cn, ents in sorted(by_class.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:20]:
        lines.append(f"| `{cn}` | {len(ents)} |")
    lines.append("")

    report_text = "\n".join(lines)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_text, encoding="utf-8")
    return report_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit a TF2 KOTH VMF + PRT1 map.")
    parser.add_argument("--vmf", type=Path, default=Path("src/koth_playtest_v2.vmf"))
    parser.add_argument("--prt", type=Path, default=Path("build/koth_playtest_v2.prt"))
    parser.add_argument("--out", type=Path, default=Path("reports/playtest_v2_audit.md"))
    args = parser.parse_args()

    run_audit(args.vmf, args.prt, args.out)
    print(f"Audit report successfully written to {args.out}")


if __name__ == "__main__":
    main()
