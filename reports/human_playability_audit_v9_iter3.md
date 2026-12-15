# Human Playability, Traverse & Class-Abuse Audit: `koth_playtest_v9_iter3.vmf`

- **Source VMF:** `src\koth_playtest_v9_iter3.vmf`
- **Walkable Grid Sampled (`96u` spacing):** `3003` standing Heavy-hull nodes across all vertical layers
- **Solids Analyzed:** `345` world + `287` detail + `54` clip + `1` skybox

## Executive Summary Scorecard

| Audit Dimension | Finding Count | Status | Notes |
|---|---:|---|---|
| Unintended Invisible Clip Walls (`>=112u` vertical) | 0 | PASS | Non-sloped `playerclip` blockers |
| Tall Interior Blocker Walls (`>192u` in Mid/Flanks) | 15 | REVIEW | Solid walls blocking jump-over |
| Unclipped Micro-Snag Lips (`20u-48u` in Mid/Flanks) | 4 | FIX | Abrupt steps without `playerclip` bevel |
| Tight Squeeze Gaps (`16u-52u` between solids) | 26 | FIX | Player-wedging / nav-trap gaps |
| Narrow Choke Corridors (`<128u` wide) | 10 clusters (10 tiles) | FIX | Single-file body-block / Demo sticky chokes |
| Low Headroom Spots (`<112u` clearance) | 2 clusters | FIX | Tight overhead ceiling / jump bonk |
| Low Outdoor Airspace (`<640u` sky headroom) | 11 clusters | REVIEW | Rocket/Sticky jump bonk zones |
| Unreachable / Isolated Walkable Surfaces | 84 clusters (677 tiles) | REVIEW | Require rocket/sticky jump or isolated ledge |
| Sniper Long Sightlines onto CP (`>=1600u`) | 4 | FIX | Unobstructed eye-level LOS to CP |
| Cross-Map Sniper Lanes (`>=2000u`) | 5406 | FIX | Unobstructed yard-to-yard sightlines |
| Spawn-Exit Sniper Exposure (`>=1400u`) | 135 | FIX | Long-range LOS directly to spawn doors |
| Elevated Buildable Sentry Perches Overlooking CP (`<=1100u`) | 26 clusters (104 tiles) | FIX | Missing `func_nobuild` on high CP-facing ledges |
| Unprotected Moving Brushes (Missing `func_nobuild`) | 4 | FIX | Prevents building on pendulums/elevators |
| High-Drop Fall Hazards (`>260u` drop near mid) | 1275 edges | REVIEW | Pyro airblast / fall-damage cliffs |

## 1. Walls, Jumpability & Invisible Walls

**Interior Wall Height Distribution:**
- `medium_wall (117-256u)`: `228` brushes
- `tall_structure (>256u)`: `99` brushes
- `scout_or_explosive (65-116u)`: `67` brushes
- `all_class_jumpable (<=64u)`: `49` brushes

