#!/usr/bin/env python3
"""
TF2 Bot Simulation Telemetry & Overhead Heatmap Analyzer
(`scripts/analyze_bot_telemetry.py`)

Parses headless TF2 bot-vs-bot simulation logs (both VScript `[BOTSIM_*]`
structured console records and standard TF2 `L*.log` server logs) for 6v6 and
12v12 sessions, compares RED/BLU winrate, cap flips, stuck-bot clusters, class
dominance, and lane utilization side by side, renders an overhead heatmap PNG
aligned to the VMF geometry, and writes a structured Markdown + JSON report.

Zero external dependencies (pure Python 3 standard library).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import gameplay_check as gc  # noqa: E402
import render_v5_previews as rvp  # noqa: E402

Vec3 = Tuple[float, float, float]
RGB = Tuple[int, int, int]

# ---------------------------------------------------------------------------
# Structured Event Data Models
# ---------------------------------------------------------------------------

@dataclass
class KillEvent:
    t: float
    a_team: str
    a_class: str
    a_pos: Optional[Vec3]
    v_team: str
    v_class: str
    v_pos: Optional[Vec3]
    weapon: str


@dataclass
class CapEvent:
    t: float
    team: str
    cp: int
    cpname: str


@dataclass
class WinEvent:
    t: float
    winner: str
    reason: int


@dataclass
class StuckEvent:
    t: float
    idx: int
    team: str
    cls: str
    pos: Vec3
    dur: float


@dataclass
class StuckCluster:
    cluster_id: int
    x: float
    y: float
    z: float
    count: int
    max_dur: float
    teams: Dict[str, int]
    classes: Dict[str, int]
    in_spawn: bool


@dataclass
class ModeMetrics:
    mode: str
    bot_quota: int
    duration_seconds: float
    total_kills: int = 0
    red_kills: int = 0
    blu_kills: int = 0
    world_kills: int = 0
    red_wins: int = 0
    blu_wins: int = 0
    red_winrate: Optional[float] = None
    red_kill_share: Optional[float] = None
    total_caps: int = 0
    red_caps: int = 0
    blu_caps: int = 0
    cap_flips: int = 0
    first_cap_time: Optional[float] = None
    sniper_kills: int = 0
    sniper_kill_share: float = 0.0
    class_kills: Dict[str, int] = field(default_factory=dict)
    class_deaths: Dict[str, int] = field(default_factory=dict)
    weapon_kills: Dict[str, int] = field(default_factory=dict)
    zone_kills: Dict[str, int] = field(default_factory=dict)
    stuck_events_total: int = 0
    stuck_clusters_outside_spawn: List[StuckCluster] = field(default_factory=list)
    stuck_clusters_in_spawn: List[StuckCluster] = field(default_factory=list)
    sniper_corridors: List[Dict[str, Any]] = field(default_factory=list)
    kills: List[KillEvent] = field(default_factory=list)
    caps: List[CapEvent] = field(default_factory=list)
    wins: List[WinEvent] = field(default_factory=list)
    stucks: List[StuckEvent] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Regexes for VScript Telemetry & Standard TF2 Server Logs
# ---------------------------------------------------------------------------

RE_VS_KILL = re.compile(
    r"\[BOTSIM_KILL\]\s+"
    r"t=([0-9.+-]+)\s+"
    r"a_uid=(-?\d+)\s+a_team=(\w+)\s+a_class=(\w+)\s+a_pos=\(([^)]+)\)\s+"
    r"v_uid=(-?\d+)\s+v_team=(\w+)\s+v_class=(\w+)\s+v_pos=\(([^)]+)\)\s+"
    r"weapon=([^\s]+)"
)
RE_VS_CAP = re.compile(
    r"\[BOTSIM_CAP\]\s+t=([0-9.+-]+)\s+team=(\w+)\s+cp=(-?\d+)\s+cpname=(.+)$"
)
RE_VS_WIN = re.compile(
    r"\[BOTSIM_WIN\]\s+t=([0-9.+-]+)\s+winner=(\w+)\s+reason=(-?\d+)"
)
RE_VS_STUCK = re.compile(
    r"\[BOTSIM_STUCK\]\s+t=([0-9.+-]+)\s+idx=(-?\d+)\s+team=(\w+)\s+class=(\w+)\s+pos=\(([^)]+)\)\s+dur=([0-9.+-]+)"
)

RE_SRV_KILL = re.compile(
    r'"[^"]*<\d+><[^>]*><(Red|Blue|RED|BLU)>"\s+killed\s+'
    r'"[^"]*<\d+><[^>]*><(Red|Blue|RED|BLU)>"\s+with\s+"([^"]+)"'
)
RE_SRV_APOS = re.compile(r'\(attacker_position\s+"([^"]+)"\)')
RE_SRV_VPOS = re.compile(r'\(victim_position\s+"([^"]+)"\)')
RE_SRV_CAP = re.compile(r'Team\s+"(Red|Blue)"\s+triggered\s+"pointcaptured"', re.IGNORECASE)
RE_SRV_WIN = re.compile(r'World\s+triggered\s+"Round_Win"\s+\(winner\s+"(Red|Blue)"\)', re.IGNORECASE)


def _norm_team(t: str) -> str:
    tu = t.strip().upper()
    if tu in ("RED", "2"):
        return "RED"
    if tu in ("BLU", "BLUE", "3"):
        return "BLU"
    if tu == "WORLD":
        return "WORLD"
    return tu


def _parse_pos(s: str) -> Optional[Vec3]:
    parts = s.strip().split()
    if len(parts) != 3:
        return None
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError:
        return None


def parse_mode_logs(
    mode: str,
    console_log_path: Optional[Path],
    server_log_path: Optional[Path],
    meta: Dict[str, Any],
    spawn_boxes: List[Tuple[Vec3, Vec3]],
) -> ModeMetrics:
    quota = int(meta.get("bot_quota", 12 if mode == "6v6" else 24))
    duration = float(meta.get("duration_seconds", 0.0))
    m = ModeMetrics(mode=mode, bot_quota=quota, duration_seconds=duration)

    con_text = ""
    if console_log_path and console_log_path.exists():
        con_text = console_log_path.read_text(encoding="utf-8", errors="replace")

    srv_text = ""
    if server_log_path and server_log_path.exists():
        srv_text = server_log_path.read_text(encoding="utf-8", errors="replace")

    # 1. Parse VScript structured records from BOTH console.log and server.log (deduplicated)
    seen_vs: set = set()
    for line in (con_text + "\n" + srv_text).splitlines():
        if "[BOTSIM_" not in line:
            continue
        # Strip leading TF2 timestamp prefix ("L MM/DD/YYYY - HH:MM:SS: ") for dedup
        tag_idx = line.find("[BOTSIM_")
        canonical = line[tag_idx:].strip()
        if canonical in seen_vs:
            continue
        seen_vs.add(canonical)
        km = RE_VS_KILL.search(canonical)
        if km:
            m.kills.append(
                KillEvent(
                    t=float(km.group(1)),
                    a_team=_norm_team(km.group(3)),
                    a_class=km.group(4).lower(),
                    a_pos=_parse_pos(km.group(5)),
                    v_team=_norm_team(km.group(7)),
                    v_class=km.group(8).lower(),
                    v_pos=_parse_pos(km.group(9)),
                    weapon=km.group(10).lower(),
                )
            )
            continue
        cm = RE_VS_CAP.search(canonical)
        if cm:
            m.caps.append(
                CapEvent(
                    t=float(cm.group(1)),
                    team=_norm_team(cm.group(2)),
                    cp=int(cm.group(3)),
                    cpname=cm.group(4).strip(),
                )
            )
            continue
        wm = RE_VS_WIN.search(canonical)
        if wm:
            m.wins.append(
                WinEvent(
                    t=float(wm.group(1)),
                    winner=_norm_team(wm.group(2)),
                    reason=int(wm.group(3)),
                )
            )
            continue
        sm = RE_VS_STUCK.search(canonical)
        if sm:
            pos = _parse_pos(sm.group(5))
            if pos is not None:
                m.stucks.append(
                    StuckEvent(
                        t=float(sm.group(1)),
                        idx=int(sm.group(2)),
                        team=_norm_team(sm.group(3)),
                        cls=sm.group(4).lower(),
                        pos=pos,
                        dur=float(sm.group(6)),
                    )
                )

    # 2. Fallback to standard TF2 server log lines for any category missing from VScript
    combined_srv = srv_text if srv_text.strip() else con_text
    if not m.kills and combined_srv:
        for idx, line in enumerate(combined_srv.splitlines()):
            sk = RE_SRV_KILL.search(line)
            if sk:
                am_pos = RE_SRV_APOS.search(line)
                vm_pos = RE_SRV_VPOS.search(line)
                m.kills.append(
                    KillEvent(
                        t=float(idx),
                        a_team=_norm_team(sk.group(1)),
                        a_class="unknown",
                        a_pos=_parse_pos(am_pos.group(1)) if am_pos else None,
                        v_team=_norm_team(sk.group(2)),
                        v_class="unknown",
                        v_pos=_parse_pos(vm_pos.group(1)) if vm_pos else None,
                        weapon=sk.group(3).lower(),
                    )
                )
    if not m.caps and combined_srv:
        for idx, line in enumerate(combined_srv.splitlines()):
            sc = RE_SRV_CAP.search(line)
            if sc:
                m.caps.append(CapEvent(t=float(idx), team=_norm_team(sc.group(1)), cp=0, cpname="cp"))
    if not m.wins and combined_srv:
        for idx, line in enumerate(combined_srv.splitlines()):
            sw = RE_SRV_WIN.search(line)
            if sw:
                m.wins.append(WinEvent(t=float(idx), winner=_norm_team(sw.group(1)), reason=0))

    _compute_aggregates(m, spawn_boxes)
    return m


def _classify_zone(pos: Optional[Vec3]) -> str:
    if pos is None:
        return "unknown"
    x, y, z = pos
    if abs(x) <= 700.0 and abs(y) <= 700.0:
        return "mid_cp"
    if y > 700.0:
        return "north_flank"
    if y < -700.0:
        return "south_flank"
    if x < -700.0:
        return "red_yard"
    if x > 700.0:
        return "blu_yard"
    return "other"


def _point_in_boxes(p: Vec3, boxes: List[Tuple[Vec3, Vec3]], pad: float = 32.0) -> bool:
    for bmin, bmax in boxes:
        if (
            bmin[0] - pad <= p[0] <= bmax[0] + pad
            and bmin[1] - pad <= p[1] <= bmax[1] + pad
            and bmin[2] - pad <= p[2] <= bmax[2] + pad
        ):
            return True
    return False


def _cluster_stuck_events(
    stucks: List[StuckEvent],
    spawn_boxes: List[Tuple[Vec3, Vec3]],
    radius: float = 160.0,
) -> Tuple[List[StuckCluster], List[StuckCluster]]:
    clusters_raw: List[List[StuckEvent]] = []
    for ev in stucks:
        placed = False
        for cl in clusters_raw:
            cx = sum(e.pos[0] for e in cl) / len(cl)
            cy = sum(e.pos[1] for e in cl) / len(cl)
            if math.hypot(ev.pos[0] - cx, ev.pos[1] - cy) <= radius:
                cl.append(ev)
                placed = True
                break
        if not placed:
            clusters_raw.append([ev])

    out_outside: List[StuckCluster] = []
    out_inside: List[StuckCluster] = []
    clusters_raw.sort(key=lambda c: len(c), reverse=True)
    cid = 1
    for cl in clusters_raw:
        cx = sum(e.pos[0] for e in cl) / len(cl)
        cy = sum(e.pos[1] for e in cl) / len(cl)
        cz = sum(e.pos[2] for e in cl) / len(cl)
        in_sp = _point_in_boxes((cx, cy, cz), spawn_boxes)
        sc = StuckCluster(
            cluster_id=cid,
            x=round(cx, 1),
            y=round(cy, 1),
            z=round(cz, 1),
            count=len(cl),
            max_dur=round(max(e.dur for e in cl), 1),
            teams=dict(Counter(e.team for e in cl)),
            classes=dict(Counter(e.cls for e in cl)),
            in_spawn=in_sp,
        )
        cid += 1
        if in_sp:
            out_inside.append(sc)
        else:
            out_outside.append(sc)
    return out_outside, out_inside


def _compute_aggregates(m: ModeMetrics, spawn_boxes: List[Tuple[Vec3, Vec3]]) -> None:
    cls_k: Counter = Counter()
    cls_d: Counter = Counter()
    wpn_k: Counter = Counter()
    zone_k: Counter = Counter()
    sniper_shots: List[Dict[str, Any]] = []

    for k in m.kills:
        m.total_kills += 1
        if k.a_team == "RED":
            m.red_kills += 1
        elif k.a_team == "BLU":
            m.blu_kills += 1
        else:
            m.world_kills += 1
        cls_k[k.a_class] += 1
        cls_d[k.v_class] += 1
        wpn_k[k.weapon] += 1
        zone_k[_classify_zone(k.v_pos)] += 1

        if k.a_class == "sniper" or "sniper" in k.weapon or "huntsman" in k.weapon:
            m.sniper_kills += 1
            if k.a_pos and k.v_pos:
                dist = math.hypot(k.a_pos[0] - k.v_pos[0], k.a_pos[1] - k.v_pos[1])
                if dist >= 600.0:
                    sniper_shots.append(
                        {
                            "a_pos": [round(c, 1) for c in k.a_pos],
                            "v_pos": [round(c, 1) for c in k.v_pos],
                            "mid_pos": [
                                round(0.5 * (k.a_pos[0] + k.v_pos[0]), 1),
                                round(0.5 * (k.a_pos[1] + k.v_pos[1]), 1),
                                round(0.5 * (k.a_pos[2] + k.v_pos[2]), 1),
                            ],
                            "dist": round(dist, 1),
                            "a_team": k.a_team,
                        }
                    )

    m.class_kills = dict(cls_k.most_common())
    m.class_deaths = dict(cls_d.most_common())
    m.weapon_kills = dict(wpn_k.most_common(12))
    m.zone_kills = dict(zone_k.most_common())
    m.sniper_corridors = sorted(sniper_shots, key=lambda s: s["dist"], reverse=True)[:15]

    pvp_kills = m.red_kills + m.blu_kills
    if pvp_kills > 0:
        m.red_kill_share = round(100.0 * m.red_kills / pvp_kills, 1)
        m.sniper_kill_share = round(100.0 * m.sniper_kills / pvp_kills, 1)

    prev_cap_team: Optional[str] = None
    for c in m.caps:
        m.total_caps += 1
        if c.team == "RED":
            m.red_caps += 1
        elif c.team == "BLU":
            m.blu_caps += 1
        if m.first_cap_time is None:
            m.first_cap_time = round(c.t, 1)
        if prev_cap_team is not None and c.team != prev_cap_team:
            m.cap_flips += 1
        prev_cap_team = c.team

    for w in m.wins:
        if w.winner == "RED":
            m.red_wins += 1
        elif w.winner == "BLU":
            m.blu_wins += 1
    total_wins = m.red_wins + m.blu_wins
    if total_wins > 0:
        m.red_winrate = round(100.0 * m.red_wins / total_wins, 1)

    m.stuck_events_total = len(m.stucks)
    out_sp, in_sp = _cluster_stuck_events(m.stucks, spawn_boxes)
    m.stuck_clusters_outside_spawn = out_sp
    m.stuck_clusters_in_spawn = in_sp


# ---------------------------------------------------------------------------
# VMF Geometry & Spawn Room Extraction
# ---------------------------------------------------------------------------

def extract_vmf_context(vmf_path: Path) -> Tuple[List[gc.ConvexSolid], List[am.VMFBlock], List[Tuple[Vec3, Vec3]]]:
    root = am.parse_vmf(vmf_path)
    worlds = root.get_children("world")
    world = worlds[0] if worlds else None
    entities = root.get_children("entity")
    solids: List[gc.ConvexSolid] = []
    spawn_boxes: List[Tuple[Vec3, Vec3]] = []

    if world:
        for s in world.get_children("solid"):
            cs = gc.parse_convex_solid(s, "world")
            if cs:
                solids.append(cs)
    for e in entities:
        cn = (e.get("classname") or "").lower()
        for s in e.get_children("solid"):
            cs = gc.parse_convex_solid(s, cn)
            if cs:
                solids.append(cs)
                if cn == "func_respawnroom":
                    spawn_boxes.append((cs.bbox_min, cs.bbox_max))
    return solids, entities, spawn_boxes


# ---------------------------------------------------------------------------
# Overhead Heatmap Renderer (Pure Python PNG, Side-by-Side 6v6 + 12v12)
# ---------------------------------------------------------------------------

def _splat_heat(grid: List[float], gw: int, gh: int, px: float, py: float, radius: int, weight: float = 1.0) -> None:
    cx = int(round(px))
    cy = int(round(py))
    r2 = float(radius * radius)
    sigma2 = max(1.0, r2 / 4.5)
    y0 = max(0, cy - radius)
    y1 = min(gh - 1, cy + radius)
    x0 = max(0, cx - radius)
    x1 = min(gw - 1, cx + radius)
    for y in range(y0, y1 + 1):
        dy2 = float((y - cy) * (y - cy))
        row_off = y * gw
        for x in range(x0, x1 + 1):
            d2 = dy2 + float((x - cx) * (x - cx))
            if d2 <= r2:
                grid[row_off + x] += weight * math.exp(-d2 / (2.0 * sigma2))


def _heat_color(norm_val: float) -> Tuple[RGB, float]:
    t = max(0.0, min(1.0, norm_val))
    if t < 0.35:
        u = t / 0.35
        return ((220, int(60 + 110 * u), 30), 0.25 + 0.35 * u)
    if t < 0.75:
        u = (t - 0.35) / 0.40
        return ((250, int(170 + 75 * u), int(30 + 35 * u)), 0.60 + 0.22 * u)
    u = (t - 0.75) / 0.25
    return ((255, 255, int(65 + 175 * u)), 0.82 + 0.12 * u)


def _render_single_panel(
    canvas: rvp.Canvas,
    y_offset: int,
    panel_h: int,
    solids: List[gc.ConvexSolid],
    entities: List[am.VMFBlock],
    metrics: ModeMetrics,
    map_label: str,
) -> None:
    W = canvas.w
    xmin, xmax = -5950.0, 5750.0
    ymin, ymax = -2650.0, 2650.0
    pad_l, pad_r, pad_t, pad_b = 50, 50, 62, 52
    scale = min((W - pad_l - pad_r) / (xmax - xmin), (panel_h - pad_t - pad_b) / (ymax - ymin))
    ox = pad_l + 0.5 * ((W - pad_l - pad_r) - (xmax - xmin) * scale)
    oy = y_offset + pad_t + 0.5 * ((panel_h - pad_t - pad_b) - (ymax - ymin) * scale)

    def to_px(x: float, y: float) -> Tuple[float, float]:
        return (ox + (x - xmin) * scale, oy + (ymax - y) * scale)

    # Panel background & border
    canvas.fill_rect(0, y_offset, W - 1, y_offset + panel_h - 1, (18, 22, 28))
    canvas.draw_line(0, y_offset, W - 1, y_offset, (65, 76, 92))

    # 1024u Grid lines
    for gx in range(-5120, 5121, 1024):
        px, _ = to_px(gx, 0)
        canvas.draw_line(px, y_offset + pad_t, px, y_offset + panel_h - pad_b, (34, 40, 50))
    for gy in range(-2048, 2049, 1024):
        _, py = to_px(0, gy)
        canvas.draw_line(pad_l, py, W - pad_r, py, (34, 40, 50))

    # Draw darkened VMF overhead geometry so heat overlay pops cleanly
    draw_items: List[Tuple[float, List[Tuple[float, float]], RGB, float]] = []
    for s in solids:
        if s.is_non_vis_tool or s.is_skybox:
            continue
        if s.bbox_min[2] >= 1200.0:
            continue
        for fverts, n_out, mat in rvp.extract_solid_faces(s):
            if n_out[2] <= 0.15:
                continue
            avg_z = sum(v[2] for v in fverts) / len(fverts)
            base_col, alpha = rvp.material_color(mat, s.owner)
            zf = max(0.45, min(0.82, 0.48 + (avg_z / 1100.0) * 0.30))
            shaded = (
                min(255, int(base_col[0] * zf)),
                min(255, int(base_col[1] * zf)),
                min(255, int(base_col[2] * zf)),
            )
            pts2d = [to_px(v[0], v[1]) for v in fverts]
            draw_items.append((avg_z, pts2d, shaded, alpha))

    draw_items.sort(key=lambda it: it[0])
    for _, pts2d, col, alpha in draw_items:
        outline = (max(0, col[0] - 25), max(0, col[1] - 25), max(0, col[2] - 25))
        canvas.fill_poly(pts2d, col, outline=outline, alpha=alpha)

    # Mark CP & pickups subtly
    cp_px, cp_py = to_px(0.0, 0.0)
    canvas.fill_circle(cp_px, cp_py, 10, (225, 205, 90), outline=(20, 20, 20))

    # Build combat heat grid (kills attacker + victim deaths) at 2x downsampled resolution for speed
    ds = 2
    gw = W // ds
    gh = panel_h // ds
    heat = [0.0] * (gw * gh)

    for k in metrics.kills:
        if k.v_pos is not None:
            vx, vy = to_px(k.v_pos[0], k.v_pos[1])
            _splat_heat(heat, gw, gh, vx / ds, (vy - y_offset) / ds, radius=14, weight=1.0)
        if k.a_pos is not None:
            ax, ay = to_px(k.a_pos[0], k.a_pos[1])
            _splat_heat(heat, gw, gh, ax / ds, (ay - y_offset) / ds, radius=10, weight=0.45)

    max_h = max(heat) if heat else 0.0
    if max_h > 0.05:
        for gy in range(gh):
            row_off = gy * gw
            py0 = y_offset + gy * ds
            for gx in range(gw):
                v = heat[row_off + gx]
                if v < max_h * 0.06:
                    continue
                col, alpha = _heat_color(v / max_h)
                px0 = gx * ds
                canvas.fill_rect(px0, py0, px0 + ds - 1, py0 + ds - 1, col, alpha=alpha)

    # Overlay sniper long-range kill vectors
    for sc in metrics.sniper_corridors[:10]:
        ax, ay = to_px(sc["a_pos"][0], sc["a_pos"][1])
        vx, vy = to_px(sc["v_pos"][0], sc["v_pos"][1])
        canvas.draw_line(ax, ay, vx, vy, (215, 110, 255), alpha=0.65)

    # Overlay individual kill/death dots subtly
    for k in metrics.kills:
        if k.v_pos is not None:
            vx, vy = to_px(k.v_pos[0], k.v_pos[1])
            col = (255, 90, 90) if k.v_team == "RED" else (90, 175, 255)
            canvas.fill_circle(vx, vy, 2, col)

    # Overlay stuck-bot clusters outside spawn as bright cyan rings
    for cl in metrics.stuck_clusters_outside_spawn[:8]:
        sx, sy = to_px(cl.x, cl.y)
        r = min(22, 8 + cl.count * 2)
        canvas.fill_circle(sx, sy, r, (40, 235, 245), outline=(255, 255, 255))
        rvp.draw_text(canvas, int(sx) + r + 4, int(sy) - 6, f"S{cl.cluster_id}({cl.count})", (170, 250, 255), scale=1)

    # Header & Stats Banner
    wr_txt = (
        f"RED {metrics.red_wins}-{metrics.blu_wins} BLU ({metrics.red_winrate:.0f}%)"
        if metrics.red_winrate is not None
        else f"NO ROUND END (KILLS R:{metrics.red_kills} B:{metrics.blu_kills})"
    )
    title = f"{map_label.upper()} - {metrics.mode.upper()} ({metrics.bot_quota} BOTS) | {wr_txt}"
    rvp.draw_text(canvas, 24, y_offset + 14, title, (245, 248, 255), scale=2)

    sub = (
        f"KILLS:{metrics.total_kills}  CAPS:{metrics.total_caps} (FLIPS:{metrics.cap_flips})  "
        f"SNIPER:{metrics.sniper_kill_share:.1f}%  STUCK CLUSTERS:{len(metrics.stuck_clusters_outside_spawn)}"
    )
    rvp.draw_text(canvas, 24, y_offset + 38, sub, (195, 210, 228), scale=1)

    # Legend at bottom of panel
    ly = y_offset + panel_h - 30
    canvas.fill_rect(24, ly, 38, ly + 12, (255, 190, 45))
    rvp.draw_text(canvas, 44, ly + 2, "COMBAT HEAT", (220, 225, 235), scale=1)

    canvas.fill_circle(165, ly + 6, 6, (40, 235, 245), outline=(255, 255, 255))
    rvp.draw_text(canvas, 178, ly + 2, "STUCK CLUSTER", (170, 250, 255), scale=1)

    canvas.draw_line(310, ly + 6, 336, ly + 6, (215, 110, 255))
    rvp.draw_text(canvas, 344, ly + 2, "SNIPER VECTOR", (225, 170, 255), scale=1)

    canvas.fill_circle(485, ly + 6, 5, (225, 205, 90), outline=(20, 20, 20))
    rvp.draw_text(canvas, 496, ly + 2, "MID CP", (235, 225, 160), scale=1)


def render_bot_heatmap(
    vmf_path: Path,
    solids: List[gc.ConvexSolid],
    entities: List[am.VMFBlock],
    modes_metrics: List[ModeMetrics],
    out_png: Path,
    map_label: str,
) -> None:
    W = 1600
    panel_h = 800
    total_h = panel_h * max(1, len(modes_metrics))
    canvas = rvp.Canvas(W, total_h, bg=(18, 22, 28))

    for idx, mm in enumerate(modes_metrics):
        _render_single_panel(canvas, idx * panel_h, panel_h, solids, entities, mm, map_label)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save_png(out_png)


# ---------------------------------------------------------------------------
# Convergence Evaluation & Actionable Map Recommendations
# ---------------------------------------------------------------------------

def _is_stationary_role_cluster(c: StuckCluster) -> bool:
    """Snipers hardscoping perches and Engineers tending sentries legitimately hold position."""
    return bool(c.classes) and set(c.classes.keys()).issubset({"sniper", "engineer"})


def evaluate_telemetry_health(modes_metrics: List[ModeMetrics]) -> Dict[str, Any]:
    """Evaluate convergence criteria across all simulated lobby sizes."""
    issues: List[Dict[str, Any]] = []

    if not modes_metrics:
        issues.append(
            {
                "type": "no_telemetry_recorded",
                "mode": "all",
                "severity": "HIGH",
                "detail": "No lobby modes were analyzed.",
            }
        )
        return {"converged": False, "issues": issues}

    for mm in modes_metrics:
        # 0. Guard against empty / failed simulations falsely reporting convergence
        if mm.total_kills == 0 and mm.total_caps == 0 and (mm.red_wins + mm.blu_wins) == 0:
            issues.append(
                {
                    "type": "no_telemetry_recorded",
                    "mode": mm.mode,
                    "severity": "HIGH",
                    "detail": f"{mm.mode} recorded 0 kills, 0 captures, and 0 round wins (empty or failed simulation).",
                }
            )
            continue

        # 1. Team balance (round winrate if >=2 rounds finished, else kill share if >=20 kills)
        if (mm.red_wins + mm.blu_wins) >= 2 and mm.red_winrate is not None:
            if mm.red_winrate < 40.0 or mm.red_winrate > 60.0:
                issues.append(
                    {
                        "type": "winrate_imbalance",
                        "mode": mm.mode,
                        "severity": "HIGH",
                        "detail": f"{mm.mode} RED winrate {mm.red_winrate:.1f}% outside 40-60% target ({mm.red_wins}R-{mm.blu_wins}B).",
                    }
                )
        elif (mm.red_kills + mm.blu_kills) >= 20 and mm.red_kill_share is not None:
            if mm.red_kill_share < 40.0 or mm.red_kill_share > 60.0:
                issues.append(
                    {
                        "type": "kill_share_imbalance",
                        "mode": mm.mode,
                        "severity": "MEDIUM",
                        "detail": f"{mm.mode} RED kill share {mm.red_kill_share:.1f}% outside 40-60% target ({mm.red_kills}R-{mm.blu_kills}B).",
                    }
                )

        # 2. Persistent stuck-bot clusters outside spawn (count >= 2, excluding stationary sniper/engineer holds <60s)
        persistent = [
            c
            for c in mm.stuck_clusters_outside_spawn
            if c.count >= 2 and not (_is_stationary_role_cluster(c) and c.max_dur < 60.0)
        ]
        if persistent:
            issues.append(
                {
                    "type": "stuck_bot_clusters",
                    "mode": mm.mode,
                    "severity": "HIGH",
                    "detail": f"{mm.mode} detected {len(persistent)} persistent stuck-bot cluster(s) outside spawn.",
                    "clusters": [asdict(c) for c in persistent[:5]],
                }
            )

        # 3. Sniper dominance (> 25% kill share with >= 10 total kills)
        if mm.total_kills >= 10 and mm.sniper_kill_share > 25.0:
            issues.append(
                {
                    "type": "sniper_dominance",
                    "mode": mm.mode,
                    "severity": "HIGH",
                    "detail": f"{mm.mode} Sniper kill share is {mm.sniper_kill_share:.1f}% (> 25% cap).",
                    "corridors": mm.sniper_corridors[:5],
                }
            )

        # 4. Cap activity (zero caps in >= 60s run)
        if mm.duration_seconds >= 60.0 and mm.total_caps == 0:
            issues.append(
                {
                    "type": "zero_captures",
                    "mode": mm.mode,
                    "severity": "MEDIUM",
                    "detail": f"{mm.mode} recorded 0 point captures in {mm.duration_seconds:.0f}s.",
                }
            )

        # 5. Unused flank lanes (< 5% of total kills when >= 20 kills)
        if mm.total_kills >= 20:
            nf = mm.zone_kills.get("north_flank", 0)
            sf = mm.zone_kills.get("south_flank", 0)
            if (nf + sf) / max(1, mm.total_kills) < 0.08:
                issues.append(
                    {
                        "type": "unused_flanks",
                        "mode": mm.mode,
                        "severity": "LOW",
                        "detail": f"{mm.mode} flank lanes saw only {nf + sf}/{mm.total_kills} kills (< 8%); flank sustain/routing could be strengthened.",
                    }
                )

    converged = len([i for i in issues if i["severity"] in ("HIGH", "MEDIUM")]) == 0
    return {"converged": converged, "issues": issues}


def write_markdown_report(
    map_name: str,
    vmf_path: Path,
    modes_metrics: List[ModeMetrics],
    health: Dict[str, Any],
    heatmap_path: Path,
    out_md: Path,
) -> None:
    lines: List[str] = []
    lines.append(f"# Automated Bot Simulation Telemetry Report: `{map_name}`")
    lines.append("")
    lines.append(f"- **VMF Source:** `{vmf_path.as_posix()}`")
    lines.append(f"- **Overhead Heatmap:** `{heatmap_path.as_posix()}`")
    lines.append(f"- **Convergence Status:** **{'CONVERGED (PASS)' if health['converged'] else 'NEEDS ITERATION'}**")
    lines.append("")

    # 1. Side-by-side comparison table
    lines.append("## 1. 6v6 vs 12v12 Telemetry Comparison")
    lines.append("")
    headers = ["Metric"] + [f"{m.mode.upper()} ({m.bot_quota} bots)" for m in modes_metrics]
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("|" + "|".join(["---"] * len(headers)) + "|")

    def _row(label: str, fn) -> str:
        return "| " + label + " | " + " | ".join(str(fn(m)) for m in modes_metrics) + " |"

    lines.append(_row("Session Duration", lambda m: f"{m.duration_seconds:.0f}s"))
    lines.append(_row("Total Kills (RED / BLU / World)", lambda m: f"{m.total_kills} ({m.red_kills} / {m.blu_kills} / {m.world_kills})"))
    lines.append(
        _row(
            "RED Kill Share",
            lambda m: f"{m.red_kill_share:.1f}%" if m.red_kill_share is not None else "N/A",
        )
    )
    lines.append(
        _row(
            "Round Wins (RED - BLU)",
            lambda m: f"{m.red_wins} - {m.blu_wins}" + (f" ({m.red_winrate:.1f}% RED)" if m.red_winrate is not None else " (no round end)"),
        )
    )
    lines.append(_row("Point Captures (RED / BLU)", lambda m: f"{m.total_caps} ({m.red_caps} / {m.blu_caps})"))
    lines.append(_row("Cap Flips", lambda m: str(m.cap_flips)))
    lines.append(_row("Sniper Kill Share (<=25% target)", lambda m: f"{m.sniper_kill_share:.1f}% ({m.sniper_kills} kills)"))
    lines.append(_row("Stuck Events (Total)", lambda m: str(m.stuck_events_total)))
    lines.append(_row("Stuck Clusters (Outside Spawn)", lambda m: str(len(m.stuck_clusters_outside_spawn))))
    lines.append("")

    # 2. Class dominance breakdown
    lines.append("## 2. Class Dominance Breakdown")
    lines.append("")
    for mm in modes_metrics:
        lines.append(f"### {mm.mode.upper()} ({mm.bot_quota} Bots)")
        lines.append("")
        if not mm.class_kills:
            lines.append("- No kill telemetry recorded.")
            lines.append("")
            continue
        lines.append("| Class | Kills | Deaths | Kill Share |")
        lines.append("|---|---:|---:|---:|")
        all_cls = sorted(set(mm.class_kills.keys()) | set(mm.class_deaths.keys()), key=lambda c: mm.class_kills.get(c, 0), reverse=True)
        denom = max(1, mm.total_kills)
        for c in all_cls:
            k = mm.class_kills.get(c, 0)
            d = mm.class_deaths.get(c, 0)
            lines.append(f"| `{c}` | {k} | {d} | {100.0 * k / denom:.1f}% |")
        lines.append("")

    # 3. Zone utilization & Stuck-bot hotspots
    lines.append("## 3. Zone Utilization & Stuck-Bot Hotspots")
    lines.append("")
    for mm in modes_metrics:
        lines.append(f"### {mm.mode.upper()} Spatial Summary")
        lines.append("")
        if mm.zone_kills:
            z_str = ", ".join(f"`{k}`: {v}" for k, v in mm.zone_kills.items())
            lines.append(f"- **Kill Distribution by Zone:** {z_str}")
        else:
            lines.append("- **Kill Distribution by Zone:** None recorded")

        if mm.stuck_clusters_outside_spawn:
            lines.append("- **Stuck-Bot Clusters Outside Spawn:**")
            for cl in mm.stuck_clusters_outside_spawn[:8]:
                lines.append(
                    f"  - `Cluster #{cl.cluster_id}` at `({cl.x:.0f}, {cl.y:.0f}, {cl.z:.0f})` "
                    f"— `{cl.count}` samples, max `{cl.max_dur:.1f}s`, teams={cl.teams}, classes={cl.classes}"
                )
        else:
            lines.append("- **Stuck-Bot Clusters Outside Spawn:** None (`0`)")

        if mm.stuck_clusters_in_spawn:
            lines.append(f"- **Stuck-Bot Clusters Inside Spawn:** `{len(mm.stuck_clusters_in_spawn)}` (typically idle/waiting bots)")
        lines.append("")

    # 4. Next-Iteration Recommendations
    lines.append("## 4. Detected Issues & Next-Iteration Recommendations")
    lines.append("")
    if not health["issues"]:
        lines.append("- **All convergence criteria met!** No structural or flow regressions detected in this bot simulation.")
    else:
        for iss in health["issues"]:
            lines.append(f"- **[{iss['severity']}] `{iss['type']}` ({iss['mode']}):** {iss['detail']}")
    lines.append("")

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")


def analyze_session(
    map_name: str,
    vmf_path: Path,
    sim_dir: Path,
    modes: List[str],
    out_md: Path,
    out_png: Path,
    copy_png_paths: Optional[List[Path]] = None,
    copy_md_paths: Optional[List[Path]] = None,
) -> Dict[str, Any]:
    solids, entities, spawn_boxes = extract_vmf_context(vmf_path)
    modes_metrics: List[ModeMetrics] = []

    for mode in modes:
        meta_path = sim_dir / f"{map_name}_{mode}_meta.json"
        con_path = sim_dir / f"{map_name}_{mode}_console.log"
        srv_path = sim_dir / f"{map_name}_{mode}_server.log"
        meta: Dict[str, Any] = {}
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
        mm = parse_mode_logs(mode, con_path, srv_path, meta, spawn_boxes)
        modes_metrics.append(mm)

    health = evaluate_telemetry_health(modes_metrics)
    render_bot_heatmap(vmf_path, solids, entities, modes_metrics, out_png, map_name)
    write_markdown_report(map_name, vmf_path, modes_metrics, health, out_png, out_md)

    if copy_png_paths:
        for dst in copy_png_paths:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(out_png, dst)
    if copy_md_paths:
        for dst in copy_md_paths:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(out_md, dst)

    summary = {
        "map_name": map_name,
        "vmf_path": str(vmf_path),
        "out_md": str(out_md),
        "out_png": str(out_png),
        "health": health,
        "modes": [
            {
                k: v
                for k, v in asdict(m).items()
                if k not in ("kills", "caps", "wins", "stucks")
            }
            for m in modes_metrics
        ],
    }
    summary_path = sim_dir / "telemetry_summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze TF2 bot simulation telemetry and render overhead heatmaps")
    parser.add_argument("--map", default="koth_playtest_v8", help="Map name (without .bsp/.vmf)")
    parser.add_argument("--vmf", default="", help="Path to VMF (defaults to src/<map>.vmf)")
    parser.add_argument("--sim-dir", default="", help="Directory containing bot sim logs (defaults to reports/bot_sim/<map>)")
    parser.add_argument("--modes", default="6v6,12v12", help="Comma-separated modes to analyze")
    parser.add_argument("--out-md", default="", help="Output Markdown report path")
    parser.add_argument("--out-png", default="", help="Output heatmap PNG path")
    parser.add_argument("--copy-png", action="append", default=[], help="Additional destination path(s) to copy the PNG")
    parser.add_argument("--copy-md", action="append", default=[], help="Additional destination path(s) to copy the MD")
    args = parser.parse_args(argv)

    repo_root = _SCRIPT_DIR.parent
    vmf_path = Path(args.vmf) if args.vmf else (repo_root / "src" / f"{args.map}.vmf")
    sim_dir = Path(args.sim_dir) if args.sim_dir else (repo_root / "reports" / "bot_sim" / args.map)
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    out_md = Path(args.out_md) if args.out_md else (repo_root / "reports" / f"bot_telemetry_{args.map}.md")
    out_png = Path(args.out_png) if args.out_png else (repo_root / "reports" / "previews" / f"{args.map}_bot_heatmap.png")

    copy_pngs = [Path(p) for p in args.copy_png]
    copy_mds = [Path(p) for p in args.copy_md]

    summary = analyze_session(
        map_name=args.map,
        vmf_path=vmf_path,
        sim_dir=sim_dir,
        modes=modes,
        out_md=out_md,
        out_png=out_png,
        copy_png_paths=copy_pngs,
        copy_md_paths=copy_mds,
    )
    print(f"[ANALYZE] Wrote report: {out_md}")
    print(f"[ANALYZE] Wrote heatmap: {out_png}")
    print(f"[ANALYZE] Converged: {summary['health']['converged']} ({len(summary['health']['issues'])} issue(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
