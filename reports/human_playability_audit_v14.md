# Human Playability, Traverse & Class-Abuse Audit: `koth_playtest_v14.vmf`

- **Source VMF:** `src\koth_playtest_v14.vmf`
- **Walkable Grid Sampled (`96u` spacing):** `3569` standing Heavy-hull nodes across all vertical layers
- **Solids Analyzed:** `440` world + `632` detail + `76` clip + `7` skybox

## Executive Summary Scorecard

| Audit Dimension | Finding Count | Status | Notes |
|---|---:|---|---|
| Unintended Invisible Clip Walls (`>=112u` vertical) | 0 | PASS | Non-sloped `playerclip` blockers |
| Tall Interior Blocker Walls (`>192u` in Mid/Flanks) | 15 | REVIEW | Solid walls blocking jump-over |
| Unclipped Micro-Snag Lips (`20u-48u` in Mid/Flanks) | 0 | PASS | Abrupt steps without `playerclip` bevel |
| Tight Squeeze Gaps (`16u-52u` between solids) | 32 | FIX | Player-wedging / nav-trap gaps |
| Narrow Choke Corridors (`<128u` wide) | 32 clusters (45 tiles) | FIX | Single-file body-block / Demo sticky chokes |
| Low Headroom Spots (`<112u` clearance) | 5 clusters | FIX | Tight overhead ceiling / jump bonk |
| Low Outdoor Airspace (`<640u` sky headroom) | 11 clusters | REVIEW | Rocket/Sticky jump bonk zones |
| Unreachable / Isolated Walkable Surfaces | 110 clusters (797 tiles) | REVIEW | Require rocket/sticky jump or isolated ledge |
| Sniper Long Sightlines onto CP (`>=1600u`) | 2 | FIX | Unobstructed eye-level LOS to CP |
| Cross-Map Sniper Lanes (`>=2000u`) | 640 | FIX | Unobstructed yard-to-yard sightlines |
| Spawn-Exit Sniper Exposure (`>=1400u`) | 33 | FIX | Long-range LOS directly to spawn doors |
| Elevated Buildable Sentry Perches Overlooking CP (`<=1100u`) | 0 clusters (0 tiles) | PASS | Missing `func_nobuild` on high CP-facing ledges |
| Unprotected Moving Brushes (Missing `func_nobuild`) | 0 | PASS | Prevents building on pendulums/elevators |
| High-Drop Fall Hazards (`>260u` drop near mid) | 1381 edges | REVIEW | Pyro airblast / fall-damage cliffs |

## 1. Walls, Jumpability & Invisible Walls

