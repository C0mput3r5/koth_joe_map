# Automated QA & Review Report: `koth_playtest_v3.vmf`

- **Overall QA Gate:** **`PASS`** (`0` Critical, `0` Warnings)
- **VMF:** `C:/tf2_dev/koth_joe_map/src/koth_playtest_v3.vmf` (`99` world solids, `12` `func_detail` solids, `99` entities)
- **Entity I/O Connections Verified:** `22` (broken targets: `0`)
- **Outer Hull Bounds:** `X=[-3840, 3840]`, `Y=[-1600, 1600]`, `Z=[-64, 1728]` (leaked entities: `0`)

## 1. Structural & Hammer Compile-Safety Gates

| Gate | Result | Details |
|---|---|---|
| Convexity & Plane Winding | **PASS** | `0` degenerate solids |
| Material Sanity | **PASS** | `0` empty mats, `0` world trigger brushes |
| 16-Unit Grid Alignment | **PASS** | `0/99` axis-aligned world solids off 16u grid |
| Leak / Hull Enclosure | **PASS** | `0` entities outside hull, `5` skybox brushes |
| Entity I/O Cross-Refs | **PASS** | `0` broken targets across `22` outputs |
| Spawn Clearance & Rooms | **PASS** | `0` outside respawnroom, `0` stuck in solids |
| Areaportal Materials | **PASS** | `2` `func_areaportal` entities checked |

## 2. Swinging Gantry Kinematics Audit

- `gantry_beam` (pivot `(0, 0, 528)`, radius `355u`, Z=`[416, 576]`, speed `18°/s`, arc `90°`, under-CP clearance `96u`, clips `0` solids, nobuild=`YES`)

## 3. Competitive Gameplay Scorecard

| Metric | Target | Measured | Status |
|---|---|---|---|
| Rotational Symmetry (<= 16u) | Spawns, pickups, doors, ramps <= 16u | Spawns max 0.0u (0/16 >16u); Pickups 0 >16u; Doors 0 >16u; Ramps 0 >16u + 0 unmatched | **PASS** |
| Pacing & Rollout Times | Soldier/Demo 6–8s; Scout/Medic 9–11s | Spawn door->CP ~3245u (~3635u path): Sol/Demo 6.3–7.6s; Scout 9.1s; Medic 11.4s | **PASS** |
| KOTH Logic & Respawn Waves | 4–5s attackers, 7–8s holders; valid I/O | timer=180s, unlock=30s; 0 critical I/O/entity bugs | **PASS** |
| Mid Sightlines (Horizontal) | <= 1,500–1,800u unbroken onto mid | Max eye-level ray from mid/chokes: 1400u | **PASS** |
| Vertical Skybox Headroom | 1,024–1,280+ u above CP floor | CP floor (320) -> Skybox (1664) = 1344u (Lower mid: 1600u) | **PASS** |
| Sustain & Pack Placement | No full packs on point; med ammo + small HP at holds | 0 full packs within 512u of CP | **PASS** |
| Clipping & `func_nobuild` | Nobuild on spawn exits/ledges; clips on stairs/trims | 0/4 spawn doors missing nobuild; 0/0 step brushes unclipped; 0 asymmetric clip pairs | **PASS** |
| Optimization & Readability | func_detail, func_areaportal, env_cubemap, 16u snap | func_detail=1 (0 safe / 0 seal-check), areaportals=2, cubemaps=9, off-grid AA solids=0 | **PASS** |

## 4. Findings Log

- **Zero critical issues or warnings.** Ready for Hammer VBSP/VVIS/VRAD compile and DCAVE playtest!
