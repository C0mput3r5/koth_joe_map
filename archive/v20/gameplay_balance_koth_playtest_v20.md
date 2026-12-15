# Competitive & Gameplay Balance Audit: `koth_playtest_v20.vmf`

- **VMF Source:** `src/koth_playtest_v20.vmf` (read-only audit)
- **PRT Source:** `build/koth_playtest_v20.prt` (`PRT1`, 889 visleaves, 2,379 portals)
- **Control Point Reference:** `cp_koth` at `(0, 0, 305)` (CP floor `Z=48`, Lower Mid `Z=-0`, Skybox `Z=2560`)
- **World Bounds:** `X=[-5856, 5647]`, `Y=[-2560, 2576]`, `Z=[-32, 2592]`

## Executive Competitive Scorecard

| Standard / Metric | Competitive Target | Measured in `koth_playtest_v20` | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 1 >16u + 1 unmatched | **FAIL** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~2579u (~2889u path): Sol/Demo 5.0–6.0s; Scout 7.2s; Medic 9.0s | **FAIL** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 1532u | **WARN** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (48) -> Skybox (2560) = 2512u (Lower mid: 2560u) | **PASS** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/12 spawn doors missing nobuild; 104/114 step brushes unclipped; 0 asymmetric clip pairs | **FAIL** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=24 (0 safe / 35 seal-check), areaportals=0, cubemaps=22, off-grid AA solids=9 | **PASS** |

## 1. Symmetry Audit (180° Rotational Around `team_control_point`, Tolerance `<= 16u`)

Symmetry transform tested: `(x, y, z) -> (0 - x, 0 - y, z)`.

### 1.1 Team Spawns (`info_player_teamspawn`)

- **Counts:** RED = `16`, BLU = `16`
- **Centroid Rotational Error:** `0.0u` (RED centroid `(-2664, -448, 352)` vs BLU `(2664, 448, 352)`)
- **Paired Spawn Error (Optimal 1-to-1 Hungarian Matching):** avg `0.0u`, max `0.0u`, **flagged (`> 16u`): `0 / 16`**

### 1.2 Health & Ammo Pickups

- **Total Pickups:** 21 (10 pairs, 1 centered, 0 unmatched)
- **Flagged Asymmetry (`> 16u`):** `0` pairs

| Classname | Side A (ID & Origin) | Side B (ID & Origin) | 3D Error | ΔZ | Status |
|---|---|---|---:|---:|---|
| `item_healthkit_small` | `4988` (-416, -480, 64) | `5087` (416, 480, 64) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `5508` (544, -880, 128) | `5530` (-544, 880, 128) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `20751` (-640, 480, 336) | `20752` (640, -480, 336) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `20755` (-704, -320, 608) | `20756` (704, 320, 608) | 0.0u | 0.0u | PASS |
| `item_healthkit_medium` | `5128` (1632, 32, 16) | `5155` (-1632, -32, 16) | 0.0u | 0.0u | PASS |
| `item_ammopack_small` | `20757` (-704, -240, 608) | `20758` (704, 240, 608) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `5015` (-416, -560, 64) | `5091` (416, 560, 64) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `5121` (1696, 32, 16) | `5157` (-1696, -32, 16) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `20753` (-640, 560, 336) | `20754` (640, -560, 336) | 0.0u | 0.0u | PASS |
| `item_ammopack_full` | `5030` (-544, 800, 128) | `5049` (544, -800, 128) | 0.0u | 0.0u | PASS |
| `item_healthkit_medium` | `6865` (0, 0, 64) | *(centered on CP)* | 0.0u | 0.0u | Center (Check sustain) |

### 1.3 Major Doorways, Visualizers, Respawn Rooms & Resupply

