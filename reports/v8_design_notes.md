# `koth_playtest_v8` Design Notes — Zero Invisible Walls & Full 3-Layer Connectivity

*Programmatically audited against [`src/koth_playtest_v7.vmf`](file:///c:/tf2_dev/koth_joe_map/src/koth_playtest_v7.vmf) (`403` world solids, `202` `func_detail` solids, `300` entities). Every proposed coordinate below has been collision-checked against existing brushes and props.*

---

## 1. Pillar 1 — "Go on ANY Surface & NO Invisible Walls" (`82` Clip Brushes Audited)

Programmatic scan confirmed **zero** `TOOLSCLIP`, `TOOLSINVISIBLE`, `TOOLSBLOCKBULLETS`, or world `TOOLSNODRAW` brushes exist. Every invisible wall in `v7` comes from **`82` `world` `TOOLS/TOOLSPLAYERCLIP` solids**, which break down cleanly into:

### A. DELETE `50` Blocking Invisible Walls (Zero Leak Risk)
1. **DELETE `24` massive sky-to-roof / airspace invisible walls:**
   - `12539`/`16117`, `13414`/`16116`, `13417`/`14758`, `13415`/`14796`, `13427`/`14759`, `13428`/`14742`, `13431`/`14741`, `16701`/`16682`, `16702`/`16687`, `16726`/`16689`, `18294`/`18296`, `16703`/`16683`.
   - **Bonus unlocked area:** Deleting `12539` + `13414` (RED) and `16117` + `16116` (BLU) opens the fully sealed outer courtyard (`X=[-4064,-2368], Y=[-1504,-48]`, `Z=320` concrete floors + curved walls up to `Z=800`) into a **brand-new outer flank loop**! Add `2–3` lights and light cover there so it feels finished.
2. **DELETE `16` underpass & prop-wrapping vertical box clips:**
   - `7725`/`7719` (empty air), `7689`/`7694`, `7687`/`7698`, `8423`/`8502`, `8413`/`8519` (over `solid=6` train boxcars/flatcars/wood piles), and `20376`/`20383`, `20360`/`20367`, `20328`/`20335` (over `solid=6` `v7` scaffolding/concrete props).
   - Also resolves the off-grid QA warnings on `8413`, `8502`, `8519` and eliminates all `8` legacy asymmetric clip pairs!
3. **DELETE `10` redundant vertical clips overlapping `METAL/METALGRATE011A`:**
   - `19382`/`19550`, `19298`/`19445`, `19627`/`19606`, `19151`/`19417`, `19270`/`19473` (all `METALGRATE011A` brushes already block players natively).

### B. KEEP `32` Thin Floor-Level Smoothing Clips Only
- Keep only the `32` low-profile sloped floor smoothers (`4` trimp ramps, `4` fallen-wall slabs, `10` `16u` rubble/pallet bevels, `14` stair/ramp smoothers) so feet never snag while running/strafing — **zero vertical/roof invisible walls**.

### C. Skybox & Extreme-Edge `func_nobuild`
- Keep all `9` existing `func_nobuild` brushes (spawn exits + pendulums + under-CP).
- Add `func_nobuild` **only** on extreme skybox-edge spawn roofs (`Z=896..1408`) and Yard high roofs (`Z=992..1408`).
- Raise skybox ceiling `686` from `Z=1408` → **`Z=1600`** (extending outer walls to `1600`), giving **`1,280u` clearance above CP** (clears QA headroom warning) and **`608u` clearance above the `Z=992` roofs**!

---

## 2. Pillar 2 — Stitch All Three Layers Together (Fixing "Disconnected" Flow)

### Layer 1: Upper Roofs / Balconies ↔ Sky-Catwalks (Rooftop-to-Rooftop Loop)
- **1A. Unblock Sky-Catwalk doorways:** Delete solid walls **`13916`** (RED) and **`11008`** (BLU) blocking the `Z=592` balconies (`10460`/`11009`) from stepping directly onto Sky-Catwalks `19834`/`19813`, and seal the `16u` floor seams.
- **1B. Connect Main Balcony (`Z=560`) to Sky-Catwalk (`Z=592`):**
  - RED: `144u`-wide bridge at **`X=[-928,-352], Y=[448,592], Z=[544->592]`** (notch parapet `19333`) + side-landing `X=[-352,-208], Y=[448,592], Z=[576,592]` flush with `19813` (completely clears ground-to-catwalk ramp `19855` at `Y=[288,448]`).
  - BLU: Mirror from `14348` at **`X=[352,960], Y=[-592,-448]`** (notch `19501`) onto `19834` (clears ramp `19861`).
- **1C. Bridge Mid-House Roof (`Z=752`) to Mid-Flank Roof (`Z=768`):**
  - Add L-deck **`X=[-928,-768], Y=[-448,-192], Z=[736,752]`** + `16u` step up to `Z=768` joining `16136` → `13927` (and BLU mirror `16201` → `13944`).
- **1D. Bridge Yard High Roof (`Z=992`) to Mid-House Roof (`Z=752`):**
  - Add descending `128u`-wide scaffolding catwalk at **`X=[-1920,-1336], Y=[464,592], Z=[992->752]`** (`22.3°` slope) connecting `13404` → `16136` (and BLU mirror `16202` → `16201`).
- **1E. Connect Yard Awning (`13348`/`14766`) to `Z=800` Roof (`13382`/`14761`):**
  - Raise top crest of `13348`/`14766` from `Z=688` → `Z=800` at `Y=±512` so jumpers landing on the awning flow straight onto the yard roof.

### Layer 2: Mid (`Z=320`) ↔ Underpass (`Z=48..192`)
- **2A. Add 2 collision-free symmetric Underpass Fast-Exit Ramps near Mid:**
  - **`X=[160,336], Y=[368,768], Z=[48->320]`** (`176u` wide, `34.2°` slope, climbing onto North Bridge `19713`; nudge crates `8503`/`8507` `32u` south).
  - **`X=[-336,-160], Y=[-768,-368], Z=[48->320]`** (`176u` wide, `34.2°` slope, climbing onto South Bridge `19741`; nudge crates `8386`/`8395` `32u` north).
  - *(Avoids `train_boxcar_noladder.mdl` in the opposite quadrants!)*
- **2B. Open under-CP sightlines & fix BLU prop Z-offset:**
  - Replace thick `288u`-long pillars **`1903`/`1910`** under CP with slim `48×48` corner steel I-beam columns at `Y=±128` for 360° underpass visibility.
  - Lower BLU's underpass flatcar & wood piles (`8515`, `8478..8498`) by `-16u` to match RED (`Z=48/96/160`).
- **2C. See-through Mid Convergence Spines:**
  - Move **`19769`** & **`19776`** from `world` → **`func_detail`** and retexture their central `128u` strip with `METAL/METALGRATE011A` so players on Mid and Underpass see each other directly.
- **2D. Fix Pickup Distribution (Currently `13/13` are in the `Z=16..128` Basement!):**
  - Currently **0 pickups** exist on Mid (`Z=320`) or Upper (`Z=560..592`). Add symmetric packs on Mid-Approach (`X=±640, Y=±480, Z=336`, Small HP + Med Ammo) and Balcony/Sky-Catwalk holds (`X=±704, Y=∓320, Z=608`, Small HP + Small Ammo), keeping `6865` (Med HP at `(0,0,64)`) as the underpass reward.

### Layer 3: Yard → Mid Transitions (Break Bottlenecks)
- **3A. Open the `160u` Yard bottleneck (`X=±2880` & `X=±1936`):**
  - Punch a `256u`-wide main archway at **`Y=[576,832], Z=[320,544]`** AND a `192u`-wide flank doorway at **`Y=[224,416], Z=[320,512]`** (clears perpendicular wall `13165`/`14746`) through RED **`13157`** and BLU **`14755`** (mirrored Y).
  - Widen the `X=±1936` doorway (`12998`/`13000` RED, `14738`/`14740` BLU) from `144u` → **`256u`** (`Y=±[768,1024]`).
- **3B. Open walled-off Flank Rooms (`X=±1168`):**
  - Punch `256u`-wide pass-throughs in `19137`/`19144` (RED) and `19403`/`19410` (BLU) at `Y=∓[768,512]` and `Y=∓[416,224]`.
- **3C. Remove duplicate ramp `19305`:**
  - Deleting redundant world ramp `19305` (sitting beneath `func_detail` ramp `19186`; BLU only has `19522`) also fixes one of the legacy ramp symmetry QA failures.

---

## 3. Live Playtest Screenshot Notes (Pinch-Gaps & Multi-Purpose Over/Under Arches)

*Captured from live `v7` in-game screenshot (`media_1797219035066_34b07ce4.jpg`):*

1. **Eliminate Unpassable Pinch-Gaps (`< 64u` between ramps & walls):**
   - In the screenshot, a narrow `~16u–32u` pinch-gap sits between the ramp's left edge and the corrugated metal wall, with a visible doorway right behind it that players cannot squeeze through (TF2 player hull is `48u` wide).
   - **`v8` Rule + Automated QA Check:** Add a pinch-gap check to `scripts/run_qa.py` flagging any gap `0u < gap < 64u` between ramps, pillars, and walls. Every gap must either be **widened to `>= 96u–128u`** (clean walkable passthrough) or **sealed flush (`0u`)** so there are zero "fake" gaps.
2. **Convert Tall Solid Wedge Ramps into Multi-Purpose "Over-and-Under" Arch Ramps:**
   - Tall solid wedge ramps (`Z = 320 → 592`, `272u` tall) waste huge playable volume underneath and block cross-movement.
   - **`v8` Upgrade:** Replace tall solid wedges (sky-catwalk climb ramps `19855`/`19861` and tall trimp/flank ramps) with **`24u`-thick sloped bridge decks on steel I-beam arches/stilts** — turning every major ramp into a **two-level multi-purpose structure** where players can **walk/trimp OVER the top** AND **run, fight, and rotate UNDERNEATH through an open `>= 128u`-tall arch**!
3. **Verify Unobstructed Ramp Crests:**
   - Ensure no grate fence (`metalgrate011a`) or wall edge sits directly across the crest landing of any ramp.
4. **Sniper-Proof, See-Through, Yet Accessible Windows (Across Mid & Flank Walls):**
   - **Split Peek-Glass + Shielded Jump-Bay Design:** Replace long blind walls on Mid/Flank buildings with wide horizontal window strips combining:
     - **Solid bulletproof glass panes (`glass/glasswindow001a` in `func_detail`)** framed by vertical rusted steel mullions (`48u–64u` spacing) — lets players **read enemy pushes and silhouettes clearly** while being **100% sniper-proof** (blocks hitscan/projectiles).
     - **Adjacent Shielded Jump-Through Bay (`48u` crouch-jumpable sill, `>= 96u` wide)** paired with an angled exterior baffle/awning so **any class can jump in/out freely** without giving enemy Snipers a free straight-on headshot lane from across mid.
   - **Alternative for High Catwalk/Yard Screens:** Staggered vertical steel louvers (`16u` fins) that break long-range sniper angles while preserving motion readability.
5. **Open Up the Claustrophobic Curved Spiral Rooms (RED `X=[-2368,-1792], Y=[-736,-176]` & BLU Mirror):**
   - **Why they feel cramped:** Solid upper curved wall rings (`12390–12401` RED / `14076–14087` BLU, `Z=512..752`), solid roof caps (`16133` / `16124`, `Z=736..752`), and inner partition wall `12464` (and BLU twin, `Z=320..512`) box the spiral into a dark silo.
   - **`v8` Open-Air Rotunda Upgrade:**
     - **Remove/open roof caps `16133`/`16124`** into open sky with broken steel skylight rafters so natural outdoor sunlight pours in.
     - **Convert alternating upper curved wall segments (`12390–12401` / `14076–14087`)** into panoramic sniper-proof peek-glass / open crumbling arch windows (keeping only structural ribs for silhouette).
     - **Breach inner partition wall `12464` (and BLU mirror)** into a wide `256u+` open archway so players flow smoothly through an airy curved amphitheater instead of a cramped alley.

---

## 4. Pillar 3 — Smooth Dynamic Ensemble, Natural Speed Areas & Elevators/Escalators

*All coordinates, VPK materials, and Source Engine entity specs verified against `src/koth_playtest_v7.vmf`, `base.fgd`/`tf.fgd`, and `tf2_misc_dir.vpk` / `hl2_misc_dir.vpk`.*

### A. Natural, Quiet, Comp-Fair Speed Areas (Zero Zip-Lines, Zero Harsh Noises)
1. **Shallow Flooded Drainage Current (Underpass, `16u` Ankle-Deep, Zero Drowning):**
   - **Dual `88u`-wide channels** (clears slim under-CP columns at `X=±[96,144]` and aligns flush with ramps `19789`/`19795`):
     - **West Southbound (`-Y`):** Water `X=[-96, -8], Y=[-944, 944], Z=[48, 64]`; `trigger_push` `Z=[48, 128]`, `pushdir="0 270 0"`, `speed="110"`, `spawnflags="1"` (Clients).
     - **East Northbound (`+Y`):** Water `X=[8, 96], Y=[-944, 944], Z=[48, 64]`; `trigger_push` `Z=[48, 128]`, `pushdir="0 90 0"`, `speed="110"`, `spawnflags="1"`.
     - **Center Curb:** `X=[-8, 8], Y=[-944, 944], Z=[48, 56]` (`8u` steppable `func_detail`, Med HP `6865` sits centered at `(0, 0, 64)`).
   - **Water Material:** `WATER/WATER_ISLAND_CHEAP` (cheap cubemap water with built-in `TextureScroll` aligned to `-Y`/`+Y`) or `WATER/WATER_HYDRO_CHEAP` (murky industrial brown + flow overlays). Zero drowning (`WL_Feet`), natural water footsteps, silent triggers.
2. **Natural Canyon Wind Drafts (Turns OFF for Cap-Holding Team):**
   - **Corridors:** RED `X=[-2832,-1952], Y=[576,832], Z=[320,480]` (`pushdir="0 0 0"`, `speed="125"`, `filtername="filter_red"`); BLU `X=[1952,2832], Y=[-832,-576], Z=[320,480]` (`pushdir="0 180 0"`, `speed="125"`, `filtername="filter_blue"`).
   - **Anti-Snowball I/O:** `logic_auto` (`4492`) enables both on `OnMultiNewRound`; `trigger_capture_area` (`4540`) `OnCapTeam1` disables RED & enables BLU; `OnCapTeam2` disables BLU & enables RED.
   - **Quiet Visuals:** `env_smokestack` (`SmokeMaterial="particle/particle_smokegrenade.vmt"`, subtle tan dust `rendercolor="210 198 175"`, `renderamt="45"`) + `func_dustmotes`. Silent entities (rely on `Granary.Outside` soundscape).

### B. 3-Variety Smooth Industrial Ensemble (Silent, `dmg=0`, 180° Symmetric)
*(Cleanup: delete `pendulum_rhythm_timer` `19957`, `pendulum_rhythm_case` `19956`, and strip their 4 stale `OnMultiNewRound` outputs from `logic_auto` `4492`.)*

1. **Continuous Spinning Overhead Crane Boom (`func_rotating`, replaces `19650`):**
   - Pivot `(0, 0, 896)` under `19658`; boom `X=[-224,224], Y=[-24,24], Z=[848,896]` + symmetric walkable decks `X=±[128,224], Y=[-48,48], Z=[656,672]` (`+80u` above Sky-Catwalks, `240u` sweep radius clears `Y=±288`).
   - `maxspeed="18"`, `fanfriction="0"`, `dmg="0"`, `solidbsp="1"`, `message=""`, `volume="0"`, `spawnflags="1"` (Start ON); reset cleanly on `OnMultiNewRound` (`Stop` + `Start` `0.05s`) to prevent angle overflow. Expand `func_nobuild` (`19659`) to `X=[-272,272], Y=[-272,272], Z=[624,928]`.
2. **Smoothly Gliding Overhead Shipping Containers (`func_tracktrain` on Supported High Rails):**
   - Corridors: North `X=[-768,768], Y=[432,544], Z=[800,1024]`, South `X=[-768,768], Y=[-544,-432], Z=[800,1024]` (walkable top `Z=896`, clears roofs `13927`/`13944`).
   - Rails at `Z=[1024,1056]` grounded by **4 vertical steel gantry stanchions** down to existing roofs/ground (zero floating rails).
   - Brush container (`192×112×96u`, `METAL/WALL011C` + `METAL/IBEAM001B`) + parented `solid=0` `pulley_block001.mdl`.
   - **Smooth Config:** `height="0"`, `velocitytype="2"` (Ease in/ease out), `orientationtype="0"`, `spawnflags="530"` (`2+16+512`), `dmg="0"`, `volume="0"`, driven by a **closed-loop `path_track` chain** (`speed`: `35 -> 95 -> 130 -> 95 -> 35`) so it decelerates smoothly with zero `DeadEnd()` slam. Add `func_nobuild` over both corridors.
3. **Eased Swinging Gondola Beams (`func_tracktrain` + Dynamic Ropes, replaces `19909`/`19947`):**
   - Level walkable gondola (`192×64×16u`) on a **closed-loop 12-node circular arc** (`radius=384u` from `(0, ±640, 960)`, `±32°`, `X=[-208,+208], Z=[576..634]`, `height="0"`, `velocitytype="2"`, `orientationtype="0"`, `spawnflags="530"`, `dmg="0"`, silent).
   - Visually suspended from `(0, ±640, 976)` with **2 `move_rope` → `keyframe_rope` pairs** (bottom endpoints parented to the gondola) so cables stay anchored while the platform stays level.

### C. Comp-Safe Conveyor Escalators & Open-Air Material Hoists
1. **Split-Lane Underpass Conveyor Escalators (`func_conveyor` on `19789`/`19795`):**
   - Split each `192u`-wide ramp into a **`96u` Upward Escalator lane** (East half `X=[0,96]` on North `19789`, `movedir="0 90 0"`; West half `X=[-96,0]` on South `19795`, `movedir="0 270 0"`, `speed="125"`, horizontal `movedir` to avoid micro-hops) + an adjacent **`96u` Static Downward lane** so Heavy/slow classes can still enter the underpass freely.
   - Optional Secondary Yard-to-Upper-Deck Escalator: RED `X=[-2528,-1952], Y=[224,416], Z=[320->560]` (`movedir="0 0 0"`, `speed="125"`); BLU mirror.
2. **Open-Air Construction Material Hoists (`func_door` Vertical Lift, Silent, Non-Overlapping):**
   - **RED:** `X=[-2752,-2624], Y=[352,480], Z=[320->560]` (`0` hits, flush with `13172`, `96u` clear of Secondary Escalator & `13157`).
   - **BLU:** `X=[2624,2752], Y=[-480,-352], Z=[320->560]` (`0` hits, flush with `14739`).
   - **Config:** `func_door`, `movedir="-90 0 0"`, `speed="95"`, `wait="3"`, `dmg="0"`, `forceclosed="0"`, `spawnflags="4096"` (Door Silent), empty `noise1`/`noise2`, parented `trigger_multiple` (`OnStartTouch -> hoist,Open`), `func_nobuild` enclosing shaft, `16u` recessed pit (`Z=[304,320]`) with `lip="-224"` (flush at both `Z=320` and `Z=560`).

---

## 5. Pillar 4 — Anti-Abuse Class Fairness, Jungle Inferno Australium Lore & Safe Mid-Line Vents/Express

### A. Keeping Every Class Fair & Fun (Without Over-Complicating the Map)

| Potential Abuse | Simple, Natural Counter-Design in `v8` |
|---|---|
| **Sniper Long Sightlines** | Cap unbroken mid sightlines `<= 1,500–1,650u` using natural aftermath cover (stacked Mann Co. crates, overturned payload cart wreckage, split bulletproof peek-glass windows + exterior baffles, and overhead gliding containers). Every sniper perch has a flank/vent/underpass counter-route. |
| **Demoman / Soldier Choke Spam** | Every yard-to-mid transition has **3+ wide (`192–256u`) independent routes** (Main Archway `Y=±[576,832]`, Flank Doorway `Y=±[224,416]`, unlocked Outer Courtyard, plus Over-and-Under Arch Ramps) so one Demo can never lock down a lane with stickies. |
| **Engineer Cheese / Stalemates** | `func_nobuild` on extreme skybox-edge roofs, moving overhead beams/containers, and vent/teleporter exits — while mid-ground flank corners allow fun, counterable mini-sentries and dispensers. |
| **Slow Classes (Heavy / Medic) Left Behind** | Shallow Flooded Drainage Current + Comeback Canyon Wind Drafts + Split-Lane Conveyor Escalators + `48u → 96u` Mann Co. crate steps + Safe Mid-Line Express Access keep Heavy/Medic right in the action. |
| **Movement Classes (Scout / Soldier / Demo / Demoknight)** | Zero invisible walls on roofs/props, `1,280u` skybox headroom (`Z=1600`), 4 dedicated `28°–30°` Trimp Ramps, and smooth overhead crane/container perches. |
| **Pyro / Spy Playmaking** | See-through maintenance vents, split jump-through flank windows, underpass drainage ambushes, and rich Mann Co. crate cover around mid. |

### B. Theme & Storytelling: "Jungle Inferno Payload Aftermath — Hidden Australium Excavation"
- **Visual Narrative:** An abandoned, overgrown construction yard in the **aftermath of a Jungle Inferno Payload blast** — cracked concrete, crumbling brick parapets, lush hanging vines & ferns (`props_island`, `props_foliage`), spilled **Mann Co. crate stacks** (`props_island/mannco_case_large.mdl`, `props_urban/urban_crate002.mdl`), wooden pallets, overturned rail-yard debris, hazard barrels, and weathered RED vs. BLU industrial structures.
- **The Hidden Australium Vault (Centerpiece Landmark Under the CP):**
  - Directly beneath the elevated CP platform (`(0, 0, 48..256)`) in the flooded underpass — **visible from above through the new see-through `METALGRATE011A` Mid Convergence Spines** — sits an exposed **golden Australium excavation shaft / vault** (stacked gold bars/ore props, excavation drill/pipes, warm golden `light` + subtle `env_spark` shimmer).
  - **End-of-Round Payoff:** When a team wins the hill (`team_control_point_master` `OnWonByTeam1`/`OnWonByTeam2`), the Australium vault flares with golden spotlights & sparks, tying the whole match's story together!

### C. Safe, Non-OP Mid-Line Vents & Express Access (High Visibility, Zero Cheese)
1. **See-Through Maintenance Vents (`128u × 128u` Walkable Steel Ducts):**
   - Run symmetrically from each team's **Mid-Yard (`X = ±2100`) → Covered Mid-Flank Staging Pocket (`X = ±960`)** (never directly onto the CP and never behind enemy spawn).
   - Built with **`METAL/METALGRATE011A` side/floor viewing slats** so BOTH players inside the vent and defenders outside can read movement clearly (high visibility, zero unfair blind ambushes).
   - Exits behind low `64u` crate cover with `func_nobuild` so players aren't instantly deleted on exit and can't camp it with sentries.
2. **Comeback-Linked Mid-Line Express Teleporter (Optional Alternative / Pairing to Wind Drafts):**
   - One-way team-filtered `trigger_teleport` (`filter_red` / `filter_blue`) located just outside Spawn Courtyard (`X = ±3500`) that drops players **safely behind cover in their own team's Mid-Line Staging Area (`X = ±1600`, `1,600u` from CP)**.
   - **Why it's Comp-Fair & NOT OP:** Cuts the long `4,647u` walk in half for slow classes, puts you in **zero immediate danger** (behind your own team's cover), gives **zero unfair backcap/flank advantage** (you still fight through mid normally), and **disables automatically when your team holds the point** (`OnCapTeam1`/`OnCapTeam2`)!

