#!/usr/bin/env python3
"""
Valve BSP v20 Reverse-Engineering Corpus Analyzer (`scripts/rea_koth_corpus.py`)

Programmatically inspects LUMP_ENTITIES (lump 0) and LUMP_MODELS (lump 14) across
all installed `koth_*.bsp` maps in TF2's `tf/maps` directory to extract empirical
human-scale, pacing, sustain, verticality, and dynamic-element benchmarks for
comparison against `koth_playtest_v4.bsp`.
"""

from __future__ import annotations

import json
import lzma
import math
import re
import statistics
import struct
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

LUMP_ENTITIES = 0
LUMP_MODELS = 14

_ENT_BLOCK_RE = re.compile(r"\{([^{}]*)\}", re.S)
_KV_RE = re.compile(r'"([^"]*)"\s+"([^"]*)"')

DYNAMIC_CLASSES = (
    "func_door_rotating",
    "func_movelinear",
    "func_tracktrain",
    "func_rotating",
    "func_conveyor",
    "trigger_push",
    "trigger_catapult",
    "logic_timer",
    "logic_case",
    "env_soundscape",
    "ambient_generic",
    "info_particle_system",
)


def parse_vec3(s: Optional[str]) -> Optional[Tuple[float, float, float]]:
    if not s:
        return None
    parts = s.strip().split()
    if len(parts) < 3:
        return None
    try:
        return (float(parts[0]), float(parts[1]), float(parts[2]))
    except ValueError:
        return None


def read_bsp_lump(fp, lump_idx: int) -> bytes:
    fp.seek(0)
    ident, version = struct.unpack("<4si", fp.read(8))
    if ident != b"VBSP":
        raise ValueError(f"Not a VBSP file: {ident!r}")
    fp.seek(8 + lump_idx * 16)
    fileofs, filelen, lump_ver, fourcc = struct.unpack("<iiii", fp.read(16))
    if filelen <= 0:
        return b""
    fp.seek(fileofs)
    raw = fp.read(filelen)
    if raw[:4] == b"LZMA":
        # Valve LZMA header: 'LZMA' (4) + actualSize (4) + lzmaSize (4) + props (5) + data
        actual_size, lzma_size = struct.unpack("<II", raw[4:12])
        props = raw[12:17]
        lzma_hdr = props + struct.pack("<Q", actual_size)
        return lzma.decompress(lzma_hdr + raw[17 : 17 + lzma_size])
    return raw


def parse_bsp_metrics(bsp_path: Path) -> Optional[Dict[str, Any]]:
    try:
        with bsp_path.open("rb") as fp:
            ent_bytes = read_bsp_lump(fp, LUMP_ENTITIES)
            mod_bytes = read_bsp_lump(fp, LUMP_MODELS)
    except Exception as exc:
        return {"map": bsp_path.stem, "error": str(exc)}

    # Model 0 = worldspawn bbox
    world_size = (0.0, 0.0, 0.0)
    if len(mod_bytes) >= 48:
        mins = struct.unpack("<3f", mod_bytes[0:12])
        maxs = struct.unpack("<3f", mod_bytes[12:24])
        world_size = (maxs[0] - mins[0], maxs[1] - mins[1], maxs[2] - mins[2])

    text = ent_bytes.decode("latin-1", errors="replace")
    ents: List[Dict[str, str]] = []
    by_class: Dict[str, List[Dict[str, str]]] = defaultdict(list)

    for m in _ENT_BLOCK_RE.finditer(text):
        d: Dict[str, str] = {}
        for km in _KV_RE.finditer(m.group(1)):
            k = km.group(1).lower()
            v = km.group(2)
            d[k] = v
        cn = d.get("classname", "unknown").lower()
        ents.append(d)
        by_class[cn].append(d)

    cps = by_class.get("team_control_point", [])
    cp_pos = parse_vec3(cps[0].get("origin")) if cps else (0.0, 0.0, 0.0)
    if cp_pos is None:
        cp_pos = (0.0, 0.0, 0.0)

    spawns = by_class.get("info_player_teamspawn", [])
    spawn_xy_dists: List[float] = []
    spawn_dz: List[float] = []
    for sp in spawns:
        org = parse_vec3(sp.get("origin"))
        if org:
            spawn_xy_dists.append(math.hypot(org[0] - cp_pos[0], org[1] - cp_pos[1]))
            spawn_dz.append(org[2] - cp_pos[2])

    # Health & ammo packs
    hp_counts = Counter()
    ammo_counts = Counter()
    pickup_xy_dists: List[float] = []
    pickup_zs: List[float] = []
    for sz in ("small", "medium", "full"):
        for e in by_class.get(f"item_healthkit_{sz}", []):
            hp_counts[sz] += 1
            org = parse_vec3(e.get("origin"))
            if org:
                pickup_xy_dists.append(math.hypot(org[0] - cp_pos[0], org[1] - cp_pos[1]))
                pickup_zs.append(org[2])
        for e in by_class.get(f"item_ammopack_{sz}", []):
            ammo_counts[sz] += 1
            org = parse_vec3(e.get("origin"))
            if org:
                pickup_xy_dists.append(math.hypot(org[0] - cp_pos[0], org[1] - cp_pos[1]))
                pickup_zs.append(org[2])

    dyn_counts = {cn: len(by_class.get(cn, [])) for cn in DYNAMIC_CLASSES}

    # Check if logic_timer uses random intervals
    random_timers = sum(1 for lt in by_class.get("logic_timer", []) if lt.get("userandomtime") == "1")

    return {
        "map": bsp_path.stem,
        "world_x": round(world_size[0], 0),
        "world_y": round(world_size[1], 0),
        "world_z": round(world_size[2], 0),
        "major_span": round(max(world_size[0], world_size[1]), 0),
        "minor_span": round(min(world_size[0], world_size[1]), 0),
        "total_entities": len(ents),
        "spawns": len(spawns),
        "avg_spawn_xy_to_cp": round(statistics.mean(spawn_xy_dists), 1) if spawn_xy_dists else 0.0,
        "min_spawn_xy_to_cp": round(min(spawn_xy_dists), 1) if spawn_xy_dists else 0.0,
        "avg_spawn_dz": round(statistics.mean(spawn_dz), 1) if spawn_dz else 0.0,
        "hp_total": sum(hp_counts.values()),
        "hp_breakdown": f"{hp_counts['small']}S/{hp_counts['medium']}M/{hp_counts['full']}F",
        "ammo_total": sum(ammo_counts.values()),
        "ammo_breakdown": f"{ammo_counts['small']}S/{ammo_counts['medium']}M/{ammo_counts['full']}F",
        "min_pickup_xy": round(min(pickup_xy_dists), 0) if pickup_xy_dists else 0.0,
        "pickup_z_span": round(max(pickup_zs) - min(pickup_zs), 0) if len(pickup_zs) >= 2 else 0.0,
        "cubemaps": len(by_class.get("env_cubemap", [])),
        "random_timers": random_timers,
        "dynamic": dyn_counts,
    }


