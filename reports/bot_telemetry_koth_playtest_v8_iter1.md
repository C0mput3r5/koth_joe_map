# Automated Bot Simulation Telemetry Report: `koth_playtest_v8_iter1`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v8_iter1.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v8_iter1_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 300s | 300s |
| Total Kills (RED / BLU / World) | 8 (5 / 2 / 1) | 52 (13 / 39 / 0) |
| RED Kill Share | 71.4% | 25.0% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 0 - 1 (0.0% RED) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 1 (0 / 1) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 21.2% (11 kills) |
| Stuck Events (Total) | 92 | 194 |
| Stuck Clusters (Outside Spawn) | 10 | 29 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `demoman` | 2 | 2 | 25.0% |
| `soldier` | 2 | 2 | 25.0% |
| `scout` | 1 | 1 | 12.5% |
| `engineer` | 1 | 0 | 12.5% |
| `world` | 1 | 0 | 12.5% |
| `heavy` | 1 | 2 | 12.5% |
| `medic` | 0 | 1 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `sniper` | 11 | 4 | 21.2% |
| `demoman` | 9 | 9 | 17.3% |
| `soldier` | 9 | 8 | 17.3% |
| `pyro` | 7 | 5 | 13.5% |
| `heavy` | 7 | 4 | 13.5% |
| `scout` | 3 | 9 | 5.8% |
| `engineer` | 3 | 4 | 5.8% |
| `spy` | 2 | 2 | 3.8% |
| `medic` | 1 | 7 | 1.9% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 6, `north_flank`: 2
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #2` at `(511, 965, 338)` — `25` samples, max `37.1s`, teams={'BLU': 25}, classes={'medic': 15, 'scout': 4, 'engineer': 1, 'soldier': 2, 'demoman': 3}
  - `Cluster #4` at `(-567, 43, 320)` — `7` samples, max `37.1s`, teams={'RED': 7}, classes={'engineer': 7}
  - `Cluster #5` at `(321, -470, 475)` — `3` samples, max `14.9s`, teams={'RED': 3}, classes={'scout': 1, 'demoman': 2}
  - `Cluster #6` at `(845, 370, 320)` — `3` samples, max `7.4s`, teams={'RED': 3}, classes={'scout': 3}
  - `Cluster #7` at `(-162, 216, 300)` — `2` samples, max `14.9s`, teams={'RED': 2}, classes={'soldier': 2}
  - `Cluster #8` at `(-152, 441, 238)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'demoman': 1}
  - `Cluster #9` at `(-538, -944, 321)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'heavy': 1}
  - `Cluster #10` at `(472, 127, 320)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'demoman': 1}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 21, `south_flank`: 18, `red_yard`: 10, `north_flank`: 2, `blu_yard`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(722, -771, 408)` — `17` samples, max `118.8s`, teams={'BLU': 17}, classes={'engineer': 17}
  - `Cluster #4` at `(555, -247, 321)` — `10` samples, max `29.7s`, teams={'BLU': 10}, classes={'medic': 8, 'soldier': 2}
  - `Cluster #5` at `(-521, -941, 333)` — `9` samples, max `7.4s`, teams={'RED': 9}, classes={'soldier': 4, 'pyro': 2, 'engineer': 1, 'medic': 1, 'demoman': 1}
  - `Cluster #6` at `(1832, -491, 560)` — `8` samples, max `22.3s`, teams={'BLU': 8}, classes={'sniper': 8}
  - `Cluster #7` at `(1642, -377, 526)` — `7` samples, max `22.3s`, teams={'BLU': 7}, classes={'sniper': 7}
  - `Cluster #9` at `(-594, -97, 344)` — `6` samples, max `14.9s`, teams={'BLU': 6}, classes={'heavy': 3, 'medic': 1, 'demoman': 2}
  - `Cluster #10` at `(-893, 471, 320)` — `6` samples, max `22.3s`, teams={'BLU': 6}, classes={'soldier': 6}
  - `Cluster #11` at `(1293, -267, 560)` — `5` samples, max `14.8s`, teams={'BLU': 5}, classes={'sniper': 5}
- **Stuck-Bot Clusters Inside Spawn:** `3` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 4 persistent stuck-bot cluster(s) outside spawn.
- **[MEDIUM] `kill_share_imbalance` (12v12):** 12v12 RED kill share 25.0% outside 40-60% target (13R-39B).
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 14 persistent stuck-bot cluster(s) outside spawn.
