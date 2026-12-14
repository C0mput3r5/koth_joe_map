# `koth_playtest_v4` Full Audit & `v5` Lean + Dynamic Innovation Masterplan

**Audited Files:** `src/koth_playtest_v4.vmf` (`371` world solids, `154` `func_detail` solids, `240` entities) & `build/koth_playtest_v4.prt`  
**Goal:** Evolve Joe's map from a giant-scale layout into a **lean, fast, 3-layer (Aerial / Mid-Ground / Underground) DCAVE staple** packed with all-class jump spots, competitive-fair fast-transit mechanics, and random-interval dynamic elements that never block core gameplay.

---

## 1. Full `koth_playtest_v4` Audit — What Works vs. Why It Still Feels "For Giants"

### 1.1 What `v4` Already Solved
- **Zero Compile / Crash Risks:** `0` leaks, `0` `func_areaportal` crashes, `0` zero-area child patches, `0` stuck spawns (`min floor delta = 32.0u`), `0.0u` spawn & pickup symmetry error.
- **Optimization Improvement (`v2` → `v4`):** Converting `143` safe interior angled brushes to `func_detail` cut visleaves from `744` → **`626`** (`-16%`), portals from `1,872` → **`1,637`** (`-13%`), and max portals/leaf from `20` → **`17`**.
- **Ramps, Doors & Logic:** All `44` ramps are walkable (`<= 34.7°`), all `4` spawn doors + visualizers + nobuilds are wired, KOTH respawn wave I/O (`6s / 8s / 4s`) and `resupply_red` (`TeamNum=2`) are fixed, and `gantry_beam` swings cleanly as a true X-axis vertical pendulum (`127u` above CP).

### 1.2 Exact Scale & Dead-Space Diagnosis ("The Giant Problem")
Programmatic analysis of `src/koth_playtest_v4.vmf` shows exactly why the map feels oversized compared to competitive KOTH staples:

| Metric | `koth_playtest_v4` | `koth_product` / `koth_bagel` | Verdict |
|---|---:|---:|---|
| **Total Map Length (X)** | **`11,503 u`** (`[-5856, +5647]`) | `4,600–5,400 u` | **2.2× too long** |
| **Total Map Width (Y)** | **`5,136 u`** (`[-2560, +2576]`) | `2,200–2,800 u` | **2.0× too wide** |
| **Spawn Door → CP (XY / Path)** | `4,647 u` / `~5,204 u` | `2,800–3,250 u` / `~3,500 u` | **+1,700 u dead travel** |
| **Rollout Times (Scout / Medic / Heavy)** | `13.0s` / `16.3s` / `22.6s` | `9–10s` / `11–12s` / `15–16s` | **4–7s too slow** |
| **CP Ceiling Clearance (`Z=320` → `1408`)** | `1,088 u` | `1,280–1,400+ u` | **Raise skybox +256u to `Z=1664`** |

**Where the Dead Space Lives (by X-Band):**
- `RED Spawn/Outer (-5856 .. -3500)`: Only `26` structural solids spread across **`2,356 u`**!
- `BLU Spawn/Outer (+3500 .. +5647)`: Only `24` structural solids spread across **`2,147 u`**!
- `Mid Arena (-1500 .. +1500)`: `147` solids — **this is where the actual fun is concentrated**, while `~4,500 u` of the map is empty outer-yard runway.

### 1.3 How to Make `v5` Lean (Recommended Hybrid Plan)
Instead of throwing away Joe's 45° courtyards, combine two surgical moves:
1. **Pull Spawn Rooms Forward (`~1,000–1,200 u` closer to Mid):** Turn the outer dead runway behind `X = ±3600` into scenic 3D-skybox/backdrop space, shrinking total map length from `11,500 u` → **`~7,600 u`** (spawn door → CP drops to **`~3,400 u`**).
2. **Add Dynamic Rollout Boost Pads (Section 3.1):** Cuts Scout/Medic/Heavy rollout by another `2–3s` without cramping the 45° courtyard fights!
3. **Raise Top Skybox (`Z = 1408` → `Z = 1664`):** Gives **`1,344 u`** vertical headroom above the CP for true aerial bombing.

---

## 2. Three-Layer Playstyle Architecture (Aerial + Mid-Ground + Underground)

