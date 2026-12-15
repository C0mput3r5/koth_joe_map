# Ramp Walkway, Connections & Outdoor Theme Audit: `koth_playtest_v8.vmf`

## 1. Ramp Walkway Width, Slope, Headroom & Connection Summary

- **Total Walkable Sloped Ramps Audited:** `69`
- **Narrow Ramps (`width < 128u`):** **`8`** *(TF2 standard: `>= 128u` minimum, `160–256u` ideal for 12v12)*
- **Steep Ramps (`slope > 35°`):** **`6`** *(max slope: `51.3°`)*
- **Tight Overhead Headroom (`< 96u` above crest):** **`3`**
- **Potentially Disconnected Top Crest / Bottom Toe:** `8` top / `2` bottom

### 1.1 Flagged Narrow or Tight-Headroom Ramps

| Solid ID | Owner | Center (X, Y, Z) | Axis | Walkway Width | Run | Slope | Headroom | Top/Bot Connected | Issue |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `13396` | `func_detail` | (-1928, 344, 888) | Y | **16u** | 304u | 31.4° | 0u | Y/Y | Narrow (16u < 128u), Low headroom (0u, solid `13404`) |
| `13399` | `func_detail` | (-2872, 344, 888) | Y | **16u** | 304u | 31.4° | 624u | Y/Y | Narrow (16u < 128u) |
| `14733` | `func_detail` | (1944, -344, 888) | Y | **16u** | 304u | 31.4° | 624u | Y/Y | Narrow (16u < 128u) |
| `14767` | `func_detail` | (2888, -344, 888) | Y | **16u** | 304u | 31.4° | 624u | Y/Y | Narrow (16u < 128u) |
| `21013` | `func_detail` | (-48, 1200, 184) | Y | **96u** | 480u | 29.5° | 1280u | Y/Y | Narrow (96u < 128u) |
| `21026` | `func_detail` | (48, -1200, 184) | Y | **96u** | 480u | 29.5° | 1280u | Y/Y | Narrow (96u < 128u) |
| `20531` | `func_detail` | (-1628, 528, 864) | X | **128u** | 584u | 22.3° | 608u | Y/Y | Narrow (128u < 128u) |
| `20538` | `func_detail` | (1628, -528, 864) | X | **128u** | 584u | 22.3° | 608u | Y/Y | Narrow (128u < 128u) |
| `19074` | `func_detail` | (864, 208, 568) | X | **160u** | 192u | 9.5° | 48u | Y/Y | Low headroom (48u, solid `21110`) |
| `18974` | `func_detail` | (-848, -208, 568) | X | **160u** | 160u | 11.3° | 48u | Y/Y | Low headroom (48u, solid `21104`) |
| `21080` | `func_detail` | (-2144, 904, 384) | Y | **192u** | 112u | 48.8° | 96u | N/Y | No top landing within 24u |
| `21086` | `func_detail` | (2144, -904, 384) | Y | **192u** | 112u | 48.8° | 96u | N/Y | No top landing within 24u |
| `20268` | `func_detail` | (-544, -1056, 304) | X | **192u** | 384u | 30.3° | 176u | N/Y | No top landing within 24u |
| `20280` | `func_detail` | (544, 1056, 304) | X | **192u** | 384u | 30.3° | 176u | N/Y | No top landing within 24u |
| `21256` | `func_detail` | (-2216, 96, 376) | Y | **336u** | 160u | 35.0° | 1168u | N/Y | No top landing within 24u |
| `21262` | `func_detail` | (2216, -96, 376) | Y | **336u** | 160u | 35.0° | 1168u | N/Y | No top landing within 24u |
| `13348` | `func_detail` | (-3280, 640, 504) | Y | **800u** | 256u | 32.0° | 912u | N/Y | No top landing within 24u |
| `14766` | `func_detail` | (3296, -640, 504) | Y | **800u** | 256u | 32.0° | 912u | N/Y | No top landing within 24u |

### 1.2 All Ramps Overview (Sorted by Walkway Width)

