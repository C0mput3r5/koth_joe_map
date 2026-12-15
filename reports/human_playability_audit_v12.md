# Human Playability, Traverse & Class-Abuse Audit: `koth_playtest_v12.vmf`

- **Source VMF:** `src\koth_playtest_v12.vmf`
- **Walkable Grid Sampled (`96u` spacing):** `3513` standing Heavy-hull nodes across all vertical layers
- **Solids Analyzed:** `407` world + `443` detail + `78` clip + `41` skybox

## Executive Summary Scorecard

| Audit Dimension | Finding Count | Status | Notes |
|---|---:|---|---|
| Unintended Invisible Clip Walls (`>=112u` vertical) | 0 | PASS | Non-sloped `playerclip` blockers |
| Tall Interior Blocker Walls (`>192u` in Mid/Flanks) | 15 | REVIEW | Solid walls blocking jump-over |
| Unclipped Micro-Snag Lips (`20u-48u` in Mid/Flanks) | 0 | PASS | Abrupt steps without `playerclip` bevel |
| Tight Squeeze Gaps (`16u-52u` between solids) | 32 | FIX | Player-wedging / nav-trap gaps |
| Narrow Choke Corridors (`<128u` wide) | 25 clusters (31 tiles) | FIX | Single-file body-block / Demo sticky chokes |
| Low Headroom Spots (`<112u` clearance) | 2 clusters | FIX | Tight overhead ceiling / jump bonk |
| Low Outdoor Airspace (`<640u` sky headroom) | 11 clusters | REVIEW | Rocket/Sticky jump bonk zones |
| Unreachable / Isolated Walkable Surfaces | 99 clusters (765 tiles) | REVIEW | Require rocket/sticky jump or isolated ledge |
| Sniper Long Sightlines onto CP (`>=1600u`) | 0 | PASS | Unobstructed eye-level LOS to CP |
| Cross-Map Sniper Lanes (`>=2000u`) | 2439 | FIX | Unobstructed yard-to-yard sightlines |
| Spawn-Exit Sniper Exposure (`>=1400u`) | 33 | FIX | Long-range LOS directly to spawn doors |
| Elevated Buildable Sentry Perches Overlooking CP (`<=1100u`) | 0 clusters (0 tiles) | PASS | Missing `func_nobuild` on high CP-facing ledges |
| Unprotected Moving Brushes (Missing `func_nobuild`) | 0 | PASS | Prevents building on pendulums/elevators |
| High-Drop Fall Hazards (`>260u` drop near mid) | 1337 edges | REVIEW | Pyro airblast / fall-damage cliffs |

## 1. Walls, Jumpability & Invisible Walls

**Interior Wall Height Distribution:**
- `medium_wall (117-256u)`: `264` brushes
- `tall_structure (>256u)`: `123` brushes
- `scout_or_explosive (65-116u)`: `79` brushes
- `all_class_jumpable (<=64u)`: `78` brushes

