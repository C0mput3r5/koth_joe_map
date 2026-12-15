# Automated QA & Review Report: `koth_playtest_v8_iter4.vmf`

- **Overall QA Gate:** **`FAIL`** (`4` Critical, `1` Warnings)
- **VMF:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v8_iter4.vmf` (`400` world solids, `279` `func_detail` solids, `444` entities)
- **Entity I/O Connections Verified:** `51` (broken targets: `0`)
- **Outer Hull Bounds:** `X=[-5856, 5647]`, `Y=[-2560, 2576]`, `Z=[-32, 1632]` (leaked entities: `0`)

## 1. Structural & Hammer Compile-Safety Gates

| Gate | Result | Details |
|---|---|---|
| Convexity & Plane Winding | **PASS** | `0` degenerate solids |
| Material Sanity | **PASS** | `0` empty mats, `0` world trigger brushes |
| 16-Unit Grid Alignment | **WARN** | `10/326` axis-aligned world solids off 16u grid |
| Leak / Hull Enclosure | **PASS** | `0` entities outside hull, `1` skybox brushes |
| Entity I/O Cross-Refs | **PASS** | `0` broken targets across `51` outputs |
| Spawn Clearance & Rooms | **PASS** | `0` outside respawnroom, `0` stuck in solids, min floor delta `32.0u` |
| Walkable Ramp Angles (<=38°) | **PASS** | `63` ramps checked, max angle `35.0°`, `0` > 38° |
| Foliage Non-Solid (`solid=0`) | **PASS** | `30` foliage/rebar props, `0` clipping issues, sym err `0.00u` |
| Rubble & Fallen-Wall Clipping | **PASS** | `8` rubble (`0` unclipped), `4` fallen walls (`0` unclipped) |
| Dedicated Trimp Ramps | **PASS** | `4` qualified (`2` RED / `2` BLU), sym err `0.00u` |
| Areaportal Crash Safety | **PASS** | `0` `func_areaportal` entities (target: `0`) |

## 2. Swinging Gantry Kinematics Audit

- No `func_door_rotating` gantry entities found.

## 3. Competitive Gameplay Scorecard

| Metric | Target | Measured | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 179.3u (1/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 3 >16u + 1 unmatched | **FAIL** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~2720u (~3046u path): Sol/Demo 5.3–6.3s; Scout 7.6s; Medic 9.5s | **FAIL** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 2080u | **FAIL** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (320) -> Skybox (1600) = 1280u (Lower mid: 1552u) | **PASS** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/10 spawn doors missing nobuild; 40/48 step brushes unclipped; 1 asymmetric clip pairs | **FAIL** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=7 (0 safe / 36 seal-check), areaportals=0, cubemaps=8, off-grid AA solids=10 | **PASS** |

## 4. Findings Log

| Severity | Category | Details |
|---|---|---|
| **WARN** | Grid Alignment | 10/326 axis-aligned world solids off 16u grid: 679, 12440, 12763, 12921, 13373, 14057, 14760, 16136 |
| **CRITICAL** | Gameplay: Rotational Symmetry (<= 16u) | Spawns max 179.3u (1/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 3 >16u + 1 unmatched |
| **CRITICAL** | Gameplay: Pacing & Rollout Times | Spawn door->CP ~2720u (~3046u path): Sol/Demo 5.3–6.3s; Scout 7.6s; Medic 9.5s |
| **CRITICAL** | Gameplay: Mid Sightlines (Horizontal) | Max eye-level ray from mid/chokes: 2080u |
| **CRITICAL** | Gameplay: Clipping & `func_nobuild` | 0/10 spawn doors missing nobuild; 40/48 step brushes unclipped; 1 asymmetric clip pairs |