**Interior Wall Height Distribution:**
- `medium_wall (117-256u)`: `292` brushes
- `tall_structure (>256u)`: `132` brushes
- `scout_or_explosive (65-116u)`: `87` brushes
- `all_class_jumpable (<=64u)`: `85` brushes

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
- **Mid CP Arena** near `(-608, 192, 345)` (3 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **Underpass/Vault** near `(0, -1440, 48)` (3 tiles): min width ~`88u` (travel axis perpendicular to `Y`)
- **Underpass/Vault** near `(0, 1440, 48)` (3 tiles): min width ~`88u` (travel axis perpendicular to `Y`)
- **Mid CP Arena** near `(736, -192, 345)` (3 tiles): min width ~`56u` (travel axis perpendicular to `X`)
- **RED Courtyard** near `(-1776, 528, 320)` (2 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **South Exterior Pipe** near `(-1008, -1824, 320)` (2 tiles): min width ~`104u` (travel axis perpendicular to `Y`)
- **RED Mid Approach** near `(-864, 240, 320)` (2 tiles): min width ~`88u` (travel axis perpendicular to `X`)
- **BLU Mid Approach** near `(912, 336, 320)` (2 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **North Exterior Pipe** near `(1008, 1824, 320)` (2 tiles): min width ~`104u` (travel axis perpendicular to `Y`)
- **RED Courtyard** near `(-2496, -672, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)
- **RED Courtyard** near `(-2304, 864, 320)` (1 tiles): min width ~`104u` (travel axis perpendicular to `X`)
- **RED Courtyard** near `(-1824, 768, 320)` (1 tiles): min width ~`120u` (travel axis perpendicular to `X`)
- **RED Mid Approach** near `(-1536, -576, 448)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)
- **RED Flank Approach** near `(-1248, 1440, 300)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)
- **Underpass/Vault** near `(-1152, 1344, 0)` (1 tiles): min width ~`88u` (travel axis perpendicular to `Y`)

### Low Headroom Spots (`<112u` vertical clearance)
- **RED Courtyard** near `(-2448, -96, 384)` (2 tiles): clearance `~96u`
- **Mid CP Arena** near `(-288, 528, 480)` (2 tiles): clearance `~96u`
- **Mid CP Arena** near `(288, -528, 480)` (2 tiles): clearance `~96u`
- **BLU Courtyard** near `(2448, 96, 384)` (2 tiles): clearance `~96u`
- **Mid Upper/Catwalk** near `(0, 0, 816)` (1 tiles): clearance `~96u`

## 3. Fight Arenas, Traverse Connectivity & Airspace

| Arena / Zone | Walkable Tiles (`96u×96u`) | Approx Open Area (`hu²`) |
|---|---:|---:|
| BLU Courtyard | 783 | 7,216,128 |
| RED Courtyard | 765 | 7,050,240 |
| Underpass/Vault | 546 | 5,031,936 |
| BLU Mid Approach | 207 | 1,907,712 |
| RED Mid Approach | 187 | 1,723,392 |
| South Exterior Pipe | 168 | 1,548,288 |
| North Exterior Pipe | 164 | 1,511,424 |
| Mid CP Arena | 145 | 1,336,320 |
| South Flank | 134 | 1,234,944 |
| North Flank | 134 | 1,234,944 |
| Mid Upper/Catwalk | 133 | 1,225,728 |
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
- **BLU Mid Approach** near `(1190, -422, 752)` (15 tiles)
- **BLU Mid Approach** near `(1190, -38, 752)` (15 tiles)
- **BLU Mid Approach** near `(1286, 346, 752)` (15 tiles)
- **BLU Flank Approach** near `(1286, 730, 752)` (15 tiles)
- **BLU Courtyard** near `(1645, 710, 752)` (15 tiles)
- **BLU Courtyard** near `(2029, 819, 752)` (15 tiles)
- **RED Courtyard** near `(-2256, -912, 742)` (14 tiles)
- **BLU Courtyard** near `(3024, -48, 801)` (14 tiles)

## 4. Class-Abuse & Counterplay Audit

### 4A. Sniper Sightlines (`>=1600u` onto CP / `>=2000u` Cross-Map / Spawn Doors)
**Unobstructed Sightlines onto Mid CP (`>=1600u`):**
- `1640u` from **North Flank** `(-576, 1536, 544)` -> Mid CP
- `1640u` from **South Flank** `(576, -1536, 544)` -> Mid CP

**Longest Cross-Map Unobstructed Sightlines (`>=2000u`):**
- `4672u`: **RED Courtyard** `(-2688, 768, 560)` <-> **BLU Courtyard** `(1920, 0, 560)`
- `4672u`: **RED Courtyard** `(-1920, 0, 560)` <-> **BLU Courtyard** `(2688, -768, 560)`
- `4293u`: **RED Mid Approach** `(-1344, -192, 576)` <-> **BLU Courtyard** `(2880, 576, 320)`
- `4145u`: **RED Courtyard** `(-3456, -192, 800)` <-> **North Flank** `(576, 768, 448)`
- `4145u`: **South Flank** `(-576, -768, 448)` <-> **BLU Courtyard** `(3456, 192, 800)`
- `4050u`: **RED Courtyard** `(-3456, -192, 800)` <-> **Mid CP Arena** `(576, 192, 400)`
- `4050u`: **RED Courtyard** `(-2688, 576, 560)` <-> **BLU Mid Approach** `(1344, 192, 560)`
- `4050u`: **RED Mid Approach** `(-1344, -192, 576)` <-> **BLU Courtyard** `(2688, -576, 560)`
- `4050u`: **Mid CP Arena** `(-576, -192, 400)` <-> **BLU Courtyard** `(3456, 192, 800)`
- `4037u`: **RED Courtyard** `(-3456, 0, 800)` <-> **Mid CP Arena** `(576, 192, 400)`
- `3958u`: **RED Courtyard** `(-3072, -192, 320)` <-> **North Flank** `(768, 768, 752)`
- `3883u`: **RED Courtyard** `(-2688, 768, 560)` <-> **BLU Mid Approach** `(1152, 192, 752)`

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
- **Mid Upper/Catwalk** near `(-510, -551, 767)` (39 high-drop edges `>260u` down)
- **South Flank** near `(-2, -608, 320)` (39 high-drop edges `>260u` down)
- **Mid CP Arena** near `(-42, 288, 324)` (34 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-620, -393, 763)` (33 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-134, -340, 587)` (33 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-201, 360, 585)` (32 high-drop edges `>260u` down)
- **Mid CP Arena** near `(0, -294, 320)` (32 high-drop edges `>260u` down)
