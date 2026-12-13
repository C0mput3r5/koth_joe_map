# Competitive KOTH Benchmark & Redesign Blueprint: `koth_playtest_v3`

**Target Server & Modes:** DCAVE Staple Map — Competitive 6s, Highlander (9v9), and 12v12 Pubs  
**Lineage:** `koth_hallowed_ground` → `koth_playtest_v2` → **`koth_playtest_v3`**  
**Grid Standard:** Strict `16`-unit Hammer alignment, exact `180°` rotational symmetry around `cp_koth (0, 0)` (`<= 0.0u` error).

---

## 1. Competitive & Pub KOTH Benchmark Matrix

Before redesigning `koth_playtest_v2`, we benchmarked the defining features of the most successful competitive and pub TF2 KOTH maps to extract what works best across 6s, Highlander, and 12v12.

| Map | Symmetry | Rollout Feel (Sol/Demo / Scout-Med) | Mid Archetype & Verticality | Sightline Control | Health / Ammo Economy | Best Feature to Adopt |
|---|---|---|---|---|---|---|
| **`koth_product`** *(Viaduct Pro)* | Mirror | Very fast (6–7s / 9–10s) | Central point + Cliff + China side house + concrete connector | Long sniper lanes across Cliff/China (dominant HL Sniper) | Scarce on point; 4× Med HP + 5× Med Ammo in side rooms/flanks | **Contested side-house ("China")** with medium health/ammo driving mid control |
| **`koth_bagel`** | Rotational | Crisp (6–8s / 9–11s) | Elevated central "battery" point with wrap-around lower ground | Strong cover (boilers/crates) breaks oppressive sniper angles | Generous Med HP in side loops; zero full packs on point | **Elevated central CP with wrap-around lower counter-routes** |
| **`koth_ashville`** *(Coalplant)* | Mirror | Compact (6–7s / 9–10s) | Multi-level industrial rooms, roof high-ground, tight chokes | Shipping containers & overhangs cap sniper lanes ~1,400–1,600u | Aggressive flank-building packs; low on-point sustain | **Roof/balcony high-ground counterplay & staggered sightline blockers** |
| **`koth_clearcut`** | Rotational | Smooth (6–8s / 9–11s) | Open mid with clean jump-friendly geometry & side flank buildings | Terrain + architecture break cross-mid lanes without feeling cramped | Balanced flank packs near chokes | **Jump-friendly 45°/clean rollout geometry with zero snag trims** |
| **`koth_lakeside`** | Mirror | Medium (7–8s / 10–11s) | Temple centerpiece + deep flank pools + under-point health pit | Open mid tempered by central pillars & bathhouse flank | Classic pool/underpass sustain; strong Engi/Sniper anchors | **Playable under-point rotation** (minus the oppressive full-pack turtle) |
| **`koth_highpass`** | Rotational | Medium (7–8s / 10–12s) | Multi-tiered bridge CP + underpass + upper dropdowns | Staggered industrial walls & bridge supports | Spread across upper/lower flanks | **Two-tier bridge CP + underpass verticality** |
| **`koth_warmtic` / `koth_cascade`** | Rotational | Balanced (6–8s / 9–11s) | 3-lane yard → mid with indoor fight rooms & fluid momentum | Controlled mid sightlines with dedicated flank tunnels | Medium ammo + small HP at forward holds | **3 distinct yard exits preventing 12v12 single-choke stalemates** |
| **`koth_playtest_v2`** *(Current)* | Rotational *(broken: 164u shift)* | Too long for Scout/Med (`13.0s / 16.3s`) | Elevated CP (`Z=320`) + underpass (`Z=48`) + 45° courtyards | Choke rays reach `2,319u` (FAIL) | Full HP directly under CP (`0u` XY); 4 asymmetric pairs | **Keep:** 2-tier CP + underpass & 45° courtyard identity. **Fix:** Compress rollout, break sightlines, fix I/O & symmetry |

### Key Takeaways Synthesized for `koth_playtest_v3`
1. **Compress Spawn-to-Mid Rollout (`~4,650u` → `3,264u` XY / `~3,656u` path):** Hits the exact golden competitive window — **Soldier/Demo `6.3–7.6s`**, **Scout `9.1s`**, **Medic `11.4s`** — eliminating the sluggish `v2` walkback while preventing spawn-camp stalemates.
2. **True 3-Lane Yard → Mid Flow (Bagel + Cascade + Product):** Every team exits their 45° courtyard into three distinct vectors:
   - **Main Bridge Lane (Center):** Direct push toward the elevated CP (`Z=320`) with staggered industrial sightline baffles (`<= 1,500u` max unobstructed sightline).
   - **Flank House / "China" (Outer +Y / -Y):** Two-story interior/balcony structure with a `func_areaportal` choke, holding **Medium Ammo + Small Health** for forward holds, plus a deep rear flank alcove with the team's **Full Ammo** and **Medium Health**.
   - **Underpass / Lower Mid (`Z=64`):** Playable sunken arena beneath the CP platform with wide ramps up to mid and side flanks — **no full health pack on the point** (replaced by twin symmetric **Small Health** kits in the lower flank pockets and **Medium Health** in the side houses).
