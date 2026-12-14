# Competitive & Gameplay Balance Audit: `koth_playtest_v7.vmf`

- **VMF Source:** `src/koth_playtest_v7.vmf` (read-only audit)
- **PRT Source:** `build/koth_playtest_v7.prt` (`PRT1`, 653 visleaves, 1,764 portals)
- **Control Point Reference:** `cp_koth` at `(0, 0, 321)` (CP floor `Z=320`, Lower Mid `Z=48`, Skybox `Z=1408`)
- **World Bounds:** `X=[-5856, 5647]`, `Y=[-2560, 2576]`, `Z=[-32, 1728]`

## Executive Competitive Scorecard

| Standard / Metric | Competitive Target | Measured in `koth_playtest_v7` | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 2 >16u + 2 unmatched | **FAIL** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~4647u (~5204u path): Sol/Demo 9.0–10.8s; Scout 13.0s; Medic 16.3s | **FAIL** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 1868u | **FAIL** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (320) -> Skybox (1408) = 1088u (Lower mid: 1360u) | **WARN** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/4 spawn doors missing nobuild; 0/12 step brushes unclipped; 8 asymmetric clip pairs | **FAIL** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=6 (0 safe / 37 seal-check), areaportals=0, cubemaps=8, off-grid AA solids=8 | **PASS** |

## 1. Symmetry Audit (180° Rotational Around `team_control_point`, Tolerance `<= 16u`)

Symmetry transform tested: `(x, y, z) -> (0 - x, 0 - y, z)`.

### 1.1 Team Spawns (`info_player_teamspawn`)

- **Counts:** RED = `16`, BLU = `16`
- **Centroid Rotational Error:** `0.0u` (RED centroid `(-5127, 1162, 560)` vs BLU `(5127, -1162, 560)`)
- **Paired Spawn Error (Optimal 1-to-1 Hungarian Matching):** avg `0.0u`, max `0.0u`, **flagged (`> 16u`): `0 / 16`**

### 1.2 Health & Ammo Pickups

- **Total Pickups:** 13 (6 pairs, 1 centered, 0 unmatched)
- **Flagged Asymmetry (`> 16u`):** `0` pairs

| Classname | Side A (ID & Origin) | Side B (ID & Origin) | 3D Error | ΔZ | Status |
|---|---|---|---:|---:|---|
| `item_healthkit_small` | `4988` (-416, -480, 80) | `5087` (416, 480, 80) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `5508` (544, -880, 128) | `5530` (-544, 880, 128) | 0.0u | 0.0u | PASS |
| `item_healthkit_medium` | `5128` (1632, 32, 16) | `5155` (-1632, -32, 16) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `5015` (-416, -560, 80) | `5091` (416, 560, 80) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `5121` (1696, 32, 16) | `5157` (-1696, -32, 16) | 0.0u | 0.0u | PASS |
| `item_ammopack_full` | `5030` (-544, 800, 128) | `5049` (544, -800, 128) | 0.0u | 0.0u | PASS |
| `item_healthkit_medium` | `6865` (0, 0, 64) | *(centered on CP)* | 0.0u | 0.0u | Center (Check sustain) |

### 1.3 Major Doorways, Visualizers, Respawn Rooms & Resupply

| Entity Type | Side A | Side B | 3D Error | Status |
|---|---|---|---:|---|
| `func_door` | `red_door1` (-4546, 1653, 616) | `blue_door1` (4549, -1678, 616) | 24.6u | **FAIL (>16u)** |
| `func_door` | `blue_door` (4549, -976, 616) | `red_door` (-4543, 949, 616) | 28.1u | **FAIL (>16u)** |
| `func_respawnroomvisualizer` | `id 4024` (-4546, 1653, 616) | `id 4048` (4544, -1672, 616) | 18.8u | **FAIL (>16u)** |
| `func_respawnroomvisualizer` | `id 4037` (-4545, 955, 616) | `id 19091` (4549, -976, 616) | 22.1u | **FAIL (>16u)** |
| `func_respawnroom` | `blue_respawn` (4911, -1367, 696) | `respawn_red` (-4910, 1348, 696) | 18.6u | **FAIL (>16u)** |
| `func_regenerate` | `resupply_blue` (4872, -1219, 584) | `resupply_red` (-4894, 1246, 592) | 36.2u | **FAIL (>16u)** |