| Entity Type | Side A | Side B | 3D Error | Status |
|---|---|---|---:|---|
| `func_door` | `yard_hoist_red` (-2688, 416, 328) | `yard_hoist_blu` (2688, -416, 328) | 0.0u | PASS |
| `func_door` | `red_wingb_door1` (-3080, -1024, 384) | `blue_wingb_door1` (3080, 1024, 384) | 0.0u | PASS |
| `func_door` | `red_wingb_door2` (-3264, -776, 384) | `blue_wingb_door2` (3264, 776, 384) | 0.0u | PASS |
| `func_door` | `red_fwd_door1` (-2568, -656, 400) | `blue_fwd_door1` (2568, 656, 400) | 0.0u | PASS |
| `func_door` | `red_fwd_door2` (-2568, -240, 400) | `blue_fwd_door2` (2568, 240, 400) | 0.0u | PASS |
| `func_door` | `red_door1` (-4546, 1653, 616) | `blue_door1` (4549, -1678, 616) | 24.6u | **FAIL (>16u)** |
| `func_door` | `blue_door` (4549, -976, 616) | `red_door` (-4543, 949, 616) | 28.1u | **FAIL (>16u)** |
| `func_respawnroomvisualizer` | `id 21528` (-3080, -1024, 384) | `id 21744` (3080, 1024, 384) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 21560` (-3264, -776, 384) | `id 21776` (3264, 776, 384) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 21584` (-3264, -1024, 568) | `id 21800` (3264, 1024, 568) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 30213` (-2552, -656, 400) | `id 30358` (2552, 656, 400) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 30237` (-2552, -240, 400) | `id 30382` (2552, 240, 400) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 4024` (-4546, 1653, 616) | `id 4048` (4544, -1672, 616) | 18.8u | **FAIL (>16u)** |
| `func_respawnroomvisualizer` | `id 4037` (-4545, 955, 616) | `id 19091` (4549, -976, 616) | 22.1u | **FAIL (>16u)** |
| `func_respawnroom` | `respawn_red_wingb` (-3264, -1024, 440) | `respawn_blue_wingb` (3264, 1024, 440) | 0.0u | PASS |
| `func_respawnroom` | `respawn_red_fwd` (-2672, -448, 480) | `respawn_blue_fwd` (2672, 448, 480) | 0.0u | PASS |
| `func_respawnroom` | `blue_respawn` (4911, -1367, 696) | `respawn_red` (-4910, 1348, 696) | 18.6u | **FAIL (>16u)** |
| `func_regenerate` | `resupply_red_wingb` (-3408, -1168, 384) | `resupply_blue_wingb` (3408, 1168, 384) | 0.0u | PASS |
| `func_regenerate` | `resupply_red_fwd` (-2736, -448, 384) | `resupply_blue_fwd` (2736, 448, 384) | 0.0u | PASS |
| `func_regenerate` | `resupply_blue` (4872, -1219, 584) | `resupply_red` (-4894, 1246, 592) | 36.2u | **FAIL (>16u)** |

> **Orphaned Visualizer Flag:** `func_respawnroomvisualizer` (id `21584`, `respawnroomname=respawn_red_wingb`) at `(-3264, -1024, 568)` (`Z=[560, 576]`) does not match any `func_door`.
> **Orphaned Visualizer Flag:** `func_respawnroomvisualizer` (id `21800`, `respawnroomname=respawn_blue_wingb`) at `(3264, 1024, 568)` (`Z=[560, 576]`) does not match any `func_door`.

### 1.4 Major Ramps (Walkable Sloped World Brushes)

- **Walkable Sloped Brushes Found:** 81 (40 rotational pairs, **1 pairs > 16u**, **1 unmatched**)

| Solid A (ID & Center) | Solid B (ID & Center) | 3D Error | Status |
|---|---|---:|---|
| `13349` (-3744, 1352, 416) (192x304x224) | `14785` (3768, -1352, 416) (208x304x224) | 24.0u | **FAIL (>16u)** |
| `12845` (-624, 1440, 72) (288x128x144) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |

## 2. Sightline & Ceiling Clearance

### 2.1 3D Eye-Level Raycasting (360° @ 1° Resolution, `Z = floor + 64u`)

| Station | Eye Origin (X, Y, Z) | Max Ray | X-Axis Span | Y-Axis Span | Diag NE–SW | Diag NW–SE | Rays > 1,500u | Rays > 1,800u |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Control Point (Upper Mid) | (0, 0, 112) | **1532u** | 704u | 1920u | 701u | 407u | 34° | 0° |
| Under-Point (Lower Mid) | (0, 0, 64) | **960u** | 16u | 1920u | 23u | 23u | 0° | 0° |
| RED Mid Choke (West) | (-896, 0, 112) | **1421u** | 1504u | 656u | 928u | 1426u | 0° | 0° |
| BLU Mid Choke (East) | (896, 0, 112) | **1421u** | 1504u | 656u | 928u | 1426u | 0° | 0° |

#### Longest Distinct Sightline Corridors from Control Point (Upper Mid) (`Z = 112`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 281° | **1532u** | `25556` (world) | (292, -1504, 112) | WARN (>1,500u) |
| 2 | 79° | **1532u** | `29823` (func_brush) | (292, 1504, 112) | WARN (>1,500u) |
| 3 | 101° | **1532u** | `25549` (world) | (-292, 1504, 112) | WARN (>1,500u) |
| 4 | 259° | **1532u** | `29839` (func_brush) | (-292, -1504, 112) | WARN (>1,500u) |
| 5 | 301° | **621u** | `26770` (func_detail) | (320, -533, 112) | PASS |

#### Prop Cover Context (Not Included in Brush-Only Raycasts)

- **`train_boxcar` Props (`4`):** Origins at `Z=50–50` (lower-mid level, top `~270u`, below upper-mid eye level `Z=112`).
- **Asymmetric Prop Pairs (`> 16u`):** `2` pairs (e.g., `security_fence256_lower.mdl` err `192.2u`, `resupply_locker.mdl` err `37.4u`).

### 2.2 Opposing Blocker-to-Blocker Check (`solid 511` vs `solid 12915` & Rotational Mirrors)

- **`solid 511` (BLU `+Y`):** `X=[1152, 2528]`, `Y=[1168, 1504]`, `Z=[0, 2560]` (size `1376x336x2560`)
- **`solid 12915` (RED `+Y`):** `X=[-2240, -1440]`, `Y=[960, 1504]`, `Z=[320, 2560]` (size `800x544x2240`)
- **Direct `+Y` Corridor X-Gap (`511` vs `12915`):** `2592u` (2D XY gap `2592u`, 3D gap `2592u`).
- **True Rotational Mirror of `solid 511`:** `solid 609` (`X=[-2528, -1152]`, `Y=[-1504, -1168]`, `Z=[0, 2560]`) — rot_err `0.0u`, X-gap `2304u`, diagonal XY gap `3281u`.
- **True Rotational Mirror of `solid 12915`:** `solid 14341` (`X=[1440, 2240]`, `Y=[-1504, -960]`, `Z=[320, 2560]`) — rot_err `0.0u`, X-gap `2880u`, diagonal XY gap `3461u`.

### 2.3 Vertical `Z` Skybox Ceiling Clearance

| Reference Floor | Floor Z | Top Skybox Z | Vertical Clearance | Target (`1,024–1,280+ u`) |
|---|---:|---:|---:|---|
| Control Point Platform (`solid 7133`) | 48 | 2560 | **2512u** | PASS |
| Lower Mid Floor (`solid 2`) | -0 | 2560 | **2560u** | PASS |
| Spawn Courtyard Floor (avg spawn Z) | 352 | 2560 | **2208u** | Info (spawn yard) |

## 3. Clipping & `func_nobuild` Check

### 3.1 Playerclip / Clip Coverage

- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` World Brushes:** `54`
- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` in `func_detail`:** `20`
- **`func_playerclip` / `func_clip_vphysics` Entities:** `0` / `0`
- **Clip Brush Symmetry:** `37` rotational pairs, **`0` asymmetric pairs (`> 16u`)**, **`0` unmatched**.
- **Step/Trim Brushes (`H <= 24u`) Without Clip:** **`104 / 114`**
- **Walkable Sloped Ramps Without Overlapping Clip:** `49 / 81` (note: smooth wedge ramps do not strictly require clip unless edged with bumpy trims/steps, but verify transitions).

#### Unclipped Step / Trim Brushes

| Solid ID | Center (X, Y, Z) | Size (WxDxH) | Z Range |
|---:|---|---|---|
| `27457` | (-120, 0, 56) | 48x288x16 | [48, 64] |
| `27464` | (120, 0, 56) | 48x288x16 | [48, 64] |
| `27471` | (-104, -160, 56) | 16x32x16 | [48, 64] |
| `27478` | (-104, 160, 56) | 16x32x16 | [48, 64] |
| `27485` | (104, -160, 56) | 16x32x16 | [48, 64] |
| `27492` | (104, 160, 56) | 16x32x16 | [48, 64] |
| `30405` | (-2784, 336, 552) | 32x288x16 | [544, 560] |
| `30510` | (2784, -488, 984) | 32x16x16 | [976, 992] |
| `30566` | (2784, -336, 552) | 32x288x16 | [544, 560] |
| `13368` | (-3016, -338, 792) | 16x128x16 | [784, 800] |
| `13372` | (-2984, -201, 792) | 48x146x16 | [784, 800] |
| `15067` | (3000, 201, 792) | 48x146x16 | [784, 800] |
| `15068` | (3032, 338, 792) | 16x128x16 | [784, 800] |
| `20461` | (-360, -352, 584) | 16x128x16 | [576, 592] |
| `20468` | (360, 352, 584) | 16x128x16 | [576, 592] |

### 3.2 `func_nobuild` Inventory & Coverage Gaps

| # | Entity ID | Team | Center (X, Y, Z) | Size (WxDxH) | Allows (S/D/T) |
|---:|---:|---|---|---|---|
| 1 | `8053` | All/Neutral | (216, -160, 264) | 272x960x112 | 0/0/0 |
| 2 | `8065` | All/Neutral | (-216, 160, 264) | 272x960x112 | 0/0/0 |
| 3 | `19106` | All/Neutral | (4552, -984, 608) | 304x304x224 | 0/0/0 |
| 4 | `19114` | All/Neutral | (-4536, 952, 624) | 304x304x224 | 0/0/0 |
| 5 | `19122` | All/Neutral | (-4552, 1656, 608) | 304x304x224 | 0/0/0 |
| 6 | `19130` | All/Neutral | (4552, -1672, 616) | 304x304x208 | 0/0/0 |
| 7 | `19659` | All/Neutral | (0, 0, 672) | 320x576x480 | 0/0/0 |
| 8 | `19917` | All/Neutral | (0, 640, 712) | 640x256x528 | 0/0/0 |
| 9 | `19955` | All/Neutral | (0, -640, 712) | 640x256x528 | 0/0/0 |
| 10 | `20903` | All/Neutral | (0, 488, 904) | 1568x160x240 | 0/0/0 |
| 11 | `20957` | All/Neutral | (0, -488, 904) | 1568x160x240 | 0/0/0 |
| 12 | `21055` | All/Neutral | (-2688, 416, 472) | 160x160x304 | 0/0/0 |
| 13 | `21079` | All/Neutral | (2688, -416, 472) | 160x160x304 | 0/0/0 |
| 14 | `21388` | All/Neutral | (-2408, 992, 1288) | 944x1024x592 | 0/0/0 |
| 15 | `21398` | All/Neutral | (2408, -992, 1288) | 944x1024x592 | 0/0/0 |
| 16 | `21544` | All/Neutral | (-3080, -1024, 400) | 112x224x160 | 0/0/0 |
| 17 | `21576` | All/Neutral | (-3264, -776, 400) | 224x112x160 | 0/0/0 |
| 18 | `21600` | All/Neutral | (-3264, -1024, 640) | 192x192x128 | 0/0/0 |
| 19 | `21760` | All/Neutral | (3080, 1024, 400) | 112x224x160 | 0/0/0 |
| 20 | `21792` | All/Neutral | (3264, 776, 400) | 224x112x160 | 0/0/0 |
| 21 | `21816` | All/Neutral | (3264, 1024, 640) | 192x192x128 | 0/0/0 |
| 22 | `22107` | 0 | (0, 0, 600) | 1664x1248x208 | 0/0/0 |
| 23 | `22115` | 0 | (0, 0, 832) | 2560x2048x256 | 0/0/0 |
| 24 | `22123` | 0 | (0, 704, 616) | 1120x224x176 | 0/0/0 |
| 25 | `22131` | 0 | (0, -704, 616) | 1120x224x176 | 0/0/0 |
| 26 | `22139` | 0 | (-944, 0, 624) | 288x1024x160 | 0/0/0 |
| 27 | `22147` | 0 | (944, 0, 624) | 288x1024x160 | 0/0/0 |
| 28 | `22155` | 0 | (0, 0, 832) | 640x512x544 | 0/0/0 |
| 29 | `22359` | 0 | (-4064, 1280, 584) | 224x160x112 | 0/0/0 |
| 30 | `22367` | 0 | (4064, -1280, 584) | 224x160x112 | 0/0/0 |
| 31 | `22741` | 0 | (0, 1520, 416) | 288x160x192 | 0/0/0 |
| 32 | `22749` | 0 | (0, -1520, 416) | 288x160x192 | 0/0/0 |
| 33 | `23515` | 0 | (0, 0, 760) | 128x608x400 | 0/0/0 |
| 34 | `24521` | 0 | (-1760, -680, 832) | 1216x976x192 | 0/0/0 |
| 35 | `24529` | 0 | (1760, 680, 832) | 1216x976x192 | 0/0/0 |
| 36 | `24537` | 0 | (-1144, 208, 624) | 432x800x160 | 0/0/0 |
| 37 | `24545` | 0 | (1144, -208, 624) | 432x800x160 | 0/0/0 |
| 38 | `24553` | 0 | (-1248, -440, 616) | 192x496x176 | 0/0/0 |
| 39 | `24561` | 0 | (1248, 440, 616) | 192x496x176 | 0/0/0 |
| 40 | `24569` | 0 | (-1080, 1168, 616) | 400x416x176 | 0/0/0 |
| 41 | `24577` | 0 | (1080, -1168, 616) | 400x416x176 | 0/0/0 |
| 42 | `25315` | 0 | (-848, -224, 392) | 64x320x144 | 0/0/0 |
| 43 | `25323` | 0 | (848, 224, 392) | 64x320x144 | 0/0/0 |
| 44 | `25489` | 0 | (0, 1632, 752) | 2560x544x416 | 0/0/0 |
| 45 | `25497` | 0 | (0, -1632, 752) | 2560x544x416 | 0/0/0 |
| 46 | `27822` | 0 | (0, 0, 328) | 288x288x80 | 0/0/0 |
| 47 | `29571` | 0 | (0, 0, 2208) | 2624x1952x576 | 0/0/0 |
| 48 | `30186` | All/Neutral | (-2664, -448, 544) | 208x800x448 | 0/0/0 |
| 49 | `30331` | All/Neutral | (2664, 448, 544) | 208x800x448 | 0/0/0 |
| 50 | `30872` | 0 | (0, 832, 1648) | 5280x256x224 | 0/0/0 |
| 51 | `30880` | 0 | (0, -832, 1648) | 5280x256x224 | 0/0/0 |
| 52 | `30888` | 0 | (-2496, 0, 1648) | 288x1536x224 | 0/0/0 |
| 53 | `30896` | 0 | (2496, 0, 1648) | 288x1536x224 | 0/0/0 |

- **Spawn Exits (`func_door`) Missing `func_nobuild`:** **`0 / 14`** (None)
- **Respawn Visualizers Missing `func_nobuild`:** **`0 / 14`**
- **Mid/High Elevated Ledges (`|X| <= 2400`, `Z >= 512`) Without Clip or `func_nobuild`:** **`9 / 47`**

## 4. KOTH Logic & Respawn Timers

- **`tf_logic_koth`:** `timer_length = 180s`, `unlock_point = 30s`
- **`trigger_capture_area`:** `area_time_to_cap = 12s`

### 4.1 Entity I/O Connections (`logic_auto` & `trigger_capture_area`)

| Source Entity | Output | Target | Input | Param | Delay | Refire |
|---|---|---|---|---|---:|---:|
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `6` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `6` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetRedTeamGoalString` | `#koth_setup_goal` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetBlueTeamGoalString` | `#koth_setup_goal` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetAutoExposureMin` | `0.7` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetAutoExposureMax` | `1.4` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetBloomScale` | `0.3` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `crane_boom` | `Stop` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `crane_boom` | `Start` | **(EMPTY)** | `0.05` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `wind_red_push` | `Enable` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `wind_blu_push` | `Enable` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `wind_red_fx` | `TurnOn` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `wind_blu_fx` | `TurnOn` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `mid_cover_panel_red` | `Open` | **(EMPTY)** | `1.0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `mid_cover_panel_blu` | `Open` | **(EMPTY)** | `1.0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_trapdoor_relay` | `CancelPending` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_trapdoor_west` | `Close` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_trapdoor_east` | `Close` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_koth_prop` | `Enable` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_koth_prop` | `EnableCollision` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `vault_tesla_hurt` | `Disable` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `vault_tesla_fx` | `TurnOff` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `vault_tesla_ambient` | `TurnOn` | **(EMPTY)** | `0.1` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `mid_glass_chandelier` | `Stop` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `mid_glass_chandelier` | `Start` | **(EMPTY)** | `0.05` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `monorail_alpha` | `TeleportToPathTrack` | `monorail_pt_0` | `0.05` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `monorail_alpha` | `StartForward` | **(EMPTY)** | `0.5` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `monorail_beta` | `TeleportToPathTrack` | `monorail_pt_12` | `0.05` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `monorail_beta` | `StartForward` | **(EMPTY)** | `0.5` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `v19_scale_mgr` | `RunScriptCode` | `OnRoundStart()` | `0.15` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `cp_koth_prop` | `Skin` | `1` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_koth_prop` | `Skin` | `2` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `wind_red_push` | `Disable` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `wind_red_fx` | `TurnOff` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `wind_blu_push` | `Enable` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `wind_blu_fx` | `TurnOn` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `wind_blu_push` | `Disable` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `wind_blu_fx` | `TurnOff` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `wind_red_push` | `Enable` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `wind_red_fx` | `TurnOn` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `cp_trapdoor_relay` | `CancelPending` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `cp_trapdoor_relay` | `Trigger` | **(EMPTY)** | `0.05` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_trapdoor_relay` | `CancelPending` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_trapdoor_relay` | `Trigger` | **(EMPTY)** | `0.05` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `v19_scale_mgr` | `RunScriptCode` | `OnCapTeam1()` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `v19_scale_mgr` | `RunScriptCode` | `OnCapTeam2()` | `0` | `-1` |

