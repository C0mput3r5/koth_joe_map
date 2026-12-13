# TF2 Map Audit Report: `koth_playtest_v2.vmf`

- **VMF Source:** `src/koth_playtest_v2.vmf`
- **PRT Source:** `build/koth_playtest_v2.prt`
- **Total Entities:** 222 (23 unique classnames)
- **World Skybox (`skyname`):** `sky_hydro_01`

## 1. Core KOTH Entities & Balance

### 1.1 KOTH Game Logic & Control Point

| Entity Class | Count | Key Details |
|---|---:|---|
| `tf_logic_koth` | 1 | timer=180s, unlock=30s |
| `team_control_point_master` | 1 | name=`` |
| `tf_gamerules` | 1 | name=`koth_gamerules` |
| `team_control_point` | 1 | name=`cp_koth`, origin=(0, 0, 321), default_owner=All/Neutral |
| `trigger_capture_area` | 1 | cap_point=`cp_koth`, time=12s, center=(0, 0, 432), size=288x288x224, Z=[320, 544] |

### 1.2 Team Spawns (`info_player_teamspawn`) & Distance to Control Point

| Team | Count | Disabled | Outside `func_respawnroom` | Avg Dist to CP (3D / XY) | Min–Max XY to CP | Avg Dist to Cap Area (XY) | Spawn Z (Avg / Min–Max) | ΔZ vs CP |
|---|---:|---:|---:|---|---|---|---|---|
| **RED** | 16 | 0 | 0 | 5215.6 / 5210.8 u | 5004.5–5384.3 u | 5210.8 u | 544.0 (544–544) | +223.0 u |
| **BLU** | 16 | 0 | 0 | 5310.7 / 5306.0 u | 5098.4–5481.9 u | 5306.0 u | 544.0 (544–544) | +223.0 u |

- **Spawn Count Balance:** RED=16 vs BLU=16 (Balanced; standard TF2 target is 16 per team).
- **Spawn-to-CP XY Distance Delta (RED − BLU):** `-95.1` units (Z height delta: `+0.0` units).

### 1.3 Respawn Rooms, Visualizers, Resupply & Nobuild Zones

#### `func_respawnroom`
| # | Team | Targetname | Center XYZ | Dimensions (WxDxH) | XY Dist to CP |
|---:|---|---|---|---|---:|
| 1 | BLU | `blue_respawn` | (4911, -1367, 696) | 1471x2093x400 | 5098.0 u |
| 2 | RED | `respawn_red` | (-4910, 1348, 696) | 1444x2072x336 | 5091.7 u |

- **`func_respawnroomvisualizer`:** 4 total (associated respawnrooms: blue_respawn, respawn_red).
- **`func_regenerate` (Resupply):** 2 total (All/Neutral: 1, BLU: 1).

#### `func_nobuild`
| # | Team | Targetname | Center XYZ | Dimensions (WxDxH) | XY Dist to CP | Allows (S/D/T) |
|---:|---|---|---|---|---:|---|
| 1 | All/Neutral | `` | (216, -160, 264) | 272x960x112 | 268.8 u | 0/0/0 |
| 2 | All/Neutral | `` | (-216, 160, 264) | 272x960x112 | 268.8 u | 0/0/0 |

## 2. Pickups & Mid-Fight Sustain

- **Detected Map Symmetry (from spawn centroids):** `rotational_180 (around CP)` around CP `(0, 0, 321)`
- **Total Health Kits:** 7 (Small: 4, Medium: 2, Full: 1)
- **Total Ammo Packs:** 6 (Small: 0, Medium: 4, Full: 2)

