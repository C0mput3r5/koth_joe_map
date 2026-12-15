#!/usr/bin/env python3
"""
Hands-Off Autonomous Closed-Loop TF2 Map Optimization Controller
(`scripts/auto_optimize_loop.py`)

Pipeline per iteration:
  1. Run headless 6v6 + 12v12 bot simulations via `scripts/run_bot_sim.ps1`.
  2. Parse combat/capture/stuck-bot logs via `scripts/analyze_bot_telemetry.py`
     and generate `reports/bot_telemetry_<map>.md` +
     `reports/previews/<map>_bot_heatmap.png`.
  3. Evaluate convergence criteria:
       - RED/BLU winrate (or kill-share proxy) within 40-60%
       - Zero persistent stuck-bot clusters outside spawn
       - Healthy capture activity (> 0 caps)
       - Sniper kill share <= 25%
  4. If issues are detected and iterations remain, generate a non-destructive
     next VMF (`src/<base>_iter<N>.vmf`, never modifying the base VMF) with
     safe, 180-degree rotationally symmetric, 16u-snapped geometry/entity fixes:
       - Stuck-bot hotspot -> symmetric 16u-snapped `TOOLS/TOOLSPLAYERCLIP`
         smoothing ramp / chamfer pad
       - Sniper dominance -> symmetric 16u-snapped `func_detail` cover baffle
         along the longest observed sniper corridor
       - Unused flank lanes -> symmetric 16u-snapped flank sustain pickups
         (`item_healthkit_small` + `item_ammopack_medium`)
  5. Recompile via `scripts/compile_v3.ps1 -CopyToTf2` and validate via
     `scripts/run_qa.py` (rejecting any structural regression).
  6. Log every iteration's before/after metrics and patches to
     `reports/auto_optimize_history.md`, guaranteeing zero orphan TF2 processes.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import analyze_bot_telemetry as abt  # noqa: E402
import audit_map as am  # noqa: E402
import build_v4 as b4  # noqa: E402
import gameplay_check as gc  # noqa: E402
import run_qa as rqa  # noqa: E402

REPO_ROOT = _SCRIPT_DIR.parent
Vec3 = Tuple[float, float, float]


def snap16(v: float) -> float:
    return float(int(round(v / 16.0)) * 16)


def cleanup_orphan_tf2_processes() -> None:
    """Ensure zero orphan srcds/tf_win64 processes remain on Windows."""
    cmd = (
        "Get-Process -Name 'tf_win64','tf','srcds','srcds_win64' -ErrorAction SilentlyContinue | "
        "Stop-Process -Force -ErrorAction SilentlyContinue"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", cmd],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except Exception:
        pass


def _extract_exclusion_zones(root: am.VMFBlock) -> List[Tuple[Vec3, Vec3]]:
    """Collect AABBs of spawns, respawnrooms, capture areas, and doors to never obstruct."""
    zones: List[Tuple[Vec3, Vec3]] = []
    for e in root.get_children("entity"):
        cn = (e.get("classname") or "").lower()
        if cn in ("func_respawnroom", "trigger_capture_area", "func_door", "func_door_rotating"):
            for s in e.get_children("solid"):
                cs = gc.parse_convex_solid(s, cn)
                if cs:
                    zones.append((cs.bbox_min, cs.bbox_max))
        elif cn == "info_player_teamspawn":
            org = am.parse_vec3(e.get("origin"))
            if org:
                zones.append(
                    (
                        (org[0] - 64.0, org[1] - 64.0, org[2] - 16.0),
                        (org[0] + 64.0, org[1] + 64.0, org[2] + 96.0),
                    )
                )
    # Also keep a 160u clear ring around the Mid CP origin (0, 0)
    zones.append(((-160.0, -160.0, 256.0), (160.0, 160.0, 512.0)))
    return zones


def _bbox_overlaps_any(bmin: Vec3, bmax: Vec3, zones: Sequence[Tuple[Vec3, Vec3]], pad: float = 16.0) -> bool:
    for zmin, zmax in zones:
        if (
            bmin[0] < zmax[0] + pad
            and bmax[0] > zmin[0] - pad
            and bmin[1] < zmax[1] + pad
            and bmax[1] > zmin[1] - pad
            and bmin[2] < zmax[2] + pad
            and bmax[2] > zmin[2] - pad
        ):
            return True
    return False


def _find_floor_z(solids: Sequence[gc.ConvexSolid], x: float, y: float, approx_z: float) -> float:
    """Find the highest walkable solid top at or below approx_z + 8 at (x, y), snapped to 16u."""
    best_z: Optional[float] = None
    for s in solids:
        if s.is_non_vis_tool or s.is_skybox:
            continue
        if s.bbox_min[0] - 8 <= x <= s.bbox_max[0] + 8 and s.bbox_min[1] - 8 <= y <= s.bbox_max[1] + 8:
            top_z = s.bbox_max[2]
            if top_z <= approx_z + 8.0:
                if best_z is None or top_z > best_z:
                    best_z = top_z
    return snap16(best_z if best_z is not None else approx_z)


def _overlaps_existing_wall(bmin: Vec3, bmax: Vec3, solids: Sequence[gc.ConvexSolid]) -> bool:
    """Return True if candidate AABB overlaps an existing solid wall/obstacle above floor level."""
    for s in solids:
        if s.is_non_vis_tool or s.is_skybox:
            continue
        if s.bbox_max[2] <= bmin[2] + 16.0:
            continue
        if (
            bmin[0] < s.bbox_max[0] - 1.0
            and bmax[0] > s.bbox_min[0] + 1.0
            and bmin[1] < s.bbox_max[1] - 1.0
            and bmax[1] > s.bbox_min[1] + 1.0
            and bmin[2] < s.bbox_max[2] - 1.0
            and bmax[2] > s.bbox_min[2] + 1.0
        ):
            return True
    return False


def _make_func_detail(ids: b4.IDAllocator, solid_blks: List[am.VMFBlock]) -> am.VMFBlock:
    return am.VMFBlock(
        name="entity",
        props=[
            ("id", ids.alloc()),
            ("classname", "func_detail"),
        ],
        children=solid_blks,
    )


def _make_pickup(ids: b4.IDAllocator, classname: str, x: float, y: float, z: float) -> am.VMFBlock:
    return am.VMFBlock(
        name="entity",
        props=[
            ("id", ids.alloc()),
            ("classname", classname),
            ("angles", "0 0 0"),
            ("origin", f"{int(snap16(x))} {int(snap16(y))} {int(snap16(z))}"),
        ],
    )


def apply_autonomous_fixes(
    src_vmf: Path,
    dst_vmf: Path,
    telemetry_summary: Dict[str, Any],
    iteration: int,
) -> List[str]:
    """
    Generate a non-destructive next VMF iteration from `src_vmf` -> `dst_vmf`
    with safe, 180-degree rotationally symmetric, 16u-snapped fixes based on
    detected telemetry issues. Returns a list of applied patch descriptions.
    """
    if src_vmf.resolve() == dst_vmf.resolve():
        raise ValueError("Refusing to overwrite source VMF in place; dst_vmf must be distinct.")

    root = am.parse_vmf(src_vmf)
    worlds = root.get_children("world")
    world = worlds[0] if worlds else None
    if world is None:
        raise RuntimeError(f"VMF missing world block: {src_vmf}")

    ids = b4.IDAllocator(root)
    zones = _extract_exclusion_zones(root)
    solids, _, _ = abt.extract_vmf_context(src_vmf)
    issues = telemetry_summary.get("health", {}).get("issues", [])

    applied: List[str] = []
    placed_xy: List[Tuple[float, float]] = []

    def _too_close(x: float, y: float, min_dist: float = 192.0) -> bool:
        return any(math.hypot(x - px, y - py) < min_dist for px, py in placed_xy)

    # 1. Smooth persistent stuck-bot clusters with symmetric 16u-snapped playerclip chamfers
    stuck_clusters: List[Dict[str, Any]] = []
    for iss in issues:
        if iss.get("type") == "stuck_bot_clusters":
            stuck_clusters.extend(iss.get("clusters", []))
    stuck_clusters.sort(key=lambda c: c.get("count", 0), reverse=True)

    for cl in stuck_clusters[:2]:
        cx = snap16(float(cl["x"]))
        cy = snap16(float(cl["y"]))
        cz = _find_floor_z(solids, cx, cy, float(cl["z"]))
        if _too_close(cx, cy):
            continue
        # Place a low 64x64x16 walkable playerclip smoothing pad symmetrically at (cx, cy) and (-cx, -cy)
        bmin_a = (cx - 32.0, cy - 32.0, cz)
        bmax_a = (cx + 32.0, cy + 32.0, cz + 16.0)
        bmin_b = (-cx - 32.0, -cy - 32.0, cz)
        bmax_b = (-cx + 32.0, -cy + 32.0, cz + 16.0)
        if _bbox_overlaps_any(bmin_a, bmax_a, zones) or _bbox_overlaps_any(bmin_b, bmax_b, zones):
            continue

        s_a = b4.make_box_solid(ids, bmin_a[0], bmin_a[1], bmin_a[2], bmax_a[0], bmax_a[1], bmax_a[2], b4.MAT_PLAYERCLIP)
        world.children.append(s_a)
        if math.hypot(cx, cy) >= 64.0:
            s_b = b4.make_box_solid(ids, bmin_b[0], bmin_b[1], bmin_b[2], bmax_b[0], bmax_b[1], bmax_b[2], b4.MAT_PLAYERCLIP)
            world.children.append(s_b)
        placed_xy.append((cx, cy))
        placed_xy.append((-cx, -cy))
        applied.append(
            f"Stuck-bot smoothing pad (TOOLSPLAYERCLIP 64x64x16, 16u-snapped) at ({int(cx)}, {int(cy)}, {int(cz)}) and symmetric mirror ({int(-cx)}, {int(-cy)}, {int(cz)})"
        )

    # 2. Break sniper-dominant corridors with symmetric 16u-snapped func_detail cover baffles
    sniper_corridors: List[Dict[str, Any]] = []
    for iss in issues:
        if iss.get("type") == "sniper_dominance":
            sniper_corridors.extend(iss.get("corridors", []))
    sniper_corridors.sort(key=lambda s: s.get("dist", 0.0), reverse=True)

    for sc in sniper_corridors[:1]:
        mid = sc.get("mid_pos")
        if not mid or len(mid) != 3:
            continue
        mx = snap16(float(mid[0]))
        my = snap16(float(mid[1]))
        mz = _find_floor_z(solids, mx, my, float(mid[2]))
        if _too_close(mx, my):
            continue
        # Orient 16u-snapped cover baffle perpendicular to the sniper shot vector
        a_pos = sc.get("a_pos")
        v_pos = sc.get("v_pos")
        hx, hy = 16.0, 64.0
        if a_pos and v_pos and len(a_pos) >= 2 and len(v_pos) >= 2:
            if abs(float(v_pos[1]) - float(a_pos[1])) > abs(float(v_pos[0]) - float(a_pos[0])):
                hx, hy = 64.0, 16.0
        bmin_a = (mx - hx, my - hy, mz)
        bmax_a = (mx + hx, my + hy, mz + 96.0)
        bmin_b = (-mx - hx, -my - hy, mz)
        bmax_b = (-mx + hx, -my + hy, mz + 96.0)
        if _bbox_overlaps_any(bmin_a, bmax_a, zones) or _bbox_overlaps_any(bmin_b, bmax_b, zones):
            continue
        if _overlaps_existing_wall(bmin_a, bmax_a, solids) or _overlaps_existing_wall(bmin_b, bmax_b, solids):
            continue

        baffle_a = b4.make_box_solid(
            ids, bmin_a[0], bmin_a[1], bmin_a[2], bmax_a[0], bmax_a[1], bmax_a[2],
            "CONCRETE/CONCRETEWALL011A", mat_top="CONCRETE/CONCRETEFLOOR003A",
        )
        root.children.append(_make_func_detail(ids, [baffle_a]))
        if math.hypot(mx, my) >= 96.0:
            baffle_b = b4.make_box_solid(
                ids, bmin_b[0], bmin_b[1], bmin_b[2], bmax_b[0], bmax_b[1], bmax_b[2],
                "CONCRETE/CONCRETEWALL011A", mat_top="CONCRETE/CONCRETEFLOOR003A",
            )
            root.children.append(_make_func_detail(ids, [baffle_b]))
        placed_xy.append((mx, my))
        placed_xy.append((-mx, -my))
        applied.append(
            f"Sniper sightline cover baffle (func_detail {int(hx*2)}x{int(hy*2)}x96, 16u-snapped) at ({int(mx)}, {int(my)}, {int(mz)}) and symmetric mirror ({int(-mx)}, {int(-my)}, {int(mz)})"
        )

    # 3. Strengthen unused flank lanes with symmetric flank sustain pickups
    has_unused_flanks = any(iss.get("type") == "unused_flanks" for iss in issues)
    if has_unused_flanks:
        # Place symmetric small HP + medium ammo along the flank lane (offset by iteration to avoid stacking)
        fx = snap16(768.0 + (iteration - 1) * 128.0)
        fy = snap16(960.0)
        fz = _find_floor_z(solids, fx, fy, 320.0) + 16.0
        bmin_a = (fx - 32.0, fy - 32.0, fz - 16.0)
        bmax_a = (fx + 32.0, fy + 32.0, fz + 48.0)
        bmin_b = (-fx - 32.0, -fy - 32.0, fz - 16.0)
        bmax_b = (-fx + 32.0, -fy + 32.0, fz + 48.0)
        if not (_bbox_overlaps_any(bmin_a, bmax_a, zones) or _bbox_overlaps_any(bmin_b, bmax_b, zones)):
            root.children.append(_make_pickup(ids, "item_healthkit_small", fx, fy, fz))
            root.children.append(_make_pickup(ids, "item_ammopack_medium", fx + 48.0, fy, fz))
            root.children.append(_make_pickup(ids, "item_healthkit_small", -fx, -fy, fz))
            root.children.append(_make_pickup(ids, "item_ammopack_medium", -fx - 48.0, -fy, fz))
            applied.append(
                f"Flank sustain pair (small HP + medium ammo, 16u-snapped) at ({int(fx)}, {int(fy)}, {int(fz)}) and symmetric mirror ({int(-fx)}, {int(-fy)}, {int(fz)})"
            )

    if applied:
        dst_vmf.parent.mkdir(parents=True, exist_ok=True)
        dst_vmf.write_text(b4.serialize_vmf(root), encoding="utf-8")
    return applied


def run_simulation(map_name: str, modes: str, duration: int, difficulty: int) -> None:
    ps1 = _SCRIPT_DIR / "run_bot_sim.ps1"
    cmd = [
        "powershell",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(ps1),
        "-MapName",
        map_name,
        "-Modes",
        modes,
        "-DurationSeconds",
        str(duration),
        "-BotDifficulty",
        str(difficulty),
    ]
    print(f"[LOOP] Running bot simulation: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"run_bot_sim.ps1 failed for {map_name} (exit code {proc.returncode})")


def run_compile(map_name: str, full_compile: bool) -> None:
    ps1 = _SCRIPT_DIR / "compile_v3.ps1"
    cmd = [
        "powershell",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(ps1),
        "-MapName",
        map_name,
        "-CopyToTf2",
    ]
    if not full_compile:
        cmd.append("-Fast")
    print(f"[LOOP] Compiling {map_name}: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"compile_v3.ps1 failed for {map_name} (exit code {proc.returncode})")


def _extract_qa_counts(qa_data: Dict[str, Any]) -> Dict[str, Any]:
    findings = qa_data.get("findings", [])
    struct_crits = [
        f for f in findings
        if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
    ]
    total_crits = [f for f in findings if f.severity == "CRITICAL"]
    off_grid = 0
    for f in findings:
        if f.category == "Grid Alignment":
            # Message format: "<N>/<M> axis-aligned world solids off 16u grid: ..."
            head = f.message.split("/", 1)[0].strip()
            if head.isdigit():
                off_grid = int(head)
            break
    return {
        "structural_criticals": len(struct_crits),
        "total_criticals": len(total_crits),
        "off_grid_aa": off_grid,
        "structural_messages": [f"[{f.category}] {f.message}" for f in struct_crits],
    }


def evaluate_qa_gate(
    baseline_vmf: Path,
    candidate_vmf: Path,
    prt_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Compare candidate VMF against baseline VMF via run_qa.audit_vmf_qa and reject regressions."""
    base_qa = rqa.audit_vmf_qa(baseline_vmf, prt_path=None, out_report=None)
    report_path = REPO_ROOT / "reports" / f"qa_review_{candidate_vmf.stem}.md"
    cand_qa = rqa.audit_vmf_qa(candidate_vmf, prt_path=prt_path, out_report=report_path)

    base_c = _extract_qa_counts(base_qa)
    cand_c = _extract_qa_counts(cand_qa)

    regressions: List[str] = []
    if cand_c["structural_criticals"] > 0 and cand_c["structural_criticals"] >= base_c["structural_criticals"]:
        if cand_c["structural_criticals"] > base_c["structural_criticals"]:
            regressions.append(
                f"New structural criticals: {base_c['structural_criticals']} -> {cand_c['structural_criticals']}"
            )
    if cand_c["total_criticals"] > base_c["total_criticals"]:
        regressions.append(
            f"New total criticals: {base_c['total_criticals']} -> {cand_c['total_criticals']}"
        )
    if cand_c["off_grid_aa"] > base_c["off_grid_aa"]:
        regressions.append(
            f"New off-grid solids: {base_c['off_grid_aa']} -> {cand_c['off_grid_aa']}"
        )

    passed = len(regressions) == 0
    return {
        "passed": passed,
        "regressions": regressions,
        "baseline": base_c,
        "candidate": cand_c,
        "report_path": str(report_path.relative_to(REPO_ROOT).as_posix()),
    }