---

## 6. Pillar 5 — Dual-Wing Spawns, 2-Way Spawn Teleporters & Roof-Hatch Launch Exit

### Architecture (Always Active, 100% 180° Symmetric, Anti-Spawncamp)
- **Wing A — Joe's 45° Main Courtyard Spawn (`8` spawns per team):** Preserves the existing 45° spawn rooms, resupply lockers, and 2 courtyard exits (`red_door`/`red_door1`, `blue_door`/`blue_door1`).
- **Wing B — New Forward Flank Spawn (`8` spawns per team, `~3,200u` from CP):**
  - Placed symmetrically in the unlocked outer flank yard (`X ≈ ±3100, Y ≈ ∓900`), landing right in the golden `3,100–3,500u` competitive KOTH rollout window!
  - Full TF2 spawn setup: team-filtered `func_respawnroom`, `func_regenerate` (resupply locker), `func_respawnroomvisualizer`, and `func_nobuild` on every exit.
  - **3 Spread-Out Exits (Impossible to Spawncamp):**
    1. **Ground Outer-Flank Door** (`func_door` + visualizer + `func_nobuild`) exiting onto the newly unlocked outer flank courtyard.
    2. **Upper Walkway Door** (`func_door` + visualizer + `func_nobuild`) exiting directly onto the elevated flank deck.
    3. **Roof-Hatch Updraft Launch Exit:** A `128u × 128u` one-way vertical roof vent shaft (capped with an enemy-blocking `func_respawnroomvisualizer` so enemies cannot drop into spawn) powered by a smooth, quiet **`trigger_push`** (`speed="580"`, angled `pushdir="-60 0 0"` RED / `"-60 180 0"` BLU, `spawnflags="1"` Clients only) that launches any class smoothly out of the roof straight onto the upper yard decks/rooftops!
