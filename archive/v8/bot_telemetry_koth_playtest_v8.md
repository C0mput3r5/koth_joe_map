# Automated Bot Simulation Telemetry Report: `koth_playtest_v8`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v8.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v8_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 300s | 300s |
| Total Kills (RED / BLU / World) | 14 (8 / 5 / 1) | 34 (18 / 16 / 0) |
| RED Kill Share | 61.5% | 52.9% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 0 - 0 (no round end) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 1 (1 / 0) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 20.6% (7 kills) |
| Stuck Events (Total) | 103 | 195 |
| Stuck Clusters (Outside Spawn) | 8 | 21 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 8 | 1 | 57.1% |
| `engineer` | 2 | 5 | 14.3% |
| `scout` | 1 | 2 | 7.1% |
| `demoman` | 1 | 1 | 7.1% |
| `world` | 1 | 0 | 7.1% |
| `soldier` | 1 | 3 | 7.1% |
| `medic` | 0 | 2 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 9 | 2 | 26.5% |
| `sniper` | 7 | 2 | 20.6% |
| `spy` | 5 | 3 | 14.7% |
| `demoman` | 5 | 6 | 14.7% |
| `engineer` | 3 | 4 | 8.8% |
| `scout` | 2 | 4 | 5.9% |
| `medic` | 2 | 6 | 5.9% |
| `pyro` | 1 | 2 | 2.9% |
| `soldier` | 0 | 5 | 0.0% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 9, `north_flank`: 2, `red_yard`: 1, `blu_yard`: 1, `south_flank`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(511, 940, 337)` — `10` samples, max `14.8s`, teams={'BLU': 10}, classes={'scout': 4, 'heavy': 3, 'demoman': 3}
  - `Cluster #5` at `(-514, -940, 336)` — `4` samples, max `14.8s`, teams={'RED': 4}, classes={'demoman': 2, 'scout': 2}
  - `Cluster #6` at `(321, -590, 238)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'heavy': 1}
  - `Cluster #7` at `(-209, 177, 320)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'heavy': 1}
  - `Cluster #8` at `(446, 469, 351)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'heavy': 1}
  - `Cluster #9` at `(305, 192, 320)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'heavy': 1}
  - `Cluster #10` at `(-328, 620, 238)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'heavy': 1}
  - `Cluster #11` at `(-540, 530, 336)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'engineer': 1}
- **Stuck-Bot Clusters Inside Spawn:** `3` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 21, `south_flank`: 4, `red_yard`: 3, `blu_yard`: 3, `north_flank`: 3
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #4` at `(499, 938, 345)` — `18` samples, max `14.9s`, teams={'BLU': 18}, classes={'soldier': 11, 'pyro': 3, 'heavy': 3, 'demoman': 1}
  - `Cluster #5` at `(-504, -938, 342)` — `11` samples, max `14.9s`, teams={'RED': 11}, classes={'soldier': 10, 'pyro': 1}
  - `Cluster #6` at `(1811, -495, 560)` — `10` samples, max `29.7s`, teams={'BLU': 10}, classes={'sniper': 10}
  - `Cluster #7` at `(1937, -933, 320)` — `5` samples, max `29.7s`, teams={'BLU': 5}, classes={'sniper': 5}
  - `Cluster #8` at `(18, -231, 320)` — `5` samples, max `22.3s`, teams={'RED': 5}, classes={'demoman': 5}
  - `Cluster #9` at `(191, 348, 51)` — `4` samples, max `7.4s`, teams={'BLU': 2, 'RED': 2}, classes={'spy': 2, 'medic': 2}
  - `Cluster #10` at `(-435, 472, 333)` — `3` samples, max `22.3s`, teams={'RED': 3}, classes={'sniper': 3}
  - `Cluster #11` at `(197, -285, 266)` — `3` samples, max `14.9s`, teams={'RED': 3}, classes={'heavy': 1, 'demoman': 2}
- **Stuck-Bot Clusters Inside Spawn:** `3` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 2 persistent stuck-bot cluster(s) outside spawn.
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 6 persistent stuck-bot cluster(s) outside spawn.
