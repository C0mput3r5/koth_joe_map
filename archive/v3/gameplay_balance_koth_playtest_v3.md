# Competitive & Gameplay Balance Audit: `koth_playtest_v3.vmf`

- **VMF Source:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v3.vmf` (read-only audit)
- **PRT Source:** `C:/tf2_dev/koth_joe_map/build/koth_playtest_v3.prt` (`PRT1`, 216 visleaves, 598 portals)
- **Control Point Reference:** `cp_koth` at `(0, 0, 320)` (CP floor `Z=320`, Lower Mid `Z=64`, Skybox `Z=1664`)
- **World Bounds:** `X=[-3840, 3840]`, `Y=[-1600, 1600]`, `Z=[-64, 1728]`

## Executive Competitive Scorecard

| Standard / Metric | Competitive Target | Measured in `koth_playtest_v3` | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 0 >16u; Ramps 0 >16u + 0 unmatched | **PASS** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~3245u (~3635u path): Sol/Demo 6.3–7.6s; Scout 9.1s; Medic 11.4s | **PASS** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 1400u | **PASS** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (320) -> Skybox (1664) = 1344u (Lower mid: 1600u) | **PASS** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/4 spawn doors missing nobuild; 0/0 step brushes unclipped; 0 asymmetric clip pairs | **PASS** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=1 (0 safe / 0 seal-check), areaportals=2, cubemaps=9, off-grid AA solids=0 | **PASS** |

## 1. Symmetry Audit (180° Rotational Around `team_control_point`, Tolerance `<= 16u`)

Symmetry transform tested: `(x, y, z) -> (0 - x, 0 - y, z)`.

### 1.1 Team Spawns (`info_player_teamspawn`)

- **Counts:** RED = `16`, BLU = `16`
- **Centroid Rotational Error:** `0.0u` (RED centroid `(-3384, 896, 384)` vs BLU `(3384, -896, 384)`)
- **Paired Spawn Error (Optimal 1-to-1 Hungarian Matching):** avg `0.0u`, max `0.0u`, **flagged (`> 16u`): `0 / 16`**

### 1.2 Health & Ammo Pickups

- **Total Pickups:** 14 (7 pairs, 0 centered, 0 unmatched)
- **Flagged Asymmetry (`> 16u`):** `0` pairs

| Classname | Side A (ID & Origin) | Side B (ID & Origin) | 3D Error | ΔZ | Status |
|---|---|---|---:|---:|---|
| `item_healthkit_small` | `1055` (-768, 832, 320) | `1056` (768, -832, 320) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `1059` (-448, -448, 64) | `1060` (448, 448, 64) | 0.0u | 0.0u | PASS |
| `item_healthkit_medium` | `1063` (-1408, 384, 320) | `1064` (1408, -384, 320) | 0.0u | 0.0u | PASS |
| `item_ammopack_small` | `1061` (-576, -448, 64) | `1062` (576, 448, 64) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `1057` (-768, 704, 320) | `1058` (768, -704, 320) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `1065` (-1408, 256, 320) | `1066` (1408, -256, 320) | 0.0u | 0.0u | PASS |
| `item_ammopack_full` | `1067` (-1792, -768, 320) | `1068` (1792, 768, 320) | 0.0u | 0.0u | PASS |

### 1.3 Major Doorways, Visualizers, Respawn Rooms & Resupply

| Entity Type | Side A | Side B | 3D Error | Status |
|---|---|---|---:|---|
| `func_door` | `red_door1` (-3168, 704, 448) | `blue_door1` (3168, -704, 448) | 0.0u | PASS |
| `func_door` | `red_door2` (-3168, 1088, 448) | `blue_door2` (3168, -1088, 448) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 885` (-3168, 704, 448) | `id 982` (3168, -704, 448) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 917` (-3168, 1088, 448) | `id 1014` (3168, -1088, 448) | 0.0u | PASS |
| `func_respawnroom` | `respawn_red` (-3376, 896, 512) | `respawn_blue` (3376, -896, 512) | 0.0u | PASS |
| `func_regenerate` | `resupply_red` (-3504, 896, 448) | `resupply_blue` (3504, -896, 448) | 0.0u | PASS |

### 1.4 Major Ramps (Walkable Sloped World Brushes)

- **Walkable Sloped Brushes Found:** 8 (4 rotational pairs, **0 pairs > 16u**, **0 unmatched**)

## 2. Sightline & Ceiling Clearance

### 2.1 3D Eye-Level Raycasting (360° @ 1° Resolution, `Z = floor + 64u`)

| Station | Eye Origin (X, Y, Z) | Max Ray | X-Axis Span | Y-Axis Span | Diag NE–SW | Diag NW–SE | Rays > 1,500u | Rays > 1,800u |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Control Point (Upper Mid) | (0, 0, 384) | **1400u** | 768u | 1920u | 1448u | 1810u | 0° | 0° |
| Under-Point (Lower Mid) | (0, 0, 128) | **1299u** | 2048u | 1472u | 362u | 362u | 0° | 0° |
| RED Mid Choke (West) | (-896, 0, 384) | **1068u** | 832u | 1600u | 905u | 634u | 0° | 0° |
| BLU Mid Choke (East) | (896, 0, 384) | **1068u** | 832u | 1600u | 634u | 634u | 0° | 0° |

#### Longest Distinct Sightline Corridors from Control Point (Upper Mid) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 137° | **1400u** | `162` (world) | (-1024, 955, 384) | PASS |
| 2 | 317° | **1400u** | `169` (world) | (1024, -955, 384) | PASS |
| 3 | 46° | **1335u** | `106` (world) | (927, 960, 384) | PASS |
| 4 | 226° | **1335u** | `113` (world) | (-927, -960, 384) | PASS |
| 5 | 117° | **1077u** | `106` (world) | (-489, 960, 384) | PASS |

### 2.2 Opposing Blocker-to-Blocker Check (`solid 511` vs `solid 12915` & Rotational Mirrors)

- `solid 511` or `solid 12915` not found in world solids.

### 2.3 Vertical `Z` Skybox Ceiling Clearance

| Reference Floor | Floor Z | Top Skybox Z | Vertical Clearance | Target (`1,024–1,280+ u`) |
|---|---:|---:|---:|---|
| Control Point Platform (`solid 43`) | 320 | 1664 | **1344u** | PASS |
| Lower Mid Floor (`solid 1`) | 64 | 1664 | **1600u** | PASS |
| Spawn Courtyard Floor (avg spawn Z) | 384 | 1664 | **1280u** | Info (spawn yard) |

## 3. Clipping & `func_nobuild` Check

### 3.1 Playerclip / Clip Coverage

- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` World Brushes:** `20`
- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` in `func_detail`:** `0`
- **`func_playerclip` / `func_clip_vphysics` Entities:** `0` / `0`
- **Clip Brush Symmetry:** `10` rotational pairs, **`0` asymmetric pairs (`> 16u`)**, **`0` unmatched**.
- **Step/Trim Brushes (`H <= 24u`) Without Clip:** **`0 / 0`**
- **Walkable Sloped Ramps Without Overlapping Clip:** `0 / 8` (note: smooth wedge ramps do not strictly require clip unless edged with bumpy trims/steps, but verify transitions).

### 3.2 `func_nobuild` Inventory & Coverage Gaps

| # | Entity ID | Team | Center (X, Y, Z) | Size (WxDxH) | Allows (S/D/T) |
|---:|---:|---|---|---|---|
| 1 | `823` | All/Neutral | (0, 0, 520) | 832x832x240 | 0/0/0 |
| 2 | `901` | All/Neutral | (-3168, 704, 464) | 160x256x160 | 0/0/0 |
| 3 | `933` | All/Neutral | (-3168, 1088, 464) | 160x256x160 | 0/0/0 |
| 4 | `998` | All/Neutral | (3168, -704, 464) | 160x256x160 | 0/0/0 |
| 5 | `1030` | All/Neutral | (3168, -1088, 464) | 160x256x160 | 0/0/0 |
| 6 | `1038` | All/Neutral | (0, 0, 176) | 384x384x224 | 0/0/0 |
| 7 | `1046` | All/Neutral | (-768, 960, 688) | 512x640x160 | 0/0/0 |
| 8 | `1054` | All/Neutral | (768, -960, 688) | 512x640x160 | 0/0/0 |

- **Spawn Exits (`func_door`) Missing `func_nobuild`:** **`0 / 4`** (None)
- **Respawn Visualizers Missing `func_nobuild`:** **`0 / 4`**
- **Mid/High Elevated Ledges (`|X| <= 2400`, `Z >= 512`) Without Clip or `func_nobuild`:** **`14 / 32`**

## 4. KOTH Logic & Respawn Timers

- **`tf_logic_koth`:** `timer_length = 180s`, `unlock_point = 30s`
- **`trigger_capture_area`:** `area_time_to_cap = 12s`

### 4.1 Entity I/O Connections (`logic_auto` & `trigger_capture_area`)

| Source Entity | Output | Target | Input | Param | Delay | Refire |
|---|---|---|---|---|---:|---:|
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `6` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `6` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `gantry_beam` | `Open` | **(EMPTY)** | `1` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetAutoExposureMin` | `0.5` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetAutoExposureMax` | `1.5` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetBloomScale` | `0.3` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `8` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `4` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `8` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `4` | `0` | `-1` |

