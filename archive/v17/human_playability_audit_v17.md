# Human Playability, Traverse & Class-Abuse Audit: `koth_playtest_v17.vmf`

- **Source VMF:** `src\koth_playtest_v17.vmf`
- **Walkable Grid Sampled (`96u` spacing):** `3525` standing Heavy-hull nodes across all vertical layers
- **Solids Analyzed:** `453` world + `753` detail + `76` clip + `7` skybox

## Executive Summary Scorecard

| Audit Dimension | Finding Count | Status | Notes |
|---|---:|---|---|
| Unintended Invisible Clip Walls (`>=112u` vertical) | 0 | PASS | Non-sloped `playerclip` blockers |
| Tall Interior Blocker Walls (`>192u` in Mid/Flanks) | 15 | REVIEW | Solid walls blocking jump-over |
| Unclipped Micro-Snag Lips (`20u-48u` in Mid/Flanks) | 0 | PASS | Abrupt steps without `playerclip` bevel |
| Tight Squeeze Gaps (`16u-52u` between solids) | 40 | FIX | Player-wedging / nav-trap gaps |
| Narrow Choke Corridors (`<128u` wide) | 30 clusters (43 tiles) | FIX | Single-file body-block / Demo sticky chokes |
| Low Headroom Spots (`<112u` clearance) | 4 clusters | FIX | Tight overhead ceiling / jump bonk |
| Low Outdoor Airspace (`<640u` sky headroom) | 18 clusters | REVIEW | Rocket/Sticky jump bonk zones |
| Unreachable / Isolated Walkable Surfaces | 129 clusters (965 tiles) | REVIEW | Require rocket/sticky jump or isolated ledge |
| Sniper Long Sightlines onto CP (`>=1600u`) | 2 | FIX | Unobstructed eye-level LOS to CP |
| Cross-Map Sniper Lanes (`>=2000u`) | 617 | FIX | Unobstructed yard-to-yard sightlines |
| Spawn-Exit Sniper Exposure (`>=1400u`) | 33 | FIX | Long-range LOS directly to spawn doors |
| Elevated Buildable Sentry Perches Overlooking CP (`<=1100u`) | 0 clusters (0 tiles) | PASS | Missing `func_nobuild` on high CP-facing ledges |
| Unprotected Moving Brushes (Missing `func_nobuild`) | 0 | PASS | Prevents building on pendulums/elevators |
| High-Drop Fall Hazards (`>260u` drop near mid) | 1321 edges | REVIEW | Pyro airblast / fall-damage cliffs |

## 1. Walls, Jumpability & Invisible Walls

**Interior Wall Height Distribution:**
- `medium_wall (117-256u)`: `357` brushes
- `tall_structure (>256u)`: `164` brushes
- `all_class_jumpable (<=64u)`: `97` brushes
- `scout_or_explosive (65-116u)`: `89` brushes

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
- **Underpass/Vault** at `(376, -552, 48)`: `48.0u` X-gap between solids `65` & `26770`
- **Underpass/Vault** at `(-752, -168, 0)`: `48.0u` Y-gap between solids `182` & `693`
- **Underpass/Vault** at `(-376, 552, 48)`: `48.0u` X-gap between solids `196` & `26763`
- **Underpass/Vault** at `(1472, 160, 0)`: `32.0u` Y-gap between solids `455` & `14050`
- **Underpass/Vault** at `(-1160, -816, 0)`: `16.0u` X-gap between solids `546` & `928`
- **Underpass/Vault** at `(-1160, -304, 0)`: `16.0u` X-gap between solids `693` & `928`
- **RED Mid Approach** at `(-1160, -296, 256)`: `16.0u` X-gap between solids `693` & `12438`
- **Underpass/Vault** at `(-344, -392, 48)`: `16.0u` X-gap between solids `693` & `20593`
- **Underpass/Vault** at `(-960, -424, 192)`: `16.0u` Y-gap between solids `693` & `26791`
- **Underpass/Vault** at `(1160, 304, 48)`: `16.0u` X-gap between solids `721` & `14050`
- **BLU Mid Approach** at `(1160, 296, 256)`: `16.0u` X-gap between solids `721` & `14051`
- **Underpass/Vault** at `(344, 392, 48)`: `16.0u` X-gap between solids `721` & `20587`
- **Underpass/Vault** at `(960, 424, 192)`: `16.0u` Y-gap between solids `721` & `26798`
- **Underpass/Vault** at `(-1160, -576, 0)`: `16.0u` X-gap between solids `928` & `18289`
- **Underpass/Vault** at `(-344, -592, 192)`: `16.0u` X-gap between solids `10472` & `20593`
- **Underpass/Vault** at `(-344, -504, 48)`: `16.0u` X-gap between solids `10482` & `20593`
- **Underpass/Vault** at `(-624, -936, 192)`: `48.0u` Y-gap between solids `10497` & `20268`
- **South Flank** at `(-432, -936, 352)`: `48.0u` Y-gap between solids `10498` & `20268`
- **Underpass/Vault** at `(344, 504, 48)`: `16.0u` X-gap between solids `10990` & `20587`
- **Underpass/Vault** at `(344, 592, 192)`: `16.0u` X-gap between solids `10991` & `20587`
- **North Flank** at `(432, 936, 352)`: `48.0u` Y-gap between solids `10993` & `20280`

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
- **RED Flank Approach** near `(-1248, 1440, 300)` (1 tiles): min width ~`120u` (travel axis perpendicular to `Y`)
- **Underpass/Vault** near `(-1152, 1344, 0)` (1 tiles): min width ~`88u` (travel axis perpendicular to `Y`)
- **North Exterior Pipe** near `(-1056, 1824, 320)` (1 tiles): min width ~`104u` (travel axis perpendicular to `Y`)

