# Competitive & Gameplay Balance Audit: `koth_playtest_v24.vmf`

- **VMF Source:** `src/koth_playtest_v24.vmf` (read-only audit)
- **PRT Source:** `build/koth_playtest_v24.prt` (`PRT1`, 233 visleaves, 584 portals)
- **Control Point Reference:** `cp_koth` at `(0, 0, 305)` (CP floor `Z=304`, Lower Mid `Z=64`, Skybox `Z=2048`)
- **World Bounds:** `X=[-5856, 5647]`, `Y=[-2560, 2576]`, `Z=[-32, 2080]`

## Executive Competitive Scorecard

| Standard / Metric | Competitive Target | Measured in `koth_playtest_v24` | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 0 >16u; Ramps 1 >16u + 2 unmatched | **FAIL** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~2579u (~2889u path): Sol/Demo 5.0–6.0s; Scout 7.2s; Medic 9.0s | **FAIL** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 2409u | **FAIL** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (304) -> Skybox (2048) = 1744u (Lower mid: 1984u) | **PASS** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/6 spawn doors missing nobuild; 32/32 step brushes unclipped; 1 asymmetric clip pairs | **FAIL** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=5 (0 safe / 37 seal-check), areaportals=0, cubemaps=22, off-grid AA solids=4 | **PASS** |

## 1. Symmetry Audit (180° Rotational Around `team_control_point`, Tolerance `<= 16u`)

Symmetry transform tested: `(x, y, z) -> (0 - x, 0 - y, z)`.

### 1.1 Team Spawns (`info_player_teamspawn`)

- **Counts:** RED = `16`, BLU = `16`
- **Centroid Rotational Error:** `0.0u` (RED centroid `(-2672, -424, 352)` vs BLU `(2672, 424, 352)`)
- **Paired Spawn Error (Optimal 1-to-1 Hungarian Matching):** avg `0.0u`, max `0.0u`, **flagged (`> 16u`): `0 / 16`**

### 1.2 Health & Ammo Pickups

- **Total Pickups:** 18 (9 pairs, 0 centered, 0 unmatched)
- **Flagged Asymmetry (`> 16u`):** `0` pairs

| Classname | Side A (ID & Origin) | Side B (ID & Origin) | 3D Error | ΔZ | Status |
|---|---|---|---:|---:|---|
| `item_healthkit_small` | `20643` (-192, 0, 64) | `20644` (192, 0, 64) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `21147` (-720, 608, 448) | `21148` (720, -608, 448) | 0.0u | 0.0u | PASS |
| `item_healthkit_small` | `21151` (-1536, -320, 320) | `21152` (1536, 320, 320) | 0.0u | 0.0u | PASS |
| `item_healthkit_medium` | `21143` (-640, 960, 320) | `21144` (640, -960, 320) | 0.0u | 0.0u | PASS |
| `item_ammopack_small` | `21149` (-816, 608, 448) | `21150` (816, -608, 448) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `5015` (-416, -560, 64) | `5091` (416, 560, 64) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `5030` (-544, 800, 128) | `5049` (544, -800, 128) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `21145` (-704, 896, 320) | `21146` (704, -896, 320) | 0.0u | 0.0u | PASS |
| `item_ammopack_medium` | `21153` (-1536, -400, 320) | `21154` (1536, 400, 320) | 0.0u | 0.0u | PASS |

### 1.3 Major Doorways, Visualizers, Respawn Rooms & Resupply

| Entity Type | Side A | Side B | 3D Error | Status |
|---|---|---|---:|---|
| `func_door` | `red_fwd_door1` (-2568, -656, 384) | `blue_fwd_door1` (2568, 656, 384) | 0.0u | PASS |
| `func_door` | `red_fwd_door2` (-2568, -240, 384) | `blue_fwd_door2` (2568, 240, 384) | 0.0u | PASS |
| `func_door` | `red_fwd_door3` (-2672, 8, 384) | `blue_fwd_door3` (2672, -8, 384) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 19886` (-2552, -656, 384) | `id 19968` (2552, 656, 384) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 19912` (-2552, -240, 384) | `id 19994` (2552, 240, 384) | 0.0u | PASS |
| `func_respawnroomvisualizer` | `id 21076` (-2672, 24, 384) | `id 21118` (2672, -24, 384) | 0.0u | PASS |
| `func_respawnroom` | `respawn_red_fwd` (-2672, -416, 480) | `respawn_blue_fwd` (2672, 416, 480) | 0.0u | PASS |
| `func_regenerate` | `resupply_red_fwd` (-2728, -448, 384) | `resupply_blue_fwd` (2728, 448, 384) | 0.0u | PASS |
| `func_regenerate` | `resupply_red_fwd2` (-2672, -792, 384) | `resupply_blue_fwd2` (2672, 792, 384) | 0.0u | PASS |