### Tall Solid Walls in Mid/Flanks (`>192u` high)
- Solid `10493` in **Underpass/Vault** at `(-760, -592, 400)`, size `(16, 608, 704)`, Z `(48, 752)` (`WOOD/WOOD_FLOOR002`)
- Solid `10497` in **Underpass/Vault** at `(-640, -904, 472)`, size `(256, 16, 560)`, Z `(192, 752)` (`WOOD/WOOD_FLOOR002`)
- Solid `10996` in **Underpass/Vault** at `(640, 904, 472)`, size `(256, 16, 560)`, Z `(192, 752)` (`CONCRETE/CONCRETEFLOOR002B`)
- Solid `10997` in **Underpass/Vault** at `(760, 600, 400)`, size `(16, 624, 704)`, Z `(48, 752)` (`CONCRETE/CONCRETEFLOOR002B`)
- Solid `12435` in **RED Flank Approach** at `(-1160, -1040, 568)`, size `(16, 256, 368)`, Z `(384, 752)` (`WOOD/WOOD_FLOOR002`)
- Solid `12883` in **RED Mid Approach** at `(-936, 104, 432)`, size `(16, 560, 224)`, Z `(320, 544)` (`WOOD/WOOD_FLOOR002`)
- Solid `12891` in **RED Mid Approach** at `(-1192, -184, 440)`, size `(528, 16, 240)`, Z `(320, 560)` (`WOOD/WOOD_FLOOR002`)
- Solid `12911` in **RED Mid Approach** at `(-1336, 200, 432)`, size `(16, 784, 224)`, Z `(320, 544)` (`WOOD/WOOD_FLOOR002`)
- Solid `14072` in **BLU Flank Approach** at `(1160, 1040, 568)`, size `(16, 256, 368)`, Z `(384, 752)` (`CONCRETE/CONCRETEFLOOR002B`)
- Solid `14349` in **BLU Mid Approach** at `(952, -96, 432)`, size `(16, 576, 224)`, Z `(320, 544)` (`CONCRETE/CONCRETEFLOOR002B`)
- Solid `14357` in **BLU Mid Approach** at `(1352, -56, 432)`, size `(16, 496, 224)`, Z `(320, 544)` (`CONCRETE/CONCRETEFLOOR002B`)
- Solid `14358` in **BLU Mid Approach** at `(1352, -456, 432)`, size `(16, 304, 224)`, Z `(320, 544)` (`CONCRETE/CONCRETEFLOOR003`)
- Solid `14359` in **BLU Flank Approach** at `(1072, -968, 432)`, size `(384, 16, 224)`, Z `(320, 544)` (`CONCRETE/CONCRETEFLOOR003`)
- Solid `14362` in **BLU Flank Approach** at `(888, -1232, 432)`, size `(16, 544, 224)`, Z `(320, 544)` (`CONCRETE/CONCRETEFLOOR003`)
- Solid `17485` in **BLU Mid Approach** at `(1208, 184, 432)`, size `(528, 16, 224)`, Z `(320, 544)` (`CONCRETE/CONCRETEFLOOR002B`)

### Unclipped `20u–48u` Micro-Snag Steps in Mid/Flanks
- Solid `19972` in **Mid CP Arena** at `(-360, -328, 320)`, size `(16, 48, 48)`
- Solid `19979` in **Mid CP Arena** at `(360, 328, 320)`, size `(16, 48, 48)`
- Solid `21850` in **Mid CP Arena** at `(-552, 80, 320)`, size `(48, 64, 48)`
- Solid `21857` in **Mid CP Arena** at `(552, -80, 320)`, size `(48, 64, 48)`

## 2. Corridors, Squeeze Gaps & Choke Points

### Tight Squeeze Gaps (`16u–52u` between solids — wedging / bot-stuck risk)
- **Underpass/Vault** at `(752, 168, 48)`: `48.0u` Y-gap between solids `9` & `721`
- **Underpass/Vault** at `(960, 168, 0)`: `48.0u` Y-gap between solids `9` & `11221`
- **Underpass/Vault** at `(-1160, -1032, 0)`: `16.0u` X-gap between solids `16` & `928`
- **Underpass/Vault** at `(1160, 1032, 0)`: `16.0u` X-gap between solids `23` & `14050`
- **Underpass/Vault** at `(-752, -168, 0)`: `48.0u` Y-gap between solids `182` & `693`
- **Underpass/Vault** at `(1472, 160, 0)`: `32.0u` Y-gap between solids `455` & `14050`
- **Underpass/Vault** at `(-1160, -816, 0)`: `16.0u` X-gap between solids `546` & `928`
- **Underpass/Vault** at `(-1160, -304, 0)`: `16.0u` X-gap between solids `693` & `928`
- **RED Mid Approach** at `(-1160, -296, 256)`: `16.0u` X-gap between solids `693` & `12438`
- **Underpass/Vault** at `(-344, -392, 48)`: `16.0u` X-gap between solids `693` & `20593`
- **Underpass/Vault** at `(1160, 304, 48)`: `16.0u` X-gap between solids `721` & `14050`
- **BLU Mid Approach** at `(1160, 296, 256)`: `16.0u` X-gap between solids `721` & `14051`
- **Underpass/Vault** at `(344, 392, 48)`: `16.0u` X-gap between solids `721` & `20587`
- **Underpass/Vault** at `(-1160, -576, 0)`: `16.0u` X-gap between solids `928` & `18289`
- **Underpass/Vault** at `(-344, -592, 192)`: `16.0u` X-gap between solids `10472` & `20593`
- **Underpass/Vault** at `(-344, -504, 48)`: `16.0u` X-gap between solids `10482` & `20593`
- **Underpass/Vault** at `(-624, -936, 192)`: `48.0u` Y-gap between solids `10497` & `20268`
- **South Flank** at `(-432, -936, 352)`: `48.0u` Y-gap between solids `10498` & `20268`
- **Underpass/Vault** at `(344, 504, 48)`: `16.0u` X-gap between solids `10990` & `20587`
- **Underpass/Vault** at `(344, 592, 192)`: `16.0u` X-gap between solids `10991` & `20587`
- **North Flank** at `(432, 936, 352)`: `48.0u` Y-gap between solids `10993` & `20280`
- **Underpass/Vault** at `(624, 936, 192)`: `48.0u` Y-gap between solids `10996` & `20280`
- **Underpass/Vault** at `(760, 816, 48)`: `16.0u` X-gap between solids `11152` & `11221`
- **Underpass/Vault** at `(1160, 544, 0)`: `16.0u` X-gap between solids `11221` & `14050`
- **Underpass/Vault** at `(760, 632, 0)`: `16.0u` X-gap between solids `11221` & `19228`

