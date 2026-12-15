# Ramp Walkway, Connections & Outdoor Theme Audit: `koth_playtest_v4.vmf`

## 1. Ramp Walkway Width, Slope, Headroom & Connection Summary

- **Total Walkable Sloped Ramps Audited:** `44`
- **Narrow Ramps (`width < 128u`):** **`6`** *(TF2 standard: `>= 128u` minimum, `160–256u` ideal for 12v12)*
- **Steep Ramps (`slope > 35°`):** **`0`** *(max slope: `34.7°`)*
- **Tight Overhead Headroom (`< 96u` above crest):** **`3`**
- **Potentially Disconnected Top Crest / Bottom Toe:** `3` top / `0` bottom

### 1.1 Flagged Narrow or Tight-Headroom Ramps

| Solid ID | Owner | Center (X, Y, Z) | Axis | Walkway Width | Run | Slope | Headroom | Top/Bot Connected | Issue |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `13396` | `func_detail` | (-1928, 344, 888) | Y | **16u** | 304u | 31.4° | 0u | Y/Y | Narrow (16u < 128u), Low headroom (0u, solid `13404`) |
| `13399` | `func_detail` | (-2872, 344, 888) | Y | **16u** | 304u | 31.4° | 432u | Y/Y | Narrow (16u < 128u) |
| `14733` | `func_detail` | (1944, -344, 888) | Y | **16u** | 304u | 31.4° | 432u | Y/Y | Narrow (16u < 128u) |
| `14767` | `func_detail` | (2888, -344, 888) | Y | **16u** | 304u | 31.4° | 432u | Y/Y | Narrow (16u < 128u) |
| `19074` | `func_detail` | (864, 232, 568) | X | **112u** | 192u | 9.5° | 816u | Y/Y | Narrow (112u < 128u) |
| `18974` | `func_detail` | (-848, -232, 568) | X | **112u** | 160u | 11.3° | 816u | Y/Y | Narrow (112u < 128u) |
| `19305` | `world` | (-1160, 1440, 128) | X | **128u** | 240u | 33.7° | 256u | N/Y | No top landing within 24u |
| `19571` | `func_detail` | (3952, -608, 416) | Y | **224u** | 320u | 33.0° | 64u | Y/Y | Low headroom (64u, solid `14764`) |
| `19354` | `func_detail` | (-3952, 608, 416) | Y | **224u** | 320u | 33.0° | 64u | Y/Y | Low headroom (64u, solid `13409`) |
| `13348` | `func_detail` | (-3280, 640, 504) | Y | **800u** | 256u | 32.0° | 720u | N/Y | No top landing within 24u |
| `14766` | `func_detail` | (3296, -640, 504) | Y | **800u** | 256u | 32.0° | 720u | N/Y | No top landing within 24u |

### 1.2 All Ramps Overview (Sorted by Walkway Width)

| Solid ID | Owner | Center (X, Y, Z) | Width | Run | Rise | Slope | Headroom |
|---|---|---|---:|---:|---:|---:|---:|
| `13396` | `func_detail` | (-1928, 344, 888) | 16u | 304u | 176u | 31.4° | 0u |
| `13399` | `func_detail` | (-2872, 344, 888) | 16u | 304u | 176u | 31.4° | 432u |
| `14733` | `func_detail` | (1944, -344, 888) | 16u | 304u | 176u | 31.4° | 432u |
| `14767` | `func_detail` | (2888, -344, 888) | 16u | 304u | 176u | 31.4° | 432u |
| `19074` | `func_detail` | (864, 232, 568) | 112u | 192u | 48u | 9.5° | 816u |
| `18974` | `func_detail` | (-848, -232, 568) | 112u | 160u | 48u | 11.3° | 816u |
| `19305` | `world` | (-1160, 1440, 128) | 128u | 240u | 320u | 33.7° | 256u |
| `19186` | `func_detail` | (-1160, 1440, 224) | 128u | 240u | 192u | 33.7° | 224u |
| `7180` | `func_detail` | (-960, 1272, 104) | 128u | 208u | 80u | 18.6° | 144u |
| `10522` | `func_detail` | (-416, -576, 376) | 128u | 320u | 144u | 21.8° | 304u |
| `10995` | `func_detail` | (416, 576, 376) | 128u | 320u | 144u | 21.8° | 304u |
| `12845` | `func_detail` | (-624, 1440, 72) | 128u | 288u | 144u | 20.6° | 144u |
| `19522` | `func_detail` | (1160, -1440, 224) | 128u | 240u | 192u | 33.7° | 224u |
| `14365` | `func_detail` | (960, -1272, 104) | 128u | 208u | 80u | 18.6° | 144u |
| `10515` | `func_detail` | (-544, -576, 248) | 128u | 320u | 144u | 21.8° | 432u |
| `11004` | `func_detail` | (544, 576, 248) | 128u | 320u | 144u | 21.8° | 432u |
| `13268` | `func_detail` | (-3360, 1836, 608) | 141u | 322u | 192u | 28.6° | 176u |
| `14792` | `func_detail` | (3376, -1836, 608) | 141u | 322u | 192u | 28.6° | 176u |
| `93` | `func_detail` | (1024, -840, 56) | 144u | 256u | 112u | 20.6° | 144u |
| `287` | `func_detail` | (-1024, 840, 56) | 144u | 256u | 112u | 20.6° | 144u |