### 1.4 Major Ramps (Walkable Sloped World Brushes)

- **Walkable Sloped Brushes Found:** 40 (19 rotational pairs, **1 pairs > 16u**, **2 unmatched**)

| Solid A (ID & Center) | Solid B (ID & Center) | 3D Error | Status |
|---|---|---:|---|
| `13349` (-3744, 1352, 416) (192x304x224) | `14785` (3768, -1352, 416) (208x304x224) | 24.0u | **FAIL (>16u)** |
| `19305` (-1160, 1440, 128) (240x128x320) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |
| `12845` (-624, 1440, 72) (288x128x144) | **NO MIRROR WITHIN 256u** | — | **FAIL (Unmatched)** |

## 2. Sightline & Ceiling Clearance

### 2.1 3D Eye-Level Raycasting (360° @ 1° Resolution, `Z = floor + 64u`)

| Station | Eye Origin (X, Y, Z) | Max Ray | X-Axis Span | Y-Axis Span | Diag NE–SW | Diag NW–SE | Rays > 1,500u | Rays > 1,800u |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Control Point (Upper Mid) | (0, 0, 368) | **1525u** | 960u | 1568u | 2127u | 1267u | 4° | 0° |
| Under-Point (Lower Mid) | (0, 0, 128) | **1544u** | 704u | 3008u | 701u | 407u | 38° | 0° |
| RED Mid Choke (West) | (-896, 0, 368) | **2409u** | 736u | 480u | 2285u | 815u | 45° | 27° |
| BLU Mid Choke (East) | (896, 0, 368) | **2409u** | 736u | 480u | 2285u | 815u | 45° | 27° |

#### Longest Distinct Sightline Corridors from Control Point (Upper Mid) (`Z = 368`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 230° | **1525u** | `392` (world) | (-980, -1168, 368) | WARN (>1,500u) |
| 2 | 50° | **1525u** | `1306` (world) | (980, 1168, 368) | WARN (>1,500u) |
| 3 | 343° | **1338u** | `21162` (func_detail) | (1280, -391, 368) | PASS |
| 4 | 163° | **1338u** | `21155` (func_detail) | (-1280, 391, 368) | PASS |
| 5 | 121° | **1269u** | `21169` (func_detail) | (-654, 1088, 368) | PASS |

#### Longest Distinct Sightline Corridors from RED Mid Choke (West) (`Z = 368`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 29° | **2409u** | `511` (world) | (1211, 1168, 368) | **FAIL (>1,800u)** |
| 2 | 332° | **2317u** | `21176` (func_detail) | (1150, -1088, 368) | **FAIL (>1,800u)** |
| 3 | 224° | **1681u** | `609` (world) | (-2105, -1168, 368) | WARN (>1,500u) |
| 4 | 204° | **1471u** | `20384` (func_detail) | (-2240, -598, 368) | PASS |
| 5 | 130° | **1420u** | `21169` (func_detail) | (-1809, 1088, 368) | PASS |

#### Longest Distinct Sightline Corridors from BLU Mid Choke (East) (`Z = 368`)

| Rank | Azimuth | Distance | Hit Solid ID | Hit Point (X, Y, Z) | Assessment |
|---:|---:|---:|---|---|---|
| 1 | 209° | **2409u** | `609` (world) | (-1211, -1168, 368) | **FAIL (>1,800u)** |
| 2 | 152° | **2317u** | `21169` (func_detail) | (-1150, 1088, 368) | **FAIL (>1,800u)** |
| 3 | 44° | **1681u** | `511` (world) | (2105, 1168, 368) | WARN (>1,500u) |
| 4 | 24° | **1471u** | `20391` (func_detail) | (2240, 598, 368) | PASS |
| 5 | 310° | **1420u** | `21176` (func_detail) | (1809, -1088, 368) | PASS |