def main() -> None:
    maps_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\maps")
    bsps = sorted(maps_dir.glob("koth_*.bsp"))
    results = []
    for p in bsps:
        if "playtest_v3" in p.stem:
            continue
        m = parse_bsp_metrics(p)
        if m and "error" not in m:
            results.append(m)

    # Exclude Halloween event duplicates & meme maps when computing official baseline medians
    official_core = [
        r for r in results
        if not r["map"].endswith("_event")
        and r["map"] not in ("koth_playtest_v4", "koth_trainsawlaser")
        and r["avg_spawn_xy_to_cp"] > 0
    ]

    def med(key: str) -> float:
        return round(statistics.median([r[key] for r in official_core]), 1)

    def pct(key: str, q: float) -> float:
        vals = sorted(r[key] for r in official_core)
        return round(vals[int(q * (len(vals) - 1))], 1)

    print(f"Analyzed {len(results)} KOTH BSPs ({len(official_core)} core non-event official/community maps)\n")
    print("=== OFFICIAL/COMMUNITY KOTH CORPUS MEDIANS (p25 | MEDIAN | p75) ===")
    for lbl, k in [
        ("Major Span (Length)", "major_span"),
        ("Minor Span (Width)", "minor_span"),
        ("World Height (Z)", "world_z"),
        ("Avg Spawn->CP XY", "avg_spawn_xy_to_cp"),
        ("Min Spawn->CP XY", "min_spawn_xy_to_cp"),
        ("Total Health Kits", "hp_total"),
        ("Total Ammo Packs", "ammo_total"),
        ("Pickup Z Span", "pickup_z_span"),
        ("env_cubemap Count", "cubemaps"),
    ]:
        print(f"  {lbl:22s}: p25={pct(k,0.25):7.1f} | med={med(k):7.1f} | p75={pct(k,0.75):7.1f}")

    # Spotlight beloved classics + dynamic showcases + koth_playtest_v4
    spotlight = [
        "koth_viaduct", "koth_lakeside_final", "koth_harvest_final", "koth_highpass",
        "koth_king", "koth_brazil", "koth_suijin", "koth_sawmill", "koth_nucleus",
        "koth_badlands", "koth_cascade", "koth_lazarus", "koth_sharkbay", "koth_probed",
        "koth_rotunda", "koth_megalo", "koth_playtest_v4",
    ]
    by_name = {r["map"]: r for r in results}
    print("\n=== SPOTLIGHT MAPS ===")
    print(f"{'Map':22s} | {'Span (L x W x H)':19s} | {'Spwn->CP':8s} | {'HP':9s} | {'Ammo':9s} | {'Push':4s} | {'MovL':4s} | {'RotD':4s} | {'TrkT':4s} | {'RndT':4s} | {'SndS':4s}")
    for nm in spotlight:
        r = by_name.get(nm)
        if not r:
            continue
        d = r["dynamic"]
        span = f"{r['major_span']:.0f}x{r['minor_span']:.0f}x{r['world_z']:.0f}"
        print(
            f"{nm:22s} | {span:19s} | {r['avg_spawn_xy_to_cp']:7.0f}u | "
            f"{r['hp_breakdown']:9s} | {r['ammo_breakdown']:9s} | "
            f"{d['trigger_push']:4d} | {d['func_movelinear']:4d} | {d['func_door_rotating']:4d} | "
            f"{d['func_tracktrain']:4d} | {r['random_timers']:4d} | {d['env_soundscape']:4d}"
        )

    out_json = Path("reports/koth_corpus_rea.json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps({"core_count": len(official_core), "maps": results}, indent=2), encoding="utf-8")
    print(f"\nSaved full raw corpus metrics to {out_json}")


if __name__ == "__main__":
    main()