### Narrow Single-File Choke Corridors (`<128u` wide)
- **RED Courtyard** near `(-2304, 864, 320)` (1 tiles): min width ~`104u` (travel axis perpendicular to `X`)
- **Underpass/Vault** near `(-1152, 1344, 0)` (1 tiles): min width ~`88u` (travel axis perpendicular to `Y`)
- **Underpass/Vault** near `(-960, 1248, 100)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Mid Upper/Catwalk** near `(-576, -288, 592)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Mid CP Arena** near `(-480, 192, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)
- **Mid CP Arena** near `(480, -192, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)
- **Mid Upper/Catwalk** near `(576, 288, 592)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Underpass/Vault** near `(960, -1248, 100)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Underpass/Vault** near `(1152, -1344, 0)` (1 tiles): min width ~`72u` (travel axis perpendicular to `Y`)
- **BLU Courtyard** near `(2304, -864, 320)` (1 tiles): min width ~`104u` (travel axis perpendicular to `X`)

### Low Headroom Spots (`<112u` vertical clearance)
- **Underpass/Vault** near `(-480, -624, 236)` (2 tiles): clearance `~88u`
- **Mid CP Arena** near `(480, 624, 236)` (2 tiles): clearance `~48u`

## 3. Fight Arenas, Traverse Connectivity & Airspace

| Arena / Zone | Walkable Tiles (`96u×96u`) | Approx Open Area (`hu²`) |
|---|---:|---:|
| BLU Courtyard | 716 | 6,598,656 |
| RED Courtyard | 701 | 6,460,416 |
| Underpass/Vault | 529 | 4,875,264 |
| BLU Mid Approach | 200 | 1,843,200 |
| RED Mid Approach | 179 | 1,649,664 |
| Mid CP Arena | 153 | 1,410,048 |
| Mid Upper/Catwalk | 126 | 1,161,216 |
| South Flank | 101 | 930,816 |
| North Flank | 101 | 930,816 |
| BLU Flank Approach | 73 | 672,768 |
| RED Flank Approach | 63 | 580,608 |
| RED Spawn/Rear | 31 | 285,696 |
| BLU Spawn/Rear | 30 | 276,480 |

### Low Outdoor Airspace (`<640u` ceiling clearance)
- **BLU Courtyard** near `(1685, -267, 320)` (9 tiles): ceiling clearance `~224u`
- **RED Courtyard** near `(-1716, 252, 320)` (8 tiles): ceiling clearance `~224u`
- **RED Courtyard** near `(-2592, 480, 864)` (5 tiles): ceiling clearance `~112u`
- **RED Courtyard** near `(-2160, 480, 864)` (4 tiles): ceiling clearance `~112u`
- **RED Mid Approach** near `(-864, 48, 320)` (4 tiles): ceiling clearance `~320u`
- **BLU Mid Approach** near `(864, -48, 320)` (4 tiles): ceiling clearance `~320u`
- **RED Courtyard** near `(-2208, -384, 320)` (1 tiles): ceiling clearance `~192u`
- **RED Mid Approach** near `(-1440, 384, 320)` (1 tiles): ceiling clearance `~224u`
- **South Flank** near `(-480, -960, 340)` (1 tiles): ceiling clearance `~252u`
- **North Flank** near `(480, 960, 340)` (1 tiles): ceiling clearance `~252u`
- **BLU Courtyard** near `(2208, 384, 320)` (1 tiles): ceiling clearance `~192u`

