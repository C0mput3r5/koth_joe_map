# Automated Bot Simulation Telemetry Report: `koth_playtest_v8_iter3`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v8_iter3.vmf`
- **Overhead Heatmap:** `C:/tf2_dev/koth_joe_map/reports/previews/koth_playtest_v8_iter3_bot_heatmap.png`
- **Convergence Status:** **NEEDS ITERATION**

## 1. 6v6 vs 12v12 Telemetry Comparison

| Metric | 6V6 (12 bots) | 12V12 (24 bots) |
|---|---|---|
| Session Duration | 300s | 300s |
| Total Kills (RED / BLU / World) | 20 (14 / 6 / 0) | 55 (40 / 15 / 0) |
| RED Kill Share | 70.0% | 72.7% |
| Round Wins (RED - BLU) | 1 - 0 (100.0% RED) | 1 - 0 (100.0% RED) |
| Point Captures (RED / BLU) | 1 (1 / 0) | 1 (1 / 0) |
| Cap Flips | 0 | 0 |
| Sniper Kill Share (<=25% target) | 0.0% (0 kills) | 12.7% (7 kills) |
| Stuck Events (Total) | 71 | 191 |
| Stuck Clusters (Outside Spawn) | 7 | 22 |

## 2. Class Dominance Breakdown

### 6V6 (12 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `heavy` | 7 | 3 | 35.0% |
| `soldier` | 6 | 4 | 30.0% |
| `scout` | 2 | 3 | 10.0% |
| `engineer` | 2 | 2 | 10.0% |
| `medic` | 2 | 4 | 10.0% |
| `demoman` | 1 | 4 | 5.0% |

### 12V12 (24 Bots)

| Class | Kills | Deaths | Kill Share |
|---|---:|---:|---:|
| `demoman` | 10 | 14 | 18.2% |
| `soldier` | 10 | 10 | 18.2% |
| `spy` | 9 | 5 | 16.4% |
| `heavy` | 8 | 2 | 14.5% |
| `sniper` | 7 | 1 | 12.7% |
| `pyro` | 4 | 6 | 7.3% |
| `engineer` | 4 | 8 | 7.3% |
| `medic` | 2 | 4 | 3.6% |
| `scout` | 1 | 5 | 1.8% |

## 3. Zone Utilization & Stuck-Bot Hotspots

### 6V6 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 14, `north_flank`: 3, `red_yard`: 1, `south_flank`: 1, `blu_yard`: 1
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(323, 583, 210)` — `19` samples, max `59.4s`, teams={'RED': 19}, classes={'medic': 9, 'soldier': 9, 'engineer': 1}
  - `Cluster #4` at `(-206, 447, 327)` — `4` samples, max `14.8s`, teams={'RED': 4}, classes={'engineer': 2, 'medic': 1, 'demoman': 1}
  - `Cluster #5` at `(484, 944, 353)` — `3` samples, max `7.4s`, teams={'BLU': 3}, classes={'engineer': 1, 'heavy': 2}
  - `Cluster #6` at `(-328, 616, 238)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'engineer': 1}
  - `Cluster #7` at `(-842, 594, 320)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'medic': 1}
  - `Cluster #8` at `(-392, -886, 192)` — `1` samples, max `7.4s`, teams={'BLU': 1}, classes={'medic': 1}
  - `Cluster #9` at `(-245, 280, 240)` — `1` samples, max `7.4s`, teams={'RED': 1}, classes={'heavy': 1}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

### 12V12 Spatial Summary

- **Kill Distribution by Zone:** `mid_cp`: 32, `south_flank`: 9, `blu_yard`: 7, `north_flank`: 7
- **Stuck-Bot Clusters Outside Spawn:**
  - `Cluster #3` at `(-175, 834, 320)` — `11` samples, max `22.3s`, teams={'RED': 11}, classes={'heavy': 9, 'medic': 2}
  - `Cluster #4` at `(-1003, 24, 560)` — `6` samples, max `29.7s`, teams={'RED': 6}, classes={'sniper': 6}
  - `Cluster #5` at `(-908, 475, 468)` — `6` samples, max `14.9s`, teams={'RED': 6}, classes={'medic': 3, 'sniper': 3}
  - `Cluster #6` at `(-310, 258, 284)` — `5` samples, max `22.3s`, teams={'RED': 5}, classes={'soldier': 3, 'medic': 2}
  - `Cluster #7` at `(801, 70, 320)` — `3` samples, max `7.4s`, teams={'RED': 3}, classes={'soldier': 3}
  - `Cluster #8` at `(383, -264, 336)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'scout': 2}
  - `Cluster #9` at `(468, 947, 362)` — `2` samples, max `7.4s`, teams={'BLU': 2}, classes={'heavy': 1, 'pyro': 1}
  - `Cluster #10` at `(-1789, 535, 560)` — `2` samples, max `7.4s`, teams={'RED': 2}, classes={'sniper': 2}
- **Stuck-Bot Clusters Inside Spawn:** `2` (typically idle/waiting bots)

## 4. Detected Issues & Next-Iteration Recommendations

- **[MEDIUM] `kill_share_imbalance` (6v6):** 6v6 RED kill share 70.0% outside 40-60% target (14R-6B).
- **[HIGH] `stuck_bot_clusters` (6v6):** 6v6 detected 3 persistent stuck-bot cluster(s) outside spawn.
- **[MEDIUM] `kill_share_imbalance` (12v12):** 12v12 RED kill share 72.7% outside 40-60% target (40R-15B).
- **[HIGH] `stuck_bot_clusters` (12v12):** 12v12 detected 8 persistent stuck-bot cluster(s) outside spawn.
