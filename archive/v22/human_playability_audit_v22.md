# Human Playability, Traverse & Class-Abuse Audit: `koth_playtest_v22.vmf`

- **Source VMF:** `src\koth_playtest_v22.vmf`
- **Walkable Grid Sampled (`96u` spacing):** `2504` standing Heavy-hull nodes across all vertical layers
- **Solids Analyzed:** `227` world + `117` detail + `19` clip + `3` skybox

## Executive Summary Scorecard

| Audit Dimension | Finding Count | Status | Notes |
|---|---:|---|---|
| Unintended Invisible Clip Walls (`>=112u` vertical) | 0 | PASS | Non-sloped `playerclip` blockers |
| Tall Interior Blocker Walls (`>192u` in Mid/Flanks) | 0 | PASS | Solid walls blocking jump-over |
| Unclipped Micro-Snag Lips (`20u-48u` in Mid/Flanks) | 0 | PASS | Abrupt steps without `playerclip` bevel |
| Tight Squeeze Gaps (`16u-52u` between solids) | 22 | FIX | Player-wedging / nav-trap gaps |
| Narrow Choke Corridors (`<128u` wide) | 6 clusters (6 tiles) | FIX | Single-file body-block / Demo sticky chokes |
| Low Headroom Spots (`<112u` clearance) | 0 clusters | PASS | Tight overhead ceiling / jump bonk |
| Low Outdoor Airspace (`<640u` sky headroom) | 0 clusters | PASS | Rocket/Sticky jump bonk zones |
| Unreachable / Isolated Walkable Surfaces | 71 clusters (500 tiles) | REVIEW | Require rocket/sticky jump or isolated ledge |
| Sniper Long Sightlines onto CP (`>=1600u`) | 0 | PASS | Unobstructed eye-level LOS to CP |
| Cross-Map Sniper Lanes (`>=2000u`) | 3111 | FIX | Unobstructed yard-to-yard sightlines |
| Spawn-Exit Sniper Exposure (`>=1400u`) | 0 | PASS | Long-range LOS directly to spawn doors |
| Elevated Buildable Sentry Perches Overlooking CP (`<=1100u`) | 0 clusters (0 tiles) | PASS | Missing `func_nobuild` on high CP-facing ledges |
| Unprotected Moving Brushes (Missing `func_nobuild`) | 0 | PASS | Prevents building on pendulums/elevators |
| High-Drop Fall Hazards (`>260u` drop near mid) | 316 edges | REVIEW | Pyro airblast / fall-damage cliffs |

## 1. Walls, Jumpability & Invisible Walls

**Interior Wall Height Distribution:**
- `medium_wall (117-256u)`: `110` brushes
- `tall_structure (>256u)`: `70` brushes
- `scout_or_explosive (65-116u)`: `39` brushes
- `all_class_jumpable (<=64u)`: `34` brushes

## 2. Corridors, Squeeze Gaps & Choke Points

