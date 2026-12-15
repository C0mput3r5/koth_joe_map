# Automated Bot Simulation Telemetry Report: `koth_playtest_v8_iter2`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v8_iter2.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v8_iter2_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 300s | 300s |
| Total Kills (RED / BLU / World) | 21 (6 / 15 / 0) | 52 (31 / 21 / 0) |
| RED Kill Share | 28.6% | 59.6% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 1 - 0 (100.0% RED) |
| Point Captures (RED / BLU) | 1 (0 / 1) | 1 (1 / 0) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 21.2% (11 kills) |
| Stuck Events (Total) | 108 | 217 |
| Stuck Clusters (Outside Spawn) | 11 | 15 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `demoman` | 6 | 6 | 28.6% |
| `heavy` | 5 | 0 | 23.8% |
| `engineer` | 4 | 3 | 19.0% |
| `scout` | 3 | 7 | 14.3% |
| `soldier` | 3 | 3 | 14.3% |
| `medic` | 0 | 2 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `sniper` | 11 | 4 | 21.2% |
| `spy` | 9 | 6 | 17.3% |
| `engineer` | 9 | 7 | 17.3% |
| `heavy` | 7 | 3 | 13.5% |
| `demoman` | 5 | 9 | 9.6% |
| `soldier` | 5 | 5 | 9.6% |
| `pyro` | 3 | 9 | 5.8% |
| `scout` | 2 | 6 | 3.8% |
| `medic` | 1 | 3 | 1.9% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 17, `south_flank`: 2, `red_yard`: 1, `north_flank`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(193, 348, 51)` — `17` samples, max `74.2s`, teams={'RED': 17}, classes={'medic': 3, 'soldier': 14}
  - `Cluster #4` at `(718, -119, 320)` — `12` samples, max `81.7s`, teams={'BLU': 12}, classes={'engineer': 12}
  - `Cluster #5` at `(-447, -939, 375)` — `6` samples, max `7.4s`, teams={'RED': 6}, classes={'heavy': 3, 'scout': 3}
  - `Cluster #6` at `(460, -161, 332)` — `6` samples, max `14.9s`, teams={'BLU': 6}, classes={'heavy': 6}
  - `Cluster #7` at `(452, 936, 372)` — `2` samples, max `7.4s`, teams={'BLU': 2}, classes={'demoman': 2}
  - `Cluster #8` at `(905, -400, 325)` — `2` samples, max `7.4s`, teams={'BLU': 2}, classes={'soldier': 2}
  - `Cluster #9` at `(-514, -341, 320)` — `2` samples, max `14.9s`, teams={'BLU': 2}, classes={'soldier': 2}
  - `Cluster #10` at `(309, -347, 238)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'heavy': 1}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 29, `north_flank`: 8, `blu_yard`: 7, `red_yard`: 4, `south_flank`: 4
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(-440, -982, 379)` — `16` samples, max `29.7s`, teams={'RED': 16}, classes={'soldier': 5, 'medic': 10, 'demoman': 1}
  - `Cluster #5` at `(457, 952, 370)` — `12` samples, max `14.8s`, teams={'BLU': 12}, classes={'soldier': 12}
  - `Cluster #6` at `(-1785, 523, 560)` — `8` samples, max `29.7s`, teams={'RED': 8}, classes={'sniper': 8}
  - `Cluster #7` at `(191, 348, 51)` — `7` samples, max `29.7s`, teams={'RED': 7}, classes={'engineer': 7}
  - `Cluster #8` at `(-952, 487, 596)` — `4` samples, max `14.8s`, teams={'RED': 4}, classes={'sniper': 4}
  - `Cluster #9` at `(1633, -452, 560)` — `2` samples, max `7.4s`, teams={'BLU': 2}, classes={'sniper': 2}
  - `Cluster #10` at `(-1241, 931, 336)` — `2` samples, max `14.8s`, teams={'RED': 2}, classes={'sniper': 2}
  - `Cluster #11` at `(1775, -921, 320)` — `2` samples, max `7.4s`, teams={'BLU': 2}, classes={'engineer': 1, 'demoman': 1}
- **Stuck-Bot Clusters Inside Spawn:** `4` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[MEDIUM] `kill_share_imbalance` (6v6):** 6v6 RED kill share 28.6% outside 40-60% target (6R-15B).
- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 7 persistent stuck-bot cluster(s) outside spawn.
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 3 persistent stuck-bot cluster(s) outside spawn.
