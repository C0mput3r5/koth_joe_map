#!/usr/bin/env python3
"""
Pure-Python 2D + 3D Software Renderer for `src/koth_playtest_v5.vmf`.

Generates 4 high-resolution PNG previews directly from the actual 3D convex
brush polygons of `src/koth_playtest_v5.vmf` (zero external dependencies):
  1. `v5_overhead.png`    - Top-down annotated tactical overhead map
  2. `v5_elevation.png`   - Side-view X-Z vertical elevation cutaway
  3. `v5_3d_mid.png`      - 3D perspective view of Mid Arena & Swinging Pendulum
  4. `v5_3d_overview.png` - 3D aerial overview of the full outdoor map
"""

from __future__ import annotations

import argparse
import math
import shutil
import struct
import sys
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import gameplay_check as gc  # noqa: E402

Vec3 = am.Vec3
RGB = Tuple[int, int, int]


# ---------------------------------------------------------------------------
# Minimal Pure-Python PNG Encoder & 2D Rasterizer
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, width: int, height: int, bg: RGB = (20, 24, 30)) -> None:
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 3)
        self.fill(bg)

    def fill(self, col: RGB) -> None:
        r, g, b = col
        row = bytes((r, g, b)) * self.w
        for y in range(self.h):
            off = y * self.w * 3
            self.buf[off : off + self.w * 3] = row

    def fill_sky_gradient(self, top_col: RGB, bot_col: RGB) -> None:
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            r = int(top_col[0] * (1 - t) + bot_col[0] * t)
            g = int(top_col[1] * (1 - t) + bot_col[1] * t)
            b = int(top_col[2] * (1 - t) + bot_col[2] * t)
            row = bytes((r, g, b)) * self.w
            off = y * self.w * 3
            self.buf[off : off + self.w * 3] = row

    def set_px(self, x: int, y: int, col: RGB) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = col[0]
            self.buf[i + 1] = col[1]
            self.buf[i + 2] = col[2]

    def blend_px(self, x: int, y: int, col: RGB, alpha: float) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            ia = 1.0 - alpha
            self.buf[i] = int(self.buf[i] * ia + col[0] * alpha)
            self.buf[i + 1] = int(self.buf[i + 1] * ia + col[1] * alpha)
            self.buf[i + 2] = int(self.buf[i + 2] * ia + col[2] * alpha)

    def draw_line(self, x0: float, y0: float, x1: float, y1: float, col: RGB, alpha: float = 1.0) -> None:
        ix0, iy0, ix1, iy1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx = abs(ix1 - ix0)
        dy = abs(iy1 - iy0)
        sx = 1 if ix0 < ix1 else -1
        sy = 1 if iy0 < iy1 else -1
        err = dx - dy
        while True:
            if alpha >= 0.99:
                self.set_px(ix0, iy0, col)
            else:
                self.blend_px(ix0, iy0, col, alpha)
            if ix0 == ix1 and iy0 == iy1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                ix0 += sx
            if e2 < dx:
                err += dx
                iy0 += sy

    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, col: RGB, alpha: float = 1.0) -> None:
        xa, xb = max(0, min(x0, x1)), min(self.w - 1, max(x0, x1))
        ya, yb = max(0, min(y0, y1)), min(self.h - 1, max(y0, y1))
        if xa > xb or ya > yb:
            return
        if alpha >= 0.99:
            span = bytes(col) * (xb - xa + 1)
            for y in range(ya, yb + 1):
                off = (y * self.w + xa) * 3
                self.buf[off : off + len(span)] = span
        else:
            for y in range(ya, yb + 1):
                for x in range(xa, xb + 1):
                    self.blend_px(x, y, col, alpha)

    def fill_circle(self, cx: float, cy: float, r: int, col: RGB, outline: Optional[RGB] = None) -> None:
        icx, icy = int(round(cx)), int(round(cy))
        r2 = r * r
        ro2 = (r + 1) * (r + 1)
        for dy in range(-r - 1, r + 2):
            for dx in range(-r - 1, r + 2):
                d2 = dx * dx + dy * dy
                if d2 <= r2:
                    self.set_px(icx + dx, icy + dy, col)
                elif outline and d2 <= ro2:
                    self.set_px(icx + dx, icy + dy, outline)

    def fill_poly(
        self,
        pts: Sequence[Tuple[float, float]],
        col: RGB,
        outline: Optional[RGB] = None,
        alpha: float = 1.0,
    ) -> None:
        n = len(pts)
        if n < 3:
            return
        ys = [p[1] for p in pts]
        ymin = max(0, int(math.floor(min(ys))))
        ymax = min(self.h - 1, int(math.ceil(max(ys))))
        if ymin > ymax:
            return

        r, g, b = col
        w = self.w
        buf = self.buf
        for y in range(ymin, ymax + 1):
            yf = y + 0.5
            xs: List[float] = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yf < y2) or (y2 <= yf < y1):
                    t = (yf - y1) / (y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
            if len(xs) < 2:
                continue
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(math.floor(xs[k])))
                xb = min(w - 1, int(math.ceil(xs[k + 1])))
                if xa > xb:
                    continue
                if alpha >= 0.99:
                    span = bytes((r, g, b)) * (xb - xa + 1)
                    off = (y * w + xa) * 3
                    buf[off : off + len(span)] = span
                else:
                    ia = 1.0 - alpha
                    for x in range(xa, xb + 1):
                        off = (y * w + x) * 3
                        buf[off] = int(buf[off] * ia + r * alpha)
                        buf[off + 1] = int(buf[off + 1] * ia + g * alpha)
                        buf[off + 2] = int(buf[off + 2] * ia + b * alpha)

        if outline:
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                self.draw_line(x1, y1, x2, y2, outline)

    def save_png(self, path: Path) -> None:
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            off = y * stride
            raw.extend(self.buf[off : off + stride])

        def chunk(tag: bytes, data: bytes) -> bytes:
            return (
                struct.pack("!I", len(data))
                + tag
                + data
                + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            )

        ihdr = struct.pack("!IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), level=6))
            + chunk(b"IEND", b"")
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(png)


# Tiny 5x7 uppercase bitmap font for clean crisp labels
_FONT: Dict[str, List[str]] = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01110","10001","10000","10000","10000","10001","01110"],
    "D": ["11100","10010","10001","10001","10001","10010","11100"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "G": ["01110","10001","10000","10111","10001","10001","01110"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["01110","00100","00100","00100","00100","00100","01110"],
    "J": ["00111","00010","00010","00010","10010","10010","01100"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
    "Q": ["01110","10001","10001","10001","10101","10010","01101"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    "X": ["10001","10001","01010","00100","01010","10001","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    "Z": ["11111","00001","00010","00100","01000","10000","11111"],
    "0": ["01110","10011","10101","10101","11001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00110","01000","10000","11111"],
    "3": ["11110","00001","00001","01110","00001","00001","11110"],
    "4": ["00010","00110","01010","10010","11111","00010","00010"],
    "5": ["11111","10000","11110","00001","00001","10001","01110"],
    "6": ["01110","10000","11110","10001","10001","10001","01110"],
    "7": ["11111","00001","00010","00100","01000","01000","01000"],
    "8": ["01110","10001","10001","01110","10001","10001","01110"],
    "9": ["01110","10001","10001","01111","00001","00010","01100"],
    "-": ["00000","00000","00000","11111","00000","00000","00000"],
    ":": ["00000","00100","00100","00000","00100","00100","00000"],
    "/": ["00001","00010","00010","00100","01000","01000","10000"],
    "(": ["00010","00100","01000","01000","01000","00100","00010"],
    ")": ["01000","00100","00010","00010","00010","00100","01000"],
    "+": ["00000","00100","00100","11111","00100","00100","00000"],
    "=": ["00000","00000","11111","00000","11111","00000","00000"],
    ".": ["00000","00000","00000","00000","00000","01100","01100"],
    ",": ["00000","00000","00000","00000","00100","00100","01000"],
    " ": ["00000","00000","00000","00000","00000","00000","00000"],
}


def draw_text(canvas: Canvas, x: int, y: int, text: str, col: RGB = (245, 245, 245), scale: int = 2) -> None:
    cx = x
    for ch in text.upper():
        glyph = _FONT.get(ch, _FONT[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    canvas.fill_rect(cx + rx * scale, y + ry * scale, cx + (rx + 1) * scale - 1, y + (ry + 1) * scale - 1, col)
        cx += 6 * scale


# ---------------------------------------------------------------------------
# Material Color Palette (Matching v5 Outdoor Rail-Yard / Timber-Dam Theme)
# ---------------------------------------------------------------------------

def material_color(mat: str, owner: str = "world") -> Tuple[RGB, float]:
    mu = mat.upper()
    if owner == "func_door_rotating":
        if "IBEAM" in mu:
            return ((235, 145, 45), 1.0)  # High-vis industrial gantry orange/steel
        return ((215, 115, 35), 1.0)
    if "METALGRATE" in mu:
        return ((120, 195, 215), 0.55)  # See-through grate
    if "WOOD_BRIDGE" in mu:
        return ((204, 152, 82), 1.0)    # Golden timber ramps
    if "WOOD_WALL" in mu:
        return ((176, 86, 68), 1.0)     # Warm RED timber walls
    if "WOOD_FLOOR" in mu:
        return ((186, 126, 92), 1.0)    # RED timber decks
    if "BRICKWALL" in mu:
        return ((158, 74, 62), 1.0)     # Weathered brick / rubble
    if "WALL011" in mu:
        return ((118, 108, 102), 1.0)   # Rusted corrugated sheet metal
    if "METALWALL" in mu:
        return ((96, 128, 162), 1.0)    # Cool BLU steel walls
    if "CONCRETEFLOOR002" in mu:
        return ((126, 140, 154), 1.0)   # Weathered BLU concrete
    if "CONCRETEFLOOR003" in mu or "CONCRETEFLOOR004" in mu:
        return ((175, 170, 158), 1.0)   # Cracked sunlit concrete / trimp slabs
    if "CONCRETEWALL" in mu:
        return ((146, 142, 134), 1.0)   # Stained rebar concrete
    if "GRAVELGROUND" in mu:
        return ((132, 124, 112), 1.0)   # Gravel yard ground
    if "DIRTGROUND" in mu:
        return ((144, 124, 96), 1.0)    # Canyon earth
    if "IBEAM" in mu:
        return ((110, 114, 120), 1.0)
    return ((145, 145, 145), 1.0)


def extract_solid_faces(solid: gc.ConvexSolid) -> List[Tuple[List[Vec3], Vec3, str]]:
    """Extract ordered convex polygon faces (verts, outward_normal, material) from a ConvexSolid."""
    faces: List[Tuple[List[Vec3], Vec3, str]] = []
    if not solid.verts:
        return faces
    eps = 0.25
    for idx, (n_in, d) in enumerate(solid.planes):
        mat = solid.materials[idx] if idx < len(solid.materials) else "UNKNOWN"
        mu = mat.upper()
        if "NODRAW" in mu or "SKYBOX" in mu or "CLIP" in mu or "TRIGGER" in mu:
            continue
        fverts = [v for v in solid.verts if abs(am.vdot(n_in, v) - d) <= eps]
        if len(fverts) < 3:
            continue
        # Deduplicate close vertices
        uniq: List[Vec3] = []
        for v in fverts:
            if not any(am.dist3d(v, u) < 0.5 for u in uniq):
                uniq.append(v)
        if len(uniq) < 3:
            continue
        # Outward normal is -n_in
        n_out = (-n_in[0], -n_in[1], -n_in[2])
        # Build tangent basis on plane to sort vertices counter-clockwise
        cx = sum(v[0] for v in uniq) / len(uniq)
        cy = sum(v[1] for v in uniq) / len(uniq)
        cz = sum(v[2] for v in uniq) / len(uniq)
        ref = (0.0, 0.0, 1.0) if abs(n_out[2]) < 0.9 else (1.0, 0.0, 0.0)
        u = am.vnorm(am.vcross(ref, n_out))
        w = am.vcross(n_out, u)
        uniq.sort(key=lambda v: math.atan2(am.vdot((v[0] - cx, v[1] - cy, v[2] - cz), w), am.vdot((v[0] - cx, v[1] - cy, v[2] - cz), u)))
        faces.append((uniq, n_out, mat))
    return faces


# ---------------------------------------------------------------------------
# View 1: Top-Down Overhead Tactical Blueprint
# ---------------------------------------------------------------------------

def render_overhead(
    solids: List[gc.ConvexSolid],
    entities: List[am.VMFBlock],
    out_path: Path,
    ver_lbl: str = "V7",
) -> None:
    W, H = 1600, 860
    c = Canvas(W, H, bg=(22, 26, 33))

    # Map bounds with padding
    xmin, xmax = -5950.0, 5750.0
    ymin, ymax = -2650.0, 2650.0
    pad_l, pad_r, pad_t, pad_b = 50, 50, 70, 80
    scale = min((W - pad_l - pad_r) / (xmax - xmin), (H - pad_t - pad_b) / (ymax - ymin))
    ox = pad_l + 0.5 * ((W - pad_l - pad_r) - (xmax - xmin) * scale)
    oy = pad_t + 0.5 * ((H - pad_t - pad_b) - (ymax - ymin) * scale)

    def to_px(x: float, y: float) -> Tuple[float, float]:
        return (ox + (x - xmin) * scale, oy + (ymax - y) * scale)

    # 1024u Grid lines
    for gx in range(-5120, 5121, 1024):
        px, _ = to_px(gx, 0)
        c.draw_line(px, pad_t, px, H - pad_b, (40, 46, 56))
    for gy in range(-2048, 2049, 1024):
        _, py = to_px(0, gy)
        c.draw_line(pad_l, py, W - pad_r, py, (40, 46, 56))

    # Draw upward-facing faces sorted by Z so upper decks sit cleanly over lower ground
    draw_items: List[Tuple[float, List[Tuple[float, float]], RGB, float]] = []
    for s in solids:
        if s.is_non_vis_tool or s.is_skybox:
            continue
        # Skip huge skybox-touching outer ceiling slabs so we can see inside
        if s.bbox_min[2] >= 1200.0:
            continue
        for fverts, n_out, mat in extract_solid_faces(s):
            if n_out[2] <= 0.15:
                continue
            avg_z = sum(v[2] for v in fverts) / len(fverts)
            base_col, alpha = material_color(mat, s.owner)
            # Subtle height brightness boost
            zf = max(0.70, min(1.22, 0.72 + (avg_z / 1100.0) * 0.48))
            shaded = (
                min(255, int(base_col[0] * zf)),
                min(255, int(base_col[1] * zf)),
                min(255, int(base_col[2] * zf)),
            )
            pts2d = [to_px(v[0], v[1]) for v in fverts]
            draw_items.append((avg_z, pts2d, shaded, alpha))

    draw_items.sort(key=lambda it: it[0])
    for _, pts2d, col, alpha in draw_items:
        outline = (max(0, col[0] - 35), max(0, col[1] - 35), max(0, col[2] - 35))
        c.fill_poly(pts2d, col, outline=outline, alpha=alpha)

    # Overlay entities: spawns, doors, pickups, CP, pendulum arc
    for e in entities:
        cn = (e.get("classname") or "").lower()
        org = am.parse_vec3(e.get("origin"))
        if cn == "info_player_teamspawn" and org:
            px, py = to_px(org[0], org[1])
            col = (235, 65, 65) if (e.get("teamnum") == "2") else (65, 145, 245)
            c.fill_circle(px, py, 4, col, outline=(15, 15, 15))
        elif cn.startswith("item_healthkit_") and org:
            px, py = to_px(org[0], org[1])
            c.fill_rect(int(px) - 5, int(py) - 2, int(px) + 5, int(py) + 2, (70, 235, 95))
            c.fill_rect(int(px) - 2, int(py) - 5, int(px) + 2, int(py) + 5, (70, 235, 95))
        elif cn.startswith("item_ammopack_") and org:
            px, py = to_px(org[0], org[1])
            c.fill_rect(int(px) - 4, int(py) - 4, int(px) + 4, int(py) + 4, (245, 200, 55))
        elif cn == "prop_static" and org:
            mdl = (e.get("model") or "").lower()
            if any(k in mdl for k in ("props_foliage/", "hanging_vine", "fern_", "shrub_", "grass_")):
                px, py = to_px(org[0], org[1])
                c.fill_circle(px, py, 5, (58, 168, 74), outline=(22, 74, 30))
        elif cn == "func_door":
            bb = am.entity_bbox(e)
            if bb:
                p0 = to_px(bb[0][0], bb[0][1])
                p1 = to_px(bb[1][0], bb[1][1])
                c.fill_rect(int(min(p0[0], p1[0])) - 2, int(min(p0[1], p1[1])) - 2, int(max(p0[0], p1[0])) + 2, int(max(p0[1], p1[1])) + 2, (255, 235, 80))

    # Highlight CP & Pendulum swing corridor at (0, 0)
    cpx, cpy = to_px(0, 0)
    c.fill_circle(cpx, cpy, 10, (255, 215, 45), outline=(20, 20, 20))
    # Pendulum N-S swing envelope (Y = +-225u)
    p_top = to_px(0, 225)
    p_bot = to_px(0, -225)
    c.draw_line(p_top[0], p_top[1], p_bot[0], p_bot[1], (255, 150, 40))
    c.fill_circle(p_top[0], p_top[1], 4, (255, 150, 40))
    c.fill_circle(p_bot[0], p_bot[1], 4, (255, 150, 40))

    # Labels & Legend
    draw_text(c, 24, 16, f"KOTH PLAYTEST {ver_lbl} - OVERHEAD TACTICAL MAP (OVERGROWN CONSTRUCTION YARD)", (245, 245, 245), scale=2)
    draw_text(c, 24, 42, "RED SPAWN (WEST)  <---  ELEVATED CP + 3 PENDULUMS + 4 TRIMP RAMPS  --->  BLU SPAWN (EAST)", (185, 205, 225), scale=2)

    # Legend bar at bottom
    ly = H - 54
    legend = [
        ((158, 74, 62), "RED BRICK"),
        ((96, 128, 162), "BLU STEEL"),
        ((175, 170, 158), "TRIMP/FALL SLABS"),
        ((58, 168, 74), "FOLIAGE"),
        ((235, 145, 45), "PENDULUMS"),
        ((70, 235, 95), "HP"),
        ((245, 200, 55), "AMMO"),
    ]
    lx = 24
    for col, lbl in legend:
        c.fill_rect(lx, ly, lx + 16, ly + 16, col)
        draw_text(c, lx + 22, ly + 2, lbl, (230, 230, 230), scale=2)
        lx += 22 + len(lbl) * 12 + 24

    c.save_png(out_path)


# ---------------------------------------------------------------------------
# View 2: Side Elevation X-Z Cutaway
# ---------------------------------------------------------------------------

def render_elevation(solids: List[gc.ConvexSolid], out_path: Path, ver_lbl: str = "V7") -> None:
    W, H = 1600, 620
    c = Canvas(W, H, bg=(22, 26, 33))
    c.fill_sky_gradient((82, 128, 178), (226, 204, 176))  # Warm sky_hydro_01 sky!

    xmin, xmax = -5950.0, 5750.0
    zmin, zmax = -80.0, 1520.0
    pad_l, pad_r, pad_t, pad_b = 70, 50, 64, 60
    sx = (W - pad_l - pad_r) / (xmax - xmin)
    sz = (H - pad_t - pad_b) / (zmax - zmin)

    def to_px(x: float, z: float) -> Tuple[float, float]:
        return (pad_l + (x - xmin) * sx, H - pad_b - (z - zmin) * sz)

    # Elevation reference lines
    for rz, lbl in [(64, "Z=64 UNDERPASS"), (320, "Z=320 CP FLOOR"), (544, "Z=544 SPAWN"), (896, "Z=896 PENDULUM PIVOT"), (1408, "Z=1408 SKYBOX")]:
        _, py = to_px(0, rz)
        c.draw_line(pad_l, py, W - pad_r, py, (255, 255, 255), alpha=0.35)
        draw_text(c, 74, int(py) - 14, lbl, (30, 35, 45), scale=1)

    # Draw solids near the center corridor (|Y| <= 1200) sorted by Y back-to-front
    vis = [s for s in solids if not s.is_non_vis_tool and not s.is_skybox and s.bbox_min[1] <= 1200 and s.bbox_max[1] >= -1200]
    vis.sort(key=lambda s: -s.center[1])
    for s in vis:
        base_col, alpha = material_color(s.materials[0] if s.materials else "", s.owner)
        p0 = to_px(s.bbox_min[0], s.bbox_min[2])
        p1 = to_px(s.bbox_max[0], s.bbox_max[2])
        x0, x1 = int(min(p0[0], p1[0])), int(max(p0[0], p1[0]))
        y0, y1 = int(min(p0[1], p1[1])), int(max(p0[1], p1[1]))
        c.fill_rect(x0, y0, x1, y1, base_col, alpha=min(0.82, alpha))
        c.draw_line(x0, y0, x1, y0, (35, 35, 40), alpha=0.5)
        c.draw_line(x0, y1, x1, y1, (35, 35, 40), alpha=0.5)

    # Highlight CP & Pendulum
    cpx, cpy = to_px(0, 320)
    c.fill_circle(cpx, cpy, 8, (255, 215, 45), outline=(20, 20, 20))
    draw_text(c, 24, 16, f"KOTH PLAYTEST {ver_lbl} - SIDE ELEVATION PROFILE (X-Z CUTAWAY, SKY HYDRO 01)", (25, 30, 40), scale=2)

    c.save_png(out_path)


# ---------------------------------------------------------------------------
# Views 3 & 4: Real 3D Perspective Shaded Polygon Renderer
# ---------------------------------------------------------------------------

def render_3d_view(
    solids: List[gc.ConvexSolid],
    cam_pos: Vec3,
    look_at: Vec3,
    fov_deg: float,
    title: str,
    out_path: Path,
    max_dist: float = 12000.0,
    foliage_pts: Optional[List[Vec3]] = None,
) -> None:
    W, H = 1280, 760
    c = Canvas(W, H)
    # Warm sunlit sky_hydro_01 sky-to-horizon gradient
    c.fill_sky_gradient((68, 122, 182), (232, 206, 174))

    # Camera orthonormal basis
    fwd = am.vnorm(am.vsub(look_at, cam_pos))
    right = am.vnorm(am.vcross(fwd, (0.0, 0.0, 1.0)))
    up = am.vcross(right, fwd)

    f = (0.5 * W) / math.tan(math.radians(fov_deg * 0.5))

    # Sun direction matching light_environment (angles="0 51 0", pitch="-37")
    yaw_r = math.radians(51.0)
    pitch_r = math.radians(37.0)
    sun_dir = am.vnorm((
        -math.cos(pitch_r) * math.cos(yaw_r),
        -math.cos(pitch_r) * math.sin(yaw_r),
        math.sin(pitch_r),
    ))
    fog_col = (216, 204, 188)

    polys: List[Tuple[float, List[Tuple[float, float]], RGB, float]] = []

    for s in solids:
        if s.is_non_vis_tool or s.is_skybox:
            continue
        if am.dist3d(s.center, cam_pos) > max_dist:
            continue
        for fverts, n_out, mat in extract_solid_faces(s):
            # Backface culling
            to_cam = am.vsub(cam_pos, fverts[0])
            if am.vdot(n_out, to_cam) <= 0.0:
                continue

            # Transform vertices to camera space
            cam_pts: List[Vec3] = []
            all_behind = True
            any_near = False
            for v in fverts:
                rel = am.vsub(v, cam_pos)
                cz = am.vdot(rel, fwd)
                cx = am.vdot(rel, right)
                cy = am.vdot(rel, up)
                if cz > 16.0:
                    all_behind = False
                if cz <= 16.0:
                    any_near = True
                cam_pts.append((cx, cy, cz))
            if all_behind or any_near:
                continue

            proj: List[Tuple[float, float]] = []
            depth_sum = 0.0
            for cx, cy, cz in cam_pts:
                px = 0.5 * W + (cx / cz) * f
                py = 0.5 * H - (cy / cz) * f
                proj.append((px, py))
                depth_sum += cz
            avg_depth = depth_sum / len(cam_pts)

            # Skip completely offscreen polygons
            if max(p[0] for p in proj) < 0 or min(p[0] for p in proj) >= W:
                continue
            if max(p[1] for p in proj) < 0 or min(p[1] for p in proj) >= H:
                continue

            # Sun + ambient shading + warm outdoor atmospheric fog
            base_col, alpha = material_color(mat, s.owner)
            ndotl = max(0.0, am.vdot(n_out, sun_dir))
            hemi = 0.5 + 0.5 * n_out[2]
            lit = 0.38 + 0.52 * ndotl + 0.16 * hemi
            r = min(255, int(base_col[0] * lit))
            g = min(255, int(base_col[1] * lit))
            b = min(255, int(base_col[2] * lit))

            # Distance fog matching env_fog_controller (1500..6800, max 0.55)
            fog_t = max(0.0, min(0.55, ((avg_depth - 1500.0) / 5300.0) * 0.55))
            r = int(r * (1 - fog_t) + fog_col[0] * fog_t)
            g = int(g * (1 - fog_t) + fog_col[1] * fog_t)
            b = int(b * (1 - fog_t) + fog_col[2] * fog_t)

            polys.append((avg_depth, proj, (r, g, b), alpha))

    # Painter's algorithm: farthest polygons first
    polys.sort(key=lambda p: p[0], reverse=True)
    for _, proj, col, alpha in polys:
        edge = (max(0, col[0] - 28), max(0, col[1] - 28), max(0, col[2] - 28))
        c.fill_poly(proj, col, outline=edge, alpha=alpha)

    # Overlay foliage markers in 3D perspective
    if foliage_pts:
        f_draw = []
        for fv in foliage_pts:
            if am.dist3d(fv, cam_pos) > max_dist:
                continue
            rel = am.vsub(fv, cam_pos)
            cz = am.vdot(rel, fwd)
            if cz <= 32.0:
                continue
            cx = am.vdot(rel, right)
            cy = am.vdot(rel, up)
            px = 0.5 * W + (cx / cz) * f
            py = 0.5 * H - (cy / cz) * f
            if 0 <= px < W and 0 <= py < H:
                rad = max(3, min(14, int(18000.0 / cz)))
                f_draw.append((cz, px, py, rad))
        f_draw.sort(key=lambda it: it[0], reverse=True)
        for _, px, py, rad in f_draw:
            c.fill_circle(px, py, rad, (58, 162, 70), outline=(26, 82, 34))

    # Top title banner
    c.fill_rect(0, 0, W - 1, 44, (18, 22, 28), alpha=0.72)
    draw_text(c, 18, 14, title, (245, 245, 245), scale=2)
    c.save_png(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 2D/3D previews of a VMF.")
    parser.add_argument("--vmf", type=Path, default=Path("src/koth_playtest_v6.vmf"))
    parser.add_argument("--prefix", type=str, default="v6")
    args = parser.parse_args()

    vmf_path = args.vmf
    pref = args.prefix
    ver_lbl = pref.upper()
    out_dir = Path("reports/previews")
    artifact_dir = Path(r"C:\Users\HOME\.gemini\antigravity\brain\bc5487e8-efc4-4c94-8365-3104d7e27ac9")

    vmf = am.parse_vmf(vmf_path)
    world = vmf.get_children("world")[0]
    entities = vmf.get_children("entity")

    solids: List[gc.ConvexSolid] = []
    for sb in world.get_children("solid"):
        cs = gc.parse_convex_solid(sb, "world")
        if cs:
            solids.append(cs)
    for ent in entities:
        cn = (ent.get("classname") or "").lower()
        if cn in ("func_detail", "func_door", "func_door_rotating", "func_brush"):
            for sb in ent.get_children("solid"):
                cs = gc.parse_convex_solid(sb, cn)
                if cs:
                    solids.append(cs)

    files = [
        out_dir / f"{pref}_overhead.png",
        out_dir / f"{pref}_elevation.png",
        out_dir / f"{pref}_3d_mid.png",
        out_dir / f"{pref}_3d_overview.png",
    ]

    foliage_pts: List[Vec3] = []
    for ent in entities:
        if (ent.get("classname") or "").lower() == "prop_static":
            mdl = (ent.get("model") or "").lower()
            if any(k in mdl for k in ("props_foliage/", "hanging_vine", "fern_", "shrub_", "grass_")):
                org = am.parse_vec3(ent.get("origin"))
                if org:
                    foliage_pts.append(org)

    print(f"Rendering 1/4: Top-down overhead map ({ver_lbl})...")
    render_overhead(solids, entities, files[0], ver_lbl=ver_lbl)

    print(f"Rendering 2/4: Side elevation cutaway ({ver_lbl})...")
    render_elevation(solids, files[1], ver_lbl=ver_lbl)

    print(f"Rendering 3/4: 3D Mid Arena, Foliage, Fallen Walls & Trimp Ramps ({ver_lbl})...")
    render_3d_view(
        solids,
        cam_pos=(120.0, -1150.0, 640.0),
        look_at=(0.0, 0.0, 440.0),
        fov_deg=78.0,
        title=f"KOTH PLAYTEST {ver_lbl} - 3D MID OVERGROWN YARD, FALLEN WALLS AND TRIMP RAMPS",
        out_path=files[2],
        max_dist=5200.0,
        foliage_pts=foliage_pts,
    )

    print(f"Rendering 4/4: 3D Aerial Outdoor Overview ({ver_lbl})...")
    render_3d_view(
        solids,
        cam_pos=(-1800.0, -4400.0, 4400.0),
        look_at=(0.0, 0.0, 200.0),
        fov_deg=65.0,
        title=f"KOTH PLAYTEST {ver_lbl} - 3D AERIAL OVERVIEW (OVERGROWN CONSTRUCTION YARD)",
        out_path=files[3],
        max_dist=13000.0,
        foliage_pts=foliage_pts,
    )

    # Copy previews to artifact dir for direct embedding in artifact gallery
    for f in files:
        shutil.copy2(f, artifact_dir / f.name)
        print(f"Saved {f} and {artifact_dir / f.name}")


if __name__ == "__main__":
    main()
