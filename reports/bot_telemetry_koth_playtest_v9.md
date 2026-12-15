# Automated Bot Simulation Telemetry Report: `koth_playtest_v9`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v9.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v9_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 240s | 240s |
| Total Kills (RED / BLU / World) | 22 (16 / 6 / 0) | 21 (16 / 5 / 0) |
| RED Kill Share | 72.7% | 76.2% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 0 - 0 (no round end) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 1 (1 / 0) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 14.3% (3 kills) |
| Stuck Events (Total) | 64 | 139 |
| Stuck Clusters (Outside Spawn) | 4 | 13 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 10 | 3 | 45.5% |
| `engineer` | 5 | 1 | 22.7% |
| `scout` | 3 | 7 | 13.6% |
| `demoman` | 2 | 3 | 9.1% |
| `soldier` | 2 | 5 | 9.1% |
| `medic` | 0 | 3 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `scout` | 4 | 4 | 19.0% |
| `spy` | 4 | 1 | 19.0% |
| `heavy` | 3 | 0 | 14.3% |
| `sniper` | 3 | 0 | 14.3% |
| `demoman` | 3 | 7 | 14.3% |
| `soldier` | 2 | 3 | 9.5% |
| `pyro` | 1 | 1 | 4.8% |
| `medic` | 1 | 1 | 4.8% |
| `engineer` | 0 | 4 | 0.0% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 16, `south_flank`: 4, `blu_yard`: 2
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #4` at `(543, 959, 319)` — `3` samples, max `7.4s`, teams={'BLU': 3}, classes={'demoman': 2, 'medic': 1}
  - `Cluster #5` at `(393, 355, 320)` — `2` samples, max `14.9s`, teams={'BLU': 2}, classes={'heavy': 2}
  - `Cluster #6` at `(683, 754, 450)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'engineer': 1}
  - `Cluster #7` at `(-392, -221, 320)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'soldier': 1}
- **Stuck-Bot Clusters Inside Spawn:** `3` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 10, `south_flank`: 6, `blu_yard`: 4, `north_flank`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #2` at `(569, 957, 303)` — `18` samples, max `44.6s`, teams={'BLU': 18}, classes={'medic': 17, 'demoman': 1}
  - `Cluster #4` at `(-1878, 528, 560)` — `9` samples, max `22.3s`, teams={'RED': 9}, classes={'sniper': 9}
  - `Cluster #5` at `(-944, -207, 413)` — `8` samples, max `14.9s`, teams={'RED': 8}, classes={'sniper': 5, 'engineer': 3}
  - `Cluster #6` at `(-106, -145, 320)` — `3` samples, max `14.8s`, teams={'RED': 3}, classes={'medic': 2, 'soldier': 1}
  - `Cluster #7` at `(-134, -516, 48)` — `3` samples, max `22.3s`, teams={'RED': 3}, classes={'medic': 3}
  - `Cluster #8` at `(480, -244, 331)` — `3` samples, max `7.4s`, teams={'RED': 3}, classes={'soldier': 2, 'medic': 1}
  - `Cluster #9` at `(-473, -944, 360)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'pyro': 1, 'scout': 1}
  - `Cluster #10` at `(-550, -423, 320)` — `2` samples, max `14.9s`, teams={'RED': 2}, classes={'heavy': 2}
- **Stuck-Bot Clusters Inside Spawn:** `3` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[MEDIUM] `kill_share_imbalance` (6v6):** 6v6 RED kill share 72.7% outside 40-60% target (16R-6B).
- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 2 persistent stuck-bot cluster(s) outside spawn.
- **[MEDIUM] `kill_share_imbalance` (12v12):** 12v12 RED kill share 76.2% outside 40-60% target (16R-5B).
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 7 persistent stuck-bot cluster(s) outside spawn.