*...and 24 wider ramps (`>= 144u`).*

### 1.3 Spawn Doorways (`func_door`)

| Door | Center (X, Y, Z) | Width | Height | Assessment |
|---|---|---:|---:|---|
| `blue_door` | (4549, -976, 616) | 192u | 176u | PASS (ample) |
| `red_door` | (-4543, 949, 616) | 192u | 176u | PASS (ample) |
| `red_door1` | (-4546, 1653, 616) | 192u | 176u | PASS (ample) |
| `blue_door1` | (4549, -1678, 616) | 192u | 176u | PASS (ample) |

## 2. Outdoor Theme, Materials & Atmosphere Audit

- **Skybox (`skyname`):** `sky_hydro_01` *(TF2 Hydro — warm sunlit canyon / industrial hydro-dam outdoor sky)*
- **Brush Face Materials:** `2755` dev/placeholder faces (**`97.7%`**), `66` themed faces (`2.3%`), `337` tool faces

### 2.1 Top Materials Currently in `koth_playtest_v4.vmf`

| Material | Face Count |
|---|---:|
| `CUSTOMDEV/DEV_MEASUREGENERIC01RED` | 1103 |
| `CUSTOMDEV/DEV_MEASUREGENERIC01BLU` | 1098 |
| `DEV/DEV_MEASUREGENERIC01B` | 478 |
| `TOOLS/TOOLSPLAYERCLIP` | 331 |
| `DEV/DEV_MEASUREGENERIC01` | 70 |
| `METAL/METALGRATE011A` | 60 |
| `DEV/DEV_BLENDMEASURE` | 6 |
| `TOOLS/TOOLSSKYBOX` | 6 |
| `METAL/IBEAM001B` | 6 |

### 2.2 Props Currently Placed (`prop_static` / `prop_dynamic`)

| Model | Count |
|---|---:|
| `models/props_forest/wood_pile.mdl` | 12 |
| `models/props_trainyard/awning001.mdl` | 8 |
| `models/props_vehicles/train_boxcar_noladder.mdl` | 4 |
| `models/props_vehicles/train_flatcar_bed.mdl` | 2 |
| `models/props_farm/concrete_block001.mdl` | 2 |
| `models/props_urban/urban_crate002.mdl` | 2 |
| `models/props_manor/cardboard_box_set_02.mdl` | 2 |
| `models/props_island/mannco_case_large.mdl` | 2 |
| `models/props_gameplay/security_fence256_lower.mdl` | 2 |
| `models/props_gameplay/resupply_locker.mdl` | 2 |
| `models/props_gameplay/cap_point_base.mdl` | 1 |

### 2.3 Outdoor Atmosphere Entity Checklist

| Entity | Count | Outdoor Impact |
|---|---:|---|
| `light_environment` | 1 | Present |
| `env_tonemap_controller` | 1 | Present |
| `shadow_control` | 1 | Present |
| `env_cubemap` | 8 | Present |
| `env_fog_controller` | 0 | **MISSING** |
| `env_sun` | 0 | **MISSING** |
| `sky_camera (3D Skybox)` | 0 | **MISSING** |
| `env_soundscape` | 0 | **MISSING** |