- **Instant 2-Way Spawn-to-Spawn Teleporters:**
  - Inside both Wing A and Wing B (`func_respawnroom`), a clearly signposted glowing archway (`trigger_teleport` + `info_teleport_destination`, team-filtered with `filter_red`/`filter_blue`, zero cooldown, silent/soft whoosh) lets any player instantly hop between the Main 45° Spawn and the Forward Flank Spawn whenever one exit is contested.

---

## 7. Pillar 6 — "KING OF KOTH" Veteran Skill-Ceiling Tech & 1960s Doomsday Space-Race Lore

*All 25 TF2 VPK models (binary `.mdl` hulls), 13 `.vmt` materials, TF2 movement physics (`<= 64u` crouch-jump, `> 45.57°` surf), and 16u coordinates independently verified against `src/koth_playtest_v7.vmf` and `tf2_misc_dir.vpk`.*

### A. Disguised "Unintentional-Looking" Veteran Movement Toolkit
1. **Natural `48°–52°` Surf-Eaves & Retaining Slabs (`func_detail`):**
   - **SURF 1 (Yard Blast-Deflector, `48.81°`, `96u` headroom under `13172`/`14739`):** RED `X=[-2240,-2048], Y=[848,960], Z=[320,448]`; BLU `X=[2048,2240], Y=[-960,-848], Z=[320,448]`.
   - **SURF 2 (Mid-Flank Roof Eave, `51.34°`):** RED `X=[-768,-400], Y=[-1040,-912], Z=[592,752]`; BLU `X=[400,768], Y=[912,1040], Z=[592,752]`.
   - **SURF 3 (Mid-House Roof Eave, `49.40°`):** RED `X=[-928,-832], Y=[-176,256], Z=[640,752]`; BLU `X=[864,960], Y=[-256,176], Z=[640,752]` *(flush to BLU `16201`)*.
