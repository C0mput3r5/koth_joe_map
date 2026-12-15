#!/usr/bin/env python3
"""
Version Archiver for `koth_joe_map` (`scripts/archive_version.py`).

Copies each map version's `.vmf`, `.bsp` (if present), `.prt`, `.nav`, compile log,
and matching QA / audit / gameplay / bot-telemetry reports into `archive/<version>/`,
and writes a verifiable `manifest.json` (timestamps, file sizes, SHA-256 hashes).

Usage:
    python scripts/archive_version.py --all-legacy          # Populate archive/v2 .. archive/v10
    python scripts/archive_version.py --version v11         # Archive v11 after compile & QA
    python scripts/archive_version.py --version v9_iter3    # Archive any specific version tag
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_version_files(root: Path, version: str) -> List[Path]:
    """Return all existing source, build, and report files belonging to `version` (e.g. 'v10')."""
    v = version.lower().lstrip("/")
    if not v.startswith("v"):
        v = f"v{v}"
    map_stem = f"koth_playtest_{v}"

    candidates: List[Path] = []

    # 1. Source VMF
    vmf = root / "src" / f"{map_stem}.vmf"
    if vmf.exists():
        candidates.append(vmf)

    # 2. Build artifacts (BSP, PRT, NAV, compile logs)
    build_dir = root / "build"
    for suffix in (".bsp", ".prt", ".nav", "_compile.log", ".log"):
        p = build_dir / f"{map_stem}{suffix}"
        if p.exists():
            candidates.append(p)

    # 3. Matching QA / audit / gameplay / telemetry / design reports
    reports_dir = root / "reports"
    if reports_dir.exists():
        exact_patterns = [
            f"qa_review_{map_stem}.md",
            f"gameplay_balance_{map_stem}.md",
            f"gameplay_balance_{v}.md",
            f"human_playability_audit_{v}.md",
            f"bot_telemetry_{map_stem}.md",
            f"bot_telemetry_{v}.md",
            f"playtest_{v}_audit.md",
            f"{v}_ramps_and_theme_audit.md",
            f"{v}_design_notes.md",
            f"{v}_audit_and_v5_evolution.md",
        ]
        seen = set()
        for name in exact_patterns:
            rp = reports_dir / name
            if rp.exists() and rp not in seen:
                candidates.append(rp)
                seen.add(rp)

    return candidates


def archive_version(root: Path, version: str, force: bool = True) -> Dict[str, object]:
    v = version.lower().lstrip("/")
    if not v.startswith("v"):
        v = f"v{v}"

    files = collect_version_files(root, v)
    dest_dir = root / "archive" / v
    dest_dir.mkdir(parents=True, exist_ok=True)

    manifest_entries: List[Dict[str, object]] = []
    for src in files:
        dst = dest_dir / src.name
        if force or not dst.exists():
            shutil.copy2(src, dst)
        manifest_entries.append(
            {
                "filename": src.name,
                "source": src.relative_to(root).as_posix(),
                "size_bytes": dst.stat().st_size,
                "sha256": sha256_file(dst),
            }
        )

    manifest = {
        "version": v,
        "archived_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "file_count": len(manifest_entries),
        "files": manifest_entries,
    }
    (dest_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Archive TF2 map versions into archive/<version>/")
    parser.add_argument("--version", type=str, default=None, help="Single version tag to archive (e.g. v11)")
    parser.add_argument("--all-legacy", action="store_true", help="Archive v2 through v10")
    args = parser.parse_args()

    versions: List[str] = []
    if args.all_legacy:
        versions.extend([f"v{i}" for i in range(2, 11)])
    if args.version:
        versions.append(args.version)

    if not versions:
        parser.error("Specify --version vN and/or --all-legacy")

    for v in versions:
        m = archive_version(REPO_ROOT, v)
        print(f"[archive] {m['version']}: archived {m['file_count']} files -> archive/{m['version']}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