### Tight Squeeze Gaps (`16u–52u` between solids — wedging / bot-stuck risk)
- **Underpass/Vault** at `(752, 168, 48)`: `48.0u` Y-gap between solids `9` & `721`
- **Underpass/Vault** at `(960, 168, 0)`: `48.0u` Y-gap between solids `9` & `11221`
- **Underpass/Vault** at `(-1160, -1032, 0)`: `16.0u` X-gap between solids `16` & `928`
- **Underpass/Vault** at `(1160, 1032, 0)`: `16.0u` X-gap between solids `23` & `14050`
- **Underpass/Vault** at `(376, -552, 48)`: `48.0u` X-gap between solids `65` & `20156`
- **Underpass/Vault** at `(-752, -168, 0)`: `48.0u` Y-gap between solids `182` & `693`
- **Underpass/Vault** at `(-376, 552, 48)`: `48.0u` X-gap between solids `196` & `20150`
- **Underpass/Vault** at `(1472, 160, 0)`: `32.0u` Y-gap between solids `455` & `14050`
- **Underpass/Vault** at `(-1160, -816, 0)`: `16.0u` X-gap between solids `546` & `928`
- **Underpass/Vault** at `(-1160, -304, 0)`: `16.0u` X-gap between solids `693` & `928`
- **RED Mid Approach** at `(-1160, -296, 256)`: `16.0u` X-gap between solids `693` & `12438`
- **Underpass/Vault** at `(1160, 304, 48)`: `16.0u` X-gap between solids `721` & `14050`
- **BLU Mid Approach** at `(1160, 296, 256)`: `16.0u` X-gap between solids `721` & `14051`
- **Underpass/Vault** at `(-1160, -576, 0)`: `16.0u` X-gap between solids `928` & `18289`
- **Underpass/Vault** at `(760, 816, 48)`: `16.0u` X-gap between solids `11152` & `11221`
- **Underpass/Vault** at `(1160, 544, 0)`: `16.0u` X-gap between solids `11221` & `14050`
- **Underpass/Vault** at `(760, 632, 0)`: `16.0u` X-gap between solids `11221` & `19228`
- **Underpass/Vault** at `(-760, -632, 0)`: `16.0u` X-gap between solids `18289` & `19207`
- **Underpass/Vault** at `(376, -552, 112)`: `48.0u` X-gap between solids `142` & `20156`
- **Underpass/Vault** at `(-376, 552, 112)`: `48.0u` X-gap between solids `189` & `20150`
- **Underpass/Vault** at `(-368, 664, 48)`: `32.0u` X-gap between solids `19158` & `20150`
- **Underpass/Vault** at `(368, -664, 48)`: `32.0u` X-gap between solids `19172` & `20156`

### Narrow Single-File Choke Corridors (`<128u` wide)
- **RED Courtyard** near `(-1728, 288, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Underpass/Vault** near `(-1152, 1344, 0)` (1 tiles): min width ~`88u` (travel axis perpendicular to `Y`)
- **Underpass/Vault** near `(-960, 1248, 100)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Underpass/Vault** near `(960, -1248, 100)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Underpass/Vault** near `(1152, -1344, 0)` (1 tiles): min width ~`72u` (travel axis perpendicular to `Y`)
- **BLU Courtyard** near `(1728, -288, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)

## 3. Fight Arenas, Traverse Connectivity & Airspace

| Arena / Zone | Walkable Tiles (`96u×96u`) | Approx Open Area (`hu²`) |
|---|---:|---:|
| BLU Courtyard | 596 | 5,492,736 |
| RED Courtyard | 588 | 5,419,008 |
| Underpass/Vault | 567 | 5,225,472 |
| Mid CP Arena | 160 | 1,474,560 |
| RED Mid Approach | 90 | 829,440 |
| BLU Mid Approach | 90 | 829,440 |
| South Flank | 75 | 691,200 |
| North Flank | 75 | 691,200 |
| RED Flank Approach | 70 | 645,120 |
| BLU Flank Approach | 70 | 645,120 |
| RED Spawn/Rear | 32 | 294,912 |
| South Exterior Pipe | 32 | 294,912 |
| BLU Spawn/Rear | 31 | 285,696 |
| North Exterior Pipe | 28 | 258,048 |

### Elevated / Isolated Surfaces (Not reachable by `<=64u` ground-jump chain from Mid CP)
*(Expected for rocket/sticky-jump perches or high roofs; verify each is either intentionally explosive-jumpable or has a ramp/parkour step-up.)*
- **RED Courtyard** near `(-3226, -1286, 320)` (15 tiles)
- **RED Courtyard** near `(-3226, -134, 800)` (15 tiles)
- **RED Courtyard** near `(-3226, 250, 800)` (15 tiles)
- **RED Courtyard** near `(-3226, 730, 320)` (15 tiles)
- **RED Courtyard** near `(-3226, 1114, 320)` (15 tiles)
- **BLU Courtyard** near `(3085, -1197, 320)` (15 tiles)
- **BLU Courtyard** near `(3014, -326, 800)` (15 tiles)
- **BLU Courtyard** near `(3014, 1018, 320)` (15 tiles)
- **BLU Courtyard** near `(3110, -806, 320)` (15 tiles)
- **RED Courtyard** near `(-3057, -52, 320)` (13 tiles)
- **BLU Courtyard** near `(2998, 229, 320)` (13 tiles)
- **BLU Courtyard** near `(3109, -310, 320)` (13 tiles)
- **RED Courtyard** near `(-3216, 288, 320)` (12 tiles)
- **RED Courtyard** near `(-3000, -1016, 320)` (12 tiles)
- **BLU Courtyard** near `(2984, 632, 320)` (12 tiles)

