# Deep REA Study & Human-Experience Design Bible for `koth_joe_map`

**Empirical Corpus:** 48 installed official & community TF2 KOTH `.bsp` maps reverse-engineered via [scripts/rea_koth_corpus.py](file:///c:/tf2_dev/koth_joe_map/scripts/rea_koth_corpus.py) (raw data in [reports/koth_corpus_rea.json](file:///c:/tf2_dev/koth_joe_map/reports/koth_corpus_rea.json)), combined with level-design psychology from TF2Maps.net and competitive 6s/Highlander/12v12 staples.

---

## 1. Hard Empirical Data: Reverse-Engineering 48 Real TF2 KOTH Maps

By parsing `LUMP_ENTITIES` (lump 0) and `LUMP_MODELS` (lump 14) across **36 core non-event official & community KOTH maps** (`viaduct`, `lakeside`, `harvest`, `highpass`, `king`, `brazil`, `suijin`, `sawmill`, `nucleus`, `badlands`, `cascade`, `lazarus`, `sharkbay`, `probed`, `rotunda`, `megalo`, etc.), here is the exact mathematical signature of a beloved TF2 KOTH map vs. `koth_playtest_v4`:

| Empirical Metric | TF2 KOTH p25 | **TF2 KOTH Median** | TF2 KOTH p75 | **`koth_playtest_v4`** | Diagnosis |
|---|---:|---:|---:|---:|---|
| **Avg Spawn → CP (XY)** | `3,152 u` | **`3,678 u`** | `3,960 u` | **`5,258 u`** | **+43% too long** (`+1,580 u` above median!) |
| **Min Spawn → CP (XY)** | `3,009 u` | **`3,468 u`** | `3,766 u` | **`5,005 u`** | **2.2× longer than `koth_harvest` (`2,288 u`)** |
| **Total Health Kits** | `8` | **`11`** | `14` | **`7` (`4S/3M/0F`)** | **Below p25** on a 43% larger map (feels dry!) |
| **Total Ammo Packs** | `8` | **`9.5`** | `12` | **`6` (`0S/4M/2F`)** | **Below p25**; needs more Small/Medium mid sustain |
| **Pickup Vertical Z Spread** | `224 u` | **`326.5 u`** | `448 u` | `256 u` | Good baseline; ideal for 3-layer verticality |
| **`env_soundscape` Entities** | `3` | **`8–48`** *(modern: `48–80`)* | `62` | **`0`** | **Completely silent atmosphere** |
| **Dynamic / Moving Entities** | `0` | **`6–24`** *(in `probed`/`rotunda`/`megalo`)* | `16` | **`1`** (`gantry_beam`) | Huge room for non-blocking living-world motion |

### Spotlight Reverse-Engineered Maps

| Map | Spawn → CP | Health Kits | Ammo Packs | `trigger_push` | `func_door_rotating` | `func_tracktrain` | Random Timers | Soundscapes | Human-Fun Secret |
|---|---:|---|---|---|---|---:|---:|---:|---|
| `koth_harvest_final` | `2,288 u` | `4S/4M/0F` | `0S/8M/0F` | 0 | 0 | 0 | 0 | 2 | Instant action + iconic jumpable barn roofs |
| `koth_nucleus` | `2,476 u` | `2S/2M/0F` | `2S/5M/0F` | 0 | 0 | 0 | 0 | 6 | 360° ring verticality + dramatic center pit |
| `koth_suijin` | `2,726 u` | `2S/5M/0F` | `4S/7M/1F` | 0 | 0 | 0 | 0 | 3 | Multi-level roofs + unforgettable shrine silhouette |
| `koth_king` | `3,290 u` | `6S/4M/0F` | `8S/2M/2F` | 0 | 0 | 0 | 0 | 4 | Dense side-room packs + tight 3-lane brawl |
| `koth_sawmill` | `3,393 u` | `2S/4M/0F` | `2S/2M/2F` | 0 | 0 | 0 | 0 | 4 | Moving saw hazards (`func_movelinear`) + roof drops |
| `koth_lazarus` | `3,587 u` | `6S/9M/0F` | `8S/6M/2F` | 0 | 0 | 0 | 0 | 62 | Rich flank sustain + end-of-round Fountain payoff |
| `koth_highpass` | `3,738 u` | `4S/5M/0F` | `4S/6M/0F` | 0 | 0 | 0 | 0 | 8 | Crisp mid sightline breaks + fast flank rotations |
| `koth_probed` | `3,863 u` | `4S/5M/0F` | `5S/3M/1F` | **16** | **9** | **4** | **24** | **48** | `trigger_push` tractor beams + 24 random timers! |
| `koth_rotunda` | `3,896 u` | `2S/12M/0F` | `4S/10M/0F` | **6** | **1** | **12** | **1** | **12** | Constant visual motion (`12` trains) + generous Med HP |
| **`koth_playtest_v4`** | **`5,258 u`** | **`4S/3M/0F`** | **`0S/4M/2F`** | **0** | **1** | **0** | **0** | **0** | Solid vertical pendulum — now needs scale, sustain & life! |

---

## 2. The Psychology of a "Fun Human Experience" in TF2

Technical symmetry alone doesn't make players vote for a map at 2 AM on DCAVE. The most beloved TF2 maps all nail five **human-psychology loops**:

1. **Zero "Dead Air" (The 10-Second Rule):** Walking for 16–22 seconds without seeing an enemy or hitting a fun jump feels like a chore. The sweet spot is **`2,800–3,500 u`** (or a fun speed/jump mechanic that makes the rollout itself a mini-game).
2. **Micro-Playgrounds for Every Class:** Players stay in love with a map when *their* class has a secret trick — a `48u → 96u` crate climb for Heavy/Medic, a `120u` double-jump shortcut for Scout, a clean `30°` trimp ramp for Demoknight, a surf escape for Medic, and a high aerial perch for Soldier/Demo.
3. **See the Fight Before You're In It:** Tall blind walls cause frustration ("I walked through a narrow passage and got instantly crit-rocketed"). Low `64u–96u` jumpable cover + see-through `metalgrate011a` fences let humans *read* the battlefield and make smart, heroic decisions.
4. **Dynamic Surprise Without Cheap Deaths:** Players LOVE a world that feels alive (moving cranes, steam vents, swinging beams, distant trains) **as long as** every dynamic mechanic has an **audible/visual cue**, **`dmg = 0` (never randomly crushes you)**, and **never blocks a main walking lane**.
5. **"Did You Just See That?!" Moments:** Maps become server legends when they create stories (*"I rode the steam vent out of underpass and airshot a Soldier off the swinging pendulum!"*).

---

## 3. My Top 7 Recommendations for `koth_playtest_v5` (Ranked by Fun Impact)

### Recommendation #1 — **Make It Lean (`5,258 u` → `3,200–3,500 u`) + Comeback-Linked "Momentum Boost Strips"**
- **Physical Trim:** Pull both spawn rooms forward `~1,200 u` (repurposing the empty outer runway beyond `X = ±3600` as scenic backdrop), landing right in the `koth_king` / `koth_sawmill` / `koth_lazarus` golden window (`3,200–3,500 u`).
- **Comp-Legal Innovation Never Seen Before:** Embed a glowing `128u × 512u` **Momentum Boost Strip** (`trigger_push`, `spawnflags="1"` Clients only, `speed="360"`, horizontal `pushdir` toward mid, with scrolling floor chevron overlays + turbine whoosh) in each team's yard rollout lane:
  - **Neutral (start of round):** Both strips **ON** → fast, exhilarating opening mid-fight.
  - **When RED caps (`OnCapTeam1`):** RED's strip **Disables**, BLU's **Enables** (and flips on `OnCapTeam2`).
  - **Why humans love it:** Slow classes (Medic, Heavy, Engineer) stop feeling like they're jogging through mud, Soldiers/Demos can bunnyhop/rocket-jump off the strip for insane momentum, and it acts as a **tactile, interactive anti-snowball mechanic**!

### Recommendation #2 — **Simple Underground Passthrough + Twin Pneumatic Steam Jump Vents**
- **Keep Underground Simple & Bright:** A clean, wide (`256u–320u`), well-lit X-shaped passthrough directly beneath the CP (`Z=64..288`) with 2 gentle `<= 30°` exit ramps. No maze, no dark dead-ends.
- **Add Twin Pneumatic Steam Jump Vents** (proven in `koth_probed` with `trigger_push` `spawnflags="1"`):
  - Two 180°-symmetric floor grates in the underpass with vertical `trigger_push` (`pushdir="-90 0 0"`, `speed="680"`) + `info_particle_system` steam burst + loud `ambient_generic` hiss.
  - Launches *any* class straight up out of the underground passthrough onto the `Z=320` mid flank or `Z=448` ledge!
  - **Fair & Fun:** Predictable arc (rewarding airshots!), audible hiss (no silent cheap backstabs), and `func_nobuild` on the exit rim.

### Recommendation #3 — **Upgrade Sustain to the Official TF2 Median (`10` Health Kits, `10` Ammo Packs)**
- `v4` currently has only `7` health kits (below the 25th percentile of all TF2 KOTH maps).
- Upgrade to **`4 Small + 6 Medium Health (0 Full)`** and **`4 Small + 6 Medium Ammo (0 Full)`** spread across all 3 vertical tiers (`Z = 64` underpass pockets, `Z = 320` mid flanks, `Z = 416–544` upper holds) — matching the exact sustain feel of `koth_highpass`, `koth_king`, and `koth_rotunda`.

### Recommendation #4 — **Build an All-Class Movement Playground (3-Tier Parkour)**
- **Raise Skybox `+256 u` (`Z = 1408` → `Z = 1664`):** Gives **`1,344 u`** aerial clearance above the CP so Soldiers/Demos never bonk the ceiling when bombing over the `Z = 896` Pendulum pivot.
- **All-Class `48u → 96u` Crate Parkour:** Place `48u`-tall wooden/metal crates beside lowered `96u` mid cover walls so **every class** (Medic, Pyro, Spy, Heavy, Sniper) can crouch-jump onto mid cover in 2 hops.
- **Scout `112u–128u` Chains & Pendulum Perch:** Add `Z = 432` stepping ledges near mid so Scouts can double-jump directly onto the `Z = 448` bottom ledge of the swinging Pendulum Gantry or up to `Z = 544` flanking catwalks.
- **Demoknight Trimp & Medic Surf Ramps:** Smoothly clipped `28°–32°` angled flank wedges along the outer mid edges.

### Recommendation #5 — **Random-Interval "Living World" Dynamic Layer (`logic_timer` `UseRandomTime=1`, `dmg=0`)**
Inspired directly by `koth_probed`'s `24` random timers (`lowerrandombound="7"`, `upperrandombound="15"`) and `koth_rotunda`'s `12` moving trains — **all 180° symmetric, zero crush damage, never blocking ground lanes:**
1. **Sliding Overhead Crane Trolleys (`func_movelinear` at `Z = 672..736`):** Randomly glides across high aerial rails every `10–24s` — creates shifting **aerial bombing cover & rocket-jump perches** `352u` above the CP floor.
2. **Pop-Up `64u` Mid Blast Fins (`func_movelinear`):** Two low `64u` jumpable blast shields along the outer mid bridge edges that rise for `10s` on a random `15–30s` interval (preceded by a `2s` warning beep + yellow light), then retract completely flush into the floor.
3. **Swinging Pendulum Rhythm Variation:** Add a `logic_timer` (`15–30s`) that occasionally toggles `gantry_beam` between `SetSpeed 20` and `SetSpeed 30` for subtle, readable organic rhythm.
4. **Atmosphere-Only Background Motion:** Rotating industrial exhaust turbines (`func_rotating` sealed safely behind `metalgrate011a` grates in the underpass) + distant high-altitude overhead monorail carts (`func_tracktrain` at `Z = 960`).

### Recommendation #6 — **Add Real Valve Soundscapes (`env_soundscape`)**
Right now `koth_playtest_v4` has **`0` soundscapes** (compared to `48–80` in `probed`, `lazarus`, `brazil`, `cascade`). Adding just **4 zone soundscapes** transforms the human feel overnight:
- **Spawn Rooms:** `warehouse.inside_spawn_foyer`
- **45° Courtyards:** `Granary.Outside`
- **Mid Arena:** Industrial wind + subtle mechanical hum around the Pendulum pivot
- **Underground Passthrough:** `Granary.Inside` (echoing chamber) + periodic steam vent hiss

### Recommendation #7 — **End-of-Round Celebration Payoff (The `koth_lazarus` Effect)**
Wire `team_control_point_master` (`OnWonByTeam1` / `OnWonByTeam2`) to trigger a **5-second victory spectacle** over mid: `gantry_beam` shifts into celebratory overdrive (`SetSpeed 60`), team-colored `point_spotlight` beams / `env_spark` showers fire from the overhead pivot, and a steam-vent celebration burst erupts — giving every match a memorable DCAVE signature ending!

---

## 4. Suggested `v5` Prototyping Roadmap
Once Joe finishes his `v4` playtest:
1. **Quick Win Pass (`v5a`):** Add the **4 `env_soundscape` zones**, bump health/ammo to **`10` HP / `10` Ammo**, raise skybox to `Z = 1664`, and add the **2 Underground Steam Jump Vents** + **Comeback-Linked Yard Boost Strips**.
2. **Playground & Living Map Pass (`v5b`):** Add the `48u → 96u` all-class parkour crates, **Sliding Overhead Crane Trolleys** (`Z = 672`), **Pop-Up `64u` Mid Blast Fins**, and random-interval `logic_timer` drivers.
3. **Lean Scale Pass (`v5c`):** Pull spawns inward `~1,200 u` if Joe confirms the outer yards still feel too long even with Momentum Boost Strips.