### Low Headroom Spots (`<112u` vertical clearance)
- **RED Courtyard** near `(-2448, -96, 384)` (2 tiles): clearance `~96u`
- **Mid CP Arena** near `(-288, 528, 480)` (2 tiles): clearance `~96u`
- **Mid CP Arena** near `(288, -528, 480)` (2 tiles): clearance `~96u`
- **BLU Courtyard** near `(2448, 96, 384)` (2 tiles): clearance `~96u`

## 3. Fight Arenas, Traverse Connectivity & Airspace

| Arena / Zone | Walkable Tiles (`96u×96u`) | Approx Open Area (`hu²`) |
|---|---:|---:|
| BLU Courtyard | 780 | 7,188,480 |
| RED Courtyard | 762 | 7,022,592 |
| Underpass/Vault | 544 | 5,013,504 |
| BLU Mid Approach | 203 | 1,870,848 |
| RED Mid Approach | 181 | 1,668,096 |
| South Exterior Pipe | 168 | 1,548,288 |
| North Exterior Pipe | 164 | 1,511,424 |
| Mid CP Arena | 136 | 1,253,376 |
| Mid Upper/Catwalk | 132 | 1,216,512 |
| South Flank | 129 | 1,188,864 |
| North Flank | 129 | 1,188,864 |
| BLU Flank Approach | 74 | 681,984 |
| RED Flank Approach | 64 | 589,824 |
| RED Spawn/Rear | 30 | 276,480 |
| BLU Spawn/Rear | 29 | 267,264 |

### Low Outdoor Airspace (`<640u` ceiling clearance)
- **BLU Courtyard** near `(1685, -267, 320)` (9 tiles): ceiling clearance `~224u`
- **RED Courtyard** near `(-1716, 252, 320)` (8 tiles): ceiling clearance `~224u`
- **RED Courtyard** near `(-2592, 480, 864)` (5 tiles): ceiling clearance `~112u`
- **RED Courtyard** near `(-2592, 864, 560)` (5 tiles): ceiling clearance `~416u`
- **BLU Courtyard** near `(2208, -864, 560)` (5 tiles): ceiling clearance `~416u`
- **RED Courtyard** near `(-2160, 480, 864)` (4 tiles): ceiling clearance `~112u`
- **RED Courtyard** near `(-2160, 864, 560)` (4 tiles): ceiling clearance `~416u`
- **BLU Courtyard** near `(2640, -864, 560)` (4 tiles): ceiling clearance `~416u`
- **RED Courtyard** near `(-2208, -864, 464)` (1 tiles): ceiling clearance `~272u`
- **RED Courtyard** near `(-2208, -384, 320)` (1 tiles): ceiling clearance `~192u`
- **RED Courtyard** near `(-1920, 864, 320)` (1 tiles): ceiling clearance `~160u`
- **RED Flank Approach** near `(-1440, -864, 544)` (1 tiles): ceiling clearance `~192u`

