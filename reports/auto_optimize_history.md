# Autonomous Closed-Loop Map Optimization History

- **Last Updated:** `2026-12-14T09:36:27`
- **Total Iterations Recorded:** `4`

## Iteration Summary Table

| Iter | Map | Mode | Kills (R/B) | RED Winrate | Caps (Flips) | Sniper % | Stuck Clusters | Converged | Patches Applied |
|---:|---|---|---|---:|---|---:|---:|---|---|
| 0 | `koth_playtest_v9` | `6v6` | 22 (16/6) | N/A | 1 (0) | 0.0% | 4 | **NO** | 1 -> `koth_playtest_v9_iter1` |
| 0 | `koth_playtest_v9` | `12v12` | 21 (16/5) | N/A | 1 (0) | 14.3% | 13 | **NO** | 1 -> `koth_playtest_v9_iter1` |
| 1 | `koth_playtest_v9_iter1` | `6v6` | 9 (5/4) | N/A | 1 (0) | 0.0% | 10 | **NO** | 3 -> `koth_playtest_v9_iter2` |
| 1 | `koth_playtest_v9_iter1` | `12v12` | 51 (28/23) | N/A | 2 (1) | 27.5% | 10 | **NO** | 3 -> `koth_playtest_v9_iter2` |
| 2 | `koth_playtest_v9_iter2` | `6v6` | 21 (9/12) | N/A | 1 (0) | 0.0% | 3 | **NO** | 2 -> `koth_playtest_v9_iter3` |
| 2 | `koth_playtest_v9_iter2` | `12v12` | 47 (33/13) | 100.0% | 1 (0) | 21.7% | 19 | **NO** | 2 -> `koth_playtest_v9_iter3` |
| 3 | `koth_playtest_v9_iter3` | `6v6` | 24 (14/10) | N/A | 1 (0) | 0.0% | 5 | **NO** | None |
| 3 | `koth_playtest_v9_iter3` | `12v12` | 46 (21/25) | N/A | 2 (1) | 4.3% | 12 | **NO** | None |

## Detailed Iteration Log

### Iteration 0: `koth_playtest_v9`

- **Converged:** `False`
- **Telemetry Report:** `reports/bot_telemetry_koth_playtest_v9.md`
- **Heatmap PNG:** `reports/previews/koth_playtest_v9_bot_heatmap.png`
- **Detected Issues:**
  - `[MEDIUM] kill_share_imbalance (6v6)`: 6v6 RED kill share 72.7% outside 40-60% target (16R-6B).
  - `[HIGH] stuck_bot_clusters (6v6)`: 6v6 detected 2 persistent stuck-bot cluster(s) outside spawn.
  - `[MEDIUM] kill_share_imbalance (12v12)`: 12v12 RED kill share 76.2% outside 40-60% target (16R-5B).
  - `[HIGH] stuck_bot_clusters (12v12)`: 12v12 detected 7 persistent stuck-bot cluster(s) outside spawn.
- **Generated Next Iteration:** `src/koth_playtest_v9_iter1.vmf`
  - Stuck-bot smoothing pad (TOOLSPLAYERCLIP 64x64x16, 16u-snapped) at (576, 960, 192) and symmetric mirror (-576, -960, 192)
- **QA Regression Gate (`run_qa.py`):** **PASS (0 regressions)** (structural criticals: `0 -> 0`, total criticals: `4 -> 4`, off-grid solids: `14 -> 14`)

### Iteration 1: `koth_playtest_v9_iter1`

- **Converged:** `False`
- **Telemetry Report:** `reports/bot_telemetry_koth_playtest_v9_iter1.md`
- **Heatmap PNG:** `reports/previews/koth_playtest_v9_iter1_bot_heatmap.png`
- **Detected Issues:**
  - `[HIGH] stuck_bot_clusters (6v6)`: 6v6 detected 6 persistent stuck-bot cluster(s) outside spawn.
  - `[HIGH] stuck_bot_clusters (12v12)`: 12v12 detected 2 persistent stuck-bot cluster(s) outside spawn.
  - `[HIGH] sniper_dominance (12v12)`: 12v12 Sniper kill share is 27.5% (> 25% cap).
- **Generated Next Iteration:** `src/koth_playtest_v9_iter2.vmf`
  - Stuck-bot smoothing pad (TOOLSPLAYERCLIP 64x64x16, 16u-snapped) at (560, 944, 192) and symmetric mirror (-560, -944, 192)
  - Stuck-bot smoothing pad (TOOLSPLAYERCLIP 64x64x16, 16u-snapped) at (-592, -528, 48) and symmetric mirror (592, 528, 48)
  - Sniper sightline cover baffle (func_detail 32x128x96, 16u-snapped) at (256, -112, 320) and symmetric mirror (-256, 112, 320)
- **QA Regression Gate (`run_qa.py`):** **PASS (0 regressions)** (structural criticals: `0 -> 0`, total criticals: `4 -> 4`, off-grid solids: `14 -> 14`)

### Iteration 2: `koth_playtest_v9_iter2`

- **Converged:** `False`
- **Telemetry Report:** `reports/bot_telemetry_koth_playtest_v9_iter2.md`
- **Heatmap PNG:** `reports/previews/koth_playtest_v9_iter2_bot_heatmap.png`
- **Detected Issues:**
  - `[HIGH] stuck_bot_clusters (6v6)`: 6v6 detected 2 persistent stuck-bot cluster(s) outside spawn.
  - `[MEDIUM] kill_share_imbalance (12v12)`: 12v12 RED kill share 71.7% outside 40-60% target (33R-13B).
  - `[HIGH] stuck_bot_clusters (12v12)`: 12v12 detected 6 persistent stuck-bot cluster(s) outside spawn.
- **Generated Next Iteration:** `src/koth_playtest_v9_iter3.vmf`
  - Stuck-bot smoothing pad (TOOLSPLAYERCLIP 64x64x16, 16u-snapped) at (-480, -960, 192) and symmetric mirror (480, 960, 192)
  - Stuck-bot smoothing pad (TOOLSPLAYERCLIP 64x64x16, 16u-snapped) at (-256, 544, 48) and symmetric mirror (256, -544, 48)
- **QA Regression Gate (`run_qa.py`):** **PASS (0 regressions)** (structural criticals: `0 -> 0`, total criticals: `4 -> 4`, off-grid solids: `14 -> 14`)

### Iteration 3: `koth_playtest_v9_iter3`

- **Converged:** `False`
- **Telemetry Report:** `reports/bot_telemetry_koth_playtest_v9_iter3.md`
- **Heatmap PNG:** `reports/previews/koth_playtest_v9_iter3_bot_heatmap.png`
- **Detected Issues:**
  - `[HIGH] stuck_bot_clusters (6v6)`: 6v6 detected 2 persistent stuck-bot cluster(s) outside spawn.
  - `[HIGH] stuck_bot_clusters (12v12)`: 12v12 detected 4 persistent stuck-bot cluster(s) outside spawn.
