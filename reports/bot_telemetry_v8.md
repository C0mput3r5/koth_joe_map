# Automated Bot Simulation Telemetry Report: `koth_playtest_v8`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v8.vmf`
- **Overhead Heatmap:** `reports/previews/v8_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 75s | 75s |
| Total Kills (RED / BLU / World) | 4 (3 / 1 / 0) | 13 (8 / 5 / 0) |
| RED Kill Share | 75.0% | 61.5% |
| Round Wins (RED - BLU) | 0 - 0 (no round end) | 0 - 0 (no round end) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 0 (0 / 0) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 23.1% (3 kills) |
| Stuck Events (Total) | 2 | 32 |
| Stuck Clusters (Outside Spawn) | 1 | 3 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `demoman` | 2 | 1 | 50.0% |
| `scout` | 1 | 1 | 25.0% |
| `soldier` | 1 | 0 | 25.0% |
| `engineer` | 0 | 1 | 0.0% |
| `medic` | 0 | 1 | 0.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `demoman` | 4 | 4 | 30.8% |
| `sniper` | 3 | 0 | 23.1% |
| `engineer` | 2 | 1 | 15.4% |
| `soldier` | 2 | 2 | 15.4% |
| `heavy` | 2 | 1 | 15.4% |
| `spy` | 0 | 2 | 0.0% |
| `scout` | 0 | 1 | 0.0% |
| `pyro` | 0 | 2 | 0.0% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 3, `north_flank`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #1` at `(493, 936, 348)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'demoman': 1}
- **Stuck-Bot Clusters Inside Spawn:** `1` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 12, `south_flank`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(-832, -200, 584)` — `5` samples, max `37.1s`, teams={'RED': 5}, classes={'sniper': 5}
  - `Cluster #4` at `(197, 348, 51)` — `2` samples, max `14.8s`, teams={'RED': 2}, classes={'soldier': 2}
  - `Cluster #5` at `(-878, 242, 320)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'engineer': 1}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 1 persistent stuck-bot cluster(s) outside spawn.
- **[MEDIUM] `zero_captures` (12v12):** 12v12 recorded 0 point captures in 75s.
