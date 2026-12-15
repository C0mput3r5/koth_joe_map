# Automated Bot Simulation Telemetry Report: `koth_playtest_v8_iter5`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v8_iter5.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v8_iter5_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 240s | 240s |
| Total Kills (RED / BLU / World) | 9 (9 / 0 / 0) | 34 (24 / 10 / 0) |
| RED Kill Share | 100.0% | 70.6% |
| Round Wins (RED - BLU) | 1 - 0 (100.0% RED) | 0 - 0 (no round end) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 1 (1 / 0) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 17.6% (6 kills) |
| Stuck Events (Total) | 98 | 154 |
| Stuck Clusters (Outside Spawn) | 14 | 13 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 5 | 1 | 55.6% |
| `scout` | 2 | 0 | 22.2% |
| `demoman` | 2 | 2 | 22.2% |
| `soldier` | 0 | 1 | 0.0% |
| `medic` | 0 | 1 | 0.0% |
| `engineer` | 0 | 4 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 7 | 1 | 20.6% |
| `sniper` | 6 | 1 | 17.6% |
| `demoman` | 5 | 3 | 14.7% |
| `spy` | 5 | 5 | 14.7% |
| `soldier` | 4 | 9 | 11.8% |
| `pyro` | 2 | 5 | 5.9% |
| `scout` | 2 | 3 | 5.9% |
| `engineer` | 2 | 6 | 5.9% |
| `medic` | 1 | 1 | 2.9% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 3, `south_flank`: 3, `blu_yard`: 2, `north_flank`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #2` at `(-707, 286, 341)` — `15` samples, max `59.4s`, teams={'RED': 15}, classes={'engineer': 10, 'heavy': 3, 'medic': 2}
  - `Cluster #3` at `(488, -168, 325)` — `10` samples, max `22.3s`, teams={'RED': 10}, classes={'heavy': 7, 'medic': 3}
  - `Cluster #4` at `(548, 938, 317)` — `9` samples, max `14.9s`, teams={'BLU': 9}, classes={'heavy': 3, 'demoman': 4, 'soldier': 2}
  - `Cluster #5` at `(283, 218, 295)` — `4` samples, max `22.3s`, teams={'RED': 4}, classes={'heavy': 3, 'medic': 1}
  - `Cluster #6` at `(244, -541, 240)` — `3` samples, max `7.4s`, teams={'RED': 3}, classes={'soldier': 3}
  - `Cluster #7` at `(689, -122, 320)` — `3` samples, max `14.9s`, teams={'RED': 3}, classes={'demoman': 3}
  - `Cluster #8` at `(-578, -677, 225)` — `2` samples, max `14.9s`, teams={'RED': 2}, classes={'soldier': 2}
  - `Cluster #9` at `(42, 22, 328)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'demoman': 1}
- **Stuck-Bot Clusters Inside Spawn:** `1` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 19, `south_flank`: 6, `north_flank`: 5, `blu_yard`: 3, `red_yard`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #2` at `(545, 944, 317)` — `25` samples, max `29.7s`, teams={'BLU': 25}, classes={'medic': 16, 'demoman': 3, 'heavy': 5, 'pyro': 1}
  - `Cluster #4` at `(-996, 460, 576)` — `5` samples, max `22.3s`, teams={'RED': 5}, classes={'sniper': 5}
  - `Cluster #5` at `(-322, 587, 238)` — `4` samples, max `7.4s`, teams={'RED': 4}, classes={'medic': 2, 'heavy': 2}
  - `Cluster #6` at `(-506, -936, 292)` — `3` samples, max `7.4s`, teams={'BLU': 1, 'RED': 2}, classes={'scout': 2, 'demoman': 1}
  - `Cluster #7` at `(-1731, 430, 560)` — `3` samples, max `7.4s`, teams={'RED': 3}, classes={'sniper': 3}
  - `Cluster #8` at `(-538, 472, 336)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'sniper': 2}
  - `Cluster #9` at `(-1372, 153, 560)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'sniper': 2}
  - `Cluster #10` at `(-1764, 533, 560)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'sniper': 2}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 7 persistent stuck-bot cluster(s) outside spawn.
- **[MEDIUM] `kill_share_imbalance` (12v12):** 12v12 RED kill share 70.6% outside 40-60% target (24R-10B).
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 5 persistent stuck-bot cluster(s) outside spawn.
