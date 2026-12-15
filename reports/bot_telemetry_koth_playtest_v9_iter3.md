# Automated Bot Simulation Telemetry Report: `koth_playtest_v9_iter3`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v9_iter3.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v9_iter3_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 240s | 240s |
| Total Kills (RED / BLU / World) | 24 (14 / 10 / 0) | 46 (21 / 25 / 0) |
| RED Kill Share | 58.3% | 45.7% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 0 - 0 (no round end) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 2 (1 / 1) |
| Cap Flips | 0 | 1 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 4.3% (2 kills) |
| Stuck Events (Total) | 52 | 109 |
| Stuck Clusters (Outside Spawn) | 5 | 12 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 12 | 2 | 50.0% |
| `engineer` | 5 | 6 | 20.8% |
| `soldier` | 3 | 3 | 12.5% |
| `scout` | 2 | 6 | 8.3% |
| `demoman` | 2 | 4 | 8.3% |
| `medic` | 0 | 3 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 14 | 2 | 30.4% |
| `demoman` | 8 | 10 | 17.4% |
| `engineer` | 6 | 6 | 13.0% |
| `soldier` | 6 | 7 | 13.0% |
| `pyro` | 3 | 3 | 6.5% |
| `scout` | 3 | 5 | 6.5% |
| `medic` | 3 | 6 | 6.5% |
| `sniper` | 2 | 0 | 4.3% |
| `spy` | 1 | 7 | 2.2% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 21, `south_flank`: 2, `blu_yard`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(-394, -221, 322)` — `5` samples, max `14.8s`, teams={'BLU': 5}, classes={'heavy': 5}
  - `Cluster #4` at `(-512, 173, 326)` — `4` samples, max `14.8s`, teams={'RED': 4}, classes={'medic': 3, 'soldier': 1}
  - `Cluster #5` at `(-671, -627, 508)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'engineer': 1}
  - `Cluster #6` at `(538, 359, 320)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'demoman': 1}
  - `Cluster #7` at `(-328, -892, 320)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'engineer': 1}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 31, `south_flank`: 10, `north_flank`: 5
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(-448, -1003, 374)` — `9` samples, max `37.1s`, teams={'RED': 9}, classes={'pyro': 2, 'medic': 6, 'soldier': 1}
  - `Cluster #4` at `(-1753, 426, 560)` — `8` samples, max `22.3s`, teams={'RED': 8}, classes={'sniper': 8}
  - `Cluster #6` at `(-1002, 24, 560)` — `3` samples, max `22.3s`, teams={'RED': 3}, classes={'sniper': 3}
  - `Cluster #7` at `(-333, 200, 323)` — `3` samples, max `14.9s`, teams={'BLU': 3}, classes={'heavy': 2, 'medic': 1}
  - `Cluster #8` at `(-1597, 936, 336)` — `2` samples, max `14.9s`, teams={'RED': 2}, classes={'sniper': 2}
  - `Cluster #9` at `(432, 937, 383)` — `2` samples, max `7.4s`, teams={'BLU': 2}, classes={'demoman': 2}
  - `Cluster #10` at `(-472, -11, 320)` — `2` samples, max `14.8s`, teams={'BLU': 2}, classes={'scout': 2}
  - `Cluster #11` at `(135, -1387, 48)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'medic': 1}
- **Stuck-Bot Clusters Inside Spawn:** `3` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 2 persistent stuck-bot cluster(s) outside spawn.
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 4 persistent stuck-bot cluster(s) outside spawn.