### Tall Solid Walls in Mid/Flanks (`>192u` high)
- Solid `10493` in **Underpass/Vault** at `(-760, -592, 400)`, size `(16, 608, 704)`, Z `(48, 752)` (`TOOLS/TOOLSNODRAW`)
- Solid `10497` in **Underpass/Vault** at `(-640, -904, 472)`, size `(256, 16, 560)`, Z `(192, 752)` (`TOOLS/TOOLSNODRAW`)
- Solid `10996` in **Underpass/Vault** at `(640, 904, 472)`, size `(256, 16, 560)`, Z `(192, 752)` (`TOOLS/TOOLSNODRAW`)
- Solid `10997` in **Underpass/Vault** at `(760, 600, 400)`, size `(16, 624, 704)`, Z `(48, 752)` (`TOOLS/TOOLSNODRAW`)
- Solid `12435` in **RED Flank Approach** at `(-1160, -1040, 568)`, size `(16, 256, 368)`, Z `(384, 752)` (`WOOD/WOOD_FLOOR002`)
- Solid `12891` in **RED Mid Approach** at `(-1192, -184, 440)`, size `(528, 16, 240)`, Z `(320, 560)` (`WOOD/WOOD_FLOOR002`)
- Solid `12911` in **RED Mid Approach** at `(-1336, 200, 432)`, size `(16, 784, 224)`, Z `(320, 544)` (`WOOD/WOOD_FLOOR002`)
- Solid `14072` in **BLU Flank Approach** at `(1160, 1040, 568)`, size `(16, 256, 368)`, Z `(384, 752)` (`CONCRETE/CONCRETEFLOOR002B`)
- Solid `14357` in **BLU Mid Approach** at `(1352, -56, 432)`, size `(16, 496, 224)`, Z `(320, 544)` (`TOOLS/TOOLSNODRAW`)
- Solid `14358` in **BLU Mid Approach** at `(1352, -456, 432)`, size `(16, 304, 224)`, Z `(320, 544)` (`TOOLS/TOOLSNODRAW`)
- Solid `14359` in **BLU Flank Approach** at `(1072, -968, 432)`, size `(384, 16, 224)`, Z `(320, 544)` (`TOOLS/TOOLSNODRAW`)
- Solid `14362` in **BLU Flank Approach** at `(888, -1232, 432)`, size `(16, 544, 224)`, Z `(320, 544)` (`TOOLS/TOOLSNODRAW`)
- Solid `17485` in **BLU Mid Approach** at `(1208, 184, 432)`, size `(528, 16, 224)`, Z `(320, 544)` (`CONCRETE/CONCRETEFLOOR002B`)
- Solid `22277` in **RED Mid Approach** at `(-936, 208, 432)`, size `(16, 352, 224)`, Z `(320, 544)` (`TOOLS/TOOLSNODRAW`)
- Solid `22284` in **BLU Mid Approach** at `(936, -208, 432)`, size `(16, 352, 224)`, Z `(320, 544)` (`CONCRETE/CONCRETEFLOOR002B`)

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
- **Underpass/Vault** near `(0, -1440, 48)` (3 tiles): min width ~`88u` (travel axis perpendicular to `Y`)
- **Underpass/Vault** near `(0, 1440, 48)` (3 tiles): min width ~`88u` (travel axis perpendicular to `Y`)
- **RED Courtyard** near `(-1776, 528, 320)` (2 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **BLU Mid Approach** near `(912, 336, 320)` (2 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **RED Courtyard** near `(-2304, 864, 320)` (1 tiles): min width ~`104u` (travel axis perpendicular to `X`)
- **RED Courtyard** near `(-1824, 768, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **RED Mid Approach** near `(-1536, -576, 448)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)
- **RED Flank Approach** near `(-1248, 1440, 300)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)
- **Underpass/Vault** near `(-1152, 1344, 0)` (1 tiles): min width ~`88u` (travel axis perpendicular to `Y`)
- **Underpass/Vault** near `(-960, 1248, 100)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **RED Mid Approach** near `(-864, -384, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **North Flank** near `(-768, 1344, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Mid CP Arena** near `(-672, 96, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Mid Upper/Catwalk** near `(-576, -288, 592)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Mid CP Arena** near `(-480, 192, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)

### Low Headroom Spots (`<112u` vertical clearance)
- **Mid CP Arena** near `(-288, 528, 480)` (2 tiles): clearance `~96u`
- **Mid CP Arena** near `(288, -528, 480)` (2 tiles): clearance `~96u`

## 3. Fight Arenas, Traverse Connectivity & Airspace

| Arena / Zone | Walkable Tiles (`96u×96u`) | Approx Open Area (`hu²`) |
|---|---:|---:|
| BLU Courtyard | 759 | 6,994,944 |
| RED Courtyard | 741 | 6,829,056 |
| Underpass/Vault | 552 | 5,087,232 |
| BLU Mid Approach | 207 | 1,907,712 |
| RED Mid Approach | 187 | 1,723,392 |
| South Exterior Pipe | 175 | 1,612,800 |
| North Exterior Pipe | 171 | 1,575,936 |
| Mid CP Arena | 147 | 1,354,752 |
| Mid Upper/Catwalk | 131 | 1,207,296 |
| South Flank | 120 | 1,105,920 |
| North Flank | 120 | 1,105,920 |
| BLU Flank Approach | 75 | 691,200 |
| RED Flank Approach | 65 | 599,040 |
| RED Spawn/Rear | 32 | 294,912 |
| BLU Spawn/Rear | 31 | 285,696 |

### Low Outdoor Airspace (`<640u` ceiling clearance)
- **BLU Courtyard** near `(1685, -267, 320)` (9 tiles): ceiling clearance `~224u`
- **RED Courtyard** near `(-1716, 252, 320)` (8 tiles): ceiling clearance `~224u`
- **RED Courtyard** near `(-2592, 480, 864)` (5 tiles): ceiling clearance `~112u`
- **RED Courtyard** near `(-2160, 480, 864)` (4 tiles): ceiling clearance `~112u`
- **RED Mid Approach** near `(-864, 48, 320)` (4 tiles): ceiling clearance `~320u`
- **BLU Mid Approach** near `(864, -48, 320)` (4 tiles): ceiling clearance `~320u`
- **South Flank** near `(-576, -960, 416)` (3 tiles): ceiling clearance `~176u`
- **North Flank** near `(576, 960, 416)` (3 tiles): ceiling clearance `~176u`
- **RED Courtyard** near `(-2208, -384, 320)` (1 tiles): ceiling clearance `~192u`
- **RED Mid Approach** near `(-1440, 384, 320)` (1 tiles): ceiling clearance `~224u`
- **BLU Courtyard** near `(2208, 384, 320)` (1 tiles): ceiling clearance `~192u`

### Elevated / Isolated Surfaces (Not reachable by `<=64u` ground-jump chain from Mid CP)
*(Expected for rocket/sticky-jump perches or high roofs; verify each is either intentionally explosive-jumpable or has a ramp/parkour step-up.)*
- **RED Courtyard** near `(-3226, -134, 800)` (15 tiles)
- **RED Courtyard** near `(-3226, 250, 800)` (15 tiles)
- **RED Courtyard** near `(-3226, 1018, 320)` (15 tiles)
- **RED Courtyard** near `(-1907, -922, 752)` (15 tiles)
- **RED Flank Approach** near `(-1523, -922, 752)` (15 tiles)
- **South Flank** near `(-634, -710, 764)` (15 tiles)
- **Mid Upper/Catwalk** near `(518, 442, 766)` (15 tiles)
- **BLU Mid Approach** near `(1094, -333, 752)` (15 tiles)
- **BLU Mid Approach** near `(1286, 442, 752)` (15 tiles)
- **BLU Flank Approach** near `(1286, 826, 752)` (15 tiles)
- **RED Courtyard** near `(-2256, -912, 742)` (14 tiles)
- **BLU Courtyard** near `(1632, 631, 752)` (14 tiles)
- **BLU Courtyard** near `(3024, -48, 801)` (14 tiles)
- **RED Courtyard** near `(-1713, -539, 752)` (13 tiles)
- **RED Mid Approach** near `(-1189, 251, 752)` (13 tiles)

## 4. Class-Abuse & Counterplay Audit

### 4A. Sniper Sightlines (`>=1600u` onto CP / `>=2000u` Cross-Map / Spawn Doors)
- **PASS:** `0` unobstructed sightlines `>=1600u` directly onto Mid CP.

**Longest Cross-Map Unobstructed Sightlines (`>=2000u`):**
- `6072u`: **RED Courtyard** `(-3456, -1152, 576)` <-> **BLU Courtyard** `(2304, 768, 752)`
- `5830u`: **RED Courtyard** `(-2304, -768, 752)` <-> **BLU Courtyard** `(3264, 960, 576)`
- `5709u`: **RED Courtyard** `(-3456, -1152, 576)` <-> **BLU Courtyard** `(1920, 768, 752)`
- `5598u`: **RED Courtyard** `(-1920, -960, 752)` <-> **BLU Courtyard** `(3264, 1152, 576)`
- `5528u`: **RED Courtyard** `(-1920, -768, 752)` <-> **BLU Courtyard** `(3264, 1152, 576)`
- `5464u`: **RED Courtyard** `(-3456, -1152, 576)` <-> **BLU Courtyard** `(1728, 576, 752)`
- `5464u`: **RED Courtyard** `(-2880, -960, 544)` <-> **BLU Courtyard** `(2304, 768, 752)`
- `5464u`: **RED Courtyard** `(-2304, -768, 752)` <-> **BLU Courtyard** `(2880, 960, 544)`
- `5464u`: **RED Courtyard** `(-1920, -768, 752)` <-> **BLU Courtyard** `(3264, 960, 576)`
- `5223u`: **RED Courtyard** `(-3072, -960, 576)` <-> **BLU Courtyard** `(1920, 576, 752)`
- `5170u`: **RED Flank Approach** `(-1536, -768, 752)` <-> **BLU Courtyard** `(3264, 1152, 576)`
- `5102u`: **RED Courtyard** `(-3456, -1152, 576)` <-> **BLU Mid Approach** `(1344, 576, 752)`

**Spawn-Exit Sniper Exposure (`>=1400u`):**
- Door `blue_door1` visible from `2187u` away at **BLU Courtyard** `(2880, -192, 812)`
- Door `red_door1` visible from `2168u` away at **RED Courtyard** `(-2880, 192, 812)`
- Door `blue_wingb_door2` visible from `1764u` away at **BLU Mid Approach** `(1536, 192, 320)`
- Door `red_wingb_door1` visible from `1578u` away at **RED Courtyard** `(-2304, 384, 320)`
- Door `blue_wingb_door1` visible from `1578u` away at **BLU Courtyard** `(2304, -384, 320)`
- Door `red_wingb_door2` visible from `1523u` away at **RED Courtyard** `(-1728, -384, 752)`

### 4B. Engineer / Sentry Perch Abuse (`Z>=480u`, `<=1100u` from CP, Missing `func_nobuild`)
- **PASS:** No unguarded high-ground Sentry perches overlooking CP.
- **PASS:** All moving brushes are protected by `func_nobuild`.

### 4C. Sustain / Pickup Balance & High-Perch Ammo
- **PASS:** No medium/full health or ammo packs sitting right on the CP.

**High-Ground Ammo Packs (`Z>=544u` near Mid — potential Sentry/Spy fuel):**
- `item_ammopack_small` at `(-704, -240, 608)` (`744u` from CP)
- `item_ammopack_small` at `(704, 240, 608)` (`744u` from CP)

### 4D. Pyro / Fall-Damage Hazards Near Mid
- **South Flank** near `(-593, -763, 766)` (73 high-drop edges `>260u` down)
- **North Flank** near `(503, 761, 768)` (72 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(480, 489, 767)` (52 high-drop edges `>260u` down)
- **South Flank** near `(0, -610, 320)` (40 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-510, -551, 767)` (39 high-drop edges `>260u` down)
- **RED Mid Approach** near `(-1094, 337, 752)` (35 high-drop edges `>260u` down)
- **Mid CP Arena** near `(-42, 288, 324)` (34 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-620, -393, 763)` (33 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-134, -340, 587)` (33 high-drop edges `>260u` down)
- **BLU Mid Approach** near `(1079, -486, 752)` (33 high-drop edges `>260u` down)
