# Competitive & Gameplay Balance Audit: `koth_playtest_v2.vmf`

- **VMF Source:** `src/koth_playtest_v2.vmf` (read-only audit)
- **PRT Source:** `build/koth_playtest_v2.prt` (`PRT1`, 744 visleaves, 1,872 portals)
- **Control Point Reference:** `cp_koth` at `(0, 0, 321)` (CP floor `Z=320`, Lower Mid `Z=48`, Skybox `Z=1408`)
- **World Bounds:** `X=[-5856, 5647]`, `Y=[-2560, 2576]`, `Z=[-32, 1728]`

## Executive Competitive Scorecard

| Standard / Metric | Competitive Target | Measured in `koth_playtest_v2` | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 164.4u (16/16 >16u); Pickups 4 >16u; Doors 2 >16u; Ramps 2 >16u + 2 unmatched | **FAIL** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~4647u (~5204u path): Sol/Demo 9.0–10.8s; Scout 13.0s; Medic 16.3s | **FAIL** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 8 critical I/O/entity bugs | **FAIL** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 2319u | **FAIL** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (320) -> Skybox (1408) = 1088u (Lower mid: 1360u) | **WARN** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 1 full pack(s) within 512u of CP (item_healthkit_full at (0, 0, 64)) | **FAIL** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 4/4 spawn doors missing nobuild; 0/4 step brushes unclipped; 6 asymmetric clip pairs | **FAIL** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=0 (143 safe / 37 seal-check), areaportals=0, cubemaps=0, off-grid AA solids=8 | **FAIL** |

## 1. Symmetry Audit (180° Rotational Around `team_control_point`, Tolerance `<= 16u`)

Symmetry transform tested: `(x, y, z) -> (0 - x, 0 - y, z)`.

### 1.1 Team Spawns (`info_player_teamspawn`)

- **Counts:** RED = `16`, BLU = `16`
- **Centroid Rotational Error:** `164.4u` (RED centroid `(-5096, 1086, 544)` vs BLU `(5159, -1238, 544)`)
- **Paired Spawn Error (Optimal 1-to-1 Hungarian Matching):** avg `164.4u`, max `164.4u`, **flagged (`> 16u`): `16 / 16`**
- **Rigid Translation Diagnosis:** All `16` spawns form an identical formation shifted by a constant vector `(ΔX=-63.2u, ΔY=+151.8u, ΔZ=+0.0u)` (max residual `0.01u` after removing centroid shift).