2. **Soldier/Demo Wall-Jump Skip Curves:**
   - **Mid-House Rollout Corner Chamfer:** `64×64` `45°` corner chamfer cutting the `90°` corner at RED `(-1344, 592)` (`12911`/`19613`) and BLU `(1360, -624)` (`14358`/`19592`), `Z=[320,544]`.
   - **Open-Air Rotunda Ring:** Keep curved brick walls `12312–12315` (and BLU mirror) flush & snag-free at `Z=[304,512]` for continuous rollout wall-skips.
3. **Hidden `16u` Steel-Beam Parkour Ledges (`<= 64u` Steps — Truly Climbable by Scout, Spy & Pyro!):**
   - **Mid-House Exterior Climb (`Z=320 → 560` over `Z=608` parapet, 4 ledges):** RED `X=[-928,-912]` (flush to `12883`), BLU `X=[928,944]` (flush to `14349`), stepping `Z=384, 448, 512, 560`.
   - **Mid-Flank Exterior Climb (`Z=320 → 768` Roof, 6 ledges):** RED `X=[-784,-768]` (flush to `10493`), BLU `X=[768,784]` (flush to `10997`), stepping `Z=384, 448, 512, 576, 640, 704`.
4. **Demoknight Trimp Curves:**
   - **TRIMP CURVE A (`26° → 34° → 41°`):** RED `X=[-2384,-2048], Y=[16,176], Z=[320,512]`; BLU `X=[2048,2384], Y=[-176,-16], Z=[320,512]` *(clears doorways `13168`/`14745`)*.
   - **TRIMP CURVE B (`30° → 38°`):** RED `X=[-2848,-2544], Y=[-1440,-1248], Z=[320,496]`; BLU `X=[2544,2848], Y=[1248,1440], Z=[320,496]`.
   - **Yard Awning Dual-Pitch (`13348`/`14766`):** Split lower `128u` at `34°` (trimp) and upper `128u` at `48°` (surf straight onto `13382`/`14761` `Z=800`).