3. **High-Bomb Headroom (`1,344u` above CP):** Raised the top skybox ceiling to `Z = 1664` (`1,344u` above CP `Z=320`, `1,600u` above lower mid `Z=64`), surpassing the `1,280u` competitive ideal for Soldier/Demo high bombs.
4. **Strict Anti-Snowball KOTH Logic:** Fixed all broken `v2` respawn wave I/O — `logic_auto` sets both teams to `6s` at round start (`param="6"`, `delay="0"`), and `trigger_capture_area` sets **Holder = `8s`**, **Attacker = `4s`** for **both** RED (`OnCapTeam1`) and BLU (`OnCapTeam2`).

---

## 2. Signature Innovation: The Twin-Arm Counterweight Swinging Gantry ("The Pendulum Gantry")

To give Joe's map a **never-before-seen, unforgettable DCAVE centerpiece** that remains **100% competitively fair** in 6s, Highlander, and 12v12:

### Concept & Competitive Fairness Guarantee
- Suspended directly over the control point on a central industrial pivot at **`(0, 0, 528)`** (`208u` above the CP floor `Z=320`), a **Twin-Arm Counterweight Gantry Beam** (`768u` total span: two identical `384u` opposing arms extending from `(0, 0)`) oscillates smoothly back and forth through a `90°` arc (`-45°` to `+45°`) at a calm, readable **`18°/sec`** (`5s` per sweep).
- **Zero Timing Asymmetry:** Because both opposing arms are rigidly linked in exact **180° rotational symmetry** around `(0, 0)`, at *every single server tick*, whatever cover, jump perch, or sightline break Arm A provides to RED, Arm B provides the exact mirrored equivalent to BLU.

### Gameplay Functions
1. **Dynamic Anti-Sniper Sightline Sweeper:** Hanging counterweight baffles (`Z = 416..512`) at each arm tip periodically sweep across upper-mid sniper lanes — punishing passive hard-scoping while rewarding timed peeks and team coordination.
2. **High-Skill Jump Perch & Bomb Launchpad:** Soldiers, Demos, and Double-Jumping Scouts can jump onto the `Z = 544` upper gantry deck (`224u` above CP) for a brief moving high-ground angle over the point or to chain a surf-bomb onto enemy Medics.
3. **Zero Cheese / Zero Jank:**
   - Built on **`func_door_rotating`** (the TF2 multiplayer gold standard for solid walkable moving brushes — avoids `func_pendulum` client-prediction sliding/jitter).
   - Configured with `dmg = 0` (never randomly crushes players), `forceclosed = 1`, `wait = -1`, `speed = 18`, `distance = 90`, self-looping via `OnFullyOpen -> !self -> Close` and `OnFullyClosed -> !self -> Open`, kicked off by `logic_auto -> OnMultiNewRound -> gantry_beam -> Open`.
   - Covered by a **`func_nobuild`** sweep volume (`Z = 496..640`) so Engineers cannot build unkillable floating sentries on the beam.

---

## 3. Spatial Architecture & Lane Flow (`koth_playtest_v3`)

```mermaid
flowchart LR
    RS["RED Spawn\n(-3008, 896, 384)\n16 Spawns + Resupply"] --> RC["RED 45° Courtyard\n(-2688..-1920)"]
    RC --> RL1["RED Main Bridge\n(Choke + Sightline Baffle)"]
    RC --> RL2["RED Flank House\n(Areaportal + Balcony\nSmall HP + Med Ammo)"]
    RC --> RL3["RED Lower Tunnel\n(Ramp to Z=64 Underpass)"]

    RL1 --> CP["ELEVATED CP (0,0,320)\n+ Twin-Arm Swinging Gantry\n(Pivot 0,0,528)"]
    RL2 --> CP
    RL3 --> UND["Playable Underpass (Z=64)\n(No Full Pack on Point)"]
    UND --> CP

    CP --> BL1["BLU Main Bridge\n(Choke + Sightline Baffle)"]
    CP --> BL2["BLU Flank House\n(Areaportal + Balcony\nSmall HP + Med Ammo)"]
    UND --> BL3["BLU Lower Tunnel\n(Ramp to Z=64 Underpass)"]

    BL1 --> BC["BLU 45° Courtyard\n(1920..2688)"]
    BL2 --> BC
    BL3 --> BC
    BC --> BS["BLU Spawn\n(3008, -896, 384)\n16 Spawns + Resupply"]
```

### Exact 16-Unit Coordinate Spec (`src/koth_playtest_v3.vmf`)