### Elevated / Isolated Surfaces (Not reachable by `<=64u` ground-jump chain from Mid CP)
*(Expected for rocket/sticky-jump perches or high roofs; verify each is either intentionally explosive-jumpable or has a ramp/parkour step-up.)*
- **RED Courtyard** near `(-3226, -38, 800)` (15 tiles)
- **RED Courtyard** near `(-3226, 346, 800)` (15 tiles)
- **RED Courtyard** near `(-3226, 1018, 320)` (15 tiles)
- **RED Courtyard** near `(-2650, 1114, 560)` (15 tiles)
- **RED Courtyard** near `(-2387, 621, 557)` (15 tiles)
- **RED Courtyard** near `(-1907, -922, 752)` (15 tiles)
- **Mid Upper/Catwalk** near `(518, 442, 766)` (15 tiles)
- **BLU Mid Approach** near `(1190, -422, 752)` (15 tiles)
- **BLU Mid Approach** near `(1190, -38, 752)` (15 tiles)
- **BLU Mid Approach** near `(1286, 346, 752)` (15 tiles)
- **BLU Courtyard** near `(1645, 710, 752)` (15 tiles)
- **BLU Courtyard** near `(2150, -710, 560)` (15 tiles)
- **BLU Courtyard** near `(2438, -1286, 560)` (15 tiles)
- **RED Flank Approach** near `(-1529, -926, 752)` (14 tiles)
- **RED Mid Approach** near `(-1179, 322, 752)` (14 tiles)

## 4. Class-Abuse & Counterplay Audit

### 4A. Sniper Sightlines (`>=1600u` onto CP / `>=2000u` Cross-Map / Spawn Doors)
**Unobstructed Sightlines onto Mid CP (`>=1600u`):**
- `1640u` from **North Flank** `(-576, 1536, 544)` -> Mid CP
- `1640u` from **South Flank** `(576, -1536, 544)` -> Mid CP

**Longest Cross-Map Unobstructed Sightlines (`>=2000u`):**
- `5431u`: **RED Courtyard** `(-3456, -384, 816)` <-> **BLU Courtyard** `(1920, 384, 320)`
- `5431u`: **RED Courtyard** `(-1920, -384, 320)` <-> **BLU Courtyard** `(3456, 384, 816)`
- `5407u`: **RED Courtyard** `(-1920, -384, 320)` <-> **BLU Courtyard** `(3456, 192, 800)`
- `5051u`: **RED Mid Approach** `(-1536, -384, 320)` <-> **BLU Courtyard** `(3456, 384, 816)`
- `4992u`: **RED Courtyard** `(-3456, -576, 816)` <-> **BLU Mid Approach** `(1536, -576, 836)`
- `4992u`: **RED Mid Approach** `(-1536, 576, 836)` <-> **BLU Courtyard** `(3456, 576, 816)`
- `4672u`: **RED Courtyard** `(-2688, 768, 560)` <-> **BLU Courtyard** `(1920, 0, 560)`
- `4616u`: **RED Courtyard** `(-3264, -576, 560)` <-> **BLU Flank Approach** `(1152, 768, 752)`
- `4466u`: **RED Flank Approach** `(-1152, -960, 752)` <-> **BLU Courtyard** `(2880, 960, 544)`
- `4433u`: **RED Courtyard** `(-3456, -576, 816)` <-> **BLU Mid Approach** `(960, -192, 880)`
- `4433u`: **RED Mid Approach** `(-960, 192, 880)` <-> **BLU Courtyard** `(3456, 576, 816)`
- `4420u`: **RED Mid Approach** `(-960, 384, 880)` <-> **BLU Courtyard** `(3456, 576, 816)`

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
- **South Flank** near `(-590, -689, 766)` (75 high-drop edges `>260u` down)
- **North Flank** near `(503, 761, 768)` (72 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(480, 489, 767)` (52 high-drop edges `>260u` down)
- **South Flank** near `(-2, -608, 320)` (39 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-620, -393, 763)` (33 high-drop edges `>260u` down)
- **South Flank** near `(-444, -807, 768)` (32 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-135, -342, 587)` (32 high-drop edges `>260u` down)
- **Mid CP Arena** near `(-6, 573, 320)` (32 high-drop edges `>260u` down)
- **Mid Upper/Catwalk** near `(-204, 362, 586)` (31 high-drop edges `>260u` down)
- **RED Mid Approach** near `(-1117, 336, 752)` (30 high-drop edges `>260u` down)