### Elevated / Isolated Surfaces (Not reachable by `<=64u` ground-jump chain from Mid CP)
*(Expected for rocket/sticky-jump perches or high roofs; verify each is either intentionally explosive-jumpable or has a ramp/parkour step-up.)*
- **RED Courtyard** near `(-3226, -134, 800)` (15 tiles)
- **RED Courtyard** near `(-3226, 250, 800)` (15 tiles)
- **RED Courtyard** near `(-3226, 1018, 320)` (15 tiles)
- **RED Courtyard** near `(-2170, -902, 752)` (15 tiles)
- **RED Courtyard** near `(-1811, -922, 752)` (15 tiles)
- **RED Mid Approach** near `(-1402, -326, 752)` (15 tiles)
- **South Flank** near `(-634, -710, 764)` (15 tiles)
- **Mid Upper/Catwalk** near `(518, 442, 766)` (15 tiles)
- **BLU Mid Approach** near `(1094, -333, 752)` (15 tiles)
- **BLU Mid Approach** near `(1286, 442, 752)` (15 tiles)
- **BLU Flank Approach** near `(1286, 826, 752)` (15 tiles)
- **BLU Courtyard** near `(3110, -1190, 320)` (15 tiles)
- **RED Flank Approach** near `(-1495, -706, 752)` (14 tiles)
- **BLU Courtyard** near `(1632, 631, 752)` (14 tiles)
- **BLU Courtyard** near `(3024, -48, 801)` (14 tiles)

## 4. Class-Abuse & Counterplay Audit

### 4A. Sniper Sightlines (`>=1600u` onto CP / `>=2000u` Cross-Map / Spawn Doors)
**Unobstructed Sightlines onto Mid CP (`>=1600u`):**
- `2121u` from **RED Courtyard** `(-2112, 192, 812)` -> Mid CP
- `2121u` from **BLU Courtyard** `(2112, -192, 812)` -> Mid CP
- `1739u` from **RED Courtyard** `(-1728, -192, 752)` -> Mid CP
- `1739u` from **BLU Courtyard** `(1728, 192, 752)` -> Mid CP

**Longest Cross-Map Unobstructed Sightlines (`>=2000u`):**
- `6923u`: **RED Courtyard** `(-3456, -192, 800)` <-> **BLU Courtyard** `(3456, 192, 800)`
- `6923u`: **RED Courtyard** `(-3456, 192, 800)` <-> **BLU Courtyard** `(3456, -192, 800)`
- `6923u`: **RED Courtyard** `(-3264, -1152, 576)` <-> **BLU Courtyard** `(3264, 1152, 576)`
- `6915u`: **RED Courtyard** `(-3456, 0, 800)` <-> **BLU Courtyard** `(3456, 192, 800)`
- `6912u`: **RED Courtyard** `(-3456, -192, 800)` <-> **BLU Courtyard** `(3456, -192, 800)`
- `6861u`: **RED Courtyard** `(-3456, -1152, 576)` <-> **BLU Courtyard** `(3072, 960, 576)`
- `6621u`: **RED Courtyard** `(-3072, -960, 576)` <-> **BLU Courtyard** `(3264, 960, 576)`
- `6553u`: **RED Courtyard** `(-3456, -192, 800)` <-> **BLU Courtyard** `(3072, 384, 800)`
- `6553u`: **RED Courtyard** `(-3072, -384, 800)` <-> **BLU Courtyard** `(3456, 192, 800)`
- `6539u`: **RED Courtyard** `(-3456, 0, 800)` <-> **BLU Courtyard** `(3072, 384, 800)`
- `6539u`: **RED Courtyard** `(-3072, 192, 800)` <-> **BLU Courtyard** `(3456, -192, 800)`
- `6531u`: **RED Courtyard** `(-3072, -384, 800)` <-> **BLU Courtyard** `(3456, -192, 800)`