## 5. Visleaf & `func_detail` Check (`PRT1` + World Solids)

- **PRT1 Summary:** `889` visleaves, `2,379` portals, avg `5.35` portals/leaf, p95 `12`, max `23`.
- **Current `func_detail` Entities:** `24` (788 brushes converted)
- **Flagged Angled / Complex Vis-Cutting World Brushes:** **`35`** total (`31` with 45° faces, `0` with >6 sides)
  - **Category A — Safe to `func_detail`:** **`0`** brushes (interior ramps, curved flank wall segments, trims)
  - **Category B — Verify Seal First:** **`35`** brushes (outer 45° courtyard walls, skybox-touching or perimeter solids)
- **Other Optimization / Grid Checks:** `func_areaportal*`: `0`, `func_occluder`: `0`, `env_cubemap`: `22`, off-16u-grid axis-aligned world solids: `9 / 460`.

### 5.1 Category A — Safe to `func_detail` (Top 20 of 0)

| Solid ID | Sides | Angled | Size (WxDxH) | Center (X, Y, Z) | Reason |
|---:|---:|---:|---|---|---|

### 5.2 Category B — Verify Seal First (Top 20 of 35)

| Solid ID | Sides | Angled | 45° | Size (WxDxH) | Center (X, Y, Z) | Seal Risk Reason |
|---:|---:|---:|---|---|---|---|
| `12737` | 6 | 4 | Yes | 272x270x2592 | (-4328, 737, 1264) | reaches skybox ceiling (Z_max=2560); touches world bottom (Z_min=-32) with void below; outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (272x270x2592) |
| `12697` | 6 | 4 | Yes | 152x141x2592 | (-4140, 554, 1264) | reaches skybox ceiling (Z_max=2560); touches world bottom (Z_min=-32) with void below; outer 45° courtyard perimeter wall/floor/roof |
| `12769` | 6 | 3 | Yes | 512x528x2560 | (-3168, 1768, 1280) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (512x528x2560) |
| `872` | 6 | 4 | Yes | 280x280x2560 | (-4756, 1164, 1280) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (280x280x2560) |
| `858` | 6 | 4 | Yes | 297x294x2560 | (-4771, 1427, 1280) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (297x294x2560) |
| `14781` | 6 | 3 | Yes | 512x528x2560 | (3184, -1768, 1280) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (512x528x2560) |
| `12746` | 6 | 4 | Yes | 288x300x2380 | (-4320, 1882, 1370) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (288x300x2380) |
| `15793` | 6 | 4 | Yes | 290x292x2144 | (4327, -1902, 1488) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (290x292x2144) |
| `15534` | 6 | 4 | Yes | 218x204x2128 | (4363, -794, 1496) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof |
| `767` | 6 | 4 | Yes | 294x294x2032 | (4776, -1451, 1544) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (294x294x2032) |
| `427` | 6 | 4 | Yes | 272x272x2032 | (4764, -1191, 1544) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (272x272x2032) |
| `420` | 6 | 4 | Yes | 204x204x1856 | (4549, -976, 1632) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof |
| `774` | 6 | 4 | Yes | 204x204x1856 | (4549, -1678, 1632) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof |
| `12595` | 6 | 4 | Yes | 201x201x1856 | (-4545, 1652, 1632) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof |
| `12597` | 6 | 4 | Yes | 205x206x1856 | (-4543, 951, 1632) | reaches skybox ceiling (Z_max=2560); outer 45° courtyard perimeter wall/floor/roof |
| `788` | 6 | 4 | Yes | 1007x1007x336 | (5143, -835, 696) | touches outer world X/Y perimeter; outer 45° courtyard perimeter wall/floor/roof |
| `907` | 6 | 4 | Yes | 1007x1007x336 | (-5137, 807, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `830` | 6 | 4 | Yes | 373x370x336 | (-4379, 2201, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `879` | 6 | 4 | Yes | 362x362x336 | (-4464, 496, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `851` | 6 | 4 | Yes | 1075x1075x336 | (-5091, 1837, 696) | outer 45° courtyard perimeter wall/floor/roof |

*...and 15 additional perimeter/sealing brushes.*

## 6. Estimated Rollout Times (Spawn Exit -> Control Point)

- **Nearest Spawn Door to CP (XY):** RED = `2579u`, BLU = `2579u` (avg `2579u`; estimated walkable path with `1.12x` corner/ramp factor = `2889u`).

| Class / Role | Assumed Speed | Direct XY Time | Est. Path Time | Competitive Target | Status |
|---|---:|---:|---:|---|---|
| Soldier / Demoman (Jump Rollout) | 480–580 HU/s | 4.4–5.4s | **5.0–6.0s** | 6–8s | WARN/FAIL |
| Scout | 400 HU/s | 6.4s | **7.2s** | 9–11s | PASS |
| Medic | 320 HU/s | 8.1s | **9.0s** | 9–11s | PASS |