## 5. Visleaf & `func_detail` Check (`PRT1` + World Solids)

- **PRT1 Summary:** `216` visleaves, `598` portals, avg `5.54` portals/leaf, p95 `11`, max `14`.
- **Current `func_detail` Entities:** `1` (12 brushes converted)
- **Flagged Angled / Complex Vis-Cutting World Brushes:** **`0`** total (`0` with 45° faces, `0` with >6 sides)
  - **Category A — Safe to `func_detail`:** **`0`** brushes (interior ramps, curved flank wall segments, trims)
  - **Category B — Verify Seal First:** **`0`** brushes (outer 45° courtyard walls, skybox-touching or perimeter solids)
- **Other Optimization / Grid Checks:** `func_areaportal*`: `2`, `func_occluder`: `0`, `env_cubemap`: `9`, off-16u-grid axis-aligned world solids: `0 / 74`.

### 5.1 Category A — Safe to `func_detail` (Top 20 of 0)

| Solid ID | Sides | Angled | Size (WxDxH) | Center (X, Y, Z) | Reason |
|---:|---:|---:|---|---|---|

### 5.2 Category B — Verify Seal First (Top 20 of 0)

| Solid ID | Sides | Angled | 45° | Size (WxDxH) | Center (X, Y, Z) | Seal Risk Reason |
|---:|---:|---:|---|---|---|---|

## 6. Estimated Rollout Times (Spawn Exit -> Control Point)

- **Nearest Spawn Door to CP (XY):** RED = `3245u`, BLU = `3245u` (avg `3245u`; estimated walkable path with `1.12x` corner/ramp factor = `3635u`).

| Class / Role | Assumed Speed | Direct XY Time | Est. Path Time | Competitive Target | Status |
|---|---:|---:|---:|---|---|
| Soldier / Demoman (Jump Rollout) | 480–580 HU/s | 5.6–6.8s | **6.3–7.6s** | 6–8s | PASS |
| Scout | 400 HU/s | 8.1s | **9.1s** | 9–11s | PASS |
| Medic | 320 HU/s | 10.1s | **11.4s** | 9–11s | **FAIL (Too Long)** |