**Spawn-Exit Sniper Exposure (`>=1400u`):**
- Door `red_wingb_door2` visible from `2952u` away at **Mid Upper/Catwalk** `(-576, 576, 580)`
- Door `blue_wingb_door2` visible from `2952u` away at **Mid Upper/Catwalk** `(576, -576, 580)`
- Door `red_wingb_door1` visible from `2457u` away at **RED Mid Approach** `(-1152, 576, 752)`
- Door `blue_wingb_door1` visible from `2457u` away at **BLU Mid Approach** `(1152, -576, 752)`
- Door `red_door` visible from `2374u` away at **RED Courtyard** `(-2112, 768, 320)`
- Door `blue_door1` visible from `2274u` away at **BLU Courtyard** `(2496, -576, 320)`
- Door `blue_door` visible from `2191u` away at **BLU Courtyard** `(2304, -768, 320)`
- Door `red_door1` visible from `2168u` away at **RED Courtyard** `(-2880, 192, 812)`
- Door `yard_hoist_red` visible from `1546u` away at **RED Courtyard** `(-1920, -960, 320)`
- Door `yard_hoist_blu` visible from `1546u` away at **BLU Courtyard** `(1920, 960, 320)`

### 4B. Engineer / Sentry Perch Abuse (`Z>=480u`, `<=1100u` from CP, Missing `func_nobuild`)
- **Mid Upper/Catwalk** near `(-288, 363, 578)` (9 buildable tiles, `463u` from CP with direct LOS)
- **Mid Upper/Catwalk** near `(235, -373, 586)` (9 buildable tiles, `441u` from CP with direct LOS)
- **BLU Mid Approach** near `(900, 204, 752)` (8 buildable tiles, `923u` from CP with direct LOS)
- **Mid Upper/Catwalk** near `(-261, -329, 587)` (7 buildable tiles, `420u` from CP with direct LOS)
- **Mid Upper/Catwalk** near `(206, 357, 587)` (7 buildable tiles, `412u` from CP with direct LOS)
- **BLU Mid Approach** near `(1001, -219, 752)` (7 buildable tiles, `1025u` from CP with direct LOS)
- **RED Mid Approach** near `(-912, -96, 752)` (6 buildable tiles, `917u` from CP with direct LOS)
- **North Flank** near `(-422, 691, 558)` (5 buildable tiles, `810u` from CP with direct LOS)
- **South Flank** near `(422, -691, 558)` (5 buildable tiles, `810u` from CP with direct LOS)
- **Mid Upper/Catwalk** near `(499, 307, 758)` (5 buildable tiles, `586u` from CP with direct LOS)
- **BLU Mid Approach** near `(902, -422, 592)` (5 buildable tiles, `996u` from CP with direct LOS)
- **Mid Upper/Catwalk** near `(-720, -288, 756)` (4 buildable tiles, `775u` from CP with direct LOS)

**Moving Brushes Missing `func_nobuild`:**
- `func_rotating` (`crane_boom`) at `(-176, 0, 680)`
- `func_rotating` (`crane_boom`) at `(176, 0, 680)`
- `func_rotating` (`crane_boom`) at `(-176, 0, 856)`
- `func_rotating` (`crane_boom`) at `(176, 0, 856)`

### 4C. Sustain / Pickup Balance & High-Perch Ammo
- **PASS:** No medium/full health or ammo packs sitting right on the CP.

**High-Ground Ammo Packs (`Z>=544u` near Mid — potential Sentry/Spy fuel):**
- `item_ammopack_small` at `(-704, -240, 608)` (`744u` from CP)
- `item_ammopack_small` at `(704, 240, 608)` (`744u` from CP)

### 4D. Pyro / Fall-Damage Hazards Near Mid
- **South Flank** near `(-593, -763, 766)` (73 high-drop edges `>260u` down)
- **North Flank** near `(504, 761, 768)` (71 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(496, 488, 767)` (59 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-510, -550, 767)` (41 high-drop edges `>260u` down)
- **Mid CP Arena** near `(-12, 349, 320)` (41 high-drop edges `>260u` down)
- **South Flank** near `(0, -610, 320)` (40 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-625, -389, 763)` (39 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-119, -335, 586)` (37 high-drop edges `>260u` down)
- **RED Mid Approach** near `(-1094, 337, 752)` (35 high-drop edges `>260u` down)
- **Mid CP Arena** near `(3, -291, 320)` (33 high-drop edges `>260u` down)
