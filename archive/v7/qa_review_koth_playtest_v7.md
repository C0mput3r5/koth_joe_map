# Automated QA & Review Report: `koth_playtest_v7.vmf`

- **Overall QA Gate:** **`FAIL`** (`4` Critical, `4` Warnings)
- **VMF:** `src/koth_playtest_v7.vmf` (`403` world solids, `202` `func_detail` solids, `300` entities)
- **Entity I/O Connections Verified:** `43` (broken targets: `0`)
- **Outer Hull Bounds:** `X=[-5856, 5647]`, `Y=[-2560, 2576]`, `Z=[-32, 1728]` (leaked entities: `0`)

## 1. Structural & Hammer Compile-Safety Gates

| Gate | Result | Details |
|---|---|---|
| Convexity & Plane Winding | **PASS** | `0` degenerate solids |
| Material Sanity | **PASS** | `0` empty mats, `0` world trigger brushes |
| 16-Unit Grid Alignment | **WARN** | `11/330` axis-aligned world solids off 16u grid |
| Leak / Hull Enclosure | **PASS** | `0` entities outside hull, `1` skybox brushes |
| Entity I/O Cross-Refs | **PASS** | `0` broken targets across `43` outputs |
| Spawn Clearance & Rooms | **PASS** | `0` outside respawnroom, `0` stuck in solids, min floor delta `32.0u` |
| Walkable Ramp Angles (<=38°) | **PASS** | `56` ramps checked, max angle `34.7°`, `0` > 38° |
| Foliage Non-Solid (`solid=0`) | **PASS** | `30` foliage/rebar props, `0` clipping issues, sym err `0.00u` |
| Rubble & Fallen-Wall Clipping | **PASS** | `8` rubble (`0` unclipped), `4` fallen walls (`0` unclipped) |
| Dedicated Trimp Ramps | **PASS** | `4` qualified (`2` RED / `2` BLU), sym err `0.00u` |
| Areaportal Crash Safety | **PASS** | `0` `func_areaportal` entities (target: `0`) |

## 2. Swinging Gantry Kinematics Audit

- `gantry_beam` (axis `X-axis (vertical pendulum)`, pivot `(0, 0, 896)`, arm `449u`, Z=`[448, 896]`, speed `25°/s`, arc `60°`, under-CP clearance `127u`, clips `0` solids, nobuild=`YES`)
- `gantry_beam_north` (axis `Y-axis (vertical pendulum)`, pivot `(0, 640, 960)`, arm `497u`, Z=`[464, 960]`, speed `30°/s`, arc `64°`, under-CP clearance `143u`, clips `0` solids, nobuild=`YES`)
- `gantry_beam_south` (axis `Y-axis (vertical pendulum)`, pivot `(0, -640, 960)`, arm `497u`, Z=`[464, 960]`, speed `30°/s`, arc `64°`, under-CP clearance `143u`, clips `0` solids, nobuild=`YES`)

## 3. Competitive Gameplay Scorecard

| Metric | Target | Measured | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 2 >16u + 2 unmatched | **FAIL** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~4647u (~5204u path): Sol/Demo 9.0–10.8s; Scout 13.0s; Medic 16.3s | **FAIL** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 1868u | **FAIL** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (320) -> Skybox (1408) = 1088u (Lower mid: 1360u) | **WARN** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/4 spawn doors missing nobuild; 0/12 step brushes unclipped; 8 asymmetric clip pairs | **FAIL** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=6 (0 safe / 37 seal-check), areaportals=0, cubemaps=8, off-grid AA solids=8 | **PASS** |

## 4. Findings Log

| Severity | Category | Details |
|---|---|---|
| **WARN** | Grid Alignment | 11/330 axis-aligned world solids off 16u grid: 679, 8413, 8502, 8519, 12440, 12763, 12921, 13373 |
| **WARN** | Swinging Gantry | `gantry_beam_north` pivot (0, 640, 960) offset 640.0u from CP XY |
| **WARN** | Swinging Gantry | `gantry_beam_south` pivot (0, -640, 960) offset 640.0u from CP XY |
| **CRITICAL** | Gameplay: Rotational Symmetry (<= 16u) | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 2 >16u; Ramps 2 >16u + 2 unmatched |
| **CRITICAL** | Gameplay: Pacing & Rollout Times | Spawn door->CP ~4647u (~5204u path): Sol/Demo 9.0–10.8s; Scout 13.0s; Medic 16.3s |
| **CRITICAL** | Gameplay: Mid Sightlines (Horizontal) | Max eye-level ray from mid/chokes: 1868u |
| **WARN** | Gameplay: Vertical Skybox Headroom | CP floor (320) -> Skybox (1408) = 1088u (Lower mid: 1360u) |
| **CRITICAL** | Gameplay: Clipping & `func_nobuild` | 0/4 spawn doors missing nobuild; 0/12 step brushes unclipped; 8 asymmetric clip pairs |