```mermaid
flowchart TB
    subgraph L1["LAYER 1: AERIAL SKY-GAME (Z = 544 .. 1664)"]
        A1["Pendulum Gantry (Z=448..896)\nX-axis vertical swing"]
        A2["Overhead Crane Trolleys (Z=672..736)\nRandom-interval aerial jump perches"]
        A3["Upper Yard Parapets & Catwalks (Z=544..640)"]
    end

    subgraph L2["LAYER 2: MID-GROUND BRAWLERS (Z = 320 .. 448)"]
        M1["Elevated CP Platform (0,0,320)"]
        M2["64-96u Jumpable Cover Walls + 48u Parkour Steps"]
        M3["See-Through Grate Fences (metalgrate011a)\nReadable fights, zero blind corners"]
    end

    subgraph L3["LAYER 3: SIMPLE UNDERGROUND PASSTHROUGH (Z = 64 .. 288)"]
        U1["Bright X-Shaped Underpass Tunnel (256u+ wide)"]
        U2["2 Walkable Ramps (<=30 deg) + Small HP/Ammo"]
        U3["2 Pneumatic Steam Jump Vents\nLaunches straight up to Mid Flanks (Z=320+)"]
    end

    L3 -- "Steam Jump Vents / Ramps" --> L2
    L2 -- "Rocket/Sticky/Double-Jump & Boost Pads" --> L1
    L1 -- "High Bombs / Drop-downs" --> L2
```

### Layer-by-Layer Design Spec
1. **Aerial Layer (`Z = 544..1664`):**
   - Skybox raised to `Z = 1664` (`+256 u` over `v4`) so Soldiers & Demos can bomb over the `Z = 896` Pendulum pivot without hitting their heads on the skybox.
   - Add two narrow **`64u`-wide steel catwalk ribs** flanking mid at `Z = 544` (accessible via explosive jumps, Scout double-jumps off `Z = 432` crates, or the Underground Steam Vents).
2. **Mid-Ground Layer (`Z = 320..448`):**
   - Keep mid open and punchy: all interior cover walls capped at **`64u` (crouch-jumpable by every class)** or **`96u` (stepped with a `48u` crate/ledge)**.
   - Use **see-through `metal/metalgrate011a` screens** for sightline framing so players always read enemy pushes instead of bumping into blind corridors.
3. **Simple Underground Passthrough (`Z = 64..288`):**
   - Keep it **clean, fast, and impossible to get lost in**: a wide (`256u–320u`), well-lit straight passthrough directly beneath the CP connecting RED lower flank ↔ BLU lower flank, with:
     - **2 gentle ramps (`<= 30°`)** back up to mid ground.
     - **2 Pneumatic Steam Jump Vents** (one per side, 180° symmetric) that pop flankers straight up onto the mid-ground flank balcony!
     - **Small Health + Small Ammo** tucked in side alcoves (no full health kit under CP).

---

## 3. All-Class Fun Jump Spots (Exact Hammer Unit Heights)

Every class should feel rewarded for knowing the map's movement tech:

| Class / Mobility Tier | Exact Jump Height | Signature Jump Spots to Add in `v5` |
|---|---|---|
| **All Classes (Crouch-Jump)** | **`48u–64u`** | Stacked `48u` → `96u` crate-to-parapet parkour chains onto every lowered mid divider wall (`Z=320 → 368 → 416`), letting Medics, Pyros, Spies, and Heavies claim high ground without ramps. |
| **Scout (Double-Jump / Winger)** | **`112u–144u`** | Chained mid-flank crates (`Z=320 → 432 → 544` balcony) + **Pendulum Jump**: double-jump off the `Z=416` mid cover onto the `Z=448` bottom ledge of the swinging Pendulum Gantry as it sweeps past! |
| **Soldier & Demoman** | **`256u–512u+`** | Smooth `28°` yard skip-ramps (`func_detail` + `playerclip`) for speed-pogo rollouts; high `Z=672` moving crane trolleys as temporary sniper-proof bombing perches. |
| **Demoknight (Trimping) & Medic (Surfing)** | **`28°–33°` slopes** | Cleanly clipped angled flank wedges along the outer mid edges designed specifically for Demoknight trimps across mid and Medic explosive-surf escapes onto the `Z=544` balcony. |
| **Pyro (Detonator / Thruster) & Spy** | **`128u–192u`** | Underground Steam Vent → silent drop-down behind enemy mid-bridge holders, plus `128u` grate-top ledges for Spy trickstab/decloak plays (all high ledges protected by `func_nobuild`). |

---

## 4. Never-Before-Seen Competitive Fast-Transit Mechanics (100% Symmetric & Legal in TF2)

### Innovation A: **Comeback-Linked "Momentum Boost Strips" (`trigger_push` / `func_conveyor`)**
- **What it is:** Embedded glowing floor conveyor/pneumatic boost strips (`128u wide × 512u long`) in each team's yard rollout lane (`trigger_push` horizontal `speed = 340`, `spawnflags = 1` Clients only, paired with scrolling chevron overlays + subtle turbine hum).
- **Why it's never been done in comp KOTH:** Wire each team's boost strip to `trigger_capture_area`:
  - **Neutral (round start):** Both teams' boost strips are **ON** → fast, explosive opening mid-fight (Medic/Heavy/Scout arrive 2–3s faster).
  - **RED captures CP (`OnCapTeam1`):** RED's boost strip **turns OFF** (`Disable`), BLU's stays **ON** (`Enable`) — giving the **attacking team faster rollouts** while the holding team walks normally!
  - **BLU captures CP (`OnCapTeam2`):** Flips instantly (BLU OFF, RED ON).