## 4. Class-Abuse & Counterplay Audit

### 4A. Sniper Sightlines (`>=1600u` onto CP / `>=2000u` Cross-Map / Spawn Doors)
- **PASS:** `0` unobstructed sightlines `>=1600u` directly onto Mid CP.

**Longest Cross-Map Unobstructed Sightlines (`>=2000u`):**
- `5498u`: **RED Courtyard** `(-2688, -1152, 320)` <-> **BLU Courtyard** `(2688, 0, 656)`
- `5498u`: **RED Courtyard** `(-2688, 0, 656)` <-> **BLU Courtyard** `(2688, 1152, 320)`
- `5390u`: **RED Courtyard** `(-2688, -1152, 320)` <-> **BLU Courtyard** `(2688, -768, 320)`
- `5390u`: **RED Courtyard** `(-2688, -960, 320)` <-> **BLU Courtyard** `(2688, -1344, 320)`
- `5390u`: **RED Courtyard** `(-2688, 768, 320)` <-> **BLU Courtyard** `(2688, 1152, 320)`
- `5390u`: **RED Courtyard** `(-2688, 1344, 320)` <-> **BLU Courtyard** `(2688, 960, 320)`
- `5379u`: **RED Courtyard** `(-2688, -1152, 320)` <-> **BLU Courtyard** `(2688, -960, 320)`
- `5379u`: **RED Courtyard** `(-2688, 768, 320)` <-> **BLU Courtyard** `(2688, 960, 320)`
- `5376u`: **RED Courtyard** `(-2688, 1152, 320)` <-> **BLU Courtyard** `(2688, 1152, 320)`
- `5198u`: **RED Courtyard** `(-2688, -1152, 320)` <-> **BLU Courtyard** `(2496, -768, 320)`
- `5198u`: **RED Courtyard** `(-2688, -960, 320)` <-> **BLU Courtyard** `(2496, -1344, 320)`
- `5198u`: **RED Courtyard** `(-2688, 1344, 320)` <-> **BLU Courtyard** `(2496, 960, 320)`
- **PASS:** `0` spawn exits exposed to `>=1400u` sniper sightlines.

### 4B. Engineer / Sentry Perch Abuse (`Z>=480u`, `<=1100u` from CP, Missing `func_nobuild`)
- **PASS:** No unguarded high-ground Sentry perches overlooking CP.
- **PASS:** All moving brushes are protected by `func_nobuild`.

### 4C. Sustain / Pickup Balance & High-Perch Ammo
- **PASS:** No medium/full health or ammo packs sitting right on the CP.

### 4D. Pyro / Fall-Damage Hazards Near Mid
- **South Flank** near `(-149, -854, 326)` (40 high-drop edges `>260u` down)
- **North Flank** near `(114, 861, 327)` (37 high-drop edges `>260u` down)
- **North Flank** near `(-206, 856, 321)` (34 high-drop edges `>260u` down)
- **South Flank** near `(166, -879, 320)` (33 high-drop edges `>260u` down)
- **Mid CP Arena** near `(-253, 31, 325)` (25 high-drop edges `>260u` down)
- **Mid CP Arena** near `(225, -92, 326)` (23 high-drop edges `>260u` down)
- **North Flank** near `(-620, 642, 439)` (13 high-drop edges `>260u` down)
- **South Flank** near `(576, -620, 431)` (13 high-drop edges `>260u` down)
- **BLU Flank Approach** near `(1104, -835, 320)` (10 high-drop edges `>260u` down)
- **Mid CP Arena** near `(-11, 192, 320)` (9 high-drop edges `>260u` down)