def write_history_markdown(history: List[Dict[str, Any]], out_path: Path) -> None:
    lines: List[str] = []
    lines.append("# Autonomous Closed-Loop Map Optimization History")
    lines.append("")
    lines.append(f"- **Last Updated:** `{datetime.now().isoformat(timespec='seconds')}`")
    lines.append(f"- **Total Iterations Recorded:** `{len(history)}`")
    lines.append("")
    lines.append("## Iteration Summary Table")
    lines.append("")
    lines.append("| Iter | Map | Mode | Kills (R/B) | RED Winrate | Caps (Flips) | Sniper % | Stuck Clusters | Converged | Patches Applied |")
    lines.append("|---:|---|---|---|---:|---|---:|---:|---|---|")

    for entry in history:
        it = entry["iteration"]
        mname = entry["map_name"]
        conv = "YES" if entry["converged"] else "NO"
        patches = f"{len(entry.get('patches_applied', []))} -> `{entry.get('next_map', '-')}`" if entry.get("patches_applied") else "None"
        for mm in entry.get("modes", []):
            wr = f"{mm['red_winrate']:.1f}%" if mm.get("red_winrate") is not None else "N/A"
            lines.append(
                f"| {it} | `{mname}` | `{mm['mode']}` | {mm['total_kills']} ({mm['red_kills']}/{mm['blu_kills']}) | "
                f"{wr} | {mm['total_caps']} ({mm['cap_flips']}) | {mm['sniper_kill_share']:.1f}% | "
                f"{len(mm.get('stuck_clusters_outside_spawn', []))} | **{conv}** | {patches} |"
            )

    lines.append("")
    lines.append("## Detailed Iteration Log")
    lines.append("")
    for entry in history:
        lines.append(f"### Iteration {entry['iteration']}: `{entry['map_name']}`")
        lines.append("")
        lines.append(f"- **Converged:** `{entry['converged']}`")
        lines.append(f"- **Telemetry Report:** `{entry['out_md']}`")
        lines.append(f"- **Heatmap PNG:** `{entry['out_png']}`")
        if entry.get("issues"):
            lines.append("- **Detected Issues:**")
            for iss in entry["issues"]:
                lines.append(f"  - `[{iss['severity']}] {iss['type']} ({iss['mode']})`: {iss['detail']}")
        else:
            lines.append("- **Detected Issues:** None")
        if entry.get("patches_applied"):
            lines.append(f"- **Generated Next Iteration:** `{entry.get('next_vmf')}`")
            for p in entry["patches_applied"]:
                lines.append(f"  - {p}")
        if entry.get("qa_result"):
            qr = entry["qa_result"]
            status = "PASS (0 regressions)" if qr.get("passed") else f"REJECTED ({'; '.join(qr.get('regressions', []))})"
            bc = qr.get("baseline", {})
            cc = qr.get("candidate", {})
            lines.append(
                f"- **QA Regression Gate (`run_qa.py`):** **{status}** "
                f"(structural criticals: `{bc.get('structural_criticals', '?')} -> {cc.get('structural_criticals', '?')}`, "
                f"total criticals: `{bc.get('total_criticals', '?')} -> {cc.get('total_criticals', '?')}`, "
                f"off-grid solids: `{bc.get('off_grid_aa', '?')} -> {cc.get('off_grid_aa', '?')}`)"
            )
        lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Autonomous closed-loop TF2 bot-sim map optimizer")
    parser.add_argument("--map", default="koth_playtest_v8", help="Base map name (never modified in place)")
    parser.add_argument("--max-iters", type=int, default=3, help="Maximum optimization iterations")
    parser.add_argument("--modes", default="6v6,12v12", help="Comma-separated lobby modes")
    parser.add_argument("--duration", type=int, default=90, help="Seconds per mode per simulation")
    parser.add_argument("--bot-difficulty", type=int, default=2, help="TF2 bot difficulty (0-3)")
    parser.add_argument("--full-compile", action="store_true", help="Use full VVIS/VRAD instead of -Fast")
    parser.add_argument("--reuse-initial-sim", action="store_true", help="Reuse existing sim logs for iteration 0 if present")
    parser.add_argument("--dry-run", action="store_true", help="Skip live TF2 sim & VBSP compile; test telemetry->patch->QA->history pipeline")
    args = parser.parse_args(argv)

    base_map = args.map
    modes_list = [m.strip() for m in args.modes.split(",") if m.strip()]
    history: List[Dict[str, Any]] = []
    history_md = REPO_ROOT / "reports" / "auto_optimize_history.md"

    current_map = base_map
    try:
        for it in range(0, args.max_iters + 1):
            current_vmf = REPO_ROOT / "src" / f"{current_map}.vmf"
            sim_dir = REPO_ROOT / "reports" / "bot_sim" / current_map
            out_md = REPO_ROOT / "reports" / f"bot_telemetry_{current_map}.md"
            out_png = REPO_ROOT / "reports" / "previews" / f"{current_map}_bot_heatmap.png"

            if not current_vmf.exists():
                raise FileNotFoundError(f"VMF not found: {current_vmf}")

            should_sim = not args.dry_run
            if it == 0 and args.reuse_initial_sim and (sim_dir / f"{current_map}_{modes_list[0]}_console.log").exists():
                print(f"[LOOP] Reusing existing simulation logs in {sim_dir}")
                should_sim = False

            if should_sim:
                run_simulation(current_map, args.modes, args.duration, args.bot_difficulty)

            summary = abt.analyze_session(
                map_name=current_map,
                vmf_path=current_vmf,
                sim_dir=sim_dir,
                modes=modes_list,
                out_md=out_md,
                out_png=out_png,
            )
            converged = bool(summary["health"]["converged"])
            issues = summary["health"]["issues"]

            record: Dict[str, Any] = {
                "iteration": it,
                "map_name": current_map,
                "out_md": str(out_md.relative_to(REPO_ROOT).as_posix()),
                "out_png": str(out_png.relative_to(REPO_ROOT).as_posix()),
                "converged": converged,
                "issues": issues,
                "modes": summary["modes"],
                "patches_applied": [],
            }

            if converged:
                print(f"[LOOP] Iteration {it} ({current_map}) CONVERGED! Stopping loop.")
                history.append(record)
                write_history_markdown(history, history_md)
                break

            if it >= args.max_iters:
                print(f"[LOOP] Reached --max-iters={args.max_iters}. Stopping loop.")
                history.append(record)
                write_history_markdown(history, history_md)
                break

            next_map = f"{base_map}_iter{it + 1}"
            next_vmf = REPO_ROOT / "src" / f"{next_map}.vmf"
            patches = apply_autonomous_fixes(current_vmf, next_vmf, summary, it + 1)
            record["patches_applied"] = patches

            if not patches:
                print(f"[LOOP] No safe automated geometry patches applicable for remaining issues on {current_map}. Stopping.")
                history.append(record)
                write_history_markdown(history, history_md)
                break

            record["next_map"] = next_map
            record["next_vmf"] = str(next_vmf.relative_to(REPO_ROOT).as_posix())
            print(f"[LOOP] Generated {next_vmf} with {len(patches)} symmetric 16u-snapped patch(es).")

            # Pre-compile QA structural regression gate: reject broken VMFs before compiling
            qa_res = evaluate_qa_gate(current_vmf, next_vmf, prt_path=None)
            record["qa_result"] = qa_res
            if not qa_res["passed"]:
                print(f"[LOOP] QA REGRESSION GATE REJECTED {next_vmf}: {qa_res['regressions']}")
                rejected_vmf = next_vmf.with_suffix(".rejected.vmf")
                if rejected_vmf.exists():
                    rejected_vmf.unlink()
                next_vmf.rename(rejected_vmf)
                record["rejected_vmf"] = str(rejected_vmf.relative_to(REPO_ROOT).as_posix())
                history.append(record)
                write_history_markdown(history, history_md)
                break

            if not args.dry_run:
                run_compile(next_map, args.full_compile)
                prt_path = REPO_ROOT / "build" / f"{next_map}.prt"
                if prt_path.exists():
                    record["qa_result"] = evaluate_qa_gate(current_vmf, next_vmf, prt_path=prt_path)

            history.append(record)
            write_history_markdown(history, history_md)

            if args.dry_run:
                print("[LOOP] Dry-run complete after 1 patch + QA gate cycle.")
                break

            current_map = next_map
    finally:
        cleanup_orphan_tf2_processes()

    print(f"[LOOP] History written to {history_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