- **Competitive Genius:** It acts as a **physical, skill-interactive anti-snowball mechanic** alongside respawn waves — slow classes (Heavy, Medic, Engi) feel way more fun to play on KOTH, and Soldiers/Demos can bunnyhop/rocket-jump off the boost strip for crazy rollout speed!

### Innovation B: **Pneumatic Steam Jump Vents (Underground → Mid-Flank Launchers)**
- **What it is:** Twin 180°-symmetric floor grates in the Underground Passthrough (`Z=64`) with a vertical `trigger_push` (`pushdir = "-90 0 0"`, `speed = 680`, `1.2s` cooldown via `logic_relay` or continuous smooth updraft) + `info_particle_system` steam burst + loud audible hiss (`ambient_generic`).
- **Why it works in Comp & Pubs:**
  - Turns the underground passthrough into a high-tempo **vertical flank launcher** (any class can rocket up from `Z=64` to the `Z=320` mid flank or `Z=448` ledge!).
  - **100% Fair Counterplay:** Predictable parabolic arc (rewarding Soldier/Demo airshots & Sniper flicks) and unmistakable steam audio cue so defenders are never unfairly backstabbed in silence.
  - Enclosed by `func_nobuild` at the exit rim so Engineers can't trap vents with unkillable sentries.

---

## 5. Dynamic "Living Map" — Random-Interval Moving Elements (Zero Gameplay Blocking)

All dynamic props/brushes below use **`logic_timer` (`UseRandomTime = 1`) → `logic_case` (`PickRandom`)**, always run in **exact 180° rotational symmetry** (one trigger moves both RED and BLU twins simultaneously!), have **`dmg = 0`** (zero unfair crush deaths), and **never block main walking paths**:

| # | Dynamic Feature | Source Entity Setup | Random Interval | Gameplay Role (Non-Blocking) |
|---|---|---|---|---|
| **1** | **Overhead Pendulum Gantry (`gantry_beam`)** *(in `v4`)* | `func_door_rotating` (`spawnflag 64` X-axis) + `logic_timer` (`12–25s`) | Random speed shift (`20°/s` ↔ `30°/s`) or `2s` apex pause | Sweeps upper-mid sniper lanes & offers a moving aerial jump perch (`127u` above CP). |
| **2** | **Sliding Overhead Crane Trolleys** | Twin `func_movelinear` beams at `Z = 672..736` (`speed = 90`, `dmg = 0`) | Random `10–24s` glide across aerial rails | Shifting **aerial cover & rocket-jump perches** high above combat (`352u` above CP — never touches ground). |
| **3** | **Pop-Up Mid Blast Fins (Crouch Cover)** | Twin `func_movelinear` `64u`-tall low shields along mid bridge outer edges + `2s` warning beep/light | Random `15–30s` cycle (stays up `10s`, retracts flush into floor) | Temporarily creates `64u` jumpable crouch-cover on mid; retracts flush so main lanes are never blocked. |
| **4** | **Underground Exhaust Turbines** | `func_rotating` fan blades safely sealed behind `metalgrate011a` grates | Random `8–18s` rev-up bursts (audio + particle steam) | Pure atmosphere & visual motion in the underground passthrough; zero collision with players. |
| **5** | **High-Altitude Overhead Monorail Carts** | `func_tracktrain` on `Z = 960` perimeter sky-rails | Random `20–45s` pass-through | Unforgettable industrial visual spectacle & map identity with zero interference on combat. |

---

## 6. Recommended Next Implementation Order (for `v5`)

1. **Wait for Joe's `v4` Playtest Notes** (confirm spawns, doors, ramps, jumpable walls, grates, and pendulum feel in live TF2).
2. **Phase 1 (`v5a` — Lean & Fast):** Raise skybox to `Z = 1664`, add the **Comeback-Linked Momentum Boost Strips** in both yards, and add the **2 Underground Pneumatic Steam Jump Vents**.
3. **Phase 2 (`v5b` — Parkour & Living Map):** Add the `48u → 96u` all-class parkour crate chains, the **Sliding Overhead Crane Trolleys** (`Z = 672`), and the **Pop-Up 64u Blast Fins** driven by `logic_timer` (`UseRandomTime=1`).
4. **Phase 3 (`v5c` — Trim Outer Dead Space):** If Joe agrees after playtesting with Boost Strips, pull the spawn rooms inward by `~1,000 u` to make the physical map footprint as lean as `koth_product` / `koth_bagel`.