| # | RED ID & Origin | BLU ID & Origin | 3D Error | XY Error | ΔZ | Status |
|---:|---|---|---:|---:|---:|---|
| 1 | `3785` (-5018, 1107, 544) | `3465` (5081, -1259, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 2 | `3783` (-4961, 1051, 544) | `3463` (5025, -1202, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 3 | `3787` (-5074, 1051, 544) | `3467` (5138, -1202, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 4 | `3801` (-5244, 1107, 544) | `3481` (5307, -1259, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 5 | `3803` (-5188, 1051, 544) | `3483` (5251, -1202, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 6 | `3795` (-5188, 1164, 544) | `3475` (5251, -1316, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 7 | `3789` (-5131, 1107, 544) | `3469` (5194, -1259, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 8 | `3791` (-5074, 1164, 544) | `3471` (5138, -1316, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 9 | `3781` (-5018, 994, 544) | `3461` (5081, -1146, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 10 | `3767` (-4905, 994, 544) | `3439` (4968, -1146, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 11 | `3779` (-4961, 938, 544) | `3459` (5025, -1089, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 12 | `3797` (-5244, 1220, 544) | `3477` (5307, -1372, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 13 | `3805` (-5131, 994, 544) | `3485` (5194, -1146, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 14 | `3807` (-5074, 938, 544) | `3487` (5138, -1089, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 15 | `3799` (-5188, 1277, 544) | `3479` (5251, -1429, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |
| 16 | `3793` (-5131, 1220, 544) | `3473` (5194, -1372, 544) | 164.4u | 164.4u | 0.0u | **FAIL (>16u)** |

### 1.2 Health & Ammo Pickups

- **Total Pickups:** 13 (6 pairs, 1 centered, 0 unmatched)
- **Flagged Asymmetry (`> 16u`):** `4` pairs
- **Sustain Flag:** `item_healthkit_full` (id `6865`) at `(0, 0, 64)` is `0u` from CP (target: keep full packs off the point in deeper flanks).

| Classname | Side A (ID & Origin) | Side B (ID & Origin) | 3D Error | ΔZ | Status |
|---|---|---|---:|---:|---|
| `item_ammopack_medium` | `5015` (-416, -560, 80) | `5091` (400, 528, 64) | 39.2u | 16.0u | **FAIL (>16u)** |
| `item_ammopack_medium` | `5121` (1712, 48, 0) | `5157` (-1680, -32, 1) | 35.8u | 1.0u | **FAIL (>16u)** |
| `item_healthkit_medium` | `5128` (1648, 48, 1) | `5155` (-1616, -32, 1) | 35.8u | 0.0u | **FAIL (>16u)** |
| `item_healthkit_small` | `4988` (-416, -480, 80) | `5087` (400, 464, 64) | 27.7u | 16.0u | **FAIL (>16u)** |
| `item_healthkit_small` | `5508` (544, -880, 128) | `5530` (-544, 880, 128) | 0.0u | 0.0u | PASS |
| `item_ammopack_full` | `5030` (-544, 800, 128) | `5049` (544, -800, 128) | 0.0u | 0.0u | PASS |
| `item_healthkit_full` | `6865` (0, 0, 64) | *(centered on CP)* | 0.0u | 0.0u | Center (Check sustain) |

### 1.3 Major Doorways, Visualizers, Respawn Rooms & Resupply

| Entity Type | Side A | Side B | 3D Error | Status |
|---|---|---|---:|---|
| `func_door` | `red_door1` (-4546, 1653, 616) | `blue_door1` (4549, -1678, 616) | 24.6u | **FAIL (>16u)** |
| `func_door` | `blue_door` (4549, -976, 616) | `red_door` (-4543, 949, 616) | 28.1u | **FAIL (>16u)** |
| `func_respawnroomvisualizer` | `id 4024` (-4546, 1653, 616) | `id 4048` (4544, -1672, 616) | 18.8u | **FAIL (>16u)** |
| `func_respawnroomvisualizer` | `id 3711` (4072, -1024, 88) | **UNMATCHED** | — | **FAIL (Unmatched)** |
| `func_respawnroomvisualizer` | `id 4037` (-4545, 955, 616) | **UNMATCHED** | — | **FAIL (Unmatched)** |
| `func_respawnroom` | `blue_respawn` (4911, -1367, 696) | `respawn_red` (-4910, 1348, 696) | 18.6u | **FAIL (>16u)** |
| `func_regenerate` | `resupply_blue` (4872, -1219, 584) | `resupply_red` (-4894, 1246, 592) | 36.2u | **FAIL (>16u)** |

> **Orphaned Visualizer Flag:** `func_respawnroomvisualizer` (id `3711`, `respawnroomname=blue_respawn`) at `(4072, -1024, 88)` (`Z=[0, 176]`) does not match any `func_door`.

### 1.4 Major Ramps (Walkable Sloped World Brushes)

- **Walkable Sloped Brushes Found:** 44 (21 rotational pairs, **2 pairs > 16u**, **2 unmatched**)

| Solid A (ID & Center) | Solid B (ID & Center) | 3D Error | Status |
|---|---|---:|---|
| `13349` (-3744, 1352, 416) (192x304x224) | `14785` (3768, -1352, 416) (208x304x224) | 24.0u | **FAIL (>16u)** |
| `12931` (-1024, 192, 432) (160x320x256) | `14355` (1040, -208, 432) (160x320x256) | 22.6u | **FAIL (>16u)** |
| `12834` (-1176, 1440, 128) (208x128x320) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |
| `12845` (-624, 1440, 72) (288x128x144) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |

## 2. Sightline & Ceiling Clearance

### 2.1 3D Eye-Level Raycasting (360° @ 1° Resolution, `Z = floor + 64u`)

| Station | Eye Origin (X, Y, Z) | Max Ray | X-Axis Span | Y-Axis Span | Diag NE–SW | Diag NW–SE | Rays > 1,500u | Rays > 1,800u |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Control Point (Upper Mid) | (0, 0, 384) | **1803u** | 1872u | 3008u | 996u | 2715u | 111° | 1° |
| Under-Point (Lower Mid) | (0, 0, 112) | **1544u** | 192u | 3008u | 272u | 272u | 54° | 0° |
| RED Mid Choke (West) | (-896, 0, 384) | **2319u** | 1872u | 2128u | 1810u | 792u | 80° | 38° |
| BLU Mid Choke (East) | (896, 0, 384) | **2292u** | 1872u | 2128u | 1833u | 815u | 80° | 38° |

#### Longest Distinct Sightline Corridors from Control Point (Upper Mid) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 323° | **1803u** | `14341` (world) | (1440, -1085, 384) | **FAIL (>1,800u)** |
| 2 | 144° | **1780u** | `12915` (world) | (-1440, 1046, 384) | WARN (>1,500u) |
| 3 | 300° | **1737u** | `672` (world) | (868, -1504, 384) | WARN (>1,500u) |
| 4 | 120° | **1737u** | `679` (world) | (-868, 1504, 384) | WARN (>1,500u) |
| 5 | 77° | **1544u** | `371` (world) | (347, 1504, 384) | WARN (>1,500u) |

#### Longest Distinct Sightline Corridors from RED Mid Choke (West) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 345° | **2319u** | `14358` (world) | (1344, -600, 384) | **FAIL (>1,800u)** |
| 2 | 50° | **1942u** | `1306` (world) | (352, 1487, 384) | **FAIL (>1,800u)** |
| 3 | 6° | **1850u** | `14352` (world) | (944, 193, 384) | **FAIL (>1,800u)** |
| 4 | 70° | **1601u** | `371` (world) | (-349, 1504, 384) | WARN (>1,500u) |
| 5 | 30° | **1441u** | `10992` (world) | (352, 721, 384) | PASS |

#### Longest Distinct Sightline Corridors from BLU Mid Choke (East) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 166° | **2292u** | `12911` (world) | (-1328, 555, 384) | **FAIL (>1,800u)** |
| 2 | 230° | **1942u** | `392` (world) | (-352, -1487, 384) | **FAIL (>1,800u)** |
| 3 | 186° | **1834u** | `12891` (world) | (-928, -192, 384) | **FAIL (>1,800u)** |
| 4 | 250° | **1601u** | `364` (world) | (349, -1504, 384) | WARN (>1,500u) |
| 5 | 210° | **1441u** | `1285` (world) | (-352, -721, 384) | PASS |

#### Prop Cover Context (Not Included in Brush-Only Raycasts)

- **`train_boxcar` Props (`4`):** Origins at `Z=50–50` (lower-mid level, top `~270u`, below upper-mid eye level `Z=384`).
- **Asymmetric Prop Pairs (`> 16u`):** `13` pairs (e.g., `security_fence256_lower.mdl` err `192.2u`, `resupply_locker.mdl` err `37.4u`, `urban_crate002.mdl` err `19.6u`, `wood_pile.mdl` err `17.1u`).

### 2.2 Opposing Blocker-to-Blocker Check (`solid 511` vs `solid 12915` & Rotational Mirrors)

- **`solid 511` (BLU `+Y`):** `X=[1152, 2528]`, `Y=[1168, 1504]`, `Z=[0, 1408]` (size `1376x336x1408`)
- **`solid 12915` (RED `+Y`):** `X=[-2240, -1440]`, `Y=[960, 1504]`, `Z=[320, 1408]` (size `800x544x1088`)
- **Direct `+Y` Corridor X-Gap (`511` vs `12915`):** `2592u` (2D XY gap `2592u`, 3D gap `2592u`).
- **True Rotational Mirror of `solid 511`:** `solid 609` (`X=[-2528, -1152]`, `Y=[-1504, -1168]`, `Z=[0, 1408]`) — rot_err `0.0u`, X-gap `2304u`, diagonal XY gap `3281u`.
- **True Rotational Mirror of `solid 12915`:** `solid 14341` (`X=[1440, 2240]`, `Y=[-1504, -960]`, `Z=[320, 1408]`) — rot_err `0.0u`, X-gap `2880u`, diagonal XY gap `3461u`.

### 2.3 Vertical `Z` Skybox Ceiling Clearance

| Reference Floor | Floor Z | Top Skybox Z | Vertical Clearance | Target (`1,024–1,280+ u`) |
|---|---:|---:|---:|---|
| Control Point Platform (`solid 1495`) | 320 | 1408 | **1088u** | WARN (above 1,024u min, below 1,280u ideal) |
| Lower Mid Floor (`solid 7133`) | 48 | 1408 | **1360u** | PASS |
| Spawn Courtyard Floor (avg spawn Z) | 544 | 1408 | **864u** | Info (spawn yard) |

## 3. Clipping & `func_nobuild` Check

### 3.1 Playerclip / Clip Coverage

- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` World Brushes:** `34`
- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` in `func_detail`:** `0`
- **`func_playerclip` / `func_clip_vphysics` Entities:** `0` / `0`
- **Clip Brush Symmetry:** `17` rotational pairs, **`6` asymmetric pairs (`> 16u`)**, **`0` unmatched**.
- **Step/Trim Brushes (`H <= 24u`) Without Clip:** **`0 / 4`**
- **Walkable Sloped Ramps Without Overlapping Clip:** `38 / 44` (note: smooth wedge ramps do not strictly require clip unless edged with bumpy trims/steps, but verify transitions).

#### Asymmetric Clip Brushes (`> 16u`)

| Clip A (ID & Center) | Clip B (ID & Center) | 3D Error | ΔZ |
|---|---|---:|---:|
| `12539` (-3216, -352, 704) (1696x608x1408) | `16117` (3216, 352, 1024) (1696x608x1408) | 320.0u | 320.0u |
| `13414` (-2376, -904, 704) (16x528x1408) | `16116` (2376, 904, 1024) (16x528x1408) | 320.0u | 320.0u |
| `16689` (2088, 408, 1080) (592x464x656) | `16726` (-2088, -456, 1080) (592x560x656) | 48.0u | 0.0u |
| `18294` (-1136, 200, 1080) (416x784x656) | `18296` (1152, -224, 1080) (416x800x656) | 28.8u | 0.0u |
| `8413` (-262, -323, 64) (180x230x64) | `8519` (262, 317, 80) (180x230x64) | 17.1u | 16.0u |
| `8423` (-296, -280, 168) (112x80x144) | `8502` (296, 274, 184) (112x80x144) | 17.1u | 16.0u |

### 3.2 `func_nobuild` Inventory & Coverage Gaps

| # | Entity ID | Team | Center (X, Y, Z) | Size (WxDxH) | Allows (S/D/T) |
|---:|---:|---|---|---|---|
| 1 | `8053` | All/Neutral | (216, -160, 264) | 272x960x112 | 0/0/0 |
| 2 | `8065` | All/Neutral | (-216, 160, 264) | 272x960x112 | 0/0/0 |

- **Spawn Exits (`func_door`) Missing `func_nobuild`:** **`4 / 4`** (blue_door, red_door, red_door1, blue_door1)
- **Respawn Visualizers Missing `func_nobuild`:** **`4 / 4`**
- **Mid/High Elevated Ledges (`|X| <= 2400`, `Z >= 512`) Without Clip or `func_nobuild`:** **`28 / 40`**

## 4. KOTH Logic & Respawn Timers

- **`tf_logic_koth`:** `timer_length = 180s`, `unlock_point = 30s`
- **`trigger_capture_area`:** `area_time_to_cap = 12s`

### 4.1 Entity I/O Connections (`logic_auto` & `trigger_capture_area`)

| Source Entity | Output | Target | Input | Param | Delay | Refire |
|---|---|---|---|---|---:|---:|
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | **(EMPTY)** | `6` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | **(EMPTY)** | `6` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetRedTeamGoalString` | `#koth_setup_goal` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetBlueTeamGoalString` | `#koth_setup_goal` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `cp_koth_prop` | `Skin` | `1` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_koth_prop` | `Skin` | `2` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | **(EMPTY)** | `8` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | **(EMPTY)** | `4` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | **(EMPTY)** | `4` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | **(EMPTY)** | `8` | `-1` |

### 4.2 Critical KOTH Logic / Respawn Bugs Detected

- **BROKEN I/O (`logic_auto` -> `OnMultiNewRound` -> `SetBlueTeamRespawnWaveTime`):** Parameter is **EMPTY** (`""`), while `delay=6`! Source reads the wave time from `param`, NOT `delay` — this sets respawn wave time to `0` after a `6s` delay.
- **BROKEN I/O (`logic_auto` -> `OnMultiNewRound` -> `SetRedTeamRespawnWaveTime`):** Parameter is **EMPTY** (`""`), while `delay=6`! Source reads the wave time from `param`, NOT `delay` — this sets respawn wave time to `0` after a `6s` delay.
- **BROKEN I/O (`trigger_capture_area` -> `OnCapTeam1` -> `SetRedTeamRespawnWaveTime`):** Parameter is **EMPTY** (`""`), while `delay=8`! Source reads the wave time from `param`, NOT `delay` — this sets respawn wave time to `0` after a `8s` delay.
- **BROKEN I/O (`trigger_capture_area` -> `OnCapTeam1` -> `SetRedTeamRespawnWaveTime`):** Parameter is **EMPTY** (`""`), while `delay=4`! Source reads the wave time from `param`, NOT `delay` — this sets respawn wave time to `0` after a `4s` delay.
- **BROKEN I/O (`trigger_capture_area` -> `OnCapTeam2` -> `SetRedTeamRespawnWaveTime`):** Parameter is **EMPTY** (`""`), while `delay=4`! Source reads the wave time from `param`, NOT `delay` — this sets respawn wave time to `0` after a `4s` delay.
- **BROKEN I/O (`trigger_capture_area` -> `OnCapTeam2` -> `SetRedTeamRespawnWaveTime`):** Parameter is **EMPTY** (`""`), while `delay=8`! Source reads the wave time from `param`, NOT `delay` — this sets respawn wave time to `0` after a `8s` delay.
- **MISSING BLU RESPAWN WAVE OUTPUT (`trigger_capture_area`):** `SetBlueTeamRespawnWaveTime` is NEVER called on `OnCapTeam1` or `OnCapTeam2`; instead `SetRedTeamRespawnWaveTime` is called multiple times on each cap event (conflicting values).
- **MISCONFIGURED RESUPPLY (`func_regenerate` `resupply_red` id `3958`):** `TeamNum` is `0` (All/Neutral) instead of `2` (RED).

## 5. Visleaf & `func_detail` Check (`PRT1` + World Solids)

- **PRT1 Summary:** `744` visleaves, `1,872` portals, avg `5.03` portals/leaf, p95 `10`, max `20`.
- **Current `func_detail` Entities:** `0` (0 brushes converted)
- **Flagged Angled / Complex Vis-Cutting World Brushes:** **`180`** total (`59` with 45° faces, `2` with >6 sides)
  - **Category A — Safe to `func_detail`:** **`143`** brushes (interior ramps, curved flank wall segments, trims)
  - **Category B — Verify Seal First:** **`37`** brushes (outer 45° courtyard walls, skybox-touching or perimeter solids)
- **Other Optimization / Grid Checks:** `func_areaportal*`: `0`, `func_occluder`: `0`, `env_cubemap`: `0`, off-16u-grid axis-aligned world solids: `8 / 279`.

### 5.1 Category A — Safe to `func_detail` (Top 20 of 143)

| Solid ID | Sides | Angled | Size (WxDxH) | Center (X, Y, Z) | Reason |
|---:|---:|---:|---|---|---|
| `16133` | 10 | 5 | 576x544x16 | (-2080, -464, 744) | interior floor/ceiling trim or slab |
| `16124` | 9 | 4 | 576x448x16 | (2080, 416, 744) | interior floor/ceiling trim or slab |
| `13268` | 6 | 5 | 328x328x192 | (-3360, 1836, 608) | interior sloped ramp / wedge |
| `14792` | 6 | 5 | 328x328x192 | (3376, -1836, 608) | interior sloped ramp / wedge |
| `12394` | 6 | 4 | 68x51x240 | (-2098, -267, 632) | curved/segmented wall slice or pillar |
| `12395` | 6 | 4 | 64x60x240 | (-2156, -309, 632) | curved/segmented wall slice or pillar |
| `12396` | 6 | 4 | 60x67x240 | (-2209, -359, 632) | curved/segmented wall slice or pillar |
| `12397` | 6 | 4 | 59x74x240 | (-2261, -415, 632) | curved/segmented wall slice or pillar |
| `12398` | 6 | 4 | 50x70x240 | (-2304, -477, 632) | curved/segmented wall slice or pillar |
| `12399` | 6 | 4 | 39x76x240 | (-2335, -542, 632) | curved/segmented wall slice or pillar |
| `12400` | 6 | 4 | 28x78x240 | (-2354, -611, 632) | curved/segmented wall slice or pillar |
| `13110` | 6 | 4 | 28x78x240 | (-2994, -243, 680) | curved/segmented wall slice or pillar |
| `13111` | 6 | 4 | 50x70x240 | (-2944, -109, 680) | curved/segmented wall slice or pillar |
| `13112` | 6 | 4 | 39x76x240 | (-2975, -174, 680) | curved/segmented wall slice or pillar |
| `14076` | 6 | 4 | 68x51x240 | (2098, 267, 632) | curved/segmented wall slice or pillar |
| `14077` | 6 | 4 | 64x60x240 | (2156, 309, 632) | curved/segmented wall slice or pillar |
| `14078` | 6 | 4 | 60x67x240 | (2209, 359, 632) | curved/segmented wall slice or pillar |
| `14079` | 6 | 4 | 59x74x240 | (2261, 415, 632) | curved/segmented wall slice or pillar |
| `14080` | 6 | 4 | 50x70x240 | (2304, 477, 632) | curved/segmented wall slice or pillar |
| `14086` | 6 | 4 | 28x78x240 | (2354, 611, 632) | curved/segmented wall slice or pillar |

*...and 123 additional safe interior brushes.*

### 5.2 Category B — Verify Seal First (Top 20 of 37)

| Solid ID | Sides | Angled | 45° | Size (WxDxH) | Center (X, Y, Z) | Seal Risk Reason |
|---:|---:|---:|---|---|---|---|
| `12737` | 6 | 4 | Yes | 272x270x1621 | (-4328, 737, 779) | reaches skybox ceiling (Z_max=1589); touches world bottom (Z_min=-32) with void below; outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (272x270x1621) |
| `12697` | 6 | 4 | Yes | 152x141x1440 | (-4140, 554, 688) | reaches skybox ceiling (Z_max=1408); touches world bottom (Z_min=-32) with void below; outer 45° courtyard perimeter wall/floor/roof |
| `12769` | 6 | 3 | Yes | 512x528x1408 | (-3168, 1768, 704) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (512x528x1408) |
| `872` | 6 | 4 | Yes | 280x280x1408 | (-4756, 1164, 704) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (280x280x1408) |
| `858` | 6 | 4 | Yes | 297x294x1408 | (-4771, 1427, 704) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (297x294x1408) |
| `14781` | 6 | 3 | Yes | 512x528x1408 | (3184, -1768, 704) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (512x528x1408) |
| `12746` | 6 | 4 | Yes | 288x300x1408 | (-4320, 1882, 884) | reaches skybox ceiling (Z_max=1588); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (288x300x1408) |
| `15793` | 6 | 4 | Yes | 290x292x992 | (4327, -1902, 912) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (290x292x992) |
| `15534` | 6 | 4 | Yes | 218x204x976 | (4363, -794, 920) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof |
| `767` | 6 | 4 | Yes | 294x294x912 | (4776, -1451, 984) | reaches skybox ceiling (Z_max=1440); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (294x294x912) |
| `427` | 6 | 4 | Yes | 272x272x880 | (4764, -1191, 968) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (272x272x880) |
| `420` | 6 | 4 | Yes | 204x204x704 | (4549, -976, 1056) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof |
| `12597` | 6 | 4 | Yes | 205x206x704 | (-4543, 951, 1056) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof |
| `774` | 6 | 4 | Yes | 204x204x704 | (4549, -1678, 1056) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof |
| `12595` | 6 | 4 | Yes | 201x201x704 | (-4545, 1652, 1056) | reaches skybox ceiling (Z_max=1408); outer 45° courtyard perimeter wall/floor/roof |
| `788` | 6 | 4 | Yes | 1007x1007x336 | (5143, -835, 696) | touches outer world X/Y perimeter; outer 45° courtyard perimeter wall/floor/roof |
| `907` | 6 | 4 | Yes | 1007x1007x336 | (-5137, 807, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `830` | 6 | 4 | Yes | 373x370x336 | (-4379, 2201, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `879` | 6 | 4 | Yes | 362x362x336 | (-4464, 496, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `851` | 6 | 4 | Yes | 1075x1075x336 | (-5091, 1837, 696) | outer 45° courtyard perimeter wall/floor/roof |

*...and 17 additional perimeter/sealing brushes.*

## 6. Estimated Rollout Times (Spawn Exit -> Control Point)

- **Nearest Spawn Door to CP (XY):** RED = `4641u`, BLU = `4653u` (avg `4647u`; estimated walkable path with `1.12x` corner/ramp factor = `5204u`).

| Class / Role | Assumed Speed | Direct XY Time | Est. Path Time | Competitive Target | Status |
|---|---:|---:|---:|---|---|
| Soldier / Demoman (Jump Rollout) | 480–580 HU/s | 8.0–9.7s | **9.0–10.8s** | 6–8s | WARN/FAIL |
| Scout | 400 HU/s | 11.6s | **13.0s** | 9–11s | **FAIL (Too Long)** |
| Medic | 320 HU/s | 14.5s | **16.3s** | 9–11s | **FAIL (Too Long)** |

