# Automated Bot Simulation Telemetry Report: `koth_playtest_v9_iter2`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v9_iter2.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v9_iter2_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 240s | 240s |
| Total Kills (RED / BLU / World) | 21 (9 / 12 / 0) | 47 (33 / 13 / 1) |
| RED Kill Share | 42.9% | 71.7% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 1 - 0 (100.0% RED) |
| Point Captures (RED / BLU) | 1 (0 / 1) | 1 (1 / 0) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 21.7% (10 kills) |
| Stuck Events (Total) | 43 | 161 |
| Stuck Clusters (Outside Spawn) | 3 | 19 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 11 | 3 | 52.4% |
| `demoman` | 4 | 7 | 19.0% |
| `soldier` | 3 | 4 | 14.3% |
| `engineer` | 2 | 1 | 9.5% |
| `scout` | 1 | 3 | 4.8% |
| `medic` | 0 | 3 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `sniper` | 10 | 4 | 21.3% |
| `pyro` | 8 | 5 | 17.0% |
| `spy` | 7 | 5 | 14.9% |
| `engineer` | 7 | 7 | 14.9% |
| `demoman` | 5 | 6 | 10.6% |
| `soldier` | 4 | 8 | 8.5% |
| `heavy` | 3 | 1 | 6.4% |
| `scout` | 1 | 7 | 2.1% |
| `medic` | 1 | 4 | 2.1% |
| `world` | 1 | 0 | 2.1% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 13, `south_flank`: 5, `north_flank`: 2, `red_yard`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(-480, -934, 196)` — `3` samples, max `7.4s`, teams={'RED': 3}, classes={'medic': 3}
  - `Cluster #4` at `(256, -280, 240)` — `2` samples, max `14.8s`, teams={'BLU': 2}, classes={'heavy': 2}
  - `Cluster #5` at `(-401, -216, 336)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'soldier': 1}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 29, `blu_yard`: 12, `south_flank`: 3, `north_flank`: 2, `red_yard`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(-488, -954, 351)` — `10` samples, max `29.7s`, teams={'RED': 10}, classes={'soldier': 1, 'medic': 9}
  - `Cluster #4` at `(-1782, 464, 560)` — `8` samples, max `14.8s`, teams={'RED': 8}, classes={'sniper': 8}
  - `Cluster #5` at `(-258, 540, 239)` — `8` samples, max `22.3s`, teams={'RED': 8}, classes={'medic': 6, 'heavy': 2}
  - `Cluster #6` at `(-1534, 379, 560)` — `6` samples, max `14.9s`, teams={'RED': 6}, classes={'sniper': 6}
  - `Cluster #7` at `(-342, 133, 321)` — `3` samples, max `14.8s`, teams={'RED': 3}, classes={'heavy': 1, 'medic': 2}
  - `Cluster #8` at `(-432, -220, 320)` — `3` samples, max `7.4s`, teams={'RED': 1, 'BLU': 2}, classes={'demoman': 1, 'medic': 1, 'pyro': 1}
  - `Cluster #9` at `(-3033, -363, 330)` — `3` samples, max `7.4s`, teams={'RED': 3}, classes={'engineer': 3}
  - `Cluster #10` at `(195, -516, 240)` — `2` samples, max `14.9s`, teams={'RED': 2}, classes={'scout': 2}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 2 persistent stuck-bot cluster(s) outside spawn.
- **[MEDIUM] `kill_share_imbalance` (12v12):** 12v12 RED kill share 71.7% outside 40-60% target (33R-13B).
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 6 persistent stuck-bot cluster(s) outside spawn.