| Solid ID | Owner | Center (X, Y, Z) | Width | Run | Rise | Slope | Headroom |
|---|---|---|---:|---:|---:|---:|---:|
| `13396` | `func_detail` | (-1928, 344, 888) | 16u | 304u | 176u | 31.4° | 0u |
| `13399` | `func_detail` | (-2872, 344, 888) | 16u | 304u | 176u | 31.4° | 624u |
| `14733` | `func_detail` | (1944, -344, 888) | 16u | 304u | 176u | 31.4° | 624u |
| `14767` | `func_detail` | (2888, -344, 888) | 16u | 304u | 176u | 31.4° | 624u |
| `21013` | `func_detail` | (-48, 1200, 184) | 96u | 480u | 272u | 29.5° | 1280u |
| `21026` | `func_detail` | (48, -1200, 184) | 96u | 480u | 272u | 29.5° | 1280u |
| `20531` | `func_detail` | (-1628, 528, 864) | 128u | 584u | 256u | 22.3° | 608u |
| `20538` | `func_detail` | (1628, -528, 864) | 128u | 584u | 256u | 22.3° | 608u |
| `19186` | `func_detail` | (-1160, 1440, 224) | 128u | 240u | 192u | 33.7° | 224u |
| `7180` | `func_detail` | (-960, 1272, 104) | 128u | 208u | 80u | 18.6° | 144u |
| `10522` | `func_detail` | (-416, -576, 376) | 128u | 320u | 144u | 21.8° | 304u |
| `10995` | `func_detail` | (416, 576, 376) | 128u | 320u | 144u | 21.8° | 304u |
| `12845` | `func_detail` | (-624, 1440, 72) | 128u | 288u | 144u | 20.6° | 144u |
| `19522` | `func_detail` | (1160, -1440, 224) | 128u | 240u | 192u | 33.7° | 224u |
| `14365` | `func_detail` | (960, -1272, 104) | 128u | 208u | 80u | 18.6° | 144u |
| `20108` | `func_detail` | (-1184, 896, 344) | 128u | 192u | 48u | 14.0° | 1232u |
| `20120` | `func_detail` | (1184, -896, 344) | 128u | 192u | 48u | 14.0° | 1232u |
| `10515` | `func_detail` | (-544, -576, 248) | 128u | 320u | 144u | 21.8° | 432u |
| `11004` | `func_detail` | (544, 576, 248) | 128u | 320u | 144u | 21.8° | 432u |
| `13268` | `func_detail` | (-3360, 1836, 608) | 141u | 322u | 192u | 28.6° | 176u |

*...and 49 wider ramps (`>= 141u`).*

### 1.3 Spawn Doorways (`func_door`)

| Door | Center (X, Y, Z) | Width | Height | Assessment |
|---|---|---:|---:|---|
| `blue_door` | (4549, -976, 616) | 192u | 176u | PASS (ample) |
| `red_door` | (-4543, 949, 616) | 192u | 176u | PASS (ample) |
| `red_door1` | (-4546, 1653, 616) | 192u | 176u | PASS (ample) |
| `blue_door1` | (4549, -1678, 616) | 192u | 176u | PASS (ample) |
| `yard_hoist_red` | (-2688, 416, 328) | 128u | 16u | WARN (narrow/low) |
| `yard_hoist_blu` | (2688, -416, 328) | 128u | 16u | WARN (narrow/low) |
| `red_wingb_door1` | (-3080, -1024, 384) | 192u | 128u | PASS (ample) |
| `red_wingb_door2` | (-3264, -776, 384) | 192u | 128u | PASS (ample) |
| `blue_wingb_door1` | (3080, 1024, 384) | 192u | 128u | PASS (ample) |
| `blue_wingb_door2` | (3264, 776, 384) | 192u | 128u | PASS (ample) |

## 2. Outdoor Theme, Materials & Atmosphere Audit

- **Skybox (`skyname`):** `sky_hydro_01` *(TF2 Hydro — warm sunlit canyon / industrial hydro-dam outdoor sky)*
- **Brush Face Materials:** `0` dev/placeholder faces (**`0.0%`**), `3706` themed faces (`100.0%`), `238` tool faces

