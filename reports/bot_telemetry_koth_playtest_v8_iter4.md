# Automated Bot Simulation Telemetry Report: `koth_playtest_v8_iter4`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v8_iter4.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v8_iter4_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 240s | 240s |
| Total Kills (RED / BLU / World) | 16 (10 / 6 / 0) | 38 (15 / 23 / 0) |
| RED Kill Share | 62.5% | 39.5% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 0 - 0 (no round end) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 1 (0 / 1) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 39.5% (15 kills) |
| Stuck Events (Total) | 91 | 124 |
| Stuck Clusters (Outside Spawn) | 5 | 13 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `demoman` | 5 | 1 | 31.2% |
| `heavy` | 4 | 2 | 25.0% |
| `soldier` | 3 | 2 | 18.8% |
| `scout` | 2 | 4 | 12.5% |
| `engineer` | 2 | 5 | 12.5% |
| `medic` | 0 | 2 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `sniper` | 15 | 5 | 39.5% |
| `soldier` | 6 | 4 | 15.8% |
| `demoman` | 6 | 8 | 15.8% |
| `heavy` | 5 | 0 | 13.2% |
| `scout` | 2 | 3 | 5.3% |
| `engineer` | 2 | 6 | 5.3% |
| `pyro` | 1 | 4 | 2.6% |
| `spy` | 1 | 4 | 2.6% |
| `medic` | 0 | 4 | 0.0% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 14, `south_flank`: 1, `blu_yard`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #4` at `(-706, -266, 320)` — `7` samples, max `37.1s`, teams={'RED': 7}, classes={'engineer': 7}
  - `Cluster #6` at `(482, 949, 354)` — `5` samples, max `7.4s`, teams={'BLU': 5}, classes={'heavy': 2, 'scout': 2, 'demoman': 1}
  - `Cluster #7` at `(-882, 365, 336)` — `3` samples, max `22.3s`, teams={'RED': 3}, classes={'soldier': 3}
  - `Cluster #8` at `(527, -1011, 320)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'soldier': 1}
  - `Cluster #9` at `(894, -381, 336)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'soldier': 1}
- **Stuck-Bot Clusters Inside Spawn:** `4` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 22, `blu_yard`: 5, `red_yard`: 5, `north_flank`: 4, `south_flank`: 2
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(-480, -945, 356)` — `16` samples, max `44.5s`, teams={'RED': 16}, classes={'heavy': 5, 'medic': 6, 'soldier': 3, 'scout': 2}
  - `Cluster #4` at `(455, 979, 374)` — `14` samples, max `22.3s`, teams={'BLU': 14}, classes={'soldier': 4, 'medic': 8, 'scout': 1, 'pyro': 1}
  - `Cluster #5` at `(1658, -418, 560)` — `10` samples, max `37.1s`, teams={'BLU': 10}, classes={'sniper': 10}
  - `Cluster #6` at `(442, -564, 335)` — `3` samples, max `22.3s`, teams={'BLU': 3}, classes={'sniper': 3}
  - `Cluster #7` at `(-968, 33, 560)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'sniper': 2}
  - `Cluster #10` at `(1590, -315, 560)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'sniper': 1}
  - `Cluster #11` at `(-1238, 834, 336)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'sniper': 1}
  - `Cluster #12` at `(2208, -628, 560)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'sniper': 1}
- **Stuck-Bot Clusters Inside Spawn:** `4` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 2 persistent stuck-bot cluster(s) outside spawn.
- **[MEDIUM] `kill_share_imbalance` (12v12):** 12v12 RED kill share 39.5% outside 40-60% target (15R-23B).
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 2 persistent stuck-bot cluster(s) outside spawn.
- **[HIGH] `sniper_dominance` (12v12):** 12v12 Sniper kill share is 39.5% (> 25% cap).