| Zone / Element | RED Side Coordinates | BLU Side Coordinates (Exact 180° Mirror) | Notes |
|---|---|---|---|
| **World Shell** | `X = [-3328, +3328]`, `Y = [-1792, +1792]` | Same | Top playable skybox `Z = 1664`; outer shell `Z = [-64, 1792]` |
| **Control Point (`cp_koth`)** | Center `(0, 0, 320)` | Same | Platform `384x384` (`Z=288..320`); cap trigger `288x288x224` (`Z=320..544`) |
| **Swinging Gantry (`gantry_beam`)** | Pivot `(0, 0, 528)`, span `768u` | Same (twin symmetric arms) | `func_door_rotating` (`speed=18`, `distance=90`, `dmg=0`) + `func_nobuild` |
| **Respawn Rooms** | `X=[-3200, -2816]`, `Y=[512, 1280]`, `Z=[384, 640]` | `X=[2816, 3200]`, `Y=[-1280, -512]`, `Z=[384, 640]` | 16 spawns each (`4x4` grid on 16u snap), `TeamNum=2/3` `func_regenerate` |
| **Spawn Doors (`func_door` + Visualizer + `func_nobuild`)** | `(-2816, 704, 448)` & `(-2816, 1088, 448)` | `(2816, -704, 448)` & `(2816, -1088, 448)` | Nearest door XY to CP = `2,903u`; outer door = `3,019u` (calibrated to hit rollout targets) |
| **45° Angled Courtyard Walls** | Outer diagonal bevel walls at `X=-2816..-2176` | Exact 180° mirror at `X=2176..2816` | Structural sealing shell outside; interior 45° trim/ramps in `func_detail` |
| **Sightline Baffle Pillars** | `(-768, 384)` & `(-1280, -320)` (`Z=64..640`) | `(768, -384)` & `(1280, 320)` (`Z=64..640`) | Caps all upper-mid & choke horizontal sightlines `<= 1,500u` |
| **Flank House ("China") + `func_areaportal`** | `X=[-1024, -512]`, `Y=[512, 1152]` | `X=[512, 1024]`, `Y=[-1152, -512]` | Contains `func_areaportal` in doorway + forward-hold Small HP & Med Ammo |
| **Lower Mid Underpass** | `X=[-768, 768]`, `Y=[-768, 768]`, floor `Z=64` | Same | Wide ramps (`func_detail` + `TOOLS/TOOLSPLAYERCLIP`) connecting `Z=64 -> Z=320` |

### Pickup Economy (`14` Total Pickups — Zero Full Packs on CP)

| Role | Pickup | RED Side `(X, Y, Z)` | BLU Side `(X, Y, Z)` | Dist to CP |
|---|---|---|---|---:|
| **Forward Hold (Flank House)** | `item_healthkit_small` | `(-768, 832, 320)` | `(768, -832, 320)` | `1,132u` |
| **Forward Hold (Flank House)** | `item_ammopack_medium` | `(-768, 704, 320)` | `(768, -704, 320)` | `1,042u` |
| **Lower Mid Flank Pocket** | `item_healthkit_small` | `(-448, -448, 64)` | `(448, 448, 64)` | `634u` |
| **Lower Mid Flank Pocket** | `item_ammopack_small` | `(-576, -448, 64)` | `(576, 448, 64)` | `730u` |
| **Mid-Yard Connector** | `item_healthkit_medium` | `(-1408, 384, 320)` | `(1408, -384, 320)` | `1,459u` |
| **Mid-Yard Connector** | `item_ammopack_medium` | `(-1408, 256, 320)` | `(1408, -256, 320)` | `1,431u` |
| **Deep Flank (Off-Point)** | `item_ammopack_full` | `(-1792, -768, 320)` | `(1792, 768, 320)` | `1,950u` |

---

## 4. Optimization, Lighting & Artpass Checklist

- **Zero Leaking `func_detail`:** All outer sealing walls/floor/skybox are axis-aligned `world` solids (100% leak-proof); all interior ramps, 45° courtyard bevels, steps, and architectural trims are cleanly grouped into **`func_detail`**.
- **Vis Control:** `func_areaportal` entities placed inside both Flank House doorways and both Spawn Room exits.
- **Lighting & Reflections:**
  - `light_environment` (`sky_hydro_01`, warm sun `244 215 193 750`, cool ambient `156 178 255 250`, `pitch=-37`, `SunSpreadAngle=2`).
  - `env_tonemap_controller` driven by `logic_auto` (`SetAutoExposureMin 0.5`, `SetAutoExposureMax 1.5`, `SetBloomScale 0.3`).
  - `shadow_control` matching sun angles (`0 51 0`, `distance=75`).
  - `env_cubemap` grid (9 cubemaps covering CP, underpass, flank houses, yards, and spawns).
- **Hammer Compile Steps for Playtesting `src/koth_playtest_v3.vmf`:**
  1. Open `src/koth_playtest_v3.vmf` in Hammer++ / Source SDK Hammer.
  2. Run `VBSP + VVIS + VRAD (HDR)` compile (`F9`) — verify `0` leaks and fast VVIS time.
  3. Launch TF2 (`map koth_playtest_v3`), run `buildcubemaps`, and verify the Twin-Arm Swinging Gantry oscillates smoothly at `(0, 0, 528)` and respawn waves shift to `8s` (holder) / `4s` (attacker) on capture.