5. **Clean Edgebug Lips:**
   - **Mid-House Roof Steel Fascia (Non-Surf Span):** RED `X=[-928,-912], Y=[256,416], Z=[736,752]`; BLU `X=[944,960], Y=[-416,-256], Z=[736,752]`.
   - **CP Bridge Awning Outer Lips (`e7962..e8041`):** `8u` steel fascia flush outside awning hulls at `Y=±[248,256], Z=[272,280]` (`X=[-352,-96]` & `[96,352]`).

### B. 1960s Doomsday / Spytech Space-Race Ruins Lore (VPK-Verified)
1. **Sub-Floor Australium Excavation Vault Under CP:** Notch `7133`/`2` at **`X=[-96,96], Y=[-368,368], Z=[-96,40]`** (exact width of `v8` water channels, clears `v8` `X=±[96,144]` CP columns), sealed below at `Z=[-128,-96]` and capped with walkable `METAL/METALGRATE011A` at `Z=[40,48]`. Populated with `australium_container.mdl`, `power_core_type1.mdl`, tilted `rocket_lid_doomsday.mdl`, warm golden `light` (`255 196 48 220`), and round-win `env_spark`.
2. **Wrecked Payload Tracks & Derailed Cart in Yards:** RED `X=[-2624,-2240], Y=[832,944], Z=[320,432]` & BLU mirror (`track_straight_256.mdl` + bent rails `solid=0` + `dirty_bomb_cart.mdl` `solid=6`).
3. **Overgrown Outer Courtyard Rocket Debris:** RED `X=[-2752,-2400], Y=[-768,-448], Z=[320,448]` & BLU mirror (`australium_crate_doomsday.mdl`, `rocket_lid_doomsday.mdl`, `cart_bomb_separate.mdl`).
4. **Skyline Silhouettes (Post-`Z=1600` Skybox Raise):**
   - `satellite_dish001.mdl` on high Yard roofs (`13404`/`16202`, `Z=992`, `solid=0` / `func_nobuild`).
   - `rocket_gantry_doomsday.mdl` on outer roofs (`13382`/`14761`) with **`origin.z = 1037`** (base `Z=800`, crest `Z=1531 < 1600`).
5. **Easter-Egg Spytech Telemetry Booth:** Recessed into RED `12915` & BLU `14341` at `X=±[1984,2176], Y=±[960,1088], Z=[560,688]` (cleanly above upper-deck floor `13172`/`14739`), behind `GLASS/GLASSWINDOW001A` with `CONCRETE/COMPUTERWALL003`, `control_room_console01.mdl`, and `corkboard_doomsday.mdl`.

---

## 8. Open Questions to Confirm After Your Live `v7` Playtest
1. **In-game feel of `solid=6` props without clip boxes:** Once we delete the `16` prop-wrapping clip boxes, verify in-game that `siloroom_scaffolding_sm.mdl` and `train_flatcar_bed.mdl` feel clean to jump on.
2. **Sightlines after opening `13157`/`14755`:** Opening the new Yard archways will be re-checked with `scripts/run_qa.py` to make sure no new `> 1,800u` sniper corridor opens across Mid.
3. **Any additional spots you notice while testing `v7`:** Drop any extra notes (jump spots, sentry cheese, spawn rollout distance) here and we'll roll everything into `scripts/build_v8.py`!