| # | Type | Size | Origin (X, Y, Z) | XY Dist to CP | ΔZ vs CP | Symmetry Check |
|---:|---|---|---|---:|---:|---|
| 1 | Health | Small | (-416, -480, 80) | 635.2 u | -241 u | Paired (#2, err=27.7u) |
| 2 | Health | Small | (400, 464, 64) | 612.6 u | -257 u | Paired (#1, err=27.7u) |
| 3 | Health | Small | (544, -880, 128) | 1034.6 u | -193 u | Paired (#4, err=0.0u) |
| 4 | Health | Small | (-544, 880, 128) | 1034.6 u | -193 u | Paired (#3, err=0.0u) |
| 5 | Health | Medium | (1648, 48, 1) | 1648.7 u | -320 u | Paired (#6, err=35.8u) |
| 6 | Health | Medium | (-1616, -32, 1) | 1616.3 u | -320 u | Paired (#5, err=35.8u) |
| 7 | Health | Full | (0, 0, 64) | 0.0 u | -257 u | Center (self-symmetric) |
| 8 | Ammo | Medium | (-416, -560, 80) | 697.6 u | -241 u | Paired (#9, err=39.2u) |
| 9 | Ammo | Medium | (400, 528, 64) | 662.4 u | -257 u | Paired (#8, err=39.2u) |
| 10 | Ammo | Medium | (1712, 48, 0) | 1712.7 u | -321 u | Paired (#11, err=35.8u) |
| 11 | Ammo | Medium | (-1680, -32, 1) | 1680.3 u | -320 u | Paired (#10, err=35.8u) |
| 12 | Ammo | Full | (-544, 800, 128) | 967.4 u | -193 u | Paired (#13, err=0.0u) |
| 13 | Ammo | Full | (544, -800, 128) | 967.4 u | -193 u | Paired (#12, err=0.0u) |

### 2.1 Mid-Fight Sustain & Symmetry Summary

- **Within 512u of CP:** 1 health kits, 0 ammo packs.
- **Within 1024u of CP:** 3 health kits, 4 ammo packs.
- **Symmetry:** All pickups are symmetrically paired (within 64u tolerance) or centered.

## 3. Optimization & Visleafs (`PRT1` & Brush Analysis)

### 3.1 Portal File (`PRT1`) Summary

| Metric | Value |
|---|---:|
| Format | `PRT1` |
| Total Visleaves (Clusters) | 744 |
| Total Portals | 1,872 |
| Avg Portals / Visleaf | 5.03 |
| 95th Percentile Portals / Visleaf | 10 |
| Max Portals on Single Visleaf | 20 |
| Visleaves with ≥ 20 Portals | 2 |
| Visleaves with ≥ 30 Portals | 0 |

#### Top 10 Highest-Portal-Density Visleaves (Hotspots)

| Rank | Visleaf ID | Portal Count | Approx Center (X, Y, Z) | XY Dist to CP |
|---:|---:|---:|---|---:|
| 1 | 675 | 20 | (-2215, -274, 626) | 2231 u |
| 2 | 38 | 20 | (2242, 275, 611) | 2258 u |
| 3 | 623 | 19 | (-1550, -331, 876) | 1585 u |
| 4 | 571 | 18 | (-186, -472, 748) | 507 u |
| 5 | 85 | 18 | (1907, 101, 596) | 1910 u |
| 6 | 74 | 18 | (1577, 342, 883) | 1613 u |
| 7 | 674 | 17 | (-2241, -451, 762) | 2286 u |
| 8 | 177 | 17 | (176, 480, 713) | 511 u |
| 9 | 37 | 16 | (2224, 423, 761) | 2264 u |
| 10 | 673 | 14 | (-2680, -547, 952) | 2735 u |

### 3.2 World Solids vs. `func_detail` Audit

| Category | Count |
|---|---:|
| Total `world` Solids (raw) | 494 |
| — Displacements (non-vis-cutting) | 0 |
| — Tool Brushes (clip/trigger/skip/hint) | 34 |
| — Skybox Brushes | 1 |
| — **Vis-Cutting Structural World Brushes** | **459** |
| `func_detail` Entities / Brushes | 0 entities (0 brushes) |
| **Flagged: Complex World Brushes (> 6 sides)** | **2** |
| **Flagged: Angled World Brushes (non-axis-aligned faces)** | **180** |
| **Flagged: Small Axis-Aligned Detail Candidates** | **8** |

#### Top 30 Complex / Angled World Brushes (of 180 total)

| Solid ID | Sides | Angled Faces | Size (WxDxH) | Center (X, Y, Z) | Primary Material |
|---:|---:|---:|---|---|---|
| `16133` | 10 | 5 | 576x544x16 | (-2080, -464, 744) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `16124` | 9 | 4 | 576x448x16 | (2080, 416, 744) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `14792` | 6 | 5 | 328x328x192 | (3376, -1836, 608) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `13268` | 6 | 5 | 328x328x192 | (-3360, 1836, 608) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `12314` | 6 | 4 | 28x78x208 | (-2354, -611, 408) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14083` | 6 | 4 | 28x78x208 | (2354, 611, 408) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `14751` | 6 | 4 | 28x78x240 | (3010, 243, 680) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `13110` | 6 | 4 | 28x78x240 | (-2994, -243, 680) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `12400` | 6 | 4 | 28x78x240 | (-2354, -611, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14086` | 6 | 4 | 28x78x240 | (2354, 611, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `12313` | 6 | 4 | 39x76x208 | (-2335, -542, 408) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14082` | 6 | 4 | 39x76x208 | (2335, 542, 408) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `14752` | 6 | 4 | 39x76x240 | (2991, 174, 680) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `13112` | 6 | 4 | 39x76x240 | (-2975, -174, 680) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `12399` | 6 | 4 | 39x76x240 | (-2335, -542, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14087` | 6 | 4 | 39x76x240 | (2335, 542, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `12286` | 6 | 4 | 68x51x208 | (-2098, -267, 408) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14073` | 6 | 4 | 68x51x208 | (2098, 267, 408) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `12312` | 6 | 4 | 50x70x208 | (-2304, -477, 408) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14081` | 6 | 4 | 50x70x208 | (2304, 477, 408) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `12394` | 6 | 4 | 68x51x240 | (-2098, -267, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14076` | 6 | 4 | 68x51x240 | (2098, 267, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `13111` | 6 | 4 | 50x70x240 | (-2944, -109, 680) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `12398` | 6 | 4 | 50x70x240 | (-2304, -477, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14080` | 6 | 4 | 50x70x240 | (2304, 477, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `14753` | 6 | 4 | 50x70x240 | (2960, 109, 680) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `12395` | 6 | 4 | 64x60x240 | (-2156, -309, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14077` | 6 | 4 | 64x60x240 | (2156, 309, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |
| `12396` | 6 | 4 | 60x67x240 | (-2209, -359, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01RED` |
| `14078` | 6 | 4 | 60x67x240 | (2209, 359, 632) | `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` |

*...and 150 additional angled/complex world brushes.*

#### Complex / Angled World Brushes by Primary Material (Top 10)

| Material | Count |
|---|---:|
| `CUSTOMDEV/DEV_MEASUREGENERIC01RED` | 85 |
| `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` | 81 |
| `DEV/DEV_MEASUREGENERIC01B` | 14 |

- **Other Optimization Entities:** `func_areaportal*`: 0, `func_occluder`: 0.

## 4. Lighting & Environment

| Entity | Count | Status & Key Settings |
|---|---:|---|
| `light_environment` | 1 | Present — angles=`0 51 0`, pitch=`-37`, `_light`=`244 215 193 750`, `_ambient`=`156 178 255 250`, SunSpread=`.5` |
| `env_tonemap_controller` | 0 | **MISSING** (recommended for HDR exposure control) |
| `shadow_control` | 0 | **MISSING** (recommended to match sun shadow angle/color) |
| `env_cubemap` | 0 | **MISSING** (reflective surfaces/scopes will show missing reflections) |
| `env_fog_controller` | 0 | Not placed |
| `sky_camera` (3D Skybox) | 0 | Not placed |
| `light` / `light_spot` | 111 / 0 | Local interior/accent lights |

## 5. Entity Classname Inventory (Top 20)

| Classname | Count |
|---|---:|
| `light` | 111 |
| `prop_static` | 36 |
| `info_player_teamspawn` | 32 |
| `func_door` | 4 |
| `func_respawnroomvisualizer` | 4 |
| `item_ammopack_medium` | 4 |
| `item_healthkit_small` | 4 |
| `trigger_multiple` | 4 |
| `prop_dynamic` | 3 |
| `filter_activator_tfteam` | 2 |
| `func_nobuild` | 2 |
| `func_regenerate` | 2 |
| `func_respawnroom` | 2 |
| `item_ammopack_full` | 2 |
| `item_healthkit_medium` | 2 |
| `item_healthkit_full` | 1 |
| `light_environment` | 1 |
| `logic_auto` | 1 |
| `team_control_point` | 1 |
| `team_control_point_master` | 1 |