### 2.1 Top Materials Currently in `koth_playtest_v8.vmf`

| Material | Face Count |
|---|---:|
| `METAL/METALWALL001` | 726 |
| `CONCRETE/CONCRETEWALL002C` | 483 |
| `CONCRETE/CONCRETEFLOOR002` | 424 |
| `BRICK/BRICKWALL003A` | 420 |
| `METAL/IBEAM001B` | 340 |
| `WOOD/WOOD_WALL004` | 312 |
| `TOOLS/TOOLSPLAYERCLIP` | 222 |
| `METAL/METALGRATE011A` | 156 |
| `CONCRETE/CONCRETEFLOOR002B` | 148 |
| `BRICK/BRICKWALL002B` | 132 |
| `WOOD/WOOD_FLOOR002` | 132 |
| `CONCRETE/CONCRETEFLOOR003` | 101 |

### 2.2 Props Currently Placed (`prop_static` / `prop_dynamic`)

| Model | Count |
|---|---:|
| `models/props_forest/wood_pile.mdl` | 12 |
| `models/props_island/hanging_vine02.mdl` | 10 |
| `models/props_trainyard/awning001.mdl` | 8 |
| `models/props_foliage/grass_02_cluster01.mdl` | 8 |
| `models/props_vehicles/train_boxcar_noladder.mdl` | 4 |
| `models/props_farm/concrete_block001.mdl` | 4 |
| `models/props_island/mannco_case_large.mdl` | 4 |
| `models/props_swamp/fern_01.mdl` | 4 |
| `models/props_swamp/fern_02.mdl` | 4 |
| `models/props_foliage/shrub_03_cluster.mdl` | 4 |
| `models/props_hydro/2pipe_straight_64.mdl` | 4 |
| `models/props_gameplay/resupply_locker.mdl` | 4 |
| `models/props_vehicles/train_flatcar_bed.mdl` | 2 |
| `models/props_urban/urban_crate002.mdl` | 2 |
| `models/props_manor/cardboard_box_set_02.mdl` | 2 |

### 2.3 Outdoor Atmosphere Entity Checklist

| Entity | Count | Outdoor Impact |
|---|---:|---|
| `light_environment` | 1 | Present |
| `env_tonemap_controller` | 1 | Present |
| `shadow_control` | 1 | Present |
| `env_cubemap` | 8 | Present |
| `env_fog_controller` | 1 | Present |
| `env_sun` | 1 | Present |
| `sky_camera (3D Skybox)` | 0 | **MISSING** |
| `env_soundscape` | 6 | Present |

## 3. Trimp Ramps, Overgrown Foliage, Rubble & Fallen-Wall Audit

- **Qualified Symmetric Trimp Ramps:** **`4`** (`2` RED, `2` BLU, symmetry max err: `0.00u`, unmatched: `0`)
- **Non-Solid Foliage/Rebar Props (`solid=0`):** `30` total, **`0`** clipping issues, symmetry max err: `0.00u` (unmatched: `0`)
- **Brick Rubble Micro-Elevations (`<=16u` + `playerclip`):** `8` total, **`0`** unclipped, symmetry max err: `0.00u` (unmatched: `0`)
- **Fallen-Over Wall Slabs (`12°–22°` + `playerclip`):** `4` total, **`0`** unclipped, symmetry max err: `0.00u` (unmatched: `0`)

| Solid ID | Side | Center (X, Y, Z) | Width | Run | Slope | Run-Up | Headroom | Crest Lip | Playerclip |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| `20244` | RED | (-608, 728, 456) | 208u | 512u | 28.0° | 640u | 1008u | 0u (Flush) | YES |
| `20256` | BLU | (608, -728, 456) | 208u | 512u | 28.0° | 640u | 1008u | 0u (Flush) | YES |
| `21280` | RED | (-2696, -1344, 376) | 304u | 192u | 30.3° | 640u | 1168u | 0u (Flush) | YES |
| `21286` | BLU | (2696, 1344, 376) | 304u | 192u | 30.3° | 640u | 1168u | 0u (Flush) | YES |