### 1.4 Major Ramps (Walkable Sloped World Brushes)

- **Walkable Sloped Brushes Found:** 56 (27 rotational pairs, **2 pairs > 16u**, **2 unmatched**)

| Solid A (ID & Center) | Solid B (ID & Center) | 3D Error | Status |
|---|---|---:|---|
| `13349` (-3744, 1352, 416) (192x304x224) | `14785` (3768, -1352, 416) (208x304x224) | 24.0u | **FAIL (>16u)** |
| `19312` (-1024, 208, 432) (160x352x256) | `19508` (1040, -224, 432) (160x352x256) | 22.6u | **FAIL (>16u)** |
| `19305` (-1160, 1440, 128) (240x128x320) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |
| `12845` (-624, 1440, 72) (288x128x144) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |

## 2. Sightline & Ceiling Clearance

### 2.1 3D Eye-Level Raycasting (360° @ 1° Resolution, `Z = floor + 64u`)

| Station | Eye Origin (X, Y, Z) | Max Ray | X-Axis Span | Y-Axis Span | Diag NE–SW | Diag NW–SE | Rays > 1,500u | Rays > 1,800u |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Control Point (Upper Mid) | (0, 0, 384) | **1622u** | 1872u | 3008u | 996u | 996u | 72° | 0° |
| Under-Point (Lower Mid) | (0, 0, 112) | **1544u** | 192u | 1920u | 272u | 272u | 32° | 0° |
| RED Mid Choke (West) | (-896, 0, 384) | **1868u** | 1872u | 2128u | 453u | 815u | 33° | 18° |
| BLU Mid Choke (East) | (896, 0, 384) | **1852u** | 1872u | 2128u | 475u | 837u | 33° | 18° |

#### Longest Distinct Sightline Corridors from Control Point (Upper Mid) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 112° | **1622u** | `679` (world) | (-608, 1504, 384) | WARN (>1,500u) |
| 2 | 292° | **1622u** | `672` (world) | (608, -1504, 384) | WARN (>1,500u) |
| 3 | 77° | **1544u** | `371` (world) | (347, 1504, 384) | WARN (>1,500u) |
| 4 | 257° | **1544u** | `364` (world) | (-347, -1504, 384) | WARN (>1,500u) |
| 5 | 15° | **1193u** | `19403` (world) | (1152, 309, 384) | PASS |

#### Longest Distinct Sightline Corridors from RED Mid Choke (West) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 350° | **1868u** | `14349` (world) | (944, -324, 384) | **FAIL (>1,800u)** |
| 2 | 304° | **1814u** | `364` (world) | (118, -1504, 384) | **FAIL (>1,800u)** |
| 3 | 15° | **1706u** | `10997` (world) | (752, 442, 384) | WARN (>1,500u) |
| 4 | 80° | **1527u** | `679` (world) | (-631, 1504, 384) | WARN (>1,500u) |
| 5 | 261° | **1183u** | `392` (world) | (-1081, -1168, 384) | PASS |

#### Longest Distinct Sightline Corridors from BLU Mid Choke (East) (`Z = 384`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 170° | **1852u** | `12883` (world) | (-928, 322, 384) | **FAIL (>1,800u)** |
| 2 | 124° | **1814u** | `371` (world) | (-118, 1504, 384) | **FAIL (>1,800u)** |
| 3 | 195° | **1706u** | `10493` (world) | (-752, -442, 384) | WARN (>1,500u) |
| 4 | 260° | **1527u** | `672` (world) | (631, -1504, 384) | WARN (>1,500u) |
| 5 | 78° | **1194u** | `1306` (world) | (1144, 1168, 384) | PASS |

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
| Spawn Courtyard Floor (avg spawn Z) | 560 | 1408 | **848u** | Info (spawn yard) |

## 3. Clipping & `func_nobuild` Check

### 3.1 Playerclip / Clip Coverage

- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` World Brushes:** `82`
- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` in `func_detail`:** `0`
- **`func_playerclip` / `func_clip_vphysics` Entities:** `0` / `0`
- **Clip Brush Symmetry:** `41` rotational pairs, **`8` asymmetric pairs (`> 16u`)**, **`0` unmatched**.
- **Step/Trim Brushes (`H <= 24u`) Without Clip:** **`0 / 12`**
- **Walkable Sloped Ramps Without Overlapping Clip:** `21 / 56` (note: smooth wedge ramps do not strictly require clip unless edged with bumpy trims/steps, but verify transitions).

#### Asymmetric Clip Brushes (`> 16u`)

| Clip A (ID & Center) | Clip B (ID & Center) | 3D Error | ΔZ |
|---|---|---:|---:|
| `12539` (-3216, -352, 704) (1696x608x1408) | `16117` (3216, 352, 1024) (1696x608x1408) | 320.0u | 320.0u |
| `13414` (-2376, -904, 704) (16x528x1408) | `16116` (2376, 904, 1024) (16x528x1408) | 320.0u | 320.0u |
| `16689` (2088, 408, 1080) (592x464x656) | `16726` (-2088, -456, 1080) (592x560x656) | 48.0u | 0.0u |
| `19606` (1152, -616, 472) (416x16x144) | `19627` (-1136, 584, 472) (416x16x144) | 35.8u | 0.0u |
| `18294` (-1136, 200, 1080) (416x784x656) | `18296` (1152, -224, 1080) (416x800x656) | 28.8u | 0.0u |
| `19319` (-1024, 208, 432) (160x352x256) | `19515` (1040, -224, 432) (160x352x256) | 22.6u | 0.0u |
| `8413` (-262, -323, 64) (180x230x64) | `8519` (262, 317, 80) (180x230x64) | 17.1u | 16.0u |
| `8423` (-296, -280, 168) (112x80x144) | `8502` (296, 274, 184) (112x80x144) | 17.1u | 16.0u |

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

- **Spawn Exits (`func_door`) Missing `func_nobuild`:** **`0 / 4`** (None)
- **Respawn Visualizers Missing `func_nobuild`:** **`0 / 4`**
- **Mid/High Elevated Ledges (`|X| <= 2400`, `Z >= 512`) Without Clip or `func_nobuild`:** **`14 / 25`**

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
| `logic_auto` | `OnMultiNewRound` | `gantry_beam` | `Open` | **(EMPTY)** | `0.5` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetAutoExposureMin` | `0.7` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetAutoExposureMax` | `1.4` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetBloomScale` | `0.3` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `gantry_beam_north` | `Open` | **(EMPTY)** | `0.5` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `gantry_beam_south` | `Open` | **(EMPTY)** | `0.5` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `pendulum_rhythm_timer` | `Enable` | **(EMPTY)** | `2` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `cp_koth_prop` | `Skin` | `1` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_koth_prop` | `Skin` | `2` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `8` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `4` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `8` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `4` | `0` | `-1` |

## 5. Visleaf & `func_detail` Check (`PRT1` + World Solids)

- **PRT1 Summary:** `653` visleaves, `1,764` portals, avg `5.40` portals/leaf, p95 `12`, max `21`.
- **Current `func_detail` Entities:** `6` (202 brushes converted)
- **Flagged Angled / Complex Vis-Cutting World Brushes:** **`37`** total (`31` with 45° faces, `0` with >6 sides)
  - **Category A — Safe to `func_detail`:** **`0`** brushes (interior ramps, curved flank wall segments, trims)
  - **Category B — Verify Seal First:** **`37`** brushes (outer 45° courtyard walls, skybox-touching or perimeter solids)
- **Other Optimization / Grid Checks:** `func_areaportal*`: `0`, `func_occluder`: `0`, `env_cubemap`: `8`, off-16u-grid axis-aligned world solids: `8 / 283`.

### 5.1 Category A — Safe to `func_detail` (Top 20 of 0)

| Solid ID | Sides | Angled | Size (WxDxH) | Center (X, Y, Z) | Reason |
|---:|---:|---:|---|---|---|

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

