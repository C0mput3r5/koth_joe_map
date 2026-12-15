# Automated Bot Simulation Telemetry Report: `koth_playtest_v9_iter1`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v9_iter1.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v9_iter1_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 240s | 240s |
| Total Kills (RED / BLU / World) | 9 (5 / 4 / 0) | 51 (28 / 23 / 0) |
| RED Kill Share | 55.6% | 54.9% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 0 - 0 (no round end) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 2 (1 / 1) |
| Cap Flips | 0 | 1 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 27.5% (14 kills) |
| Stuck Events (Total) | 59 | 92 |
| Stuck Clusters (Outside Spawn) | 10 | 10 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 4 | 0 | 44.4% |
| `demoman` | 3 | 3 | 33.3% |
| `engineer` | 2 | 2 | 22.2% |
| `soldier` | 0 | 3 | 0.0% |
| `medic` | 0 | 1 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `sniper` | 14 | 4 | 27.5% |
| `soldier` | 11 | 7 | 21.6% |
| `demoman` | 8 | 7 | 15.7% |
| `engineer` | 5 | 6 | 9.8% |
| `spy` | 4 | 6 | 7.8% |
| `heavy` | 4 | 2 | 7.8% |
| `scout` | 2 | 7 | 3.9% |
| `medic` | 2 | 7 | 3.9% |
| `pyro` | 1 | 5 | 2.0% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 6, `blu_yard`: 2, `north_flank`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #1` at `(559, 946, 309)` — `20` samples, max `141.1s`, teams={'BLU': 20}, classes={'medic': 20}
  - `Cluster #2` at `(-586, -522, 59)` — `16` samples, max `103.9s`, teams={'RED': 16}, classes={'engineer': 16}
  - `Cluster #3` at `(217, 384, 102)` — `7` samples, max `22.3s`, teams={'RED': 7}, classes={'medic': 2, 'heavy': 5}
  - `Cluster #4` at `(31, 1029, 294)` — `4` samples, max `29.7s`, teams={'RED': 4}, classes={'soldier': 4}
  - `Cluster #6` at `(408, -132, 324)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'demoman': 1, 'medic': 1}
  - `Cluster #7` at `(496, 55, 368)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'demoman': 2}
  - `Cluster #8` at `(284, -612, 240)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'demoman': 1}
  - `Cluster #9` at `(-414, -50, 320)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'medic': 1}
- **Stuck-Bot Clusters Inside Spawn:** `1` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 32, `south_flank`: 6, `north_flank`: 5, `blu_yard`: 5, `red_yard`: 3
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #4` at `(1604, -326, 560)` — `4` samples, max `14.8s`, teams={'BLU': 4}, classes={'sniper': 4}
  - `Cluster #5` at `(594, -594, 331)` — `3` samples, max `22.3s`, teams={'BLU': 3}, classes={'sniper': 3}
  - `Cluster #6` at `(152, -271, 280)` — `3` samples, max `22.3s`, teams={'BLU': 3}, classes={'heavy': 3}
  - `Cluster #7` at `(-392, -222, 320)` — `2` samples, max `14.8s`, teams={'RED': 2}, classes={'scout': 2}
  - `Cluster #8` at `(-1705, 922, 396)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'sniper': 1}
  - `Cluster #9` at `(1534, -861, 336)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'sniper': 1}
  - `Cluster #11` at `(-840, -200, 582)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'sniper': 1}
  - `Cluster #12` at `(1333, -280, 560)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'sniper': 1}
- **Stuck-Bot Clusters Inside Spawn:** `4` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 6 persistent stuck-bot cluster(s) outside spawn.
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 2 persistent stuck-bot cluster(s) outside spawn.
- **[HIGH] `sniper_dominance` (12v12):** 12v12 Sniper kill share is 27.5% (> 25% cap).
