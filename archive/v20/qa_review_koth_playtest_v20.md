# Automated QA & Review Report: `koth_playtest_v20.vmf`

- **Overall QA Gate:** **`FAIL`** (`3` Critical, `2` Warnings)
- **VMF:** `src/koth_playtest_v20.vmf` (`558` world solids, `788` `func_detail` solids, `762` entities)
- **Entity I/O Connections Verified:** `97` (broken targets: `0`)
- **Outer Hull Bounds:** `X=[-5856, 5647]`, `Y=[-2560, 2576]`, `Z=[-32, 2592]` (leaked entities: `0`)

## 1. Structural & Hammer Compile-Safety Gates

| Gate | Result | Details |
|---|---|---|
| Convexity & Plane Winding | **PASS** | `0` degenerate solids |
| Material Sanity | **PASS** | `0` empty mats, `0` world trigger brushes |
| 16-Unit Grid Alignment | **WARN** | `13/485` axis-aligned world solids off 16u grid |
| Leak / Hull Enclosure | **PASS** | `0` entities outside hull, `9` skybox brushes |
| Entity I/O Cross-Refs | **PASS** | `0` broken targets across `97` outputs |
| Spawn Clearance & Rooms | **PASS** | `0` outside respawnroom, `0` stuck in solids, min floor delta `32.0u` |
| Walkable Ramp Angles (<=38°) | **PASS** | `81` ramps checked, max angle `37.9°`, `0` > 38° |
| Foliage Non-Solid (`solid=0`) | **PASS** | `62` foliage/rebar props, `0` clipping issues, sym err `0.00u` |
| Rubble & Fallen-Wall Clipping | **PASS** | `8` rubble (`0` unclipped), `4` fallen walls (`0` unclipped) |
| Dedicated Trimp Ramps | **PASS** | `4` qualified (`2` RED / `2` BLU), sym err `0.00u` |
| Areaportal Crash Safety | **PASS** | `0` `func_areaportal` entities (target: `0`) |

## 2. Swinging Gantry Kinematics Audit

- No `func_door_rotating` gantry entities found.

## 3. Competitive Gameplay Scorecard

| Metric | Target | Measured | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 1 >16u + 1 unmatched | **FAIL** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~2579u (~2889u path): Sol/Demo 5.0–6.0s; Scout 7.2s; Medic 9.0s | **FAIL** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 1532u | **WARN** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (48) -> Skybox (2560) = 2512u (Lower mid: 2560u) | **PASS** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/12 spawn doors missing nobuild; 104/114 step brushes unclipped; 0 asymmetric clip pairs | **FAIL** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=24 (0 safe / 35 seal-check), areaportals=0, cubemaps=22, off-grid AA solids=9 | **PASS** |

## 4. Findings Log

| Severity | Category | Details |
|---|---|---|
| **WARN** | Grid Alignment | 13/485 axis-aligned world solids off 16u grid: 12440, 12763, 12921, 13373, 14057, 14760, 16136, 20759 |
| **CRITICAL** | Gameplay: Rotational Symmetry (<= 16u) | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 1 >16u + 1 unmatched |
| **CRITICAL** | Gameplay: Pacing & Rollout Times | Spawn door->CP ~2579u (~2889u path): Sol/Demo 5.0–6.0s; Scout 7.2s; Medic 9.0s |
| **WARN** | Gameplay: Mid Sightlines (Horizontal) | Max eye-level ray from mid/chokes: 1532u |
| **CRITICAL** | Gameplay: Clipping & `func_nobuild` | 0/12 spawn doors missing nobuild; 104/114 step brushes unclipped; 0 asymmetric clip pairs |