### 2.2 Opposing Blocker-to-Blocker Check (`solid 511` vs `solid 12915` & Rotational Mirrors)

- `solid 511` or `solid 12915` not found in world solids.

### 2.3 Vertical `Z` Skybox Ceiling Clearance

| Reference Floor | Floor Z | Top Skybox Z | Vertical Clearance | Target (`1,024–1,280+ u`) |
|---|---:|---:|---:|---|
| Control Point Platform (`solid ?`) | 304 | 2048 | **1744u** | PASS |
| Lower Mid Floor (`solid 20059`) | 64 | 2048 | **1984u** | PASS |
| Spawn Courtyard Floor (avg spawn Z) | 352 | 2048 | **1696u** | Info (spawn yard) |

## 3. Clipping & `func_nobuild` Check

### 3.1 Playerclip / Clip Coverage

- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` World Brushes:** `3`
- **`TOOLS/TOOLSPLAYERCLIP` / `TOOLS/TOOLSCLIP` in `func_detail`:** `16`
- **`func_playerclip` / `func_clip_vphysics` Entities:** `0` / `0`
- **Clip Brush Symmetry:** `9` rotational pairs, **`1` asymmetric pairs (`> 16u`)**, **`1` unmatched**.
- **Step/Trim Brushes (`H <= 24u`) Without Clip:** **`32 / 32`**
- **Walkable Sloped Ramps Without Overlapping Clip:** `21 / 40` (note: smooth wedge ramps do not strictly require clip unless edged with bumpy trims/steps, but verify transitions).

#### Asymmetric Clip Brushes (`> 16u`)

| Clip A (ID & Center) | Clip B (ID & Center) | 3D Error | ΔZ |
|---|---|---:|---:|
| `8413` (-262, -323, 64) (180x230x64) | `8519` (262, 317, 80) (180x230x64) | 17.1u | 16.0u |

#### Unmatched Clip Brushes (No Mirror Within 512u)

| Solid ID | Center (X, Y, Z) | Size (WxDxH) | Material |
|---:|---|---|---|
| `19165` | (-456, 664, 56) | 144x144x112 | `TOOLS/TOOLSPLAYERCLIP` |

#### Unclipped Step / Trim Brushes

| Solid ID | Center (X, Y, Z) | Size (WxDxH) | Z Range |
|---:|---|---|---|
| `20066` | (0, -160, 56) | 224x32x16 | [48, 64] |
| `20073` | (0, 160, 56) | 224x32x16 | [48, 64] |
| `13368` | (-3016, -338, 792) | 16x128x16 | [784, 800] |
| `13372` | (-2984, -201, 792) | 48x146x16 | [784, 800] |
| `15067` | (3000, 201, 792) | 48x146x16 | [784, 800] |
| `15068` | (3032, 338, 792) | 16x128x16 | [784, 800] |
| `20722` | (-2552, -656, 584) | 16x192x16 | [576, 592] |
| `20729` | (2552, 656, 584) | 16x192x16 | [576, 592] |
| `20736` | (-2552, -240, 584) | 16x192x16 | [576, 592] |
| `20743` | (2552, 240, 584) | 16x192x16 | [576, 592] |
| `20792` | (0, 152, 248) | 224x16x16 | [240, 256] |
| `20799` | (0, -152, 248) | 224x16x16 | [240, 256] |
| `20806` | (-152, 0, 248) | 16x288x16 | [240, 256] |
| `20813` | (152, 0, 248) | 16x288x16 | [240, 256] |
| `20820` | (200, 536, 56) | 144x16x16 | [48, 64] |

### 3.2 `func_nobuild` Inventory & Coverage Gaps

| # | Entity ID | Team | Center (X, Y, Z) | Size (WxDxH) | Allows (S/D/T) |
|---:|---:|---|---|---|---|
| 1 | `19854` | 0 | (-2664, -408, 576) | 208x880x512 | 0/0/0 |
| 2 | `19936` | 0 | (2664, 408, 576) | 208x880x512 | 0/0/0 |
| 3 | `20569` | 0 | (-752, 448, 512) | 800x512x256 | 0/0/0 |
| 4 | `20577` | 0 | (752, -448, 512) | 800x512x256 | 0/0/0 |
| 5 | `20585` | 0 | (-864, -304, 496) | 576x224x224 | 0/0/0 |
| 6 | `20593` | 0 | (864, 304, 496) | 576x224x224 | 0/0/0 |
| 7 | `20601` | 0 | (-1992, -64, 520) | 1136x1696x112 | 0/0/0 |
| 8 | `20609` | 0 | (1992, 64, 520) | 1136x1696x112 | 0/0/0 |
| 9 | `20633` | 0 | (0, 0, 328) | 288x288x80 | 0/0/0 |
| 10 | `21289` | 0 | (-1072, -232, 544) | 672x1392x128 | 0/0/0 |
| 11 | `21297` | 0 | (1072, 232, 544) | 672x1392x128 | 0/0/0 |
| 12 | `21305` | 0 | (-768, 1056, 544) | 2208x160x128 | 0/0/0 |
| 13 | `21313` | 0 | (768, -1056, 544) | 2208x160x128 | 0/0/0 |

- **Spawn Exits (`func_door`) Missing `func_nobuild`:** **`0 / 6`** (None)
- **Respawn Visualizers Missing `func_nobuild`:** **`0 / 6`**
- **Mid/High Elevated Ledges (`|X| <= 2400`, `Z >= 512`) Without Clip or `func_nobuild`:** **`0 / 0`**

## 4. KOTH Logic & Respawn Timers

- **`tf_logic_koth`:** `timer_length = 180s`, `unlock_point = 30s`
- **`trigger_capture_area`:** `area_time_to_cap = 4s`

### 4.1 Entity I/O Connections (`logic_auto` & `trigger_capture_area`)

| Source Entity | Output | Target | Input | Param | Delay | Refire |
|---|---|---|---|---|---:|---:|
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `6` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `6` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetRedTeamGoalString` | `#koth_setup_goal` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `koth_gamerules` | `SetBlueTeamGoalString` | `#koth_setup_goal` | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_trapdoor_relay` | `CancelPending` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_trapdoor_west` | `Close` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_trapdoor_east` | `Close` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_koth_prop` | `Enable` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `cp_koth_prop` | `EnableCollision` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `vault_tesla_hurt` | `Disable` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `vault_tesla_fx` | `TurnOff` | **(EMPTY)** | `0` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `vault_tesla_ambient` | `TurnOn` | **(EMPTY)** | `0.1` | `-1` |
| `logic_auto` | `OnMultiNewRound` | `v22_scale_mgr` | `RunScriptCode` | `OnRoundStart()` | `0.15` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetAutoExposureMin` | `0.75` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetAutoExposureMax` | `1.35` | `0` | `-1` |
| `logic_auto` | `OnMapSpawn` | `tonemap_global` | `SetBloomScale` | `0.25` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `cp_koth_prop` | `Skin` | `1` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_koth_prop` | `Skin` | `2` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueKothClockActive` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `8` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `4` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetBlueTeamRespawnWaveTime` | `8` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `koth_gamerules` | `SetRedTeamRespawnWaveTime` | `4` | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `v22_scale_mgr` | `RunScriptCode` | `OnCapTeam1()` | `0.05` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `v22_scale_mgr` | `RunScriptCode` | `OnCapTeam2()` | `0.05` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `cp_trapdoor_relay` | `CancelPending` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam1` | `cp_trapdoor_relay` | `Trigger` | **(EMPTY)** | `0.05` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_trapdoor_relay` | `CancelPending` | **(EMPTY)** | `0` | `-1` |
| `trigger_capture_area` | `OnCapTeam2` | `cp_trapdoor_relay` | `Trigger` | **(EMPTY)** | `0.05` | `-1` |

## 5. Visleaf & `func_detail` Check (`PRT1` + World Solids)

- **PRT1 Summary:** `233` visleaves, `584` portals, avg `5.01` portals/leaf, p95 `10`, max `16`.
- **Current `func_detail` Entities:** `5` (183 brushes converted)
- **Flagged Angled / Complex Vis-Cutting World Brushes:** **`37`** total (`31` with 45° faces, `0` with >6 sides)
  - **Category A — Safe to `func_detail`:** **`0`** brushes (interior ramps, curved flank wall segments, trims)
  - **Category B — Verify Seal First:** **`37`** brushes (outer 45° courtyard walls, skybox-touching or perimeter solids)
- **Other Optimization / Grid Checks:** `func_areaportal*`: `0`, `func_occluder`: `0`, `env_cubemap`: `22`, off-16u-grid axis-aligned world solids: `4 / 196`.

### 5.1 Category A — Safe to `func_detail` (Top 20 of 0)

| Solid ID | Sides | Angled | Size (WxDxH) | Center (X, Y, Z) | Reason |
|---:|---:|---:|---|---|---|

### 5.2 Category B — Verify Seal First (Top 20 of 37)

| Solid ID | Sides | Angled | 45° | Size (WxDxH) | Center (X, Y, Z) | Seal Risk Reason |
|---:|---:|---:|---|---|---|---|
| `12697` | 6 | 4 | Yes | 152x141x2080 | (-4140, 554, 1008) | reaches skybox ceiling (Z_max=2048); touches world bottom (Z_min=-32) with void below; outer 45° courtyard perimeter wall/floor/roof |
| `12737` | 6 | 4 | Yes | 272x270x2080 | (-4328, 737, 1008) | reaches skybox ceiling (Z_max=2048); touches world bottom (Z_min=-32) with void below; outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (272x270x2080) |
| `12769` | 6 | 3 | Yes | 512x528x2048 | (-3168, 1768, 1024) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (512x528x2048) |
| `872` | 6 | 4 | Yes | 280x280x2048 | (-4756, 1164, 1024) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (280x280x2048) |
| `858` | 6 | 4 | Yes | 297x294x2048 | (-4771, 1427, 1024) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (297x294x2048) |
| `14781` | 6 | 3 | Yes | 512x528x2048 | (3184, -1768, 1024) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (512x528x2048) |
| `12746` | 6 | 4 | Yes | 288x300x1868 | (-4320, 1882, 1114) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (288x300x1868) |
| `15793` | 6 | 4 | Yes | 290x292x1632 | (4327, -1902, 1232) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (290x292x1632) |
| `15534` | 6 | 4 | Yes | 218x204x1616 | (4363, -794, 1240) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof |
| `427` | 6 | 4 | Yes | 272x272x1520 | (4764, -1191, 1288) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (272x272x1520) |
| `767` | 6 | 4 | Yes | 294x294x1520 | (4776, -1451, 1288) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof; large full-height structural wall (294x294x1520) |
| `420` | 6 | 4 | Yes | 204x204x1344 | (4549, -976, 1376) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof |
| `774` | 6 | 4 | Yes | 204x204x1344 | (4549, -1678, 1376) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof |
| `12595` | 6 | 4 | Yes | 201x201x1344 | (-4545, 1652, 1376) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof |
| `12597` | 6 | 4 | Yes | 205x206x1344 | (-4543, 951, 1376) | reaches skybox ceiling (Z_max=2048); outer 45° courtyard perimeter wall/floor/roof |
| `788` | 6 | 4 | Yes | 1007x1007x336 | (5143, -835, 696) | touches outer world X/Y perimeter; outer 45° courtyard perimeter wall/floor/roof |
| `907` | 6 | 4 | Yes | 1007x1007x336 | (-5137, 807, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `830` | 6 | 4 | Yes | 373x370x336 | (-4379, 2201, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `879` | 6 | 4 | Yes | 362x362x336 | (-4464, 496, 696) | outer 45° courtyard perimeter wall/floor/roof |
| `851` | 6 | 4 | Yes | 1075x1075x336 | (-5091, 1837, 696) | outer 45° courtyard perimeter wall/floor/roof |

*...and 17 additional perimeter/sealing brushes.*

## 6. Estimated Rollout Times (Spawn Exit -> Control Point)

- **Nearest Spawn Door to CP (XY):** RED = `2579u`, BLU = `2579u` (avg `2579u`; estimated walkable path with `1.12x` corner/ramp factor = `2889u`).

| Class / Role | Assumed Speed | Direct XY Time | Est. Path Time | Competitive Target | Status |
|---|---:|---:|---:|---|---|
| Soldier / Demoman (Jump Rollout) | 480–580 HU/s | 4.4–5.4s | **5.0–6.0s** | 6–8s | WARN/FAIL |
| Scout | 400 HU/s | 6.4s | **7.2s** | 9–11s | PASS |
| Medic | 320 HU/s | 8.1s | **9.0s** | 9–11s | PASS |

