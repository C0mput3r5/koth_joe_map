# Competitive & Gameplay Balance Audit: `koth_playtest_v8_iter1.vmf`

- **VMF Source:** `C:/Users/HOME/AppData/Local/Temp/tmppdt7eu3b/koth_playtest_v8_iter1.vmf` (read-only audit)
- **PRT Source:** *(Not yet compiled — run VBSP/VVIS in Hammer to generate `.prt`)*
- **Control Point Reference:** `cp_koth` at `(0, 0, 321)` (CP floor `Z=320`, Lower Mid `Z=48`, Skybox `Z=1600`)
- **World Bounds:** `X=[-5856, 5647]`, `Y=[-2560, 2576]`, `Z=[-32, 1632]`

## Executive Competitive Scorecard

| Standard / Metric | Competitive Target | Measured in `koth_playtest_v8_iter1` | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 179.3u (1/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 3 >16u + 1 unmatched | **FAIL** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~3246u (~3635u path): Sol/Demo 6.3–7.6s; Scout 9.1s; Medic 11.4s | **PASS** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 2080u | **FAIL** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (320) -> Skybox (1600) = 1280u (Lower mid: 1552u) | **PASS** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/8 spawn doors missing nobuild; 40/48 step brushes unclipped; 1 asymmetric clip pairs | **FAIL** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=7 (0 safe / 36 seal-check), areaportals=0, cubemaps=8, off-grid AA solids=10 | **PASS** |

## 1. Symmetry Audit (180° Rotational Around `team_control_point`, Tolerance `<= 16u`)

Symmetry transform tested: `(x, y, z) -> (0 - x, 0 - y, z)`.

### 1.1 Team Spawns (`info_player_teamspawn`)

- **Counts:** RED = `16`, BLU = `16`
- **Centroid Rotational Error:** `11.2u` (RED centroid `(-4197, 26, 456)` vs BLU `(4193, -37, 456)`)
- **Paired Spawn Error (Optimal 1-to-1 Hungarian Matching):** avg `11.2u`, max `179.3u`, **flagged (`> 16u`): `1 / 16`**

| # | RED ID & Origin | BLU ID & Origin | 3D Error | XY Error | ΔZ | Status |
|---:|---|---|---:|---:|---:|---|
| 1 | `3805` (-5163, 1070, 560) | `3471` (5106, -1240, 560) | 179.3u | 179.3u | 0.0u | **FAIL (>16u)** |

### 1.2 Health & Ammo Pickups

- **Total Pickups:** 25 (12 pairs, 1 centered, 0 unmatched)
- **Flagged Asymmetry (`> 16u`):** `0` pairs

| Classname | Side A (ID & Origin) | Side B (ID & Origin) | 3D Error | ΔZ | Status |
|---|---|---|---:|---:|---|
| `item_healthkit_small` | `4988` (-416, -480, 80) | `5087` (416, 480, 80) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `5508` (544, -880, 128) | `5530` (-544, 880, 128) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `20751` (-640, 480, 336) | `20752` (640, -480, 336) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `20755` (-704, -320, 608) | `20756` (704, 320, 608) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `21850` (768, 960, 208) | `21852` (-768, -960, 208) | 0.0u | 0.0u | PASS |
| `item_healthkit_medium` | `5128` (1632, 32, 16) | `5155` (-1632, -32, 16) | 0.0u | 0.0u | PASS |
| `item_ammopack_small` | `20757` (-704, -240, 608) | `20758` (704, 240, 608) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `5015` (-416, -560, 80) | `5091` (416, 560, 80) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `5121` (1696, 32, 16) | `5157` (-1696, -32, 16) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `20753` (-640, 560, 336) | `20754` (640, -560, 336) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `21851` (816, 960, 208) | `21853` (-816, -960, 208) | 0.0u | 0.0u | PASS |
| `item_ammopack_full` | `5030` (-544, 800, 128) | `5049` (544, -800, 128) | 0.0u | 0.0u | PASS |
| `item_healthkit_medium` | `6865` (0, 0, 64) | *(centered on CP)* | 0.0u | 0.0u | Center (Check sustain) |

### 1.3 Major Doorways, Visualizers, Respawn Rooms & Resupply

| Entity Type | Side A | Side B | 3D Error | Status |
|---|---|---|---:|---|
| `func_door` | `yard_hoist_red` (-2688, 416, 328) | `yard_hoist_blu` (2688, -416, 328) | 0.0u | PASS |
| `func_door` | `red_wingb_door1` (-3080, -1024, 384) | `blue_wingb_door1` (3080, 1024, 384) | 0.0u | PASS |
| `func_door` | `red_wingb_door2` (-3264, -776, 384) | `blue_wingb_door2` (3264, 776, 384) | 0.0u | PASS |
| `func_door` | `red_door1` (-4546, 1653, 616) | `blue_door1` (4549, -1678, 616) | 24.6u | **FAIL (>16u)** |
| `func_door` | `blue_door` (4549, -976, 616) | `red_door` (-4543, 949, 616) | 28.1u | **FAIL (>16u)** |
| `func_respawnroomvisualizer` | `id 21528` (-3080, -1024, 384) | `id 21744` (3080, 1024, 384) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 21560` (-3264, -776, 384) | `id 21776` (3264, 776, 384) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 21584` (-3264, -1024, 568) | `id 21800` (3264, 1024, 568) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 4024` (-4546, 1653, 616) | `id 4048` (4544, -1672, 616) | 18.8u | **FAIL (>16u)** |
| `func_respawnroomvisualizer` | `id 4037` (-4545, 955, 616) | `id 19091` (4549, -976, 616) | 22.1u | **FAIL (>16u)** |
| `func_respawnroom` | `respawn_red_wingb` (-3264, -1024, 440) | `respawn_blue_wingb` (3264, 1024, 440) | 0.0u | PASS |
| `func_respawnroom` | `blue_respawn` (4911, -1367, 696) | `respawn_red` (-4910, 1348, 696) | 18.6u | **FAIL (>16u)** |
| `func_regenerate` | `resupply_red_wingb` (-3408, -1168, 384) | `resupply_blue_wingb` (3408, 1168, 384) | 0.0u | PASS |
| `func_regenerate` | `resupply_blue` (4872, -1219, 584) | `resupply_red` (-4894, 1246, 592) | 36.2u | **FAIL (>16u)** |

> **Orphaned Visualizer Flag:** `func_respawnroomvisualizer` (id `21584`, `respawnroomname=respawn_red_wingb`) at `(-3264, -1024, 568)` (`Z=[560, 576]`) does not match any `func_door`.
> **Orphaned Visualizer Flag:** `func_respawnroomvisualizer` (id `21800`, `respawnroomname=respawn_blue_wingb`) at `(3264, 1024, 568)` (`Z=[560, 576]`) does not match any `func_door`.

### 1.4 Major Ramps (Walkable Sloped World Brushes)

- **Walkable Sloped Brushes Found:** 69 (34 rotational pairs, **3 pairs > 16u**, **1 unmatched**)

| Solid A (ID & Center) | Solid B (ID & Center) | 3D Error | Status |
|---|---|---:|---|
| `21104` (-880, 40, 696) (96x432x112) | `21110` (912, -40, 696) (96x432x112) | 32.0u | **FAIL (>16u)** |
| `13349` (-3744, 1352, 416) (192x304x224) | `14785` (3768, -1352, 416) (208x304x224) | 24.0u | **FAIL (>16u)** |
| `19312` (-1024, 208, 432) (160x352x256) | `19508` (1040, -224, 432) (160x352x256) | 22.6u | **FAIL (>16u)** |
| `12845` (-624, 1440, 72) (288x128x144) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |

## 2. Sightline & Ceiling Clearance

### 2.1 3D Eye-Level Raycasting (360° @ 1° Resolution, `Z = floor + 64u`)

| Station | Eye Origin (X, Y, Z) | Max Ray | X-Axis Span | Y-Axis Span | Diag NE–SW | Diag NW–SE | Rays > 1,500u | Rays > 1,800u |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Control Point (Upper Mid) | (0, 0, 384) | **1758u** | 1872u | 3008u | 996u | 1765u | 74° | 0° |
| Under-Point (Lower Mid) | (0, 0, 112) | **1544u** | 704u | 1920u | 272u | 272u | 38° | 0° |
| RED Mid Choke (West) | (-896, 0, 384) | **2080u** | 1872u | 2128u | 1810u | 815u | 52° | 21° |
| BLU Mid Choke (East) | (896, 0, 384) | **1970u** | 1872u | 2128u | 1833u | 837u | 52° | 21° |

#### Longest Distinct Sightline Corridors from Control Point (Upper Mid) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 325° | **1758u** | `14341` (world) | (1440, -1008, 384) | WARN (>1,500u) |
| 2 | 145° | **1758u** | `12915` (world) | (-1440, 1008, 384) | WARN (>1,500u) |
| 3 | 112° | **1622u** | `679` (world) | (-608, 1504, 384) | WARN (>1,500u) |
| 4 | 292° | **1622u** | `672` (world) | (608, -1504, 384) | WARN (>1,500u) |
| 5 | 77° | **1544u** | `371` (world) | (347, 1504, 384) | WARN (>1,500u) |

#### Longest Distinct Sightline Corridors from RED Mid Choke (West) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 343° | **2080u** | `19592` (world) | (1093, -608, 384) | **FAIL (>1,800u)** |
| 2 | 48° | **1865u** | `1306` (world) | (352, 1386, 384) | **FAIL (>1,800u)** |
| 3 | 6° | **1850u** | `14352` (world) | (944, 193, 384) | **FAIL (>1,800u)** |
| 4 | 304° | **1814u** | `364` (world) | (118, -1504, 384) | **FAIL (>1,800u)** |
| 5 | 80° | **1527u** | `679` (world) | (-631, 1504, 384) | WARN (>1,500u) |

#### Longest Distinct Sightline Corridors from BLU Mid Choke (East) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 163° | **1970u** | `19613` (world) | (-988, 576, 384) | **FAIL (>1,800u)** |
| 2 | 228° | **1865u** | `392` (world) | (-352, -1386, 384) | **FAIL (>1,800u)** |
| 3 | 186° | **1834u** | `12891` (world) | (-928, -192, 384) | **FAIL (>1,800u)** |
| 4 | 124° | **1814u** | `371` (world) | (-118, 1504, 384) | **FAIL (>1,800u)** |
| 5 | 260° | **1527u** | `672` (world) | (631, -1504, 384) | WARN (>1,500u) |

#### Prop Cover Context (Not Included in Brush-Only Raycasts)

- **`train_boxcar` Props (`4`):** Origins at `Z=50–50` (lower-mid level, top `~270u`, below upper-mid eye level `Z=384`).
- **Asymmetric Prop Pairs (`> 16u`):** `6` pairs (e.g., `security_fence256_lower.mdl` err `192.2u`, `resupply_locker.mdl` err `37.4u`, `urban_crate002.mdl` err `19.6u`, `concrete_block001.mdl` err `17.1u`).

### 2.2 Opposing Blocker-to-Blocker Check (`solid 511` vs `solid 12915` & Rotational Mirrors)

- **`solid 511` (BLU `+Y`):** `X=[1152, 2528]`, `Y=[1168, 1504]`, `Z=[0, 1600]` (size `1376x336x1600`)
- **`solid 12915` (RED `+Y`):** `X=[-2240, -1440]`, `Y=[960, 1504]`, `Z=[320, 1600]` (size `800x544x1280`)
- **Direct `+Y` Corridor X-Gap (`511` vs `12915`):** `2592u` (2D XY gap `2592u`, 3D gap `2592u`).
- **True Rotational Mirror of `solid 511`:** `solid 609` (`X=[-2528, -1152]`, `Y=[-1504, -1168]`, `Z=[0, 1600]`) — rot_err `0.0u`, X-gap `2304u`, diagonal XY gap `3281u`.
- **True Rotational Mirror of `solid 12915`:** `solid 14341` (`X=[1440, 2240]`, `Y=[-1504, -960]`, `Z=[320, 1600]`) — rot_err `0.0u`, X-gap `2880u`, diagonal XY gap `3461u`.

### 2.3 Vertical `Z` Skybox Ceiling Clearance

| Reference Floor | Floor Z | Top Skybox Z | Vertical Clearance | Target (`1,024–1,280+ u`) |
|---|---:|---:|---:|---|
| Control Point Platform (`solid 1495`) | 320 | 1600 | **1280u** | PASS |
| Lower Mid Floor (`solid 7133`) | 48 | 1600 | **1552u** | PASS |
| Spawn Courtyard Floor (avg spawn Z) | 456 | 1600 | **1144u** | Info (spawn yard) |

## 3. Clipping & `func_nobuild` Check

### 3.1 Playerclip / Clip Coverage

- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` World Brushes:** `42`
- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` in `func_detail`:** `0`
- **`func_playerclip` / `func_clip_vphysics` Entities:** `0` / `0`
- **Clip Brush Symmetry:** `21` rotational pairs, **`1` asymmetric pairs (`> 16u`)**, **`0` unmatched**.
- **Step/Trim Brushes (`H <= 24u`) Without Clip:** **`40 / 48`**
- **Walkable Sloped Ramps Without Overlapping Clip:** `39 / 69` (note: smooth wedge ramps do not strictly require clip unless edged with bumpy trims/steps, but verify transitions).

#### Asymmetric Clip Brushes (`> 16u`)

| Clip A (ID & Center) | Clip B (ID & Center) | 3D Error | ΔZ |
|---|---|---:|---:|
| `19319` (-1024, 208, 432) (160x352x256) | `19515` (1040, -224, 432) (160x352x256) | 22.6u | 0.0u |

#### Unclipped Step / Trim Brushes

| Solid ID | Center (X, Y, Z) | Size (WxDxH) | Z Range |
|---:|---|---|---|
| `13368` | (-3016, -338, 792) | 16x128x16 | [784, 800] |
| `13372` | (-2984, -201, 792) | 48x146x16 | [784, 800] |
| `15067` | (3000, 201, 792) | 48x146x16 | [784, 800] |
| `15068` | (3032, 338, 792) | 16x128x16 | [784, 800] |
| `20461` | (-360, -352, 584) | 16x128x16 | [576, 592] |
| `20468` | (360, 352, 584) | 16x128x16 | [576, 592] |
| `20510` | (-776, -368, 760) | 16x160x16 | [752, 768] |
| `20524` | (776, 368, 760) | 16x160x16 | [752, 768] |
| `20709` | (-2232, -464, 744) | 16x512x16 | [736, 752] |
| `20716` | (2232, 464, 744) | 16x512x16 | [736, 752] |
| `20723` | (-2072, -464, 744) | 16x512x16 | [736, 752] |
| `20730` | (2072, 464, 744) | 16x512x16 | [736, 752] |
| `20737` | (-1912, -464, 744) | 16x512x16 | [736, 752] |
| `20744` | (1912, 464, 744) | 16x512x16 | [736, 752] |
| `21116` | (-920, -104, 376) | 16x112x16 | [368, 384] |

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

- **Spawn Exits (`func_door`) Missing `func_nobuild`:** **`0 / 10`** (None)
- **Respawn Visualizers Missing `func_nobuild`:** **`0 / 10`**
- **Mid/High Elevated Ledges (`|X| <= 2400`, `Z >= 512`) Without Clip or `func_nobuild`:** **`20 / 25`**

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
| `trigger_capture_area` | `OnCapTeam1` | `cp_koth_prop` | `Skin` | `1` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_koth_prop` | `Skin` | `2` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `8` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `4` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `8` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `4` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `wind_red_push` | `Disable` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `wind_red_fx` | `TurnOff` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `wind_blu_push` | `Enable` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `wind_blu_fx` | `TurnOn` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `wind_blu_push` | `Disable` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `wind_blu_fx` | `TurnOff` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `wind_red_push` | `Enable` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `wind_red_fx` | `TurnOn` | **(EMPTY)** | `0` | `-1` |

## 5. Visleaf & `func_detail` Check (`PRT1` + World Solids)

- **PRT1 Summary:** `0` visleaves, `0` portals, avg `0.00` portals/leaf, p95 `0`, max `0`.
- **Current `func_detail` Entities:** `7` (279 brushes converted)
- **Flagged Angled / Complex Vis-Cutting World Brushes:** **`36`** total (`31` with 45° faces, `0` with >6 sides)
  - **Category A — Safe to `func_detail`:** **`0`** brushes (interior ramps, curved flank wall segments, trims)
  - **Category B — Verify Seal First:** **`36`** brushes (outer 45° courtyard walls, skybox-touching or perimeter solids)
- **Other Optimization / Grid Checks:** `func_areaportal*`: `0`, `func_occluder`: `0`, `env_cubemap`: `8`, off-16u-grid axis-aligned world solids: `10 / 309`.

### 5.1 Category A — Safe to `func_detail` (Top 20 of 0)

| Solid ID | Sides | Angled | Size (WxDxH) | Center (X, Y, Z) | Reason |
|---:|---:|---:|---|---|---|

### 5.2 Category B — Verify Seal First (Top 20 of 36)

| Solid ID | Sides | Angled | 45° | Size (WxDxH) | Center (X, Y, Z) | Seal Risk Reason |
|---:|---:|---:|---|---|---|---|
| `12737` | 6 | 4 | Yes | 272x270x1632 | (-4328, 737, 784) | reaches skybox ceiling (Z_max=1600); touches world bottom (Z_min=-32) with void below; outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (272x270x1632) |
| `12697` | 6 | 4 | Yes | 152x141x1632 | (-4140, 554, 784) | reaches skybox ceiling (Z_max=1600); touches world bottom (Z_min=-32) with void below; outer 45° courtyard perimeter wall/floor/roof |
| `12769` | 6 | 3 | Yes | 512x528x1600 | (-3168, 1768, 800) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (512x528x1600) |
| `872` | 6 | 4 | Yes | 280x280x1600 | (-4756, 1164, 800) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (280x280x1600) |
| `858` | 6 | 4 | Yes | 297x294x1600 | (-4771, 1427, 800) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (297x294x1600) |
| `14781` | 6 | 3 | Yes | 512x528x1600 | (3184, -1768, 800) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (512x528x1600) |
| `12746` | 6 | 4 | Yes | 288x300x1420 | (-4320, 1882, 890) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (288x300x1420) |
| `15793` | 6 | 4 | Yes | 290x292x1184 | (4327, -1902, 1008) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (290x292x1184) |
| `15534` | 6 | 4 | Yes | 218x204x1168 | (4363, -794, 1016) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof |
| `427` | 6 | 4 | Yes | 272x272x1072 | (4764, -1191, 1064) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (272x272x1072) |
| `767` | 6 | 4 | Yes | 294x294x1072 | (4776, -1451, 1064) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (294x294x1072) |
| `420` | 6 | 4 | Yes | 204x204x896 | (4549, -976, 1152) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof |
| `774` | 6 | 4 | Yes | 204x204x896 | (4549, -1678, 1152) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof |
| `12595` | 6 | 4 | Yes | 201x201x896 | (-4545, 1652, 1152) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof |
| `12597` | 6 | 4 | Yes | 205x206x896 | (-4543, 951, 1152) | reaches skybox ceiling (Z_max=1600); outer 45° courtyard perimeter wall/floor/roof |
| `788` | 6 | 4 | Yes | 1007x1007x336 | (5143, -835, 696) | touches outer world X/Y perimeter; outer 45° courtyard perimeter wall/floor/roof |
| `907` | 6 | 4 | Yes | 1007x1007x336 | (-5137, 807, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `830` | 6 | 4 | Yes | 373x370x336 | (-4379, 2201, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `879` | 6 | 4 | Yes | 362x362x336 | (-4464, 496, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `851` | 6 | 4 | Yes | 1075x1075x336 | (-5091, 1837, 696) | outer 45° courtyard perimeter wall/floor/roof |

*...and 16 additional perimeter/sealing brushes.*

## 6. Estimated Rollout Times (Spawn Exit -> Control Point)

- **Nearest Spawn Door to CP (XY):** RED = `3246u`, BLU = `3246u` (avg `3246u`; estimated walkable path with `1.12x` corner/ramp factor = `3635u`).

| Class / Role | Assumed Speed | Direct XY Time | Est. Path Time | Competitive Target | Status |
|---|---:|---:|---:|---|---|
| Soldier / Demoman (Jump Rollout) | 480–580 HU/s | 5.6–6.8s | **6.3–7.6s** | 6–8s | PASS |
| Scout | 400 HU/s | 8.1s | **9.1s** | 9–11s | PASS |
| Medic | 320 HU/s | 10.1s | **11.4s** | 9–11s | **FAIL (Too Long)** |

