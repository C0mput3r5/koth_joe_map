#!/usr/bin/env python3
"""
Automated Unit & Regression Test Suite for TF2 KOTH Map QA (`scripts/test_map_qa.py`)

Run with:
    python -m unittest discover -s scripts -p "test_*.py" -v
or via the unified QA runner:
    python scripts/run_qa.py --vmf src/koth_playtest_v4.vmf --with-tests
"""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import build_v4 as b4  # noqa: E402
import gameplay_check as gc  # noqa: E402
import run_qa as qa  # noqa: E402

REPO_ROOT = _SCRIPT_DIR.parent
V2_VMF = REPO_ROOT / "src" / "koth_playtest_v2.vmf"
V2_PRT = REPO_ROOT / "build" / "koth_playtest_v2.prt"
V3_VMF = REPO_ROOT / "src" / "koth_playtest_v3.vmf"
V4_VMF = REPO_ROOT / "src" / "koth_playtest_v4.vmf"
V4_PRT = REPO_ROOT / "build" / "koth_playtest_v4.prt"
V7_VMF = REPO_ROOT / "src" / "koth_playtest_v7.vmf"
V7_PRT = REPO_ROOT / "build" / "koth_playtest_v7.prt"
V8_VMF = REPO_ROOT / "src" / "koth_playtest_v8.vmf"
V8_PRT = REPO_ROOT / "build" / "koth_playtest_v8.prt"
V11_VMF = REPO_ROOT / "src" / "koth_playtest_v11.vmf"
V11_PRT = REPO_ROOT / "build" / "koth_playtest_v11.prt"
V12_VMF = REPO_ROOT / "src" / "koth_playtest_v12.vmf"
V12_PRT = REPO_ROOT / "build" / "koth_playtest_v12.prt"
V13_VMF = REPO_ROOT / "src" / "koth_playtest_v13.vmf"
V13_PRT = REPO_ROOT / "build" / "koth_playtest_v13.prt"
V14_VMF = REPO_ROOT / "src" / "koth_playtest_v14.vmf"
V14_PRT = REPO_ROOT / "build" / "koth_playtest_v14.prt"
V15_VMF = REPO_ROOT / "src" / "koth_playtest_v15.vmf"
V15_PRT = REPO_ROOT / "build" / "koth_playtest_v15.prt"
V16_VMF = REPO_ROOT / "src" / "koth_playtest_v16.vmf"
V16_PRT = REPO_ROOT / "build" / "koth_playtest_v16.prt"
V17_VMF = REPO_ROOT / "src" / "koth_playtest_v17.vmf"
V17_PRT = REPO_ROOT / "build" / "koth_playtest_v17.prt"
V18_VMF = REPO_ROOT / "src" / "koth_playtest_v18.vmf"
V18_PRT = REPO_ROOT / "build" / "koth_playtest_v18.prt"


class TestCoreAlgorithms(unittest.TestCase):
    def test_hungarian_optimal_matching(self) -> None:
        cost = [
            [10.0, 1.0, 5.0],
            [2.0, 8.0, 6.0],
            [7.0, 9.0, 1.0],
        ]
        assign = gc.hungarian_min_assignment(cost)
        self.assertEqual(len(assign), 3)
        total = sum(cost[r][c] for r, c in assign)
        self.assertAlmostEqual(total, 4.0, places=5)

    def test_rotational_symmetry_exact(self) -> None:
        items_a = [{"id": "1", "pos": (-500.0, 300.0, 64.0)}]
        items_b = [{"id": "2", "pos": (500.0, -300.0, 64.0)}]
        pairs, unm_a, unm_b = gc.pair_rotationally(items_a, items_b, (0.0, 0.0, 320.0))
        self.assertEqual(len(pairs), 1)
        self.assertEqual(len(unm_a), 0)
        self.assertEqual(len(unm_b), 0)
        self.assertAlmostEqual(pairs[0]["err_3d"], 0.0, places=4)

    def test_player_intersects_convex_solid_correctness(self) -> None:
        ids = b4.IDAllocator(am.VMFBlock("root"))
        box_blk = b4.make_box_solid(ids, 0, 0, 0, 200, 200, 200, "DEV/DEV_MEASUREGENERIC01B")
        box_cs = gc.parse_convex_solid(box_blk, "world")
        self.assertIsNotNone(box_cs)
        # Completely inside solid -> MUST be True
        self.assertTrue(qa.player_intersects_convex_solid((50, 50, 50), (98, 98, 122), box_cs))
        # Partially overlapping corner -> MUST be True
        self.assertTrue(qa.player_intersects_convex_solid((-20, -20, 10), (28, 28, 82), box_cs))
        # Strictly outside -> MUST be False
        self.assertFalse(qa.player_intersects_convex_solid((210, 50, 50), (258, 98, 122), box_cs))

    def test_walkable_ramp_slope_catches_steep_60deg_wedge(self) -> None:
        ids = b4.IDAllocator(am.VMFBlock("root"))
        # Rise 176 over run 100 -> ~60.4 deg steep ramp
        steep_blk = b4.make_wedge_ramp_solid(ids, 0, 0, 100, 128, 0, 0, 176, "+X", "DEV/DEV_MEASUREGENERIC01B")
        steep_cs = gc.parse_convex_solid(steep_blk, "world")
        self.assertIsNotNone(steep_cs)
        ang = qa.walkable_ramp_slope_deg(steep_cs)
        self.assertIsNotNone(ang)
        self.assertGreater(ang, 55.0)


class TestV4MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V4_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v4.vmf not found")
        prt = V4_PRT if V4_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V4_VMF, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(V4_VMF)
        cls.ents = cls.vmf.get_children("entity")

    def test_v4_zero_structural_and_playtest_critical_findings(self) -> None:
        # Structural, compile-safety, spawn, ramp, areaportal, and gantry gates must have 0 CRITICAL
        non_gameplay_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gameplay_crit),
            0,
            f"Unexpected structural/playtest CRITICAL findings in v4: {[f'{f.category}: {f.message}' for f in non_gameplay_crit]}",
        )

    def test_v4_spawns_above_floor_and_symmetric(self) -> None:
        self.assertIsNotNone(self.qa_res["min_spawn_floor_delta"])
        self.assertGreaterEqual(
            self.qa_res["min_spawn_floor_delta"],
            16.0,
            f"Spawn Z too close to floor (min delta={self.qa_res['min_spawn_floor_delta']})",
        )
        self.assertGreaterEqual(
            self.qa_res["min_spawn_floor_delta"],
            24.0,
            f"Expected v4 spawns >= +24u above floor (got {self.qa_res['min_spawn_floor_delta']})",
        )
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        self.assertEqual(self.gp["pickup_flagged_count"], 0)

    def test_v4_working_spawn_doors_triggers_and_filters(self) -> None:
        doors = [e for e in self.ents if (e.get("classname") or "").lower() == "func_door"]
        triggers = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_multiple"]
        filters = [e for e in self.ents if (e.get("classname") or "").lower() == "filter_activator_tfteam"]
        self.assertGreaterEqual(len(doors), 4, "Expected RED and BLU spawn doors (4 func_door)")
        self.assertGreaterEqual(len(triggers), 4, "Expected trigger_multiple for every spawn door")
        filter_teams = {(f.get("TeamNum") or "").strip() for f in filters}
        self.assertIn("2", filter_teams, "Missing RED filter_activator_tfteam (TeamNum=2)")
        self.assertIn("3", filter_teams, "Missing BLU filter_activator_tfteam (TeamNum=3)")

        # Every spawn door must have a func_respawnroomvisualizer aligned within 8u of its XY center
        visualizers = [e for e in self.ents if (e.get("classname") or "").lower() == "func_respawnroomvisualizer"]
        vis_centers = []
        for v in visualizers:
            bb = am.entity_bbox(v)
            if bb:
                vis_centers.append((0.5 * (bb[0][0] + bb[1][0]), 0.5 * (bb[0][1] + bb[1][1])))
        for d in doors:
            dbb = am.entity_bbox(d)
            self.assertIsNotNone(dbb)
            dcx = 0.5 * (dbb[0][0] + dbb[1][0])
            dcy = 0.5 * (dbb[0][1] + dbb[1][1])
            min_dist = min(((dcx - vx) ** 2 + (dcy - vy) ** 2) ** 0.5 for vx, vy in vis_centers)
            self.assertLessEqual(
                min_dist,
                12.0,
                f"Spawn door `{d.get('targetname')}` has no visualizer aligned within 12u (nearest={min_dist:.1f}u)",
            )

    def test_v4_walkable_ramp_angles(self) -> None:
        self.assertEqual(
            len(self.qa_res["steep_ramps"]),
            0,
            f"Ramps exceed 38 deg: {self.qa_res['steep_ramps']}",
        )
        self.assertLessEqual(
            self.qa_res["max_ramp_angle"],
            38.0,
            f"Max walkable ramp angle {self.qa_res['max_ramp_angle']:.1f}° > 38°",
        )

    def test_v4_zero_areaportals_crash_safety(self) -> None:
        self.assertEqual(
            self.qa_res["areaportal_count"],
            0,
            "v4 must have 0 func_areaportal entities until manual Hammer sealing is done",
        )

    def test_v4_vertical_pendulum_gantry_beam(self) -> None:
        gantries = [e for e in self.ents if (e.get("targetname") or "").lower() == "gantry_beam"]
        self.assertEqual(len(gantries), 1, "Expected exactly one gantry_beam entity")
        g = gantries[0]
        self.assertEqual((g.get("classname") or "").lower(), "func_door_rotating")

        sf = int(float(g.get("spawnflags") or "0"))
        self.assertTrue(
            bool(sf & (64 | 128)),
            f"gantry_beam must set X-axis (64) or Y-axis (128) vertical pendulum spawnflag (got {sf})",
        )
        org = am.parse_vec3(g.get("origin"))
        self.assertIsNotNone(org)
        self.assertGreaterEqual(org[2], 896.0, "gantry_beam pivot must be high at overhead support (Z >= 896)")
        bb = am.entity_bbox(g)
        self.assertIsNotNone(bb)
        self.assertGreaterEqual(bb[0][2] - 320.0, 128.0, "gantry_beam must leave >= 128u clearance above CP Z=320")
        self.assertEqual(float(g.get("dmg") or "0"), 0.0)

        g_conns = gc.parse_connections(g)
        self.assertTrue(any(c.output.lower() == "onfullyopen" and c.input_name.lower() == "close" for c in g_conns))
        self.assertTrue(any(c.output.lower() == "onfullyclosed" and c.input_name.lower() == "open" for c in g_conns))

        logic_autos = [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]
        self.assertGreaterEqual(len(logic_autos), 1)
        for la in logic_autos:
            self.assertNotEqual((la.get("spawnflags") or "0").strip(), "1")
        la_conns = [c for la in logic_autos for c in gc.parse_connections(la)]
        self.assertTrue(
            any(
                c.output.lower() == "onmultinewround"
                and c.target.lower() == "gantry_beam"
                and c.input_name.lower() == "open"
                for c in la_conns
            ),
            "logic_auto missing OnMultiNewRound -> gantry_beam -> Open",
        )

    def test_v4_koth_logic_resupply_grates_and_env(self) -> None:
        self.assertEqual(len(self.gp["io_issues"]), 0, f"KOTH I/O issues: {self.gp['io_issues']}")
        resupplies = [
            e for e in self.ents
            if (e.get("classname") or "").lower() == "func_regenerate"
            and (e.get("targetname") or "").lower() == "resupply_red"
        ]
        self.assertEqual(len(resupplies), 1)
        self.assertEqual((resupplies[0].get("TeamNum") or "").strip(), "2")

        for req_env in ("env_tonemap_controller", "shadow_control", "env_cubemap"):
            self.assertTrue(
                any((e.get("classname") or "").lower() == req_env for e in self.ents),
                f"Missing {req_env} in v4",
            )

        # Verify see-through grate fences exist in func_detail
        grate_count = 0
        for fd in self.ents:
            if (fd.get("classname") or "").lower() == "func_detail":
                for sb in fd.get_children("solid"):
                    for side in sb.get_children("side"):
                        if "METALGRATE" in (side.get("material") or "").upper():
                            grate_count += 1
                            break
        self.assertGreaterEqual(grate_count, 6, "Expected see-through grate fence brushes in func_detail")


class TestV3RegressionDetection(unittest.TestCase):
    def test_qa_catches_v3_areaportal_and_horizontal_gantry_bugs(self) -> None:
        if not V3_VMF.exists():
            self.skipTest("src/koth_playtest_v3.vmf not found")
        res = qa.audit_vmf_qa(V3_VMF, prt_path=None, out_report=None)
        cats = {(f.severity, f.category) for f in res["findings"]}
        self.assertIn(("CRITICAL", "Areaportal Safety"), cats, "QA must catch v3 func_areaportal crash risk")
        self.assertIn(("CRITICAL", "Swinging Gantry"), cats, "QA must catch v3 horizontal Z-axis gantry spin")


class TestV2BaselineRegression(unittest.TestCase):
    def test_v2_known_baseline_findings(self) -> None:
        if not (V2_VMF.exists() and V2_PRT.exists()):
            self.skipTest("v2 VMF/PRT not present")
        res = gc.run_gameplay_audit(V2_VMF, V2_PRT, report_path=None)
        self.assertAlmostEqual(res["spawn_max_err"], 164.4, delta=0.5)
        self.assertEqual(res["safe_detail_count"], 143)
        self.assertEqual(res["verify_seal_count"], 37)
        self.assertGreaterEqual(len(res["io_issues"]), 8)


class TestV7MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V7_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v7.vmf not found")
        prt = V7_PRT if V7_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V7_VMF, prt_path=prt, out_report=None)
        cls.v7 = cls.qa_res["v7_audit"]

    def test_v7_zero_structural_and_overgrown_critical_findings(self) -> None:
        non_gameplay_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gameplay_crit),
            0,
            f"Unexpected structural/v7 CRITICAL findings: {[f'{f.category}: {f.message}' for f in non_gameplay_crit]}",
        )

    def test_v7_foliage_nonsolid_and_symmetric(self) -> None:
        self.assertGreaterEqual(self.v7["foliage_count"], 20)
        self.assertEqual(len(self.v7["foliage_solid_bugs"]), 0)
        self.assertAlmostEqual(float(self.v7["foliage_max_err"]), 0.0, places=3)
        self.assertEqual(self.v7["foliage_unmatched"], 0)

    def test_v7_rubble_and_fallen_walls_clipped_and_symmetric(self) -> None:
        self.assertGreaterEqual(self.v7["rubble_count"], 8)
        self.assertEqual(len(self.v7["rubble_unclipped"]), 0)
        self.assertAlmostEqual(float(self.v7["rubble_max_err"]), 0.0, places=3)
        self.assertEqual(self.v7["rubble_unmatched"], 0)

        self.assertGreaterEqual(self.v7["fallen_count"], 4)
        self.assertEqual(len(self.v7["fallen_unclipped"]), 0)
        self.assertAlmostEqual(float(self.v7["fallen_max_err"]), 0.0, places=3)
        self.assertEqual(self.v7["fallen_unmatched"], 0)

    def test_v7_four_symmetric_trimp_ramps(self) -> None:
        self.assertGreaterEqual(self.v7["trimp_red_count"], 2)
        self.assertGreaterEqual(self.v7["trimp_blu_count"], 2)
        self.assertAlmostEqual(float(self.v7["trimp_max_err"]), 0.0, places=3)
        self.assertEqual(self.v7["trimp_unmatched"], 0)
        for r in self.v7["trimp_ramps"]:
            tq = r["trimp"]
            self.assertGreaterEqual(float(r["walk_width"]), 192.0)
            self.assertGreaterEqual(float(r["slope_deg"]), 24.0)
            self.assertLessEqual(float(r["slope_deg"]), 35.0)
            self.assertGreaterEqual(float(tq["runup_len"]), 384.0)
            self.assertGreaterEqual(float(r["headroom"]), 768.0)
            self.assertTrue(tq["crest_lip_clear"])
            self.assertTrue(tq["has_clip"])

    def test_v7_no_brush_overlap_no_sightline_regression_and_compact_props(self) -> None:
        # 1. No sightline regression vs v6 baseline (1868u)
        gp = gc.run_gameplay_audit(V7_VMF, V7_PRT if V7_PRT.exists() else None, report_path=None)
        self.assertLessEqual(
            gp["max_mid_sightline"],
            1900.0,
            f"v7 opened a sniper sightline ({gp['max_mid_sightline']:.1f}u > 1900u)",
        )

        # 2. No oversized cliff/pit/vine props in v7
        vmf7 = am.parse_vmf(V7_VMF)
        banned = {
            "models/props_mining/mining_scaffolding01.mdl",
            "models/props_barnblitz/pit_rebar_bb.mdl",
            "models/props_island/hanging_vine01.mdl",
            "models/props_island/island_hanging_vine03_short.mdl",
        }
        for e in vmf7.get_children("entity"):
            if (e.get("classname") or "").lower() == "prop_static":
                mdl = (e.get("model") or "").lower()
                self.assertNotIn(mdl, banned, f"Oversized/misaligned prop found in v7: {mdl}")

        # 3. Zero Z-fighting overlaps between new v7 detail solids and v6 world/detail geometry
        v6_path = V7_VMF.parent / "koth_playtest_v6.vmf"
        if v6_path.exists():
            import build_v5 as b5
            v6_max_id = b5.max_id_in_tree(am.parse_vmf(v6_path))
            world7 = vmf7.get_children("world")[0]
            all7 = [cs for sb in world7.get_children("solid") if (cs := gc.parse_convex_solid(sb, "world"))]
            for e in vmf7.get_children("entity"):
                if (e.get("classname") or "").lower() == "func_detail":
                    for sb in e.get_children("solid"):
                        cs = gc.parse_convex_solid(sb, "func_detail")
                        if cs:
                            all7.append(cs)
            vis7 = [s for s in all7 if not s.is_non_vis_tool and not s.is_skybox]
            v6_geom = [s for s in vis7 if int(s.solid_id) <= v6_max_id]
            v7_geom = [s for s in vis7 if int(s.solid_id) > v6_max_id]
            overlaps = []
            for s7 in v7_geom:
                for s6 in v6_geom:
                    ox = min(s7.bbox_max[0], s6.bbox_max[0]) - max(s7.bbox_min[0], s6.bbox_min[0])
                    oy = min(s7.bbox_max[1], s6.bbox_max[1]) - max(s7.bbox_min[1], s6.bbox_min[1])
                    oz = min(s7.bbox_max[2], s6.bbox_max[2]) - max(s7.bbox_min[2], s6.bbox_min[2])
                    if ox > 1.0 and oy > 1.0 and oz > 1.0:
                        overlaps.append((s7.solid_id, s6.solid_id))
            self.assertEqual(overlaps, [], f"v7 brushes overlap v6 geometry: {overlaps}")


class TestV8MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V8_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v8.vmf not found")
        prt = V8_PRT if V8_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V8_VMF, prt_path=prt, out_report=None)
        cls.vmf = am.parse_vmf(V8_VMF)
        cls.ents = cls.vmf.get_children("entity")

    def test_v8_zero_structural_io_spawn_areaportal_criticals(self) -> None:
        bad = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(bad),
            0,
            f"Unexpected structural CRITICAL findings in v8: {[f'{f.category}: {f.message}' for f in bad]}",
        )

    def test_v8_dual_wing_spawns_and_teleporters(self) -> None:
        rrs = [e for e in self.ents if (e.get("classname") or "").lower() == "func_respawnroom"]
        self.assertEqual(len(rrs), 4, "Expected 4 func_respawnroom triggers (Wing A + Wing B per team)")
        tps = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_teleport"]
        dests = {(e.get("targetname") or "").lower() for e in self.ents if (e.get("classname") or "").lower() == "info_teleport_destination"}
        self.assertGreaterEqual(len(tps), 4, "Expected 2-way teleporters between Wing A and Wing B for both teams")
        for tp in tps:
            tgt = (tp.get("target") or "").lower()
            self.assertIn(tgt, dests, f"Teleporter {tp.get('targetname')} points to missing destination {tgt}")
            self.assertTrue((tp.get("filtername") or "").strip(), f"Teleporter {tp.get('targetname')} missing team filtername")

    def test_v8_roof_hatch_updraft_launch_and_headroom(self) -> None:
        launches = [e for e in self.ents if (e.get("targetname") or "").lower().startswith("roof_launch_")]
        self.assertEqual(len(launches), 2, "Expected roof_launch_red and roof_launch_blue trigger_push entities")
        world = self.vmf.get_children("world")[0]
        sky_z = 1600.0
        for sb in world.get_children("solid"):
            cs = gc.parse_convex_solid(sb, "world")
            if cs and cs.is_skybox:
                sky_z = cs.bbox_min[2]
        for ln in launches:
            spd = float(ln.get("speed") or "0")
            self.assertGreaterEqual(spd, 500.0)
            pdir = (ln.get("pushdir") or "").strip().split()
            self.assertGreaterEqual(len(pdir), 3)
            self.assertLessEqual(float(pdir[0]), -45.0, "Roof launch pushdir pitch should angle upward")
            bb = am.entity_bbox(ln)
            self.assertIsNotNone(bb)
            self.assertGreaterEqual(sky_z - 576.0, 512.0, "Roof hatch must have >= 512u clear sky headroom")

    def test_v8_zero_sky_invisible_clip_walls_and_surf_slopes(self) -> None:
        world = self.vmf.get_children("world")[0]
        sky_clips = []
        for sb in world.get_children("solid"):
            cs = gc.parse_convex_solid(sb, "world")
            if cs and cs.is_clip and cs.bbox_max[2] >= 1200.0:
                sky_clips.append(cs.solid_id)
        self.assertEqual(sky_clips, [], f"Found blocking sky-height invisible clip walls in v8: {sky_clips}")

        # Verify >= 6 symmetric surf slopes (48-52 deg)
        surf_count = 0
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, "func_detail")
                    if cs and cs.has_upward_slope:
                        deg = qa.walkable_ramp_slope_deg(cs)
                        if deg is not None and 47.0 <= deg <= 53.0:
                            surf_count += 1
        self.assertGreaterEqual(surf_count, 6, f"Expected >= 6 surf slopes (48-52 deg), found {surf_count}")

    def test_v8_smooth_ensemble_and_logic_auto_persistence(self) -> None:
        tnames = {(e.get("targetname") or "").lower() for e in self.ents}
        for req in ("crane_boom", "container_north", "container_south", "gondola_north", "gondola_south", "wind_red_push", "wind_blu_push", "yard_hoist_red", "yard_hoist_blu"):
            self.assertIn(req, tnames, f"Missing v8 dynamic entity: {req}")
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")


class TestV11MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V11_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v11.vmf not found")
        prt = V11_PRT if V11_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V11_VMF, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(V11_VMF)
        cls.ents = cls.vmf.get_children("entity")

    def test_v11_zero_structural_criticals_and_areaportals(self) -> None:
        bad = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(bad),
            0,
            f"Unexpected structural CRITICAL findings in v11: {[f'{f.category}: {f.message}' for f in bad]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

    def test_v11_wingb_primary_spawn_12_4_split_and_exact_symmetry(self) -> None:
        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        self.assertEqual(len(spawns), 32)
        red_wingb = 0
        blu_wingb = 0
        red_winga = 0
        blu_winga = 0
        for sp in spawns:
            org = am.parse_vec3(sp.get("origin"))
            self.assertIsNotNone(org)
            team = (sp.get("TeamNum") or sp.get("teamnum") or "").strip()
            if team == "2":
                if abs(org[0]) < 4000.0:
                    red_wingb += 1
                else:
                    red_winga += 1
            elif team == "3":
                if abs(org[0]) < 4000.0:
                    blu_wingb += 1
                else:
                    blu_winga += 1
        self.assertEqual((red_wingb, red_winga), (12, 4))
        self.assertEqual((blu_wingb, blu_winga), (12, 4))
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)

    def test_v11_exterior_pipes_steam_slingshot_and_courtyard_boost(self) -> None:
        pushes = {
            (e.get("targetname") or "").lower(): e
            for e in self.ents
            if (e.get("classname") or "").lower() == "trigger_push"
        }
        for req in ("pipe_slingshot_north", "pipe_slingshot_south", "courtyard_boost_red", "courtyard_boost_blu"):
            self.assertIn(req, pushes, f"Missing v11 trigger_push: {req}")
            self.assertGreaterEqual(float(pushes[req].get("speed") or "0"), 420.0)

    def test_v11_mid_sightlines_and_blu_ramp_symmetry(self) -> None:
        self.assertLessEqual(
            self.gp["max_mid_sightline"],
            1650.0,
            f"v11 max mid sightline {self.gp['max_mid_sightline']:.1f}u > 1650u",
        )
        # Verify yard_hoist_* excluded from rollout (Wing B spawn doors ~3245u, not 2720u)
        self.assertGreaterEqual(self.gp["rollout"]["avg_door_xy"], 3000.0)

    def test_v11_slingshot_clearance_vent_bore_and_shifted_spawn_safety(self) -> None:
        import math

        # 1. Steam slingshots must have vertical launch impulse >= 350 u/s and no solid wall blocking their exit apron
        pushes = {
            (e.get("targetname") or "").lower(): e
            for e in self.ents
            if (e.get("classname") or "").lower() == "trigger_push"
        }
        for name in ("pipe_slingshot_north", "pipe_slingshot_south"):
            spd = float(pushes[name].get("speed") or "0")
            pitch = abs(float((pushes[name].get("pushdir") or "0 0 0").split()[0]))
            vz = spd * math.sin(math.radians(pitch))
            self.assertGreaterEqual(vz, 350.0, f"{name} vertical launch {vz:.1f} u/s too weak to clear gap")

        solids = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                solids.append(am.analyze_solid(sb))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    solids.append(am.analyze_solid(sb))

        def any_solid_in_box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> list:
            hits = []
            for s in solids:
                if any("SKYBOX" in m.upper() or "TRIGGER" in m.upper() for m in s.materials):
                    continue
                if (
                    s.bbox_min[0] < x1 - 0.5 and s.bbox_max[0] > x0 + 0.5
                    and s.bbox_min[1] < y1 - 0.5 and s.bbox_max[1] > y0 + 0.5
                    and s.bbox_min[2] < z1 - 0.5 and s.bbox_max[2] > z0 + 0.5
                ):
                    hits.append(s.solid_id)
            return hits

        # Unobstructed slingshot exit aprons
        self.assertEqual(any_solid_in_box(-128, 1360, 320, 128, 1440, 480), [], "North slingshot exit blocked")
        self.assertEqual(any_solid_in_box(-128, -1440, 320, 128, -1360, 480), [], "South slingshot exit blocked")
        # Unobstructed 128x112 elevated grated vent interiors (RED & BLU)
        self.assertEqual(any_solid_in_box(-1664, -624, 448, -1424, -496, 560), [], "RED elevated vent bore blocked")
        self.assertEqual(any_solid_in_box(1424, 496, 448, 1664, 624, 560), [], "BLU elevated vent bore blocked")

        # 2. Shifted Wing B spawns must not overlap roof_launch_red / roof_launch_blue triggers
        roof_bbs = []
        for rname in ("roof_launch_red", "roof_launch_blue"):
            if rname in pushes:
                for sb in pushes[rname].get_children("solid"):
                    s = am.analyze_solid(sb)
                    roof_bbs.append((rname, s.bbox_min, s.bbox_max))
        shifted_ids = {"3807", "3785", "3787", "3805", "3487", "3465", "3467", "3471"}
        for e in self.ents:
            if (e.get("id") or "") in shifted_ids:
                org = am.parse_vec3(e.get("origin"))
                self.assertIsNotNone(org)
                for rname, rmin, rmax in roof_bbs:
                    ov = (
                        org[0] - 24 < rmax[0] and org[0] + 24 > rmin[0]
                        and org[1] - 24 < rmax[1] and org[1] + 24 > rmin[1]
                        and org[2] < rmax[2] and org[2] + 82 > rmin[2]
                    )
                    self.assertFalse(ov, f"Shifted spawn {e.get('id')} overlaps {rname}")


class TestV12MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V12_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v12.vmf not found")
        prt = V12_PRT if V12_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V12_VMF, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(V12_VMF)
        cls.ents = cls.vmf.get_children("entity")

    def test_v12_zero_structural_criticals_areaportals_and_logic_auto(self) -> None:
        bad = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(bad),
            0,
            f"Unexpected structural CRITICAL findings in v12: {[f'{f.category}: {f.message}' for f in bad]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)

    def test_v12_six_doomsday_props_converted_to_prop_dynamic_and_symmetric(self) -> None:
        expected = {
            "21346": ("0 -96 60", "0 0 0"),
            "21347": ("0 96 60", "0 180 0"),
            "21371": ("-2576 -608 320", "12 45 0"),
            "21375": ("2576 608 320", "12 225 0"),
            "21380": ("-3872 256 1037", "0 0 0"),
            "21390": ("3872 -256 1037", "0 180 0"),
        }
        by_id = {(e.get("id") or ""): e for e in self.ents}
        for eid, (org, ang) in expected.items():
            self.assertIn(eid, by_id, f"Missing Doomsday prop {eid}")
            e = by_id[eid]
            self.assertEqual((e.get("classname") or "").lower(), "prop_dynamic")
            self.assertEqual((e.get("origin") or "").strip(), org)
            self.assertEqual((e.get("angles") or "").strip(), ang)

    def test_v12_mid_rocket_fairing_crane_clearance_cubemaps_and_nodraw(self) -> None:
        # Crane raised clear above Z=704 fairing
        cranes = [e for e in self.ents if (e.get("targetname") or "") == "crane_boom"]
        self.assertEqual(len(cranes), 1)
        cbb = am.entity_bbox(cranes[0])
        self.assertIsNotNone(cbb)
        self.assertGreaterEqual(cbb[0][2], 716.0, "crane_boom must clear Z=704 Mid Rocket Fairing")

        # Cubemap coverage >= 20
        cubemaps = [e for e in self.ents if (e.get("classname") or "").lower() == "env_cubemap"]
        self.assertGreaterEqual(len(cubemaps), 20)

        # Auto-NODRAW culling >= 12% of total world+detail faces
        total_f = 0
        nd_f = 0
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                for sd in sb.get_children("side"):
                    total_f += 1
                    if "NODRAW" in (sd.get("material") or "").upper():
                        nd_f += 1
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    for sd in sb.get_children("side"):
                        total_f += 1
                        if "NODRAW" in (sd.get("material") or "").upper():
                            nd_f += 1
        self.assertGreaterEqual(nd_f / max(1, total_f), 0.12)

    def test_v12_exterior_pipe_sightlines_under_1100u_and_weave_width(self) -> None:
        import math
        import audit_human_playability as ahp

        geo = ahp.collect_map_geometry(self.vmf)
        opaque = [s for s in geo["world"] + geo["detail"] if not ahp.is_sky_or_tool_solid(s)[3]]
        collidable = geo["world"] + geo["detail"] + geo["clips"]

        for ys in ((1632, 1728, 1824), (-1632, -1728, -1824)):
            pts = []
            for x in range(-2688, 2689, 192):
                for y in ys:
                    if ahp.hull_collides(float(x), float(y), 320.0, collidable, half_w=20.0, height=82.0) is None:
                        pts.append((float(x), float(y), 392.0))
            self.assertGreaterEqual(len(pts), 40, "Exterior pipe walkable samples missing")
            max_los = 0.0
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
                    if d > max_los and ahp.line_of_sight_clear(pts[i], pts[j], opaque):
                        max_los = d
            self.assertLessEqual(max_los, 1100.0, f"Exterior pipe LOS {max_los:.1f}u > 1100u")

    def test_v12_new_brushes_16u_snapped_zero_overlaps_and_solid_props_have_phy(self) -> None:
        import struct
        import gameplay_check as gc

        if not V11_VMF.exists():
            self.skipTest("src/koth_playtest_v11.vmf not found")
        vmf11 = am.parse_vmf(V11_VMF)
        ids11 = set()

        def collect_ids(blk) -> None:
            bid = blk.get("id")
            if bid:
                ids11.add(bid)
            for ch in blk.children:
                collect_ids(ch)

        collect_ids(vmf11)

        solids12 = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids12.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, "func_detail")
                    if cs:
                        solids12.append(("func_detail", sb.get("id") or "", cs))

        new_solids = [s for s in solids12 if s[1] not in ids11]
        self.assertGreater(len(new_solids), 20)

        # 1. Every new v12 world/func_detail brush must be snapped to 16u grid
        for cn, sid, cs in new_solids:
            for v in (*cs.bbox_min, *cs.bbox_max):
                self.assertAlmostEqual(
                    v, round(v / 16.0) * 16.0, places=2,
                    msg=f"New v12 {cn} solid {sid} off 16u grid: {cs.bbox_min}..{cs.bbox_max}",
                )

        # 2. Zero 3D volume overlaps among new v12 brushes (no Z-fighting / corner overlaps)
        for cn1, id1, cs1 in new_solids:
            for cn2, id2, cs2 in solids12:
                if id1 == id2 or (id2 not in ids11 and id2 < id1):
                    continue
                ox = min(cs1.bbox_max[0], cs2.bbox_max[0]) - max(cs1.bbox_min[0], cs2.bbox_min[0])
                oy = min(cs1.bbox_max[1], cs2.bbox_max[1]) - max(cs1.bbox_min[1], cs2.bbox_min[1])
                oz = min(cs1.bbox_max[2], cs2.bbox_max[2]) - max(cs1.bbox_min[2], cs2.bbox_min[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"New v12 {cn1}({id1}) overlaps {cn2}({id2}) by ({ox:.1f},{oy:.1f},{oz:.1f})",
                )

        # 3. Every new v12 solid=6 prop_static must have a real .phy + STATIC_PROP in local TF2 VPK
        vpk_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")
        if vpk_dir.exists():
            data = vpk_dir.read_bytes()
            _, ver, _ = struct.unpack_from("<III", data, 0)
            off = 12 if ver == 1 else 28
            vpk_idx = {}

            def read_str(o: int):
                end = data.index(b"\x00", o)
                return data[o:end].decode("ascii", "replace"), end + 1

            while True:
                ext, off = read_str(off)
                if not ext:
                    break
                while True:
                    path_s, off = read_str(off)
                    if not path_s:
                        break
                    while True:
                        name_s, off = read_str(off)
                        if not name_s:
                            break
                        _, preload_b, ai, eo, el, _ = struct.unpack_from("<IHHIIH", data, off)
                        off += 18
                        pl = data[off : off + preload_b]
                        off += preload_b
                        key = (f"{path_s}/{name_s}.{ext}" if path_s != " " else f"{name_s}.{ext}").lower()
                        vpk_idx[key] = (ai, eo, el, pl)

            checked_models = set()
            for e in self.ents:
                eid = e.get("id") or ""
                if eid in ids11 or (e.get("classname") or "").lower() != "prop_static":
                    continue
                if (e.get("solid") or "6").strip() != "6":
                    continue
                m = (e.get("model") or "").lower().replace("\\", "/")
                if m in checked_models:
                    continue
                checked_models.add(m)
                self.assertIn(m, vpk_idx, f"Missing .mdl in VPK: {m}")
                self.assertIn(m[:-4] + ".phy", vpk_idx, f"solid=6 prop_static missing .phy in VPK: {m}")
                ai, eo, el, pl = vpk_idx[m]
                if el == 0:
                    raw = pl
                else:
                    with (vpk_dir.parent / f"tf2_misc_{ai:03d}.vpk").open("rb") as f:
                        f.seek(eo)
                        raw = pl + f.read(el)
                flags = struct.unpack_from("<I", raw, 152)[0]
                self.assertTrue(bool(flags & 0x10), f"prop_static missing STATIC_PROP flag: {m}")


class TestV13MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V13_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v13.vmf not found")
        prt = V13_PRT if V13_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V13_VMF, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(V13_VMF)
        cls.ents = cls.vmf.get_children("entity")

    def test_v13_zero_structural_criticals_and_symmetry(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gp_crit),
            0,
            f"Unexpected v13 structural CRITICALs: {[f'{f.category}: {f.message}' for f in non_gp_crit]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        self.assertEqual(len(self.gp["io_issues"]), 0)

    def test_v13_every_spawn_zero_overlap_with_props_teleports_and_pushes(self) -> None:
        """Permanent regression guard: NO info_player_teamspawn may overlap any solid prop, trigger_teleport, or trigger_push."""
        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        self.assertEqual(len(spawns), 32)

        solid_props = []
        teleports = []
        pushes = []
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("prop_dynamic", "prop_static"):
                if (e.get("solid") or "6").strip() != "0":
                    org = am.parse_vec3(e.get("origin"))
                    if org:
                        solid_props.append((e.get("id"), e.get("model"), org))
            elif cn == "trigger_teleport":
                bb = am.entity_bbox(e)
                if bb:
                    teleports.append((e.get("id"), e.get("targetname"), bb))
            elif cn == "trigger_push":
                bb = am.entity_bbox(e)
                if bb:
                    pushes.append((e.get("id"), e.get("targetname"), bb))

        # Player hull around info_player_teamspawn origin: +-24 XY, [z, z+82]
        for sp in spawns:
            sid = sp.get("id")
            org = am.parse_vec3(sp.get("origin"))
            self.assertIsNotNone(org, f"Spawn {sid} missing origin")
            px0, py0, pz0 = org[0] - 24.0, org[1] - 24.0, org[2]
            px1, py1, pz1 = org[0] + 24.0, org[1] + 24.0, org[2] + 82.0

            # 1. Check solid props (conservative +-32 XY, [z, z+96] hull around prop origin)
            for pid, pmdl, porg in solid_props:
                ox = min(px1, porg[0] + 32.0) - max(px0, porg[0] - 32.0)
                oy = min(py1, porg[1] + 32.0) - max(py0, porg[1] - 32.0)
                oz = min(pz1, porg[2] + 96.0) - max(pz0, porg[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"Spawn {sid} at {org} overlaps solid prop {pid} ({pmdl}) at {porg}",
                )

            # 2. Check trigger_teleport
            for tid, tname, (tb0, tb1) in teleports:
                ox = min(px1, tb1[0]) - max(px0, tb0[0])
                oy = min(py1, tb1[1]) - max(py0, tb0[1])
                oz = min(pz1, tb1[2]) - max(pz0, tb0[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"Spawn {sid} at {org} overlaps trigger_teleport {tid} ({tname})",
                )

            # 3. Check trigger_push
            for pid, pname, (pb0, pb1) in pushes:
                ox = min(px1, pb1[0]) - max(px0, pb0[0])
                oy = min(py1, pb1[1]) - max(py0, pb0[1])
                oz = min(pz1, pb1[2]) - max(pz0, pb0[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"Spawn {sid} at {org} overlaps trigger_push {pid} ({pname})",
                )

    def test_v13_air_tubes_hyper_boosts_and_moving_features(self) -> None:
        by_name = {(e.get("targetname") or "").lower(): e for e in self.ents if e.get("targetname")}

        # 1. Yard hoists upgraded to 220 u/s
        for hname in ("yard_hoist_red", "yard_hoist_blu"):
            self.assertIn(hname, by_name)
            self.assertEqual(float(by_name[hname].get("speed") or "0"), 220.0)

        # 2. 2 symmetric func_movelinear sightline cover panels
        for pname in ("mid_cover_panel_red", "mid_cover_panel_blu"):
            self.assertIn(pname, by_name)
            ent = by_name[pname]
            self.assertEqual((ent.get("classname") or "").lower(), "func_movelinear")
            self.assertEqual(float(ent.get("dmg") or "0"), 0.0)
            self.assertLessEqual(float(ent.get("speed") or "999"), 64.0)
            conns = gc.parse_connections(ent)
            self.assertTrue(any(c.output.lower() == "onfullyopen" and c.input_name.lower() == "close" for c in conns))
            self.assertTrue(any(c.output.lower() == "onfullyclosed" and c.input_name.lower() == "open" for c in conns))

        # logic_auto spawnflags=0 triggers both panels on OnMultiNewRound
        logic_autos = [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]
        self.assertGreaterEqual(len(logic_autos), 1)
        for la in logic_autos:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")
        la_conns = [c for la in logic_autos for c in gc.parse_connections(la)]
        for pname in ("mid_cover_panel_red", "mid_cover_panel_blu"):
            self.assertTrue(
                any(c.output.lower() == "onmultinewround" and c.target.lower() == pname for c in la_conns),
                f"logic_auto missing OnMultiNewRound -> {pname}",
            )

        # 3. Glowing Glass Vertical Air-Tubes & Angled Hyper-Boost Launchers
        req_pushes = [
            "airtube_vault_mid_entry_red", "airtube_vault_mid_entry_blu",
            "airtube_vault_mid_col_red", "airtube_vault_mid_col_blu",
            "airtube_mid_deck_entry_red", "airtube_mid_deck_entry_blu",
            "airtube_mid_deck_col_red", "airtube_mid_deck_col_blu",
            "hyperboost_yard_roof_red", "hyperboost_yard_roof_blu",
            "hyperboost_mid_deck_red", "hyperboost_mid_deck_blu",
            "hyperboost_pipe_roof_red", "hyperboost_pipe_roof_blu",
        ]
        for pn in req_pushes:
            self.assertIn(pn, by_name, f"Missing v13 trigger_push: {pn}")
            self.assertEqual((by_name[pn].get("classname") or "").lower(), "trigger_push")
            self.assertGreaterEqual(float(by_name[pn].get("speed") or "0"), 720.0)

    def test_v13_new_brushes_16u_snapped_and_zero_overlaps(self) -> None:
        if not V12_VMF.exists():
            self.skipTest("src/koth_playtest_v12.vmf not found")
        vmf12 = am.parse_vmf(V12_VMF)
        ids12 = set()

        def collect_ids(blk) -> None:
            bid = blk.get("id")
            if bid:
                ids12.add(bid)
            for ch in blk.children:
                collect_ids(ch)

        collect_ids(vmf12)

        solids13 = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids13.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, "func_detail")
                    if cs:
                        solids13.append(("func_detail", sb.get("id") or "", cs))

        new_solids = [s for s in solids13 if s[1] not in ids12]
        self.assertGreater(len(new_solids), 40)

        for cn, sid, cs in new_solids:
            for v in (*cs.bbox_min, *cs.bbox_max):
                self.assertAlmostEqual(
                    v, round(v / 16.0) * 16.0, places=2,
                    msg=f"New v13 {cn} solid {sid} off 16u grid: {cs.bbox_min}..{cs.bbox_max}",
                )

        for cn1, id1, cs1 in new_solids:
            for cn2, id2, cs2 in solids13:
                if id1 == id2 or (id2 not in ids12 and id2 < id1):
                    continue
                ox = min(cs1.bbox_max[0], cs2.bbox_max[0]) - max(cs1.bbox_min[0], cs2.bbox_min[0])
                oy = min(cs1.bbox_max[1], cs2.bbox_max[1]) - max(cs1.bbox_min[1], cs2.bbox_min[1])
                oz = min(cs1.bbox_max[2], cs2.bbox_max[2]) - max(cs1.bbox_min[2], cs2.bbox_min[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"New v13 {cn1}({id1}) overlaps {cn2}({id2}) by ({ox:.1f},{oy:.1f},{oz:.1f})",
                )

    def test_v13_hyperboost_zero_push_overlap_and_clear_landing_arcs(self) -> None:
        """Every v13 hyperboost must not overlap another trigger_push and must land cleanly on its target deck."""
        import math

        pushes = []
        for e in self.ents:
            if (e.get("classname") or "").lower() == "trigger_push":
                bb = am.entity_bbox(e)
                if bb:
                    pushes.append((e.get("targetname") or "", e, bb))

        # 1. No hyperboost_* may overlap any other trigger_push
        for n1, _e1, (b10, b11) in pushes:
            if not n1.startswith("hyperboost_"):
                continue
            for n2, _e2, (b20, b21) in pushes:
                if n1 == n2:
                    continue
                ox = min(b11[0], b21[0]) - max(b10[0], b20[0])
                oy = min(b11[1], b21[1]) - max(b10[1], b20[1])
                oz = min(b11[2], b21[2]) - max(b10[2], b20[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"Hyper-boost {n1} overlaps trigger_push {n2} by ({ox:.1f},{oy:.1f},{oz:.1f})",
                )

        # 2. Ballistic arc check (exiting trigger volume -> must land on top of target Z, not slam into a wall)
        solids = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_door", "func_movelinear"):
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, cn)
                    if cs:
                        solids.append((cn, sb.get("id") or "", cs))

        expected_target_z = {
            "hyperboost_yard_roof_red": 752.0,
            "hyperboost_yard_roof_blu": 752.0,
            "hyperboost_mid_deck_red": 560.0,
            "hyperboost_mid_deck_blu": 560.0,
            "hyperboost_pipe_roof_red": 544.0,
            "hyperboost_pipe_roof_blu": 544.0,
        }

        for tn, ent, (b0, b1) in pushes:
            if tn not in expected_target_z:
                continue
            pdir = [float(v) for v in (ent.get("pushdir") or "0 0 0").split()]
            spd = float(ent.get("speed") or 0.0)
            pr, yr = math.radians(pdir[0]), math.radians(pdir[1])
            vx = spd * math.cos(pr) * math.cos(yr)
            vy = spd * math.cos(pr) * math.sin(yr)
            vz = -spd * math.sin(pr)
            x, y, z = 0.5 * (b0[0] + b1[0]), 0.5 * (b0[1] + b1[1]), b0[2]
            dt = 0.015
            # Travel through trigger volume
            for _ in range(120):
                nx, ny, nz = x + vx * dt, y + vy * dt, z + vz * dt
                if not (b0[0] <= nx <= b1[0] and b0[1] <= ny <= b1[1] and b0[2] <= nz <= b1[2]):
                    break
                x, y, z = nx, ny, nz
            # Ballistic flight after trigger exit
            cvx, cvy, cvz = vx, vy, vz
            landed_z = None
            first_hit = None
            for _ in range(250):
                x += cvx * dt
                y += cvy * dt
                z += cvz * dt
                cvz -= 800.0 * dt
                for cn, sid, cs in solids:
                    if (
                        min(x + 24.0, cs.bbox_max[0]) > max(x - 24.0, cs.bbox_min[0]) + 0.5
                        and min(y + 24.0, cs.bbox_max[1]) > max(y - 24.0, cs.bbox_min[1]) + 0.5
                        and min(z + 82.0, cs.bbox_max[2]) > max(z, cs.bbox_min[2]) + 0.5
                    ):
                        first_hit = (cn, sid, cs.bbox_max[2], z, cvz)
                        if cvz < 0.0 and z >= cs.bbox_max[2] - 16.0:
                            landed_z = cs.bbox_max[2]
                        break
                if first_hit is not None:
                    break
            self.assertIsNotNone(
                landed_z,
                f"{tn} slammed into obstacle instead of landing: first_hit={first_hit}",
            )
            self.assertAlmostEqual(
                landed_z,
                expected_target_z[tn],
                delta=16.0,
                msg=f"{tn} landed at Z={landed_z}, expected Z={expected_target_z[tn]}",
            )


class TestV14MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V14_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v14.vmf not found")
        prt = V14_PRT if V14_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V14_VMF, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(V14_VMF)
        cls.ents = cls.vmf.get_children("entity")

    def test_v14_zero_structural_criticals_and_symmetry(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gp_crit),
            0,
            f"Unexpected v14 structural CRITICALs: {[f'{f.category}: {f.message}' for f in non_gp_crit]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        self.assertEqual(len(self.gp["io_issues"]), 0)
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

    def test_v14_zero_spawn_overlaps_with_props_teleports_and_pushes(self) -> None:
        """Permanent regression guard: NO info_player_teamspawn may overlap any solid prop, trigger_teleport, or trigger_push."""
        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        self.assertEqual(len(spawns), 32)
        solid_props, teleports, pushes = [], [], []
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("prop_dynamic", "prop_static") and (e.get("solid") or "6").strip() != "0":
                org = am.parse_vec3(e.get("origin"))
                if org:
                    solid_props.append((e.get("id"), e.get("model"), org))
            elif cn == "trigger_teleport":
                bb = am.entity_bbox(e)
                if bb:
                    teleports.append((e.get("id"), e.get("targetname"), bb))
            elif cn == "trigger_push":
                bb = am.entity_bbox(e)
                if bb:
                    pushes.append((e.get("id"), e.get("targetname"), bb))

        for sp in spawns:
            sid = sp.get("id")
            org = am.parse_vec3(sp.get("origin"))
            self.assertIsNotNone(org)
            px0, py0, pz0 = org[0] - 24.0, org[1] - 24.0, org[2]
            px1, py1, pz1 = org[0] + 24.0, org[1] + 24.0, org[2] + 82.0
            for pid, pmdl, porg in solid_props:
                ox = min(px1, porg[0] + 32.0) - max(px0, porg[0] - 32.0)
                oy = min(py1, porg[1] + 32.0) - max(py0, porg[1] - 32.0)
                oz = min(pz1, porg[2] + 96.0) - max(pz0, porg[2])
                self.assertFalse(ox > 0.5 and oy > 0.5 and oz > 0.5, f"Spawn {sid} overlaps solid prop {pid} ({pmdl})")
            for tid, tname, (tb0, tb1) in teleports:
                ox = min(px1, tb1[0]) - max(px0, tb0[0])
                oy = min(py1, tb1[1]) - max(py0, tb0[1])
                oz = min(pz1, tb1[2]) - max(pz0, tb0[2])
                self.assertFalse(ox > 0.5 and oy > 0.5 and oz > 0.5, f"Spawn {sid} overlaps trigger_teleport {tid} ({tname})")
            for pid, pname, (pb0, pb1) in pushes:
                ox = min(px1, pb1[0]) - max(px0, pb0[0])
                oy = min(py1, pb1[1]) - max(py0, pb0[1])
                oz = min(pz1, pb1[2]) - max(pz0, pb0[2])
                self.assertFalse(ox > 0.5 and oy > 0.5 and oz > 0.5, f"Spawn {sid} overlaps trigger_push {pid} ({pname})")

    def test_v14_zero_floating_trigger_push_volumes(self) -> None:
        """Every non-column trigger_push in v14 must rest within 16u of a solid floor below it (0 floating pushes)."""
        by_name = {(e.get("targetname") or "").lower(): e for e in self.ents if e.get("targetname")}
        # Floating v13 hyperboost_pipe_roof_red/blu must be removed
        self.assertNotIn("hyperboost_pipe_roof_red", by_name)
        self.assertNotIn("hyperboost_pipe_roof_blu", by_name)
        # Ground pipe_slingshot_north/south must remain intact
        self.assertIn("pipe_slingshot_north", by_name)
        self.assertIn("pipe_slingshot_south", by_name)

        solids = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids.append(cs)
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_conveyor"):
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, cn)
                    if cs:
                        solids.append(cs)

        pushes = [
            ((e.get("targetname") or "").lower(), e, am.entity_bbox(e))
            for e in self.ents
            if (e.get("classname") or "").lower() == "trigger_push" and am.entity_bbox(e)
        ]
        self.assertGreaterEqual(len(pushes), 30)

        for tn, _ent, (b0, b1) in pushes:
            if "_col_" in tn:
                # Upper vertical air-tube column must rest flush on top of its matching _entry_ trigger
                entry_name = tn.replace("_col_", "_entry_")
                self.assertIn(entry_name, by_name, f"Air-tube column {tn} missing matching entry {entry_name}")
                ebb = am.entity_bbox(by_name[entry_name])
                self.assertIsNotNone(ebb)
                self.assertAlmostEqual(b0[2], ebb[1][2], delta=1.0, msg=f"{tn} not flush atop {entry_name}")
                continue
            best_floor = -9999.0
            for cs in solids:
                if (
                    min(b1[0], cs.bbox_max[0]) > max(b0[0], cs.bbox_min[0]) + 1.0
                    and min(b1[1], cs.bbox_max[1]) > max(b0[1], cs.bbox_min[1]) + 1.0
                    and cs.bbox_max[2] <= b0[2] + 8.0
                ):
                    if cs.bbox_max[2] > best_floor:
                        best_floor = cs.bbox_max[2]
            gap = b0[2] - best_floor
            self.assertLessEqual(
                gap,
                16.0,
                f"Floating trigger_push `{tn}` at Z={b0[2]:.1f} (nearest floor Z={best_floor:.1f}, gap={gap:.1f}u > 16u)",
            )

    def test_v14_skeet_shoot_48x48x82_ballistic_clearance(self) -> None:
        """All 4 Skeet-Shoot ski-jump ramps must clear all obstacles with a 48x48x82 player hull and land on target."""
        import math

        by_name = {(e.get("targetname") or "").lower(): e for e in self.ents if e.get("targetname")}
        expected_targets = {
            "skeet_flank_north": (592.0, -608.0),  # Middle Ramp 19867/20545
            "skeet_flank_south": (592.0, 608.0),   # Middle Ramp 19873/20566
            "skeet_mid_north": (320.0, -160.0),    # Mid CP Arena 1495
            "skeet_mid_south": (320.0, 160.0),     # Mid CP Arena 1495
        }
        solids = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_door", "func_movelinear"):
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, cn)
                    if cs:
                        solids.append((cn, sb.get("id") or "", cs))

        for tn, (target_z, expected_x) in expected_targets.items():
            self.assertIn(tn, by_name, f"Missing Skeet-Shoot trigger_push: {tn}")
            ent = by_name[tn]
            bb = am.entity_bbox(ent)
            self.assertIsNotNone(bb)
            b0, b1 = bb
            pdir = [float(v) for v in (ent.get("pushdir") or "0 0 0").split()]
            spd = float(ent.get("speed") or 0.0)
            pr, yr = math.radians(pdir[0]), math.radians(pdir[1])
            vx = spd * math.cos(pr) * math.cos(yr)
            vy = spd * math.cos(pr) * math.sin(yr)
            vz = -spd * math.sin(pr)
            # Test across full ramp width (left outer edge, center, right outer edge) AND back-floor entry
            cx = 0.5 * (b0[0] + b1[0])
            cy = 0.5 * (b0[1] + b1[1])
            self.assertAlmostEqual(cx, expected_x, delta=1.0)
            y_back = b1[1] - 16.0 if "north" in tn else b0[1] + 16.0
            launch_cases = [
                ("center_crest", cx, cy, 608.0),
                ("left_outer_crest", b0[0] + 8.0, cy, 608.0),
                ("right_outer_crest", b1[0] - 8.0, cy, 608.0),
                ("back_floor_entry", cx, y_back, 544.0),
            ]
            dt = 0.015
            for case_name, sx, sy, sz in launch_cases:
                x, y, z = sx, sy, sz
                for _ in range(120):
                    nx, ny, nz = x + vx * dt, y + vy * dt, z + vz * dt
                    if not (b0[0] <= nx <= b1[0] and b0[1] <= ny <= b1[1] and b0[2] <= nz <= b1[2]):
                        break
                    x, y, z = nx, ny, nz
                cvx, cvy, cvz = vx, vy, vz
                landed_z = None
                first_hit = None
                for _ in range(300):
                    x += cvx * dt
                    y += cvy * dt
                    z += cvz * dt
                    cvz -= 800.0 * dt
                    for cn, sid, cs in solids:
                        if (
                            min(x + 24.0, cs.bbox_max[0]) > max(x - 24.0, cs.bbox_min[0]) + 0.5
                            and min(y + 24.0, cs.bbox_max[1]) > max(y - 24.0, cs.bbox_min[1]) + 0.5
                            and min(z + 82.0, cs.bbox_max[2]) > max(z, cs.bbox_min[2]) + 0.5
                        ):
                            first_hit = (cn, sid, cs.bbox_max[2], x, y, z, cvz)
                            if cvz < 0.0 and z >= cs.bbox_max[2] - 20.0:
                                landed_z = cs.bbox_max[2]
                            break
                    if first_hit is not None:
                        break
                self.assertIsNotNone(landed_z, f"{tn} [{case_name}] slammed into obstacle: first_hit={first_hit}")
                self.assertAlmostEqual(
                    landed_z, target_z, delta=16.0,
                    msg=f"{tn} [{case_name}] landed at Z={landed_z}, expected Z={target_z}",
                )

    def test_v14_new_brushes_16u_snapped_and_zero_overlaps(self) -> None:
        if not V13_VMF.exists():
            self.skipTest("src/koth_playtest_v13.vmf not found")
        vmf13 = am.parse_vmf(V13_VMF)
        ids13 = set()

        def collect_ids(blk) -> None:
            bid = blk.get("id")
            if bid:
                ids13.add(bid)
            for ch in blk.children:
                collect_ids(ch)

        collect_ids(vmf13)

        solids14 = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids14.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, "func_detail")
                    if cs:
                        solids14.append(("func_detail", sb.get("id") or "", cs))

        new_solids = [s for s in solids14 if s[1] not in ids13]
        self.assertGreater(len(new_solids), 80)

        for cn, sid, cs in new_solids:
            for v in (*cs.bbox_min, *cs.bbox_max):
                self.assertAlmostEqual(
                    v, round(v / 16.0) * 16.0, places=2,
                    msg=f"New v14 {cn} solid {sid} off 16u grid: {cs.bbox_min}..{cs.bbox_max}",
                )

        for cn1, id1, cs1 in new_solids:
            for cn2, id2, cs2 in solids14:
                if id1 == id2 or (id2 not in ids13 and id2 < id1):
                    continue
                ox = min(cs1.bbox_max[0], cs2.bbox_max[0]) - max(cs1.bbox_min[0], cs2.bbox_min[0])
                oy = min(cs1.bbox_max[1], cs2.bbox_max[1]) - max(cs1.bbox_min[1], cs2.bbox_min[1])
                oz = min(cs1.bbox_max[2], cs2.bbox_max[2]) - max(cs1.bbox_min[2], cs2.bbox_min[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"New v14 {cn1}({id1}) overlaps {cn2}({id2}) by ({ox:.1f},{oy:.1f},{oz:.1f})",
                )

    def test_v14_watertight_basement_access_airtubes_and_nobuilds(self) -> None:
        by_name = {(e.get("targetname") or "").lower(): e for e in self.ents if e.get("targetname")}
        # 1. All 3 new Air-Tube pairs (2 skylight + 1 basement return)
        for prefix in ("airtube_pipe_west", "airtube_pipe_east", "airtube_basement_pipe"):
            for part in ("entry_red", "entry_blu", "col_red", "col_blu"):
                self.assertIn(f"{prefix}_{part}", by_name, f"Missing v14 air-tube push {prefix}_{part}")

        # 2. Watertight under-pipe chamber world solids present on both North and South sides
        world_boxes = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    world_boxes.append(([round(v) for v in cs.bbox_min], [round(v) for v in cs.bbox_max]))

        # Check North & South chamber floors (Z=16..48) and back walls (Z=48..288)
        self.assertIn(([160, 1536, 16], [448, 1776, 48]), world_boxes, "Missing North under-pipe chamber floor")
        self.assertIn(([-448, -1776, 16], [-160, -1536, 48]), world_boxes, "Missing South under-pipe chamber floor")
        self.assertIn(([160, 1744, 48], [448, 1776, 288]), world_boxes, "Missing North under-pipe chamber back wall")
        self.assertIn(([-448, -1776, 48], [-160, -1744, 288]), world_boxes, "Missing South under-pipe chamber back wall")
        # Check >=128u pipe bypass walkway (Y=±[1744,1904], Z=288..320)
        self.assertIn(([192, 1744, 288], [416, 1904, 320]), world_boxes, "Missing North 128u pipe bypass walkway")
        self.assertIn(([-416, -1904, 288], [-192, -1744, 320]), world_boxes, "Missing South 128u pipe bypass walkway")

        # 3. Pipe-roof func_nobuilds extended to Z=960 covering cantilevered balconies (|Y|>=1360)
        pipe_nobuilds = [
            am.entity_bbox(e)
            for e in self.ents
            if (e.get("classname") or "").lower() == "func_nobuild"
            and am.entity_bbox(e)
            and am.entity_bbox(e)[1][2] >= 960.0
            and abs(am.entity_bbox(e)[0][0]) >= 1200.0
            and (am.entity_bbox(e)[0][1] >= 1300.0 or am.entity_bbox(e)[1][1] <= -1300.0)
        ]
        self.assertGreaterEqual(len(pipe_nobuilds), 2, "Expected North & South Z=960 pipe-roof/balcony func_nobuilds")

    def test_v14_basement_ramp_clearance_and_roofhouse_sightlines(self) -> None:
        """Verify 48x48x82 standing clearance on basement ramp-down, clear Z=544->672 ramp entry, and Roof-House window."""
        solids = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_door", "func_movelinear"):
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, cn)
                    if cs:
                        solids.append((cn, sb.get("id") or "", cs))

        # 1. Legacy crates 25461/25468 blocking Z=544->672 ramp entrance must be removed
        solid_ids = {sid for _cn, sid, _cs in solids}
        self.assertNotIn("25461", solid_ids, "Legacy crate 25461 still blocks North Z=544->672 ramp entrance")
        self.assertNotIn("25468", solid_ids, "Legacy crate 25468 still blocks South Z=544->672 ramp entrance")

        # 2. Under-pipe basement ramp-down (Y=1600..1744, Z=208..320, 37.9 deg <= 38 deg) must have
        #    zero head-bonk on Z=288 and >= 64u drop shaft between Y=1600 and cliff Y=1536
        for y in range(1600, 1716, 4):
            z_surf = 208.0 + 112.0 * (y - 1600.0) / 144.0
            for cn, sid, cs in solids:
                if round(cs.bbox_min[0]) == 320 and round(cs.bbox_max[0]) == 416 and round(cs.bbox_min[1]) == 1600:
                    continue
                self.assertFalse(
                    min(368.0 + 24.0, cs.bbox_max[0]) > max(368.0 - 24.0, cs.bbox_min[0]) + 0.5
                    and min(y + 24.0, cs.bbox_max[1]) > max(y - 24.0, cs.bbox_min[1]) + 0.5
                    and min(z_surf + 82.0, cs.bbox_max[2]) > max(z_surf + 1.0, cs.bbox_min[2]) + 0.5,
                    f"Standing player on basement ramp at Y={y} (Z={z_surf:.1f}) hits {cn}({sid})",
                )
        # Drop shaft check at Y=1568 (center of 64u gap [1536, 1600]), Z=48..200
        for z in (48.0, 120.0, 192.0):
            for cn, sid, cs in solids:
                self.assertFalse(
                    min(368.0 + 24.0, cs.bbox_max[0]) > max(368.0 - 24.0, cs.bbox_min[0]) + 0.5
                    and min(1568.0 + 24.0, cs.bbox_max[1]) > max(1568.0 - 24.0, cs.bbox_min[1]) + 0.5
                    and min(z + 82.0, cs.bbox_max[2]) > max(z + 1.0, cs.bbox_min[2]) + 0.5,
                    f"Player dropping at (368, 1568, {z}) hits {cn}({sid})",
                )

        # 3. Roof-House Perch (Z=752) has clear LOS through Z=[752,896] window to Mid Ramp,
        #    while symmetric Roof-House-to-Roof-House duel is blocked by Rocket Fairing cap
        def _ray_blocked(p0, p1):
            dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            for cn, sid, cs in solids:
                tmin, tmax, hit = 0.0, 1.0, True
                for i, d in enumerate((dx, dy, dz)):
                    if abs(d) < 1e-9:
                        if p0[i] < cs.bbox_min[i] or p0[i] > cs.bbox_max[i]:
                            hit = False
                            break
                    else:
                        t1 = (cs.bbox_min[i] - p0[i]) / d
                        t2 = (cs.bbox_max[i] - p0[i]) / d
                        if t1 > t2:
                            t1, t2 = t2, t1
                        tmin = max(tmin, t1)
                        tmax = min(tmax, t2)
                        if tmin > tmax:
                            hit = False
                            break
                if hit and 0.001 < tmin < 0.999:
                    return (cn, sid)
            return None

        self.assertIsNone(
            _ray_blocked((320.0, 1600.0, 820.0), (-576.0, 368.0, 660.0)),
            "Z=752 Roof-House Perch should have clear LOS to Mid Ramp through Z=[752,896] window",
        )
        self.assertIsNotNone(
            _ray_blocked((320.0, 1600.0, 820.0), (-320.0, -1600.0, 820.0)),
            "Symmetric Roof-House-to-Roof-House sniper duel must be blocked by Rocket Fairing upper cap",
        )


class TestV15MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V15_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v15.vmf not found")
        prt = V15_PRT if V15_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V15_VMF, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(V15_VMF)
        cls.ents = cls.vmf.get_children("entity")

    def test_v15_zero_structural_criticals_and_symmetry(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gp_crit),
            0,
            f"Unexpected v15 structural CRITICALs: {[f'{f.category}: {f.message}' for f in non_gp_crit]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        self.assertEqual(len(self.gp["io_issues"]), 0)
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

    def test_v15_zero_floating_solids_props_and_pickups(self) -> None:
        """Permanent QA guard: 0 zero-face-contact static solids, 0 floating props (>4u), 0 floating pickups (>24u)."""
        import math
        import struct

        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX",
            "TOOLS/TOOLSPLAYERCLIP",
            "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER",
            "TOOLS/TOOLSNODRAW",
            "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []

        def _collect(owner_cn: str, solid_list) -> None:
            for s in solid_list:
                si = am.analyze_solid(s)
                mats = [m.upper() for m in si.materials]
                if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                    continue
                static_solids.append((owner_cn, s.get("id") or "", (*si.bbox_min, *si.bbox_max)))

        for w in self.vmf.get_children("world"):
            _collect("world", w.get_children("solid"))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                _collect(cn, e.get_children("solid"))

        # 1. Zero-face-contact static solids
        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        floating_solids = [
            (cn, sid, bb)
            for i, (cn, sid, bb) in enumerate(static_solids)
            if not any(_face_contact(bb, static_solids[j][2]) for j in range(len(static_solids)) if i != j)
        ]
        self.assertEqual(
            floating_solids,
            [],
            f"Found zero-face-contact floating static solids in v15: {[(c, s) for c, s, _ in floating_solids]}",
        )

        # 1b. Single connected component (zero floating multi-solid islands)
        n_stat = len(static_solids)
        parent = list(range(n_stat))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n_stat):
            ai = static_solids[i][2]
            for j in range(i + 1, n_stat):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        comp_roots = {_find(i) for i in range(n_stat)}
        self.assertEqual(
            len(comp_roots),
            1,
            f"Static solids in v15 split into {len(comp_roots)} disconnected components (floating island detected)",
        )

        # 2. Zero floating pickups (> 24u above solid floor)
        floating_pickups = []
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if not (cn.startswith("item_healthkit") or cn.startswith("item_ammopack")):
                continue
            org = am.parse_vec3(e.get("origin"))
            self.assertIsNotNone(org)
            ox, oy, oz = org
            best_z = max(
                (
                    bb[5]
                    for _, _, bb in static_solids
                    if bb[0] - 8.0 <= ox <= bb[3] + 8.0
                    and bb[1] - 8.0 <= oy <= bb[4] + 8.0
                    and bb[5] <= oz + 2.0
                ),
                default=-99999.0,
            )
            if oz - best_z > 24.0:
                floating_pickups.append((e.get("id"), cn, org, best_z, oz - best_z))
        self.assertEqual(
            floating_pickups,
            [],
            f"Found floating pickups (>24u above floor) in v15: {floating_pickups}",
        )

        # 3. Zero floating props (> 4u hover from brush or transitively supported prop, using VPK studiohdr_t)
        vpk_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")
        if vpk_dir.exists():
            data = vpk_dir.read_bytes()
            pos = 28
            vpk_idx = {}

            def _read_cstr(buf: bytes, p: int):
                end = buf.index(0, p)
                return buf[p:end].decode("ascii", errors="replace"), end + 1

            while pos < len(data):
                ext, pos = _read_cstr(data, pos)
                if not ext:
                    break
                while True:
                    path, pos = _read_cstr(data, pos)
                    if not path:
                        break
                    while True:
                        fn, pos = _read_cstr(data, pos)
                        if not fn:
                            break
                        _crc, pl, ai, eo, el, _term = struct.unpack_from("<IHHIHH", data, pos)
                        pos += 18 + pl
                        if ext == "mdl":
                            vpk_idx[f"{path}/{fn}.{ext}".lower()] = (ai, eo, el, pl)

            hull_cache = {}

            def _get_hull(model_path: str):
                k = model_path.replace("\\", "/").lower()
                if k in hull_cache:
                    return hull_cache[k]
                if k not in vpk_idx:
                    return None
                ai, eo, _el, _pl = vpk_idx[k]
                if ai == 0x7FFF:
                    return None
                with (vpk_dir.parent / f"tf2_misc_{ai:03d}.vpk").open("rb") as f:
                    f.seek(eo)
                    hdr = f.read(160)
                res = (struct.unpack_from("<3f", hdr, 104), struct.unpack_from("<3f", hdr, 116))
                hull_cache[k] = res
                return res

            def _rot_bbox(orig, ang, hmin, hmax):
                p, y, r = [math.radians(a) for a in ang]
                cp, sp = math.cos(p), math.sin(p)
                cy, sy = math.cos(y), math.sin(y)
                cr, sr = math.cos(r), math.sin(r)
                xs, ys, zs = [], [], []
                for vx in (hmin[0], hmax[0]):
                    for vy in (hmin[1], hmax[1]):
                        for vz in (hmin[2], hmax[2]):
                            y1 = vy * cr - vz * sr
                            z1 = vy * sr + vz * cr
                            x1 = vx
                            x2 = x1 * cp + z1 * sp
                            z2 = -x1 * sp + z1 * cp
                            y2 = y1
                            x3 = x2 * cy - y2 * sy + orig[0]
                            y3 = x2 * sy + y2 * cy + orig[1]
                            z3 = z2 + orig[2]
                            xs.append(x3)
                            ys.append(y3)
                            zs.append(z3)
                return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

            props = []
            for e in self.ents:
                cn = (e.get("classname") or "").lower()
                if not cn.startswith("prop_"):
                    continue
                m = e.get("model") or ""
                h = _get_hull(m)
                if not h:
                    continue
                orig = am.parse_vec3(e.get("origin")) or (0.0, 0.0, 0.0)
                ang = am.parse_vec3(e.get("angles")) or (0.0, 0.0, 0.0)
                props.append((e.get("id") or "", cn, m, orig, _rot_bbox(orig, ang, h[0], h[1])))

            def _touches(a, b, tol: float = 4.0) -> bool:
                return (
                    a[0] <= b[3] + tol and a[3] >= b[0] - tol
                    and a[1] <= b[4] + tol and a[4] >= b[1] - tol
                    and a[2] <= b[5] + tol and a[5] >= b[2] - tol
                )

            supported = {i for i, p in enumerate(props) if any(_touches(p[4], s[2], 4.0) for s in static_solids)}
            changed = True
            while changed:
                changed = False
                for i, p in enumerate(props):
                    if i in supported:
                        continue
                    if any(_touches(p[4], props[j][4], 4.0) for j in supported):
                        supported.add(i)
                        changed = True

            floating_props = [(props[i][0], props[i][2], props[i][3]) for i in range(len(props)) if i not in supported]
            self.assertEqual(
                floating_props,
                [],
                f"Found floating props (>4u hover) in v15: {floating_props}",
            )

    def test_v15_removed_floating_garbage_and_preserved_trimp_curves(self) -> None:
        all_solid_ids = set()
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                all_solid_ids.add(sb.get("id") or "")
        for e in self.ents:
            for sb in e.get_children("solid"):
                all_solid_ids.add(sb.get("id") or "")

        must_be_gone = {
            "23291", "23297", "23303", "23310",
            "23317", "23324", "23331", "23338", "23345", "23352", "23359", "23366",
            "22925", "22932",
            "21092", "21098", "21104", "21110", "10509", "10998",
            "21116", "21123", "21304", "21311", "21318", "21339",
        }
        still_present = sorted(must_be_gone & all_solid_ids)
        self.assertEqual(still_present, [], f"Removed floating brushes still present in v15: {still_present}")

        must_remain = {"21256", "21262", "21280", "21286"}
        missing_trimp = sorted(must_remain - all_solid_ids)
        self.assertEqual(missing_trimp, [], f"Grounded v8 dirt trimp curves accidentally removed: {missing_trimp}")

    def test_v15_new_brushes_16u_snapped_and_zero_overlaps(self) -> None:
        if not V14_VMF.exists():
            self.skipTest("src/koth_playtest_v14.vmf not found")
        vmf14 = am.parse_vmf(V14_VMF)
        ids14 = set()

        def _collect_ids(blk) -> None:
            bid = blk.get("id")
            if bid:
                ids14.add(bid)
            for ch in blk.children:
                _collect_ids(ch)

        _collect_ids(vmf14)

        solids15 = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids15.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, "func_detail")
                    if cs:
                        solids15.append(("func_detail", sb.get("id") or "", cs))

        new_solids = [(cn, sid, cs) for cn, sid, cs in solids15 if sid not in ids14]
        self.assertGreaterEqual(len(new_solids), 80)

        for cn, sid, cs in new_solids:
            for c in (*cs.bbox_min, *cs.bbox_max):
                self.assertAlmostEqual(c % 16.0, 0.0, delta=0.01, msg=f"New v15 solid {cn}({sid}) off 16u grid: {c}")

        overlaps = []
        for i, (cn1, sid1, cs1) in enumerate(new_solids):
            for cn2, sid2, cs2 in solids15:
                if sid1 == sid2:
                    continue
                if sid2 not in ids14 and sid2 < sid1:
                    continue
                ox = min(cs1.bbox_max[0], cs2.bbox_max[0]) - max(cs1.bbox_min[0], cs2.bbox_min[0])
                oy = min(cs1.bbox_max[1], cs2.bbox_max[1]) - max(cs1.bbox_min[1], cs2.bbox_min[1])
                oz = min(cs1.bbox_max[2], cs2.bbox_max[2]) - max(cs1.bbox_min[2], cs2.bbox_min[2])
                if ox > 0.5 and oy > 0.5 and oz > 0.5:
                    overlaps.append((sid1, sid2, round(ox, 1), round(oy, 1), round(oz, 1)))
        self.assertEqual(overlaps, [], f"New v15 brushes overlap existing solids: {overlaps[:10]}")

        # New v15 brushes must NOT overlap trigger_push, trigger_teleport, or moving brush entities
        blocked_cns = {"trigger_push", "trigger_teleport", "func_door", "func_tracktrain", "func_movelinear", "func_rotating"}
        ent_overlaps = []
        for e in self.ents:
            ecn = (e.get("classname") or "").lower()
            if ecn not in blocked_cns:
                continue
            etn = e.get("targetname") or ""
            for sb in e.get_children("solid"):
                cs2 = gc.parse_convex_solid(sb, ecn)
                if not cs2:
                    continue
                for _, sid1, cs1 in new_solids:
                    ox = min(cs1.bbox_max[0], cs2.bbox_max[0]) - max(cs1.bbox_min[0], cs2.bbox_min[0])
                    oy = min(cs1.bbox_max[1], cs2.bbox_max[1]) - max(cs1.bbox_min[1], cs2.bbox_min[1])
                    oz = min(cs1.bbox_max[2], cs2.bbox_max[2]) - max(cs1.bbox_min[2], cs2.bbox_min[2])
                    if ox > 0.5 and oy > 0.5 and oz > 0.5:
                        ent_overlaps.append((sid1, f"{ecn}:{etn}", round(ox, 1), round(oy, 1), round(oz, 1)))
        self.assertEqual(
            ent_overlaps,
            [],
            f"New v15 brushes overlap trigger_push/teleport/moving entities: {ent_overlaps[:10]}",
        )

        # New v15 brushes must NOT embed inside solid prop_static/prop_dynamic hulls
        vpk_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")
        if vpk_dir.exists():
            import math
            import struct

            data = vpk_dir.read_bytes()
            pos = 28
            vpk_idx = {}

            def _read_cstr(buf: bytes, p: int):
                end = buf.index(0, p)
                return buf[p:end].decode("ascii", errors="replace"), end + 1

            while pos < len(data):
                ext, pos = _read_cstr(data, pos)
                if not ext:
                    break
                while True:
                    path, pos = _read_cstr(data, pos)
                    if not path:
                        break
                    while True:
                        fn, pos = _read_cstr(data, pos)
                        if not fn:
                            break
                        _crc, pl, ai, eo, el, _term = struct.unpack_from("<IHHIHH", data, pos)
                        pos += 18 + pl
                        if ext == "mdl":
                            vpk_idx[f"{path}/{fn}.{ext}".lower()] = (ai, eo, el, pl)

            hull_cache = {}

            def _get_hull(m: str):
                k = m.replace("\\", "/").lower()
                if k in hull_cache:
                    return hull_cache[k]
                if k not in vpk_idx:
                    return None
                ai, eo, _el, _pl = vpk_idx[k]
                if ai == 0x7FFF:
                    return None
                with (vpk_dir.parent / f"tf2_misc_{ai:03d}.vpk").open("rb") as f:
                    f.seek(eo)
                    hdr = f.read(160)
                res = (struct.unpack_from("<3f", hdr, 104), struct.unpack_from("<3f", hdr, 116))
                hull_cache[k] = res
                return res

            def _rot_bbox(orig, ang, hmin, hmax):
                p, y, r = [math.radians(a) for a in ang]
                cp, sp = math.cos(p), math.sin(p)
                cy, sy = math.cos(y), math.sin(y)
                cr, sr = math.cos(r), math.sin(r)
                xs, ys, zs = [], [], []
                for vx in (hmin[0], hmax[0]):
                    for vy in (hmin[1], hmax[1]):
                        for vz in (hmin[2], hmax[2]):
                            y1 = vy * cr - vz * sr
                            z1 = vy * sr + vz * cr
                            x1 = vx
                            x2 = x1 * cp + z1 * sp
                            z2 = -x1 * sp + z1 * cp
                            y2 = y1
                            xs.append(x2 * cy - y2 * sy + orig[0])
                            ys.append(x2 * sy + y2 * cy + orig[1])
                            zs.append(z2 + orig[2])
                return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

            prop_overlaps = []
            for e in self.ents:
                ecn = (e.get("classname") or "").lower()
                if not ecn.startswith("prop_") or (e.get("solid") or "6") == "0":
                    continue
                h = _get_hull(e.get("model") or "")
                if not h:
                    continue
                pbb = _rot_bbox(am.parse_vec3(e.get("origin")) or (0, 0, 0), am.parse_vec3(e.get("angles")) or (0, 0, 0), h[0], h[1])
                for _, sid1, cs1 in new_solids:
                    ox = min(cs1.bbox_max[0], pbb[3]) - max(cs1.bbox_min[0], pbb[0])
                    oy = min(cs1.bbox_max[1], pbb[4]) - max(cs1.bbox_min[1], pbb[1])
                    oz = min(cs1.bbox_max[2], pbb[5]) - max(cs1.bbox_min[2], pbb[2])
                    if ox > 2.0 and oy > 2.0 and oz > 2.0:
                        prop_overlaps.append((sid1, e.get("id"), Path(e.get("model") or "").name, round(ox, 1), round(oy, 1), round(oz, 1)))
            self.assertEqual(
                prop_overlaps,
                [],
                f"New v15 brushes embed into solid props: {prop_overlaps[:10]}",
            )


class TestV16MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V16_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v16.vmf not found")
        prt = V16_PRT if V16_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V16_VMF, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(V16_VMF)
        cls.ents = cls.vmf.get_children("entity")
        cls.by_name = {(e.get("targetname") or "").lower(): e for e in cls.ents if e.get("targetname")}

    def test_v16_zero_structural_criticals_and_symmetry(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gp_crit),
            0,
            f"Unexpected v16 structural CRITICALs: {[f'{f.category}: {f.message}' for f in non_gp_crit]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        self.assertEqual(len(self.gp["io_issues"]), 0, f"IO issues: {self.gp['io_issues']}")
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

    def test_v16_rotating_chandelier_grounded_and_non_solid(self) -> None:
        import math

        self.assertIn("mid_glass_chandelier", self.by_name)
        ch = self.by_name["mid_glass_chandelier"]
        self.assertEqual((ch.get("classname") or "").lower(), "func_rotating")
        self.assertEqual((ch.get("spawnflags") or "").strip(), "65")
        self.assertAlmostEqual(float(ch.get("maxspeed") or 0), 24.0, places=2)

        solids = [am.analyze_solid(s) for s in ch.get_children("solid")]
        self.assertGreaterEqual(len(solids), 20)
        mats = {m.upper() for si in solids for m in si.materials}
        self.assertIn("GLASS/GLASSWINDOW001A", mats)
        self.assertIn("METAL/IBEAM001B", mats)

        for si in solids:
            self.assertGreaterEqual(si.bbox_min[2], 464.0 - 0.1)
            self.assertLessEqual(si.bbox_max[2], 576.0 + 0.1)
            for cx in (si.bbox_min[0], si.bbox_max[0]):
                for cy in (si.bbox_min[1], si.bbox_max[1]):
                    self.assertLessEqual(math.hypot(cx, cy), 256.0 + 0.1)

        # Chandelier must have 0 internal overlaps and form 1 single face-connected component (no floating petals/ribs)
        ch_bbs = [(*si.bbox_min, *si.bbox_max) for si in solids]
        n_ch = len(ch_bbs)
        parent = list(range(n_ch))

        def _ch_find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n_ch):
            a = ch_bbs[i]
            for j in range(i + 1, n_ch):
                b = ch_bbs[j]
                ox = min(a[3], b[3]) - max(a[0], b[0])
                oy = min(a[4], b[4]) - max(a[1], b[1])
                oz = min(a[5], b[5]) - max(a[2], b[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"Chandelier internal brush overlap between solids {i} and {j}: ({ox:.1f},{oy:.1f},{oz:.1f})",
                )
                if ox >= -0.5 and oy >= -0.5 and oz >= -0.5 and sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2:
                    ri, rj = _ch_find(i), _ch_find(j)
                    if ri != rj:
                        parent[ri] = rj
        self.assertEqual(
            len({_ch_find(i) for i in range(n_ch)}),
            1,
            "Chandelier solids are not a single face-connected component (floating glass petals or detached ribs)",
        )

        # 360-degree rotational sweep cylinder (R < 256, Z = 464..544) must be clear of all static solids
        world = self.vmf.get_children("world")[0]
        for s_list in [world.get_children("solid")] + [
            e.get_children("solid")
            for e in self.ents
            if (e.get("classname") or "").lower() in ("func_detail", "func_brush")
        ]:
            for s in s_list:
                si = am.analyze_solid(s)
                if si.bbox_max[2] <= 464.5 or si.bbox_min[2] >= 543.5:
                    continue
                cx = max(si.bbox_min[0], min(0.0, si.bbox_max[0]))
                cy = max(si.bbox_min[1], min(0.0, si.bbox_max[1]))
                self.assertGreaterEqual(
                    math.hypot(cx, cy),
                    256.0 - 0.1,
                    f"Static solid {s.get('id')} intrudes into chandelier 360-deg sweep cylinder",
                )

        # Grounded central steel spindle anchored to underside of 23466 (Z=576)
        has_spindle = False
        for e in self.ents:
            if (e.get("classname") or "").lower() != "func_detail":
                continue
            for s in e.get_children("solid"):
                si = am.analyze_solid(s)
                if (
                    abs(si.bbox_min[0] + 16.0) < 0.5
                    and abs(si.bbox_max[0] - 16.0) < 0.5
                    and abs(si.bbox_min[1] + 16.0) < 0.5
                    and abs(si.bbox_max[1] - 16.0) < 0.5
                    and abs(si.bbox_max[2] - 576.0) < 0.5
                ):
                    has_spindle = True
        self.assertTrue(has_spindle, "Missing grounded central steel spindle anchored to girder 23466 (Z=576)")

        # logic_auto OnMultiNewRound restarts mid_glass_chandelier
        la_conns = [
            (k, v)
            for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"
            for cb in e.get_children("connections")
            for k, v in cb.props
        ]
        self.assertTrue(
            any(k == "OnMultiNewRound" and v.startswith("mid_glass_chandelier,Start,") for k, v in la_conns),
            "logic_auto missing OnMultiNewRound -> mid_glass_chandelier,Start",
        )

    def test_v16_cp_trapdoor_recessed_pocket_zero_overlaps_and_io(self) -> None:
        # Old narrow under-CP grate/frame & unsplit bridge 1495 must be gone
        world = self.vmf.get_children("world")[0]
        world_ids = {s.get("id") or "" for s in world.get_children("solid")}
        self.assertNotIn("1495", world_ids)
        detail_ids = {
            s.get("id") or ""
            for e in self.ents if (e.get("classname") or "").lower() == "func_detail"
            for s in e.get_children("solid")
        }
        for old_id in ("23551", "23523", "23530", "23537", "23544", "20391", "20398", "20405", "20412"):
            self.assertNotIn(old_id, detail_ids)

        # Two symmetric func_movelinear trapdoor leaves at Z=[288,304]
        for tn, exp_bb, exp_dir in (
            ("cp_trapdoor_west", (-144.0, -144.0, 288.0, 0.0, 144.0, 304.0), "0 180 0"),
            ("cp_trapdoor_east", (0.0, -144.0, 288.0, 144.0, 144.0, 304.0), "0 0 0"),
        ):
            self.assertIn(tn, self.by_name)
            ent = self.by_name[tn]
            self.assertEqual((ent.get("classname") or "").lower(), "func_movelinear")
            self.assertEqual((ent.get("movedir") or "").strip(), exp_dir)
            self.assertEqual((ent.get("movedistance") or "").strip(), "144")
            self.assertEqual((ent.get("dmg") or "0").strip(), "0")
            self.assertEqual((ent.get("blockdamage") or "0").strip(), "0")
            bb = am.entity_bbox(ent)
            self.assertIsNotNone(bb)
            got = (*bb[0], *bb[1])
            for a, b in zip(got, exp_bb):
                self.assertAlmostEqual(a, b, places=2)

        # Verify ZERO volume overlap of both trapdoor leaves in BOTH closed AND fully-open retracted states
        static_bbs = []
        for s in world.get_children("solid"):
            si = am.analyze_solid(s)
            static_bbs.append(("world", s.get("id") or "", (*si.bbox_min, *si.bbox_max)))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    static_bbs.append(("func_detail", s.get("id") or "", (*si.bbox_min, *si.bbox_max)))

        leaf_states = [
            ("west_closed", (-144.0, -144.0, 288.0, 0.0, 144.0, 304.0)),
            ("west_open", (-288.0, -144.0, 288.0, -144.0, 144.0, 304.0)),
            ("east_closed", (0.0, -144.0, 288.0, 144.0, 144.0, 304.0)),
            ("east_open", (144.0, -144.0, 288.0, 288.0, 144.0, 304.0)),
        ]
        for lname, lb in leaf_states:
            for cn, sid, sb in static_bbs:
                ox = min(lb[3], sb[3]) - max(lb[0], sb[0])
                oy = min(lb[4], sb[4]) - max(lb[1], sb[1])
                oz = min(lb[5], sb[5]) - max(lb[2], sb[2])
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"Trapdoor {lname} overlaps {cn}({sid}) by ({ox:.1f},{oy:.1f},{oz:.1f})",
                )

        # Zero playerclip ledges protruding over the 288x288u shaft (X[-144,144] Y[-144,144] Z[256,400])
        for e in self.ents:
            if (e.get("classname") or "").lower() != "func_detail":
                continue
            for s in e.get_children("solid"):
                si = am.analyze_solid(s)
                if not any("PLAYERCLIP" in m.upper() for m in si.materials):
                    continue
                ox = min(si.bbox_max[0], 144.0) - max(si.bbox_min[0], -144.0)
                oy = min(si.bbox_max[1], 144.0) - max(si.bbox_min[1], -144.0)
                oz = min(si.bbox_max[2], 400.0) - max(si.bbox_min[2], 256.0)
                self.assertFalse(
                    ox > 0.5 and oy > 0.5 and oz > 0.5,
                    f"Playerclip solid {s.get('id')} protrudes into 288x288u CP shaft",
                )

        # func_nobuild covers the trapdoor shaft with explicit disallow flags
        self.assertIn("cp_trapdoor_nobuild", self.by_name)
        nb = self.by_name["cp_trapdoor_nobuild"]
        for k in ("AllowDispensers", "AllowSentry", "AllowTeleporters"):
            self.assertEqual((nb.get(k) or "").strip(), "0", f"cp_trapdoor_nobuild missing {k}=0")

        # Capture I/O wiring via cp_trapdoor_relay + cp_koth_prop DisableCollision/EnableCollision
        self.assertIn("cp_trapdoor_relay", self.by_name)
        relay = self.by_name["cp_trapdoor_relay"]
        r_conns = [v for cb in relay.get_children("connections") for k, v in cb.props if k == "OnTrigger"]
        for expected in (
            "cp_trapdoor_west,Open,,0.5,-1",
            "cp_trapdoor_east,Open,,0.5,-1",
            "cp_koth_prop,DisableCollision,,0.5,-1",
            "cp_koth_prop,Disable,,0.5,-1",
            "cp_trapdoor_west,Close,,7.5,-1",
            "cp_trapdoor_east,Close,,7.5,-1",
            "cp_koth_prop,Enable,,7.8,-1",
            "cp_koth_prop,EnableCollision,,7.8,-1",
        ):
            self.assertIn(expected, r_conns, f"Missing cp_trapdoor_relay I/O: {expected}")

        cap_areas = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_capture_area"]
        self.assertEqual(len(cap_areas), 1)
        cap_conns = [(k, v) for cb in cap_areas[0].get_children("connections") for k, v in cb.props]
        self.assertTrue(any(k == "OnCapTeam1" and v.startswith("cp_trapdoor_relay,Trigger,") for k, v in cap_conns))
        self.assertTrue(any(k == "OnCapTeam2" and v.startswith("cp_trapdoor_relay,Trigger,") for k, v in cap_conns))

    def test_v16_vault_tesla_hurt_point_tesla_and_non_overlapping_water(self) -> None:
        # trigger_hurt configuration
        self.assertIn("vault_tesla_hurt", self.by_name)
        th = self.by_name["vault_tesla_hurt"]
        self.assertEqual((th.get("classname") or "").lower(), "trigger_hurt")
        self.assertEqual((th.get("StartDisabled") or "").strip(), "1")
        self.assertEqual((th.get("damagetype") or "").strip(), "256")
        self.assertEqual((th.get("damage") or "").strip(), "4")
        self.assertEqual((th.get("nodmgforce") or "").strip(), "1")
        self.assertEqual((th.get("spawnflags") or "").strip(), "1")

        # Wired to cp_trapdoor_relay (Enable 0.5s, Disable 10.5s)
        relay = self.by_name["cp_trapdoor_relay"]
        r_conns = [v for cb in relay.get_children("connections") for k, v in cb.props if k == "OnTrigger"]
        self.assertIn("vault_tesla_hurt,Enable,,0.5,-1", r_conns)
        self.assertIn("vault_tesla_hurt,Disable,,10.5,-1", r_conns)

        # point_tesla present with sprites/lgtning.vmt; ambient trickle explicitly turned on by logic_auto
        self.assertIn("vault_tesla_fx", self.by_name)
        pt = self.by_name["vault_tesla_fx"]
        self.assertEqual((pt.get("classname") or "").lower(), "point_tesla")
        self.assertEqual((pt.get("texture") or "").lower(), "sprites/lgtning.vmt")
        self.assertIn("vault_tesla_ambient", self.by_name)
        la_conns = [
            (k, v)
            for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"
            for cb in e.get_children("connections")
            for k, v in cb.props
        ]
        self.assertTrue(
            any(k == "OnMultiNewRound" and v.startswith("vault_tesla_ambient,TurnOn,") for k, v in la_conns),
            "logic_auto missing OnMultiNewRound -> vault_tesla_ambient,TurnOn (point_tesla starts OFF by default in Source)",
        )

        # Non-overlapping water brushes covering full 288x288u drop shaft
        world = self.vmf.get_children("world")[0]
        water_bbs = []
        solid_bbs = []
        for s in world.get_children("solid"):
            si = am.analyze_solid(s)
            if any("WATER" in m.upper() for m in si.materials):
                water_bbs.append((s.get("id") or "", (*si.bbox_min, *si.bbox_max)))
            else:
                solid_bbs.append(("world", s.get("id") or "", (*si.bbox_min, *si.bbox_max)))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    solid_bbs.append(("func_detail", s.get("id") or "", (*si.bbox_min, *si.bbox_max)))

        self.assertGreaterEqual(len(water_bbs), 8)
        for i in range(len(water_bbs)):
            id1, b1 = water_bbs[i]
            for j in range(i + 1, len(water_bbs)):
                id2, b2 = water_bbs[j]
                ox = min(b1[3], b2[3]) - max(b1[0], b2[0])
                oy = min(b1[4], b2[4]) - max(b1[1], b2[1])
                oz = min(b1[5], b2[5]) - max(b1[2], b2[2])
                self.assertFalse(ox > 0.5 and oy > 0.5 and oz > 0.5, f"Water {id1} overlaps water {id2}")
            for cn, sid, sb in solid_bbs:
                ox = min(b1[3], sb[3]) - max(b1[0], sb[0])
                oy = min(b1[4], sb[4]) - max(b1[1], sb[1])
                oz = min(b1[5], sb[5]) - max(b1[2], sb[2])
                self.assertFalse(ox > 0.5 and oy > 0.5 and oz > 0.5, f"Water {id1} overlaps {cn}({sid})")

    def test_v16_zero_floating_solids_props_and_pickups(self) -> None:
        """Zero-floating-geometry guard for v16, cleanly recognizing closed trapdoor support for cp_koth_prop."""
        import math
        import struct

        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX",
            "TOOLS/TOOLSPLAYERCLIP",
            "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER",
            "TOOLS/TOOLSNODRAW",
            "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []

        def _collect(owner_cn: str, solid_list) -> None:
            for s in solid_list:
                si = am.analyze_solid(s)
                mats = [m.upper() for m in si.materials]
                if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                    continue
                static_solids.append((owner_cn, s.get("id") or "", (*si.bbox_min, *si.bbox_max)))

        for w in self.vmf.get_children("world"):
            _collect("world", w.get_children("solid"))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                _collect(cn, e.get_children("solid"))

        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        floating_solids = [
            (cn, sid, bb)
            for i, (cn, sid, bb) in enumerate(static_solids)
            if not any(_face_contact(bb, static_solids[j][2]) for j in range(len(static_solids)) if i != j)
        ]
        self.assertEqual(
            floating_solids,
            [],
            f"Found zero-face-contact floating static solids in v16: {[(c, s) for c, s, _ in floating_solids]}",
        )

        # Single connected component
        n_stat = len(static_solids)
        parent = list(range(n_stat))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n_stat):
            ai = static_solids[i][2]
            for j in range(i + 1, n_stat):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        comp_roots = {_find(i) for i in range(n_stat)}
        self.assertEqual(len(comp_roots), 1, f"Static solids in v16 split into {len(comp_roots)} disconnected components")

        # Pickups grounded
        floating_pickups = []
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if not (cn.startswith("item_healthkit") or cn.startswith("item_ammopack")):
                continue
            org = am.parse_vec3(e.get("origin"))
            self.assertIsNotNone(org)
            ox, oy, oz = org
            best_z = max(
                (
                    bb[5]
                    for _, _, bb in static_solids
                    if bb[0] - 8.0 <= ox <= bb[3] + 8.0
                    and bb[1] - 8.0 <= oy <= bb[4] + 8.0
                    and bb[5] <= oz + 2.0
                ),
                default=-99999.0,
            )
            if oz - best_z > 24.0:
                floating_pickups.append((e.get("id"), cn, org, best_z, oz - best_z))
        self.assertEqual(floating_pickups, [], f"Found floating pickups in v16: {floating_pickups}")

        # Props grounded (recognizing closed cp_trapdoor_west/east support ONLY for cp_koth_prop)
        trapdoor_bbs = []
        for tn in ("cp_trapdoor_west", "cp_trapdoor_east"):
            ent = self.by_name.get(tn)
            if ent:
                bb = am.entity_bbox(ent)
                if bb:
                    trapdoor_bbs.append((*bb[0], *bb[1]))

        vpk_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")
        if vpk_dir.exists():
            data = vpk_dir.read_bytes()
            pos = 28
            vpk_idx = {}

            def _read_cstr(buf: bytes, p: int):
                end = buf.index(0, p)
                return buf[p:end].decode("ascii", errors="replace"), end + 1

            while pos < len(data):
                ext, pos = _read_cstr(data, pos)
                if not ext:
                    break
                while True:
                    path, pos = _read_cstr(data, pos)
                    if not path:
                        break
                    while True:
                        fn, pos = _read_cstr(data, pos)
                        if not fn:
                            break
                        _crc, pl, ai, eo, el, _term = struct.unpack_from("<IHHIHH", data, pos)
                        pos += 18 + pl
                        if ext == "mdl":
                            vpk_idx[f"{path}/{fn}.{ext}".lower()] = (ai, eo, el, pl)

            hull_cache = {}

            def _get_hull(model_path: str):
                k = model_path.replace("\\", "/").lower()
                if k in hull_cache:
                    return hull_cache[k]
                if k not in vpk_idx:
                    return None
                ai, eo, _el, _pl = vpk_idx[k]
                if ai == 0x7FFF:
                    return None
                with (vpk_dir.parent / f"tf2_misc_{ai:03d}.vpk").open("rb") as f:
                    f.seek(eo)
                    hdr = f.read(160)
                res = (struct.unpack_from("<3f", hdr, 104), struct.unpack_from("<3f", hdr, 116))
                hull_cache[k] = res
                return res

            def _rot_bbox(orig, ang, hmin, hmax):
                p, y, r = [math.radians(a) for a in ang]
                cp, sp = math.cos(p), math.sin(p)
                cy, sy = math.cos(y), math.sin(y)
                cr, sr = math.cos(r), math.sin(r)
                xs, ys, zs = [], [], []
                for vx in (hmin[0], hmax[0]):
                    for vy in (hmin[1], hmax[1]):
                        for vz in (hmin[2], hmax[2]):
                            y1 = vy * cr - vz * sr
                            z1 = vy * sr + vz * cr
                            x1 = vx
                            x2 = x1 * cp + z1 * sp
                            z2 = -x1 * sp + z1 * cp
                            y2 = y1
                            xs.append(x2 * cy - y2 * sy + orig[0])
                            ys.append(x2 * sy + y2 * cy + orig[1])
                            zs.append(z2 + orig[2])
                return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

            props = []
            for e in self.ents:
                cn = (e.get("classname") or "").lower()
                if not cn.startswith("prop_"):
                    continue
                m = e.get("model") or ""
                h = _get_hull(m)
                if not h:
                    continue
                orig = am.parse_vec3(e.get("origin")) or (0.0, 0.0, 0.0)
                ang = am.parse_vec3(e.get("angles")) or (0.0, 0.0, 0.0)
                props.append((e.get("id") or "", e.get("targetname") or "", m, orig, _rot_bbox(orig, ang, h[0], h[1])))

            def _touches(a, b, tol: float = 4.0) -> bool:
                return (
                    a[0] <= b[3] + tol and a[3] >= b[0] - tol
                    and a[1] <= b[4] + tol and a[4] >= b[1] - tol
                    and a[2] <= b[5] + tol and a[5] >= b[2] - tol
                )

            supported = set()
            for i, p in enumerate(props):
                if any(_touches(p[4], s[2], 4.0) for s in static_solids):
                    supported.add(i)
                elif p[1].lower() == "cp_koth_prop" and any(_touches(p[4], tb, 4.0) for tb in trapdoor_bbs):
                    supported.add(i)

            changed = True
            while changed:
                changed = False
                for i, p in enumerate(props):
                    if i in supported:
                        continue
                    if any(_touches(p[4], props[j][4], 4.0) for j in supported):
                        supported.add(i)
                        changed = True

            floating_props = [(props[i][0], props[i][2], props[i][3]) for i in range(len(props)) if i not in supported]
            self.assertEqual(floating_props, [], f"Found floating props (>4u hover) in v16: {floating_props}")

    def test_v16_new_brushes_16u_snapped_and_zero_overlaps(self) -> None:
        if not V15_VMF.exists():
            self.skipTest("src/koth_playtest_v15.vmf not found")
        vmf15 = am.parse_vmf(V15_VMF)
        ids15 = set()

        def _collect_ids(blk) -> None:
            bid = blk.get("id")
            if bid:
                ids15.add(bid)
            for ch in blk.children:
                _collect_ids(ch)

        _collect_ids(vmf15)

        solids16 = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids16.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, "func_detail")
                    if cs:
                        solids16.append(("func_detail", sb.get("id") or "", cs))

        new_solids = [(cn, sid, cs) for cn, sid, cs in solids16 if sid not in ids15]
        self.assertGreaterEqual(len(new_solids), 20)

        for cn, sid, cs in new_solids:
            for c in (*cs.bbox_min, *cs.bbox_max):
                self.assertAlmostEqual(
                    c,
                    round(c / 16.0) * 16.0,
                    places=2,
                    msg=f"New v16 solid {cn}({sid}) off 16u grid: {c}",
                )

        overlaps = []
        for cn1, sid1, cs1 in new_solids:
            for cn2, sid2, cs2 in solids16:
                if sid1 == sid2:
                    continue
                if sid2 not in ids15 and sid2 < sid1:
                    continue
                ox = min(cs1.bbox_max[0], cs2.bbox_max[0]) - max(cs1.bbox_min[0], cs2.bbox_min[0])
                oy = min(cs1.bbox_max[1], cs2.bbox_max[1]) - max(cs1.bbox_min[1], cs2.bbox_min[1])
                oz = min(cs1.bbox_max[2], cs2.bbox_max[2]) - max(cs1.bbox_min[2], cs2.bbox_min[2])
                if ox > 0.5 and oy > 0.5 and oz > 0.5:
                    overlaps.append((sid1, sid2, round(ox, 1), round(oy, 1), round(oz, 1)))
        self.assertEqual(overlaps, [], f"New v16 brushes overlap existing solids: {overlaps[:10]}")


class TestV17MapQA(unittest.TestCase):
    """Regression suite for v17 Dual Sky-Rim Monorail Loop, Stations & Air-Tubes."""

    @classmethod
    def setUpClass(cls) -> None:
        if not V17_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v17.vmf not found")
        cls.vmf = am.parse_vmf(V17_VMF)
        cls.ents = cls.vmf.get_children("entity")
        cls.by_name = {
            (e.get("targetname") or ""): e
            for e in cls.ents
            if e.get("targetname")
        }

    def test_v17_monorail_cars_loop_pauses_and_logic_auto(self) -> None:
        # 1. Both func_tracktrain cars exist with speed=320, dmg=0, orientationtype=1
        for cname, exp_target in (
            ("monorail_alpha", "monorail_pt_0"),
            ("monorail_beta", "monorail_pt_12"),
        ):
            self.assertIn(cname, self.by_name)
            car = self.by_name[cname]
            self.assertEqual((car.get("classname") or "").lower(), "func_tracktrain")
            self.assertEqual((car.get("target") or "").strip(), exp_target)
            self.assertEqual((car.get("speed") or "").strip(), "320")
            self.assertEqual((car.get("startspeed") or "").strip(), "0")
            self.assertEqual((car.get("dmg") or "").strip(), "0")
            self.assertEqual((car.get("orientationtype") or "").strip(), "1")
            self.assertGreaterEqual(len(car.get_children("solid")), 10)

        # 2. Valid closed 24-node path_track loop with exact 180-deg rotational symmetry
        visited = []
        cur = "monorail_pt_0"
        for _ in range(24):
            self.assertIn(cur, self.by_name, f"Missing path_track node {cur}")
            node = self.by_name[cur]
            self.assertEqual((node.get("classname") or "").lower(), "path_track")
            visited.append((cur, am.parse_vec3(node.get("origin"))))
            cur = (node.get("target") or "").strip()
        self.assertEqual(cur, "monorail_pt_0", "Monorail path_track loop is not closed")
        self.assertEqual(len({n for n, _ in visited}), 24)

        for i in range(12):
            _, p1 = visited[i]
            _, p2 = visited[i + 12]
            self.assertAlmostEqual(p1[0], -p2[0], places=1)
            self.assertAlmostEqual(p1[1], -p2[1], places=1)
            self.assertAlmostEqual(p1[2], p2[2], places=1)

        # 3. Clean 2.5s boarding pause on both RED (pt_0) & BLU (pt_12) stations
        for stop_name in ("monorail_pt_0", "monorail_pt_12"):
            stop_node = self.by_name[stop_name]
            conns = [
                (k, v)
                for cb in stop_node.get_children("connections")
                for k, v in cb.props
            ]
            self.assertIn(("OnPass", "!activator,Stop,,0,-1"), conns)
            self.assertIn(("OnPass", "!activator,StartForward,,2.5,-1"), conns)

        # 4. logic_auto (spawnflags=0) OnMultiNewRound reset & start for both cars
        las = [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]
        self.assertTrue(las)
        for la in las:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")
        la_conns = [
            (k, v)
            for la in las
            for cb in la.get_children("connections")
            for k, v in cb.props
        ]
        for cname in ("monorail_alpha", "monorail_beta"):
            self.assertTrue(
                any(k == "OnMultiNewRound" and v.startswith(f"{cname},StartForward,") for k, v in la_conns),
                f"logic_auto missing OnMultiNewRound -> {cname},StartForward",
            )

    def test_v17_monorail_sweep_envelope_and_new_brushes_zero_overlaps(self) -> None:
        if not V16_VMF.exists():
            self.skipTest("src/koth_playtest_v16.vmf not found")
        vmf16 = am.parse_vmf(V16_VMF)
        ids16 = set()

        def _collect(blk) -> None:
            bid = blk.get("id")
            if bid:
                ids16.add(bid)
            for ch in blk.children:
                _collect(ch)

        _collect(vmf16)

        solids17 = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids17.append(("world", sb.get("id") or "", cs))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, "func_detail")
                    if cs:
                        solids17.append(("func_detail", sb.get("id") or "", cs))

        # 1. All new v17 static brushes are 16u-snapped and have 0 overlaps
        new_solids = [(cn, sid, cs) for cn, sid, cs in solids17 if sid not in ids16]
        self.assertGreaterEqual(len(new_solids), 50)
        for cn, sid, cs in new_solids:
            for c in (*cs.bbox_min, *cs.bbox_max):
                self.assertAlmostEqual(
                    c, round(c / 16.0) * 16.0, places=2,
                    msg=f"New v17 solid {cn}({sid}) off 16u grid: {c}",
                )

        overlaps = []
        for cn1, sid1, cs1 in new_solids:
            for cn2, sid2, cs2 in solids17:
                if sid1 == sid2:
                    continue
                if sid2 not in ids16 and sid2 < sid1:
                    continue
                ox = min(cs1.bbox_max[0], cs2.bbox_max[0]) - max(cs1.bbox_min[0], cs2.bbox_min[0])
                oy = min(cs1.bbox_max[1], cs2.bbox_max[1]) - max(cs1.bbox_min[1], cs2.bbox_min[1])
                oz = min(cs1.bbox_max[2], cs2.bbox_max[2]) - max(cs1.bbox_min[2], cs2.bbox_min[2])
                if ox > 0.5 and oy > 0.5 and oz > 0.5:
                    overlaps.append((sid1, sid2, round(ox, 1), round(oy, 1), round(oz, 1)))
        self.assertEqual(overlaps, [], f"New v17 brushes overlap existing solids: {overlaps[:10]}")

        # 2. Full rotated 224x96x128u monorail car OBB sweep envelope along all 24 segments has 0 static-solid overlaps
        import math
        pts = [am.parse_vec3(self.by_name[f"monorail_pt_{i}"].get("origin")) for i in range(24)]
        sweep_hits = []
        for i in range(24):
            p0 = pts[i]
            p1 = pts[(i + 1) % 24]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            yaw = math.atan2(dy, dx)
            cy_a, sy_a = math.cos(yaw), math.sin(yaw)
            steps = max(8, int(math.hypot(dx, dy) // 32) + 1)
            for s in range(steps + 1):
                t = s / steps
                cx = p0[0] + dx * t
                cy = p0[1] + dy * t
                car_pts = [
                    (cx + lx * cy_a - ly * sy_a, cy + lx * sy_a + ly * cy_a)
                    for lx in (-112.0, -80.0, -48.0, 0.0, 48.0, 80.0, 112.0)
                    for ly in (-48.0, 0.0, 48.0)
                ]
                bx0 = min(p[0] for p in car_pts)
                bx1 = max(p[0] for p in car_pts)
                by0 = min(p[1] for p in car_pts)
                by1 = max(p[1] for p in car_pts)
                bz0, bz1 = 1056.5, 1184.0
                for cn, sid, cs in solids17:
                    if (
                        cs.bbox_min[0] < bx1 and cs.bbox_max[0] > bx0
                        and cs.bbox_min[1] < by1 and cs.bbox_max[1] > by0
                        and cs.bbox_min[2] < bz1 and cs.bbox_max[2] > bz0
                    ):
                        hit = False
                        for wx, wy in car_pts:
                            for wz in (1060.0, 1080.0, 1110.0, 1150.0, 1180.0):
                                if gc.point_in_solid((wx, wy, wz), cs, eps=-0.2):
                                    sweep_hits.append((i, round(cx), round(cy), cn, sid))
                                    hit = True
                                    break
                            if hit:
                                break
                        if hit:
                            break
        self.assertEqual(sweep_hits, [], f"Monorail rotated OBB sweep envelope hits static solids: {sweep_hits[:10]}")

    def test_v17_func_nobuild_coverage_and_airtubes(self) -> None:
        import math
        nb_bbs = []
        for nb_name in (
            "monorail_nobuild_north",
            "monorail_nobuild_south",
            "monorail_nobuild_west",
            "monorail_nobuild_east",
            "monorail_nobuild_roof_red",
            "monorail_nobuild_roof_blu",
        ):
            self.assertIn(nb_name, self.by_name)
            nb = self.by_name[nb_name]
            self.assertEqual((nb.get("classname") or "").lower(), "func_nobuild")
            self.assertEqual((nb.get("AllowSentry") or "").strip(), "0")
            self.assertEqual((nb.get("AllowDispensers") or "").strip(), "0")
            self.assertEqual((nb.get("AllowTeleporters") or "").strip(), "0")
            bb = am.entity_bbox(nb)
            self.assertIsNotNone(bb)
            nb_bbs.append((*bb[0], *bb[1]))

        # Every path_track node, rotated car deck corners, boarding stations & Z=816 roof decks must lie inside func_nobuild
        pts = [am.parse_vec3(self.by_name[f"monorail_pt_{i}"].get("origin")) for i in range(24)]
        check_pts = list(pts)
        check_pts.extend([
            (-3496.0, -160.0, 1072.0), (3496.0, 160.0, 1072.0),
            (-3528.0, -464.0, 816.0), (3528.0, 464.0, 816.0),
        ])
        for i in range(24):
            p0, p1 = pts[i], pts[(i + 1) % 24]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            yaw = math.atan2(dy, dx)
            cy_a, sy_a = math.cos(yaw), math.sin(yaw)
            for t in (0.0, 0.5, 1.0):
                cx, cy = p0[0] + dx * t, p0[1] + dy * t
                for lx in (-112.0, 112.0):
                    for ly in (-48.0, 48.0):
                        check_pts.append((cx + lx * cy_a - ly * sy_a, cy + lx * sy_a + ly * cy_a, 1072.0))
        for px, py, pz in check_pts:
            covered = any(
                b[0] <= px <= b[3] and b[1] <= py <= b[4] and b[2] <= pz <= b[5]
                for b in nb_bbs
            )
            self.assertTrue(covered, f"Monorail/station point ({px:.1f},{py:.1f},{pz:.1f}) not covered by func_nobuild")

        # Both two-stage Air-Tubes exist & satisfy TF2 BaseVelocity climb ceiling (0 stall, 0 fall damage)
        for prefix in ("airtube_monorail_stage1", "airtube_monorail_stage2"):
            for team in ("red", "blu"):
                en = f"{prefix}_entry_{team}"
                cn = f"{prefix}_col_{team}"
                self.assertIn(en, self.by_name)
                self.assertIn(cn, self.by_name)
                eb = am.entity_bbox(self.by_name[en])
                cb = am.entity_bbox(self.by_name[cn])
                self.assertIsNotNone(eb)
                self.assertIsNotNone(cb)
                dz = cb[1][2] - eb[0][2]
                spd = float(self.by_name[cn].get("speed") or "0")
                pitch = float((self.by_name[cn].get("pushdir") or "0 0 0").split()[0])
                vz = -spd * math.sin(math.radians(pitch))
                max_climb = (vz * vz) / 1600.0
                self.assertGreater(
                    max_climb, dz + 40.0,
                    f"{cn} BaseVelocity climb ceiling {max_climb:.1f}u too low for dZ={dz:.1f}u",
                )
                # Exit AbsVelocity.z = -800 * t must stay below TF2 650 u/s fall-damage threshold
                t_exit = (vz - math.sqrt(vz * vz - 1600.0 * dz)) / 800.0
                self.assertLess(
                    800.0 * t_exit, 650.0,
                    f"{cn} exit fall velocity {800.0 * t_exit:.1f} u/s exceeds 650 u/s fall-damage threshold",
                )

    def test_v17_zero_floating_solids_props_pickups_and_zero_spawn_overlaps(self) -> None:
        # 1. Zero func_areaportal
        areaportals = [e for e in self.ents if (e.get("classname") or "").lower() == "func_areaportal"]
        self.assertEqual(len(areaportals), 0)

        # 2. Single connected static-solid component (0 floating solids)
        world = self.vmf.get_children("world")[0]
        static_solids = []
        for s in world.get_children("solid"):
            si = am.analyze_solid(s)
            if any("SKYBOX" in m.upper() or "WATER" in m.upper() for m in si.materials):
                continue
            static_solids.append(("world", s.get("id") or "", (*si.bbox_min, *si.bbox_max)))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    if any("CLIP" in m.upper() for m in si.materials):
                        continue
                    static_solids.append(("func_detail", s.get("id") or "", (*si.bbox_min, *si.bbox_max)))

        n = len(static_solids)
        parent = list(range(n))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        tol = 1.0
        for i in range(n):
            a = static_solids[i][2]
            for j in range(i + 1, n):
                b = static_solids[j][2]
                if (
                    a[0] <= b[3] + tol and a[3] >= b[0] - tol
                    and a[1] <= b[4] + tol and a[4] >= b[1] - tol
                    and a[2] <= b[5] + tol and a[5] >= b[2] - tol
                ):
                    union(i, j)

        comps = {}
        for i in range(n):
            comps.setdefault(find(i), []).append(static_solids[i][1])
        self.assertEqual(len(comps), 1, f"Expected 1 connected static component in v17, got {len(comps)}")

        # 3. Zero spawn overlaps with convex static solids, solid props, or triggers
        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        self.assertEqual(len(spawns), 32)
        convex_solids = []
        for s in world.get_children("solid"):
            cs = gc.parse_convex_solid(s, "world")
            if cs:
                convex_solids.append(("world", s.get("id") or "", cs))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    cs = gc.parse_convex_solid(s, "func_detail")
                    if cs:
                        convex_solids.append(("func_detail", s.get("id") or "", cs))

        solid_props, triggers = [], []
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("prop_dynamic", "prop_static") and (e.get("solid") or "6").strip() != "0":
                org = am.parse_vec3(e.get("origin"))
                if org:
                    solid_props.append((e.get("id"), e.get("model"), org))
            elif cn in ("trigger_push", "trigger_teleport"):
                bb = am.entity_bbox(e)
                if bb:
                    triggers.append((cn, e.get("targetname") or e.get("id"), (*bb[0], *bb[1])))

        for sp in spawns:
            ox, oy, oz = am.parse_vec3(sp.get("origin"))
            sx0, sy0, sz0, sx1, sy1, sz1 = ox - 24, oy - 24, oz, ox + 24, oy + 24, oz + 82
            sample_pts = [
                (px, py, pz)
                for px in (ox - 23.0, ox, ox + 23.0)
                for py in (oy - 23.0, oy, oy + 23.0)
                for pz in (oz + 2.0, oz + 41.0, oz + 80.0)
            ]
            for cn, sid, cs in convex_solids:
                if (
                    cs.bbox_min[0] < sx1 and cs.bbox_max[0] > sx0
                    and cs.bbox_min[1] < sy1 and cs.bbox_max[1] > sy0
                    and cs.bbox_min[2] < sz1 and cs.bbox_max[2] > sz0
                ):
                    if any(gc.point_in_solid(pt, cs, eps=-0.2) for pt in sample_pts):
                        self.fail(f"Spawn {sp.get('id')} overlaps static {cn}({sid})")
            for pid, pmdl, porg in solid_props:
                if (
                    min(sx1, porg[0] + 32.0) - max(sx0, porg[0] - 32.0) > 0.5
                    and min(sy1, porg[1] + 32.0) - max(sy0, porg[1] - 32.0) > 0.5
                    and min(sz1, porg[2] + 96.0) - max(sz0, porg[2]) > 0.5
                ):
                    self.fail(f"Spawn {sp.get('id')} overlaps solid prop {pid} ({pmdl})")
            for cn, tn, b in triggers:
                if b[0] < sx1 and b[3] > sx0 and b[1] < sy1 and b[4] > sy0 and b[2] < sz1 and b[5] > sz0:
                    self.fail(f"Spawn {sp.get('id')} overlaps trigger {cn}({tn})")


class TestV18MapQA(unittest.TestCase):
    """Regression suite for v18 Grounded Shattered Glass Biodome Canopy & Jungle Greenhouse Biome."""

    @classmethod
    def setUpClass(cls) -> None:
        if not V18_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v18.vmf not found")
        prt = V18_PRT if V18_PRT.exists() else None
        cls.qa_res = qa.audit_vmf_qa(V18_VMF, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(V18_VMF)
        cls.ents = cls.vmf.get_children("entity")
        cls.by_name = {
            (e.get("targetname") or ""): e
            for e in cls.ents
            if e.get("targetname")
        }

    def test_v18_biodome_canopy_above_monorail_zero_overlaps_and_obb_clear(self) -> None:
        import math

        if not V17_VMF.exists():
            self.skipTest("src/koth_playtest_v17.vmf not found")
        vmf17 = am.parse_vmf(V17_VMF)
        ids17 = set()

        def _collect(blk) -> None:
            bid = blk.get("id")
            if bid:
                ids17.add(bid)
            for ch in blk.children:
                _collect(ch)

        _collect(vmf17)

        solids18 = []
        for w in self.vmf.get_children("world"):
            for sb in w.get_children("solid"):
                cs = gc.parse_convex_solid(sb, "world")
                if cs:
                    solids18.append(("world", sb.get("id") or "", sb, cs))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for sb in e.get_children("solid"):
                    cs = gc.parse_convex_solid(sb, "func_detail")
                    if cs:
                        solids18.append(("func_detail", sb.get("id") or "", sb, cs))

        new_solids = [(cn, sid, sb, cs) for cn, sid, sb, cs in solids18 if sid not in ids17]
        self.assertGreaterEqual(len(new_solids), 80, "Expected >= 80 new biodome brushes in v18")

        # 1. All new v18 brushes are 16u-snapped, below Z=1600 skybox, and have 0 overlaps
        glass_tops = set()
        arch_max_z = 0.0
        for cn, sid, sb, cs in new_solids:
            for c in (*cs.bbox_min, *cs.bbox_max):
                self.assertAlmostEqual(
                    c, round(c / 16.0) * 16.0, places=2,
                    msg=f"New v18 solid {cn}({sid}) off 16u grid: {c}",
                )
            self.assertLessEqual(cs.bbox_max[2], 1488.0 + 0.1, f"Biodome solid {sid} exceeds Z=1488 apex")
            si = am.analyze_solid(sb)
            mats = {m.upper() for m in si.materials}
            if "GLASS/GLASSWINDOW001A" in mats:
                self.assertGreaterEqual(cs.bbox_min[2], 1232.0 - 0.1, f"Biodome glass {sid} below Z=1232")
                glass_tops.add(round(cs.bbox_max[2]))
                # Central shattered oculus over Mid CP (0, 0) must remain open (no glass slab covering (0,0))
                self.assertFalse(
                    cs.bbox_min[0] < 0.0 < cs.bbox_max[0] and cs.bbox_min[1] < 0.0 < cs.bbox_max[1],
                    f"Biodome glass {sid} covers the open central Mid CP oculus",
                )
            if "METAL/IBEAM001B" in mats:
                arch_max_z = max(arch_max_z, cs.bbox_max[2])

        for tier_z in (1248, 1328, 1408):
            self.assertIn(tier_z, glass_tops, f"Missing walkable broken glass tier at Z={tier_z}")
        self.assertGreaterEqual(arch_max_z, 1488.0 - 0.1, "Missing crown steel arch ribs at Z=1488")

        overlaps = []
        for cn1, sid1, _, cs1 in new_solids:
            for cn2, sid2, _, cs2 in solids18:
                if sid1 == sid2:
                    continue
                if sid2 not in ids17 and sid2 < sid1:
                    continue
                ox = min(cs1.bbox_max[0], cs2.bbox_max[0]) - max(cs1.bbox_min[0], cs2.bbox_min[0])
                oy = min(cs1.bbox_max[1], cs2.bbox_max[1]) - max(cs1.bbox_min[1], cs2.bbox_min[1])
                oz = min(cs1.bbox_max[2], cs2.bbox_max[2]) - max(cs1.bbox_min[2], cs2.bbox_min[2])
                if ox > 0.5 and oy > 0.5 and oz > 0.5:
                    overlaps.append((sid1, sid2, round(ox, 1), round(oy, 1), round(oz, 1)))
        self.assertEqual(overlaps, [], f"New v18 brushes overlap existing solids: {overlaps[:10]}")

        # 2. Full rotated 224x96x128u monorail OBB sweep along all 24 segments has 0 collisions
        pts = [am.parse_vec3(self.by_name[f"monorail_pt_{i}"].get("origin")) for i in range(24)]
        sweep_hits = []
        for i in range(24):
            p0, p1 = pts[i], pts[(i + 1) % 24]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            yaw = math.atan2(dy, dx)
            cy_a, sy_a = math.cos(yaw), math.sin(yaw)
            steps = max(8, int(math.hypot(dx, dy) // 32) + 1)
            for s in range(steps + 1):
                t = s / steps
                cx, cy = p0[0] + dx * t, p0[1] + dy * t
                car_pts = [
                    (cx + lx * cy_a - ly * sy_a, cy + lx * sy_a + ly * cy_a)
                    for lx in (-112.0, -80.0, -48.0, 0.0, 48.0, 80.0, 112.0)
                    for ly in (-48.0, 0.0, 48.0)
                ]
                bx0 = min(p[0] for p in car_pts)
                bx1 = max(p[0] for p in car_pts)
                by0 = min(p[1] for p in car_pts)
                by1 = max(p[1] for p in car_pts)
                bz0, bz1 = 1056.5, 1184.0
                for cn, sid, _, cs in solids18:
                    if (
                        cs.bbox_min[0] < bx1 and cs.bbox_max[0] > bx0
                        and cs.bbox_min[1] < by1 and cs.bbox_max[1] > by0
                        and cs.bbox_min[2] < bz1 and cs.bbox_max[2] > bz0
                    ):
                        hit = False
                        for wx, wy in car_pts:
                            for wz in (1060.0, 1080.0, 1110.0, 1150.0, 1180.0):
                                if gc.point_in_solid((wx, wy, wz), cs, eps=-0.2):
                                    sweep_hits.append((i, round(cx), round(cy), cn, sid))
                                    hit = True
                                    break
                            if hit:
                                break
                        if hit:
                            break
        self.assertEqual(sweep_hits, [], f"v18 biodome collides with monorail rotated OBB sweep: {sweep_hits[:10]}")

        # 3. Every walkable biodome glass ramp has continuous solid floor across its full width past its top ring
        ramp_top_checks = [
            ("T1->T2 West",  (-992 + 48, -544, -416, 1328), "x"),
            ("T1->T2 East",  (992 - 48, 416, 544, 1328), "x"),
            ("T1->T2 South", (-576 + 48, 448, 576, 1328), "y"),
            ("T1->T2 North", (576 - 48, -576, -448, 1328), "y"),
            ("T2->T3 West",  (-608 + 48, -320, -224, 1408), "x"),
            ("T2->T3 East",  (608 - 48, 224, 320, 1408), "x"),
        ]
        ramp_gaps = []
        for rname, (fixed_c, span0, span1, z_top), axis in ramp_top_checks:
            for c in range(span0 + 16, span1, 32):
                px, py = (fixed_c, c) if axis == "x" else (c, fixed_c)
                has_floor = any(
                    cs.bbox_min[0] <= px <= cs.bbox_max[0]
                    and cs.bbox_min[1] <= py <= cs.bbox_max[1]
                    and abs(cs.bbox_max[2] - z_top) < 1.0
                    for _, _, _, cs in solids18
                )
                if not has_floor:
                    ramp_gaps.append((rname, px, py, z_top))
        self.assertEqual(ramp_gaps, [], f"Biodome ramp top landings have void gaps: {ramp_gaps}")

    def test_v18_biodome_func_nobuild_coverage(self) -> None:
        self.assertIn("biodome_nobuild", self.by_name)
        nb = self.by_name["biodome_nobuild"]
        self.assertEqual((nb.get("classname") or "").lower(), "func_nobuild")
        for k in ("AllowDispensers", "AllowSentry", "AllowTeleporters", "StartDisabled"):
            self.assertEqual((nb.get(k) or "").strip(), "0", f"biodome_nobuild missing {k}=0")
        nb_bb = am.entity_bbox(nb)
        self.assertIsNotNone(nb_bb)
        b0, b1 = nb_bb

        # Every static solid at Z_max >= 1216 (entire walkable biodome canopy) must be inside biodome_nobuild
        covered_count = 0
        for e in self.ents:
            if (e.get("classname") or "").lower() != "func_detail":
                continue
            for s in e.get_children("solid"):
                si = am.analyze_solid(s)
                if si.bbox_max[2] < 1216.5:
                    continue
                if any("SKYBOX" in m.upper() or "CLIP" in m.upper() for m in si.materials):
                    continue
                self.assertTrue(
                    b0[0] <= si.bbox_min[0] and si.bbox_max[0] <= b1[0]
                    and b0[1] <= si.bbox_min[1] and si.bbox_max[1] <= b1[1]
                    and b0[2] <= si.bbox_max[2] <= b1[2],
                    f"Biodome solid {s.get('id')} bbox ({si.bbox_min}..{si.bbox_max}) not fully covered by biodome_nobuild",
                )
                covered_count += 1
        self.assertGreaterEqual(covered_count, 80)

    def test_v18_biome_foliage_vpk_verified_non_solid_and_zero_floating_props(self) -> None:
        import math
        import struct

        if not V17_VMF.exists():
            self.skipTest("src/koth_playtest_v17.vmf not found")
        vmf17 = am.parse_vmf(V17_VMF)
        ids17 = {e.get("id") or "" for e in vmf17.get_children("entity")}

        new_props = [
            e for e in self.ents
            if (e.get("classname") or "").lower().startswith("prop_") and (e.get("id") or "") not in ids17
        ]
        self.assertGreaterEqual(len(new_props), 40, "Expected >= 40 new biome foliage props in v18")

        # All new foliage props must be solid=0 and come in exact 180-deg symmetric pairs
        for p in new_props:
            self.assertEqual((p.get("solid") or "6").strip(), "0", f"New biome prop {p.get('id')} is not solid=0")
        origins_by_mdl = {}
        for p in new_props:
            origins_by_mdl.setdefault((p.get("model") or "").lower(), []).append(am.parse_vec3(p.get("origin")))
        for mdl, orgs in origins_by_mdl.items():
            for ox, oy, oz in orgs:
                has_mirror = any(
                    abs(mx + ox) < 0.5 and abs(my + oy) < 0.5 and abs(mz - oz) < 0.5
                    for mx, my, mz in orgs
                )
                self.assertTrue(has_mirror, f"New biome prop {mdl} at ({ox},{oy},{oz}) missing 180-deg mirror")

        # Verify VPK existence + STATIC_PROP flag for all new props + 0 floating props across entire v18 map
        vpk_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")
        if not vpk_dir.exists():
            self.skipTest("TF2 tf2_misc_dir.vpk not found")

        data = vpk_dir.read_bytes()
        pos = 28
        vpk_idx = {}

        def _read_cstr(buf: bytes, p: int):
            end = buf.index(0, p)
            return buf[p:end].decode("ascii", errors="replace"), end + 1

        while pos < len(data):
            ext, pos = _read_cstr(data, pos)
            if not ext:
                break
            while True:
                path, pos = _read_cstr(data, pos)
                if not path:
                    break
                while True:
                    fn, pos = _read_cstr(data, pos)
                    if not fn:
                        break
                    _crc, pl, ai, eo, el, _term = struct.unpack_from("<IHHIHH", data, pos)
                    pos += 18 + pl
                    if ext == "mdl":
                        vpk_idx[f"{path}/{fn}.{ext}".lower()] = (ai, eo, el, pl)

        hull_cache = {}
        static_flag_cache = {}

        def _get_mdl_info(model_path: str):
            k = model_path.replace("\\", "/").lower()
            if k in hull_cache:
                return hull_cache[k], static_flag_cache[k]
            if k not in vpk_idx:
                return None, False
            ai, eo, _el, _pl = vpk_idx[k]
            if ai == 0x7FFF:
                return None, False
            with (vpk_dir.parent / f"tf2_misc_{ai:03d}.vpk").open("rb") as f:
                f.seek(eo)
                hdr = f.read(160)
            h = (struct.unpack_from("<3f", hdr, 104), struct.unpack_from("<3f", hdr, 116))
            is_stat = bool(struct.unpack_from("<I", hdr, 152)[0] & 0x10)
            hull_cache[k] = h
            static_flag_cache[k] = is_stat
            return h, is_stat

        for p in new_props:
            mdl = p.get("model") or ""
            h, is_stat = _get_mdl_info(mdl)
            self.assertIsNotNone(h, f"New biome prop {mdl} not found in TF2 VPK")
            if (p.get("classname") or "").lower() == "prop_static":
                self.assertTrue(is_stat, f"New biome prop_static {mdl} missing STATIC_PROP flag in VPK")

        # Zero floating props across ALL props in v18
        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX", "TOOLS/TOOLSPLAYERCLIP", "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER", "TOOLS/TOOLSNODRAW", "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []

        def _collect_solids(owner_cn: str, solid_list) -> None:
            for s in solid_list:
                si = am.analyze_solid(s)
                mats = [m.upper() for m in si.materials]
                if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                    continue
                static_solids.append((owner_cn, s.get("id") or "", (*si.bbox_min, *si.bbox_max)))

        for w in self.vmf.get_children("world"):
            _collect_solids("world", w.get_children("solid"))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                _collect_solids(cn, e.get_children("solid"))

        trapdoor_bbs = []
        for tn in ("cp_trapdoor_west", "cp_trapdoor_east"):
            ent = self.by_name.get(tn)
            if ent:
                bb = am.entity_bbox(ent)
                if bb:
                    trapdoor_bbs.append((*bb[0], *bb[1]))

        def _rot_bbox(orig, ang, hmin, hmax):
            p, y, r = [math.radians(a) for a in ang]
            cp, sp = math.cos(p), math.sin(p)
            cy, sy = math.cos(y), math.sin(y)
            cr, sr = math.cos(r), math.sin(r)
            xs, ys, zs = [], [], []
            for vx in (hmin[0], hmax[0]):
                for vy in (hmin[1], hmax[1]):
                    for vz in (hmin[2], hmax[2]):
                        y1 = vy * cr - vz * sr
                        z1 = vy * sr + vz * cr
                        x1 = vx
                        x2 = x1 * cp + z1 * sp
                        z2 = -x1 * sp + z1 * cp
                        y2 = y1
                        xs.append(x2 * cy - y2 * sy + orig[0])
                        ys.append(x2 * sy + y2 * cy + orig[1])
                        zs.append(z2 + orig[2])
            return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

        props = []
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if not cn.startswith("prop_"):
                continue
            m = e.get("model") or ""
            h, _ = _get_mdl_info(m)
            if not h:
                continue
            orig = am.parse_vec3(e.get("origin")) or (0.0, 0.0, 0.0)
            ang = am.parse_vec3(e.get("angles")) or (0.0, 0.0, 0.0)
            props.append((e.get("id") or "", e.get("targetname") or "", m, orig, _rot_bbox(orig, ang, h[0], h[1])))

        def _touches(a, b, tol: float = 4.0) -> bool:
            return (
                a[0] <= b[3] + tol and a[3] >= b[0] - tol
                and a[1] <= b[4] + tol and a[4] >= b[1] - tol
                and a[2] <= b[5] + tol and a[5] >= b[2] - tol
            )

        supported = set()
        for i, p in enumerate(props):
            if any(_touches(p[4], s[2], 4.0) for s in static_solids):
                supported.add(i)
            elif p[1].lower() == "cp_koth_prop" and any(_touches(p[4], tb, 4.0) for tb in trapdoor_bbs):
                supported.add(i)

        changed = True
        while changed:
            changed = False
            for i, p in enumerate(props):
                if i in supported:
                    continue
                if any(_touches(p[4], props[j][4], 4.0) for j in supported):
                    supported.add(i)
                    changed = True

        floating_props = [(props[i][0], props[i][2], props[i][3]) for i in range(len(props)) if i not in supported]
        self.assertEqual(floating_props, [], f"Found floating props (>4u hover) in v18: {floating_props}")

        # Zero new biome foliage props may intersect the rotated monorail car OBB sweep,
        # and every hanging vine prop's top must anchor inside a solid beam/column (never sticking into thin air above).
        pts = [am.parse_vec3(self.by_name[f"monorail_pt_{i}"].get("origin")) for i in range(24)]
        mono_boxes = []
        for i in range(24):
            p0, p1 = pts[i], pts[(i + 1) % 24]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            yaw = math.atan2(dy, dx)
            ca, sa = math.cos(yaw), math.sin(yaw)
            steps = max(8, int(math.hypot(dx, dy) // 32) + 1)
            for s in range(steps + 1):
                t = s / steps
                cx, cy = p0[0] + dx * t, p0[1] + dy * t
                cpts = [(cx + lx * ca - ly * sa, cy + lx * sa + ly * ca) for lx in (-112, 0, 112) for ly in (-48, 48)]
                mono_boxes.append((
                    min(q[0] for q in cpts), min(q[1] for q in cpts), 1056.0,
                    max(q[0] for q in cpts), max(q[1] for q in cpts), 1184.0,
                ))

        new_prop_ids = {p.get("id") or "" for p in new_props}
        prop_mono_hits = []
        vine_sky_pokes = []
        for pid, _tn, mdl, orig, bb in props:
            if pid not in new_prop_ids:
                continue
            for mb in mono_boxes:
                if (
                    bb[0] < mb[3] and bb[3] > mb[0]
                    and bb[1] < mb[4] and bb[4] > mb[1]
                    and bb[2] < mb[5] and bb[5] > mb[2]
                ):
                    prop_mono_hits.append((pid, mdl, orig))
                    break
            if "vine" in mdl.lower():
                top_z = bb[5]
                anchored_at_top = any(
                    s[2][0] - 4.0 <= orig[0] <= s[2][3] + 4.0
                    and s[2][1] - 4.0 <= orig[1] <= s[2][4] + 4.0
                    and s[2][2] - 4.0 <= top_z <= s[2][5] + 4.0
                    for s in static_solids
                )
                if not anchored_at_top:
                    vine_sky_pokes.append((pid, mdl, orig, round(top_z, 1)))
        self.assertEqual(prop_mono_hits, [], f"New biome props intrude into monorail sweep: {prop_mono_hits}")
        self.assertEqual(vine_sky_pokes, [], f"Hanging vines poke above their supporting beam into thin air: {vine_sky_pokes}")

    def test_v18_single_connected_component_zero_areaportals_and_symmetry(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gp_crit), 0,
            f"Unexpected v18 structural CRITICALs: {[f'{f.category}: {f.message}' for f in non_gp_crit]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        self.assertEqual(len(self.gp["io_issues"]), 0, f"IO issues: {self.gp['io_issues']}")
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

        # Single face-connected static-solid component (0 floating solids)
        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX", "TOOLS/TOOLSPLAYERCLIP", "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER", "TOOLS/TOOLSNODRAW", "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []

        def _collect(owner_cn: str, solid_list) -> None:
            for s in solid_list:
                si = am.analyze_solid(s)
                mats = [m.upper() for m in si.materials]
                if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                    continue
                static_solids.append((owner_cn, s.get("id") or "", (*si.bbox_min, *si.bbox_max)))

        for w in self.vmf.get_children("world"):
            _collect("world", w.get_children("solid"))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                _collect(cn, e.get_children("solid"))

        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        n = len(static_solids)
        parent = list(range(n))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n):
            ai = static_solids[i][2]
            for j in range(i + 1, n):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        comp_roots = {_find(i) for i in range(n)}
        self.assertEqual(len(comp_roots), 1, f"Static solids in v18 split into {len(comp_roots)} disconnected components")


class TestV19MapQA(unittest.TestCase):
    """Regression suite for v19 (All-Wing-B Golden-Ratio Spawns, Relocated Wing B
    Comeback Wind, Widened Mid CP Arena, and VScript Adaptive Player-Count Scaling)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.v19_path = REPO_ROOT / "src" / "koth_playtest_v19.vmf"
        cls.v19_prt = REPO_ROOT / "build" / "koth_playtest_v19.prt"
        cls.v18_path = REPO_ROOT / "src" / "koth_playtest_v18.vmf"
        if not cls.v19_path.exists():
            raise unittest.SkipTest("src/koth_playtest_v19.vmf not present")
        prt = cls.v19_prt if cls.v19_prt.exists() else None
        cls.qa_res = qa.audit_vmf_qa(cls.v19_path, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(cls.v19_path)
        cls.ents = cls.vmf.get_children("entity")
        cls.world = cls.vmf.get_children("world")[0]
        if cls.v18_path.exists():
            v18 = am.parse_vmf(cls.v18_path)
            cls.v18_solid_ids = {s.get("id") for s in v18.get_children("world")[0].get_children("solid")}
            for e in v18.get_children("entity"):
                for s in e.get_children("solid"):
                    cls.v18_solid_ids.add(s.get("id"))
        else:
            cls.v18_solid_ids = set()

    def test_v19_all_16_spawns_per_team_in_wing_b_zero_overlaps_and_retired_teleports(self) -> None:
        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        self.assertEqual(len(spawns), 32)
        red_pts = []
        blu_pts = []
        for sp in spawns:
            team = sp.get("TeamNum")
            x, y, z = map(float, sp.get("origin").split())
            self.assertAlmostEqual(z, 352.0, places=1, msg=f"Spawn {sp.get('id')} Z != 352")
            if team == "2":
                self.assertTrue(-3456.0 < x < -3072.0 and -1280.0 < y < -768.0, f"RED spawn {sp.get('id')} outside Wing B: {(x, y, z)}")
                red_pts.append((sp.get("id"), x, y, z))
            elif team == "3":
                self.assertTrue(3072.0 < x < 3456.0 and 768.0 < y < 1280.0, f"BLU spawn {sp.get('id')} outside Wing B: {(x, y, z)}")
                blu_pts.append((sp.get("id"), x, y, z))
        self.assertEqual(len(red_pts), 16, "Expected all 16 RED spawns in Wing B")
        self.assertEqual(len(blu_pts), 16, "Expected all 16 BLU spawns in Wing B")

        # Exact 0.0u 180-deg rotational symmetry
        blu_set = {(round(x, 1), round(y, 1), round(z, 1)) for _, x, y, z in blu_pts}
        for sid, x, y, z in red_pts:
            self.assertIn((round(-x, 1), round(-y, 1), round(z, 1)), blu_set, f"RED spawn {sid} missing exact BLU mirror")

        # Mutual spacing >= 48u (non-overlapping 48x48 player hulls)
        import math
        for team_pts in (red_pts, blu_pts):
            for i in range(len(team_pts)):
                for j in range(i + 1, len(team_pts)):
                    d = math.hypot(team_pts[i][1] - team_pts[j][1], team_pts[i][2] - team_pts[j][2])
                    self.assertGreaterEqual(d, 48.0, f"Spawns {team_pts[i][0]} and {team_pts[j][0]} too close ({d:.1f}u)")

        # Wing A <-> Wing B teleporters retired
        tps = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_teleport"]
        self.assertEqual(len(tps), 0, f"Expected 0 Wing A <-> Wing B trigger_teleport entities, found {len(tps)}")

        # Zero overlap between spawns and solid props, func_regenerate, or trigger_push
        pushes = []
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("trigger_push", "func_regenerate"):
                bb = am.entity_bbox(e)
                if bb:
                    pushes.append((e.get("id"), e.get("targetname") or cn, bb))
        for sid, x, y, z in red_pts + blu_pts:
            pmin = (x - 24.0, y - 24.0, z)
            pmax = (x + 24.0, y + 24.0, z + 82.0)
            for pid, pname, (bmin, bmax) in pushes:
                ox = min(pmax[0], bmax[0]) - max(pmin[0], bmin[0])
                oy = min(pmax[1], bmax[1]) - max(pmin[1], bmin[1])
                oz = min(pmax[2], bmax[2]) - max(pmin[2], bmin[2])
                self.assertFalse(ox > 0.5 and oy > 0.5 and oz > 0.5, f"Spawn {sid} overlaps {pname} ({pid})")

    def test_v19_comeback_wind_on_wing_b_rollout_lane(self) -> None:
        by_name = {e.get("targetname"): e for e in self.ents if e.get("targetname")}
        wred = by_name.get("wind_red_push")
        wblu = by_name.get("wind_blu_push")
        self.assertIsNotNone(wred)
        self.assertIsNotNone(wblu)
        self.assertEqual(wred.get("speed"), "240")
        self.assertEqual(wblu.get("speed"), "240")
        self.assertEqual(wred.get("pushdir"), "0 0 0")
        self.assertEqual(wblu.get("pushdir"), "0 180 0")

        rbb = am.entity_bbox(wred)
        bbb = am.entity_bbox(wblu)
        self.assertIsNotNone(rbb)
        self.assertIsNotNone(bbb)
        # RED wind on Wing B's negative-Y rollout lane; BLU exact 180-deg mirror
        self.assertLess(rbb[1][1], 0.0, "wind_red_push must be on Wing B negative-Y side")
        self.assertGreater(bbb[0][1], 0.0, "wind_blu_push must be on Wing B positive-Y side")
        self.assertAlmostEqual(rbb[0][0], -bbb[1][0], places=1)
        self.assertAlmostEqual(rbb[1][0], -bbb[0][0], places=1)
        self.assertAlmostEqual(rbb[0][1], -bbb[1][1], places=1)
        self.assertAlmostEqual(rbb[1][1], -bbb[0][1], places=1)

        # Verify zero overlap with world / func_detail solids inside Z=(320.5, 479.5)
        for wname, (wmn, wmx) in (("wind_red_push", rbb), ("wind_blu_push", bbb)):
            for s in self.world.get_children("solid"):
                si = am.analyze_solid(s)
                if si.bbox_max[2] <= 320.5 or si.bbox_min[2] >= 479.5:
                    continue
                ox = min(wmx[0], si.bbox_max[0]) - max(wmn[0], si.bbox_min[0])
                oy = min(wmx[1], si.bbox_max[1]) - max(wmn[1], si.bbox_min[1])
                oz = min(wmx[2], si.bbox_max[2]) - max(wmn[2], si.bbox_min[2])
                self.assertFalse(ox > 0.5 and oy > 0.5 and oz > 0.5, f"{wname} overlaps world solid {s.get('id')}")

    def test_v19_widened_mid_cp_arena_zero_trapdoor_or_column_overlaps(self) -> None:
        # Collect newly added v19 func_detail solids (4 flanking aprons + 2 shifted baffles)
        new_solids = []
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    if s.get("id") not in self.v18_solid_ids:
                        si = am.analyze_solid(s)
                        new_solids.append((s.get("id"), si))
        self.assertGreaterEqual(len(new_solids), 6, "Expected 4 Mid CP aprons + 2 shifted baffles")

        # All new v19 detail brushes must be 16u-snapped and clear of v16 trapdoor (X[-144,144] Y[-144,144])
        # and relocated columns (X=+-112..+-144, Y=+-144..+-176, Z[48,256])
        trap_bb = ((-144.0, -144.0, 256.0), (144.0, 144.0, 320.0))
        apron_area = 0.0
        for sid, si in new_solids:
            for v in (*si.bbox_min, *si.bbox_max):
                self.assertAlmostEqual(v % 16.0, 0.0, places=2, msg=f"New solid {sid} not 16u-snapped: {v}")
            ox = min(si.bbox_max[0], trap_bb[1][0]) - max(si.bbox_min[0], trap_bb[0][0])
            oy = min(si.bbox_max[1], trap_bb[1][1]) - max(si.bbox_min[1], trap_bb[0][1])
            oz = min(si.bbox_max[2], trap_bb[1][2]) - max(si.bbox_min[2], trap_bb[0][2])
            self.assertFalse(ox > 0.5 and oy > 0.5 and oz > 0.5, f"New solid {sid} overlaps v16 trapdoor")
            if abs(si.bbox_min[2] - 288.0) < 0.5 and abs(si.bbox_max[2] - 320.0) < 0.5:
                apron_area += (si.bbox_max[0] - si.bbox_min[0]) * (si.bbox_max[1] - si.bbox_min[1])
        self.assertGreaterEqual(apron_area, 120000.0, f"Expected >=120,000 sq u added Mid CP apron area, got {apron_area}")

    def test_v19_adaptive_scale_vscript_shutters_nav_blockers_and_cap_outputs(self) -> None:
        nut_path = REPO_ROOT / "scripts" / "v19_adaptive_scale.nut"
        self.assertTrue(nut_path.exists(), "scripts/v19_adaptive_scale.nut missing")
        nut_text = nut_path.read_text(encoding="utf-8")
        self.assertTrue(all(ord(c) < 128 for c in nut_text), "v19_adaptive_scale.nut must be pure 7-bit ASCII")
        for token in (
            "OnRoundStart", "OnCapTeam1", "OnCapTeam2", "m_bInWaitingForPlayers",
            "mp_tournament", "KeyValueFromFloat", "BlockNav", "UnblockNav",
            "SetRedTimer", "SetBlueTimer", "v19_pipe_shutter", "v19_pipe_nav_blocker",
        ):
            self.assertIn(token, nut_text, f"Missing required VScript token {token}")

        by_name = {e.get("targetname"): e for e in self.ents if e.get("targetname")}
        mgr = by_name.get("v19_scale_mgr")
        self.assertIsNotNone(mgr, "logic_script v19_scale_mgr missing")
        self.assertEqual((mgr.get("classname") or "").lower(), "logic_script")
        self.assertEqual(mgr.get("vscripts"), "v19_adaptive_scale.nut")

        # logic_auto triggers OnRoundStart()
        la_list = [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]
        self.assertTrue(la_list)
        la_conns = [v for e in la_list for c in e.get_children("connections") for _, v in c.props]
        self.assertTrue(
            any("v19_scale_mgr" in v and "OnRoundStart()" in v for v in la_conns),
            "logic_auto missing OnMultiNewRound -> v19_scale_mgr OnRoundStart()",
        )

        # trigger_capture_area uses cap-aware VScript outputs (no hardcoded wave overwrites)
        cap_list = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_capture_area"]
        self.assertEqual(len(cap_list), 1)
        cap_conns = [(k, v) for c in cap_list[0].get_children("connections") for k, v in c.props]
        for k, v in cap_conns:
            self.assertNotIn("setredteamrespawnwavetime", v.lower())
            self.assertNotIn("setblueteamrespawnwavetime", v.lower())
        self.assertTrue(any(k == "OnCapTeam1" and "OnCapTeam1()" in v for k, v in cap_conns))
        self.assertTrue(any(k == "OnCapTeam2" and "OnCapTeam2()" in v for k, v in cap_conns))

        # Per-doorway Exterior Pipe shutters (24 func_brush) & nav blockers (24 func_nav_blocker).
        # Each entity MUST hold exactly 1 solid with a tight doorway-only AABB (never a single
        # map-wide func_nav_blocker that would block the entire nav mesh!).
        shutters = [e for e in self.ents if e.get("targetname") == "v19_pipe_shutter"]
        navbs = [e for e in self.ents if e.get("targetname") == "v19_pipe_nav_blocker"]
        self.assertEqual(len(shutters), 24, f"Expected 24 per-doorway func_brush shutters, got {len(shutters)}")
        self.assertEqual(len(navbs), 24, f"Expected 24 per-doorway func_nav_blocker entities, got {len(navbs)}")
        for sh in shutters:
            self.assertEqual((sh.get("classname") or "").lower(), "func_brush")
            self.assertEqual(sh.get("Solidity"), "0")
            self.assertEqual(sh.get("StartDisabled"), "1")
            sols = sh.get_children("solid")
            self.assertEqual(len(sols), 1, "Each v19_pipe_shutter must be a 1-solid entity")
            bb = am.entity_bbox(sh)
            self.assertIsNotNone(bb)
            self.assertLessEqual(bb[1][0] - bb[0][0], 256.5, f"Shutter X span too wide: {bb}")
            self.assertLessEqual(bb[1][1] - bb[0][1], 32.5, f"Shutter Y span too wide: {bb}")
        for nb in navbs:
            self.assertEqual((nb.get("classname") or "").lower(), "func_nav_blocker")
            sols = nb.get_children("solid")
            self.assertEqual(len(sols), 1, "Each v19_pipe_nav_blocker must be a 1-solid entity (tight AABB)")
            bb = am.entity_bbox(nb)
            self.assertIsNotNone(bb)
            self.assertLessEqual(bb[1][0] - bb[0][0], 256.5, f"Nav blocker X span too wide (would block mid!): {bb}")
            self.assertLessEqual(bb[1][1] - bb[0][1], 32.5, f"Nav blocker Y span too wide (would block mid!): {bb}")

        # Verify 100% watertight North Exterior Pipe wall (Y=1520, X=-2800..2800, Z=48..1584)
        # when shutters are enabled so players cannot walk onto pipe roof and drop into locked pipes
        wall_blocks = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            if si.bbox_min[1] < 1536.0 and si.bbox_max[1] > 1504.0:
                wall_blocks.append((si.bbox_min, si.bbox_max))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush"):
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    if si.bbox_min[1] < 1536.0 and si.bbox_max[1] > 1504.0:
                        wall_blocks.append((si.bbox_min, si.bbox_max))
        open_cells = 0
        for x in range(-2792, 2800, 16):
            for z in range(56, 1584, 16):
                if not any(b[0][0] <= x <= b[1][0] and b[0][2] <= z <= b[1][2] for b in wall_blocks):
                    open_cells += 1
        self.assertEqual(open_cells, 0, f"Found {open_cells} unshuttered 16u cells along North Exterior Pipe wall")

    def test_v19_single_connected_component_zero_areaportals_and_symmetry(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gp_crit), 0,
            f"Unexpected v19 structural CRITICALs: {[f'{f.category}: {f.message}' for f in non_gp_crit]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        self.assertEqual(len(self.gp["io_issues"]), 0, f"IO issues: {self.gp['io_issues']}")
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

        # Single face-connected static-solid component (0 floating solids)
        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX", "TOOLS/TOOLSPLAYERCLIP", "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER", "TOOLS/TOOLSNODRAW", "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []

        def _collect(owner_cn: str, solid_list) -> None:
            for s in solid_list:
                si = am.analyze_solid(s)
                mats = [m.upper() for m in si.materials]
                if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                    continue
                static_solids.append((owner_cn, s.get("id") or "", (*si.bbox_min, *si.bbox_max)))

        for w in self.vmf.get_children("world"):
            _collect("world", w.get_children("solid"))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                _collect(cn, e.get_children("solid"))

        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        n = len(static_solids)
        parent = list(range(n))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n):
            ai = static_solids[i][2]
            for j in range(i + 1, n):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        comp_roots = {_find(i) for i in range(n)}
        self.assertEqual(len(comp_roots), 1, f"Static solids in v19 split into {len(comp_roots)} disconnected components")


class TestV20MapQA(unittest.TestCase):
    """v20 Lean & Iconic 3-Layer KOTH: Shorter Length, Huge Skybox Height & Crisp Boosts."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.v20_path = REPO_ROOT / "src" / "koth_playtest_v20.vmf"
        cls.v20_prt = REPO_ROOT / "build" / "koth_playtest_v20.prt"
        if not cls.v20_path.exists():
            raise unittest.SkipTest("src/koth_playtest_v20.vmf not generated")
        prt = cls.v20_prt if cls.v20_prt.exists() else None
        cls.qa_res = qa.audit_vmf_qa(cls.v20_path, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(cls.v20_path)
        cls.world = cls.vmf.get_children("world")[0]
        cls.ents = cls.vmf.get_children("entity")

    def test_v20_skybox_ceiling_and_cp_headroom(self) -> None:
        lid = [s for s in self.world.get_children("solid") if (s.get("id") or "") == "686"]
        self.assertEqual(len(lid), 1, "Expected skybox ceiling lid solid 686")
        si = am.analyze_solid(lid[0])
        self.assertGreaterEqual(si.bbox_min[2], 2560.0, f"Skybox ceiling {si.bbox_min[2]} < 2560")
        cp_z = 320.0
        self.assertGreaterEqual(si.bbox_min[2] - cp_z, 2200.0, "Expected >= 2,200u headroom above Mid CP")

    def test_v20_forward_spawns_compact_symmetric_and_zero_overlaps(self) -> None:
        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        red = [e for e in spawns if (e.get("TeamNum") or e.get("teamnum")) == "2"]
        blu = [e for e in spawns if (e.get("TeamNum") or e.get("teamnum")) == "3"]
        self.assertEqual(len(red), 16, f"Expected 16 RED spawns, got {len(red)}")
        self.assertEqual(len(blu), 16, f"Expected 16 BLU spawns, got {len(blu)}")

        all_pts = []
        for sp in red:
            x, y, z = [float(v) for v in (sp.get("origin") or "0 0 0").split()]
            self.assertGreaterEqual(x, -2768.0)
            self.assertLessEqual(x, -2560.0)
            self.assertGreaterEqual(y, -848.0)
            self.assertLessEqual(y, -48.0)
            all_pts.append((x, y, z))
        for sp in blu:
            x, y, z = [float(v) for v in (sp.get("origin") or "0 0 0").split()]
            self.assertGreaterEqual(x, 2560.0)
            self.assertLessEqual(x, 2768.0)
            self.assertGreaterEqual(y, 48.0)
            self.assertLessEqual(y, 848.0)
            all_pts.append((x, y, z))

        avg_xy = sum(math.hypot(x, y) for x, y, _ in all_pts) / len(all_pts)
        self.assertLessEqual(avg_xy, 2850.0, f"avg_xy_to_cp {avg_xy:.1f}u > 2850u")
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)

        # Mutual spacing >= 64u and >= 96u from resupply lockers
        lockers = [
            tuple(float(v) for v in (e.get("origin") or "0 0 0").split())
            for e in self.ents
            if (e.get("classname") or "").lower() == "prop_dynamic"
            and "resupply_locker" in (e.get("model") or "").lower()
            and abs(float((e.get("origin") or "0 0 0").split()[0])) <= 2800.0
        ]
        self.assertEqual(len(lockers), 2, "Expected 2 Forward Spawn resupply lockers")
        for i, (x0, y0, z0) in enumerate(all_pts):
            for lx, ly, _ in lockers:
                if (x0 < 0) == (lx < 0):
                    self.assertGreaterEqual(
                        math.hypot(x0 - lx, y0 - ly), 96.0,
                        f"Spawn ({x0},{y0}) too close to resupply locker ({lx},{ly})",
                    )
            for j in range(i + 1, len(all_pts)):
                x1, y1, _ = all_pts[j]
                self.assertGreaterEqual(math.hypot(x0 - x1, y0 - y1), 64.0)

        # Zero overlap with any trigger_push, trigger_teleport, trigger_multiple, func_regenerate
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn not in ("trigger_push", "trigger_teleport", "trigger_multiple", "func_regenerate"):
                continue
            bb = am.entity_bbox(e)
            if not bb:
                continue
            for sx, sy, sz in all_pts:
                if (bb[0][0] - 24 < sx < bb[1][0] + 24 and
                    bb[0][1] - 24 < sy < bb[1][1] + 24 and
                    bb[0][2] < sz + 72 and sz < bb[1][2]):
                    self.fail(f"Spawn ({sx},{sy},{sz}) overlaps {cn} {e.get('id')} {e.get('targetname')}")

        # Forward spawn doors, visualizers, respawnrooms, and regenerates exist
        names = {e.get("targetname") or "" for e in self.ents}
        for req in (
            "respawn_red_fwd", "respawn_blue_fwd",
            "resupply_red_fwd", "resupply_blue_fwd",
            "red_fwd_door1", "red_fwd_door2",
            "blue_fwd_door1", "blue_fwd_door2",
        ):
            self.assertIn(req, names, f"Missing Forward Spawn entity {req}")

        # Forward spawn doors open fast (>=600), fit inside ceiling Z=640, and visualizers show NO_ENTRY
        fwd_doors = [
            e for e in self.ents
            if (e.get("classname") or "").lower() == "func_door" and "_fwd_door" in (e.get("targetname") or "")
        ]
        self.assertEqual(len(fwd_doors), 4)
        for fd in fwd_doors:
            self.assertGreaterEqual(float(fd.get("speed") or "0"), 600.0)
            dbb = am.entity_bbox(fd)
            self.assertLessEqual(dbb[1][2] + (dbb[1][2] - dbb[0][2]), 640.5, f"Door {fd.get('targetname')} clips through roof")
        fwd_vis = [
            e for e in self.ents
            if (e.get("classname") or "").lower() == "func_respawnroomvisualizer"
            and (e.get("respawnroomname") or "").endswith("_fwd")
        ]
        self.assertEqual(len(fwd_vis), 4)
        for fv in fwd_vis:
            mats = {
                (side.get("material") or "").upper()
                for s in fv.get_children("solid")
                for side in s.get_children("side")
            }
            self.assertIn("OVERLAYS/NO_ENTRY", mats, f"Forward visualizer {fv.get('id')} missing OVERLAYS/NO_ENTRY")

    def test_v20_decluttered_boost_count(self) -> None:
        pushes = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_push"]
        self.assertLessEqual(len(pushes), 16, f"Expected <= 16 trigger_push entities, got {len(pushes)}")
        self.assertGreaterEqual(len(pushes), 6, f"Expected >= 6 crisp trigger_push entities, got {len(pushes)}")
        push_names = {e.get("targetname") or "" for e in pushes}
        for req in ("wind_red_push", "wind_blu_push", "pipe_slingshot_north", "pipe_slingshot_south"):
            self.assertIn(req, push_names, f"Missing expected core push {req}")

    def test_v20_scenic_biodome_and_monorail_height_and_obb_clear(self) -> None:
        # Biodome (func_detail 29637) lifted >= 1920 (excluding its 10 grounding columns) and 0 angled ramps
        biodome = [e for e in self.ents if (e.get("classname") or "").lower() == "func_detail" and (e.get("id") or "") == "29637"]
        self.assertEqual(len(biodome), 1, "Expected Biodome func_detail 29637")
        canopy_count = 0
        for s in biodome[0].get_children("solid"):
            si = am.analyze_solid(s)
            self.assertEqual(si.angled_sides, 0, f"Biodome should have 0 walkable ramps, found angled solid {si.solid_id}")
            if si.bbox_min[2] >= 1000.0:
                self.assertGreaterEqual(si.bbox_min[2], 1920.0, f"Biodome solid {si.solid_id} below Z=1920: {si.bbox_min[2]}")
                canopy_count += 1
        self.assertGreaterEqual(canopy_count, 80)

        # Monorail cars & path_tracks >= 1500 and 0 rotated OBB collisions against static solids
        cars = [e for e in self.ents if (e.get("classname") or "").lower() == "func_tracktrain" and (e.get("targetname") or "").startswith("monorail_")]
        self.assertEqual(len(cars), 2)
        for c in cars:
            bb = am.entity_bbox(c)
            self.assertIsNotNone(bb)
            self.assertGreaterEqual(bb[0][2], 1500.0, f"Monorail car {c.get('targetname')} below Z=1500: {bb[0][2]}")

        pts = []
        for e in self.ents:
            if (e.get("classname") or "").lower() == "path_track" and (e.get("targetname") or "").startswith("monorail_pt_"):
                idx = int((e.get("targetname") or "").split("_")[-1])
                x, y, z = [float(v) for v in (e.get("origin") or "0 0 0").split()]
                self.assertGreaterEqual(z, 1500.0)
                pts.append((idx, x, y, z))
        self.assertEqual(len(pts), 24)
        pts.sort()

        static_bbs = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            static_bbs.append((s.get("id") or "", si.bbox_min, si.bbox_max))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    static_bbs.append((s.get("id") or "", si.bbox_min, si.bbox_max))

        for i in range(len(pts)):
            _, x0, y0, z0 = pts[i]
            _, x1, y1, z1 = pts[(i + 1) % len(pts)]
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy)
            ux, uy = dx / L, dy / L
            vx, vy = -uy, ux
            steps = max(2, int(L // 64))
            for k in range(steps + 1):
                t = k / steps
                cx, cy = x0 + dx * t, y0 + dy * t
                hx = abs(ux) * 112.0 + abs(vx) * 48.0
                hy = abs(uy) * 112.0 + abs(vy) * 48.0
                for sid, b0, b1 in static_bbs:
                    if b1[2] <= z0 + 0.5 or b0[2] >= z0 + 127.5:
                        continue
                    if b1[0] <= cx - hx + 0.5 or b0[0] >= cx + hx - 0.5:
                        continue
                    if b1[1] <= cy - hy + 0.5 or b0[1] >= cy + hy - 0.5:
                        continue
                    bcx, bcy = 0.5 * (b0[0] + b1[0]), 0.5 * (b0[1] + b1[1])
                    bhx, bhy = 0.5 * (b1[0] - b0[0]), 0.5 * (b1[1] - b0[1])
                    rx, ry = bcx - cx, bcy - cy
                    if (abs(rx * ux + ry * uy) < 112.0 + abs(ux) * bhx + abs(uy) * bhy - 0.5 and
                        abs(rx * vx + ry * vy) < 48.0 + abs(vx) * bhx + abs(vy) * bhy - 0.5):
                        self.fail(f"Monorail OBB collision at seg {i} ({cx:.0f},{cy:.0f}) with solid {sid}")

    def test_v20_cp_trapdoor_tesla_chandelier_and_vscript_intact(self) -> None:
        names = {e.get("targetname") or "" for e in self.ents}
        for req in (
            "mid_glass_chandelier",
            "cp_trapdoor_west",
            "cp_trapdoor_east",
            "cp_trapdoor_relay",
            "vault_tesla_hurt",
            "vault_tesla_fx",
            "v19_scale_mgr",
        ):
            self.assertIn(req, names, f"Missing signature v20 entity {req}")
        self.assertTrue((REPO_ROOT / "scripts" / "v19_adaptive_scale.nut").exists())

    def test_v20_single_connected_component_zero_areaportals_and_zero_new_overlaps(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(
            len(non_gp_crit), 0,
            f"Unexpected v20 structural CRITICALs: {[f'{f.category}: {f.message}' for f in non_gp_crit]}",
        )
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertEqual(len(self.gp["io_issues"]), 0, f"IO issues: {self.gp['io_issues']}")
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

        # Single face-connected static-solid component (0 floating solids) + 0 overlaps on new v20 brushes
        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX", "TOOLS/TOOLSPLAYERCLIP", "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER", "TOOLS/TOOLSNODRAW", "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []
        all_solids = []

        def _collect(owner_cn: str, solid_list) -> None:
            for s in solid_list:
                si = am.analyze_solid(s)
                sid = int(s.get("id") or "0")
                bb = (*si.bbox_min, *si.bbox_max)
                all_solids.append((owner_cn, sid, bb))
                mats = [m.upper() for m in si.materials]
                if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                    continue
                static_solids.append((owner_cn, sid, bb))

        _collect("world", self.world.get_children("solid"))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                _collect(cn, e.get_children("solid"))

        # Check new v20 solids (id > 30079) have 0 overlaps with any static solid
        new_solids = [x for x in all_solids if x[1] > 30079]
        for src1, id1, a in new_solids:
            for src2, id2, b in all_solids:
                if id1 == id2 or (id2 > 30079 and id2 < id1):
                    continue
                if min(a[3], b[3]) - max(a[0], b[0]) > 0.5 and \
                   min(a[4], b[4]) - max(a[1], b[1]) > 0.5 and \
                   min(a[5], b[5]) - max(a[2], b[2]) > 0.5:
                    self.fail(f"v20 solid overlap: {src1}:{id1} vs {src2}:{id2}")

        # New v20 solids must NOT overlap trigger_push, trigger_teleport, or moving brush entities
        blocked_cns = {"trigger_push", "trigger_teleport", "func_door", "func_tracktrain", "func_movelinear", "func_rotating"}
        for e in self.ents:
            ecn = (e.get("classname") or "").lower()
            if ecn not in blocked_cns:
                continue
            ebb = am.entity_bbox(e)
            if not ebb:
                continue
            b = (*ebb[0], *ebb[1])
            for src1, id1, a in new_solids:
                if min(a[3], b[3]) - max(a[0], b[0]) > 0.5 and \
                   min(a[4], b[4]) - max(a[1], b[1]) > 0.5 and \
                   min(a[5], b[5]) - max(a[2], b[2]) > 0.5:
                    self.fail(f"v20 solid {src1}:{id1} overlaps {ecn}:{e.get('targetname')}")

        # Zero missing METAL/METALFLOOR001 materials
        for e in self.ents:
            for s in e.get_children("solid"):
                for side in s.get_children("side"):
                    self.assertNotEqual(
                        (side.get("material") or "").upper(),
                        "METAL/METALFLOOR001",
                        f"Missing TF2 material METAL/METALFLOOR001 on {e.get('classname')}:{e.get('targetname')}",
                    )

        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        n = len(static_solids)
        parent = list(range(n))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n):
            ai = static_solids[i][2]
            for j in range(i + 1, n):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        comp_roots = {_find(i) for i in range(n)}
        self.assertEqual(len(comp_roots), 1, f"Static solids in v20 split into {len(comp_roots)} disconnected components")


class TestV21MapQA(unittest.TestCase):
    """v21 Real Valve Shutter Spawn Doors, Spawn/Exit Flow & Inert Pipe-Tube Cleanup."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.v21_path = REPO_ROOT / "src" / "koth_playtest_v21.vmf"
        cls.v21_prt = REPO_ROOT / "build" / "koth_playtest_v21.prt"
        if not cls.v21_path.exists():
            raise unittest.SkipTest("src/koth_playtest_v21.vmf not generated")
        prt = cls.v21_prt if cls.v21_prt.exists() else None
        cls.qa_res = qa.audit_vmf_qa(cls.v21_path, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(cls.v21_path)
        cls.world = cls.vmf.get_children("world")[0]
        cls.ents = cls.vmf.get_children("entity")

    def test_v21_real_shutter_doors_crush_proof_and_vpk_verified(self) -> None:
        fwd_doors = {
            (e.get("targetname") or ""): e
            for e in self.ents
            if (e.get("classname") or "").lower() == "func_door"
            and "_fwd_door" in (e.get("targetname") or "")
        }
        self.assertEqual(
            set(fwd_doors.keys()),
            {"red_fwd_door1", "red_fwd_door2", "blue_fwd_door1", "blue_fwd_door2"},
        )

        # Parented shutter prop_dynamic lookup
        shutter_props = {
            (e.get("parentname") or ""): e
            for e in self.ents
            if (e.get("classname") or "").lower() == "prop_dynamic"
            and "door_slide_large_door.mdl" in (e.get("model") or "").lower()
        }
        frame_props = [
            e for e in self.ents
            if (e.get("classname") or "").lower() == "prop_static"
            and "door_slide_large_frame.mdl" in (e.get("model") or "").lower()
        ]
        self.assertEqual(len(frame_props), 4, "Expected 4 grounded door_slide_large_frame.mdl frames")
        for fp in frame_props:
            self.assertEqual((fp.get("solid") or "").strip(), "0")

        vpk_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")
        vpk_data = vpk_dir.read_bytes() if vpk_dir.exists() else None

        for dname, fd in fwd_doors.items():
            self.assertEqual((fd.get("wait") or "").strip(), "-1", f"{dname} must have wait=-1")
            self.assertEqual((fd.get("dmg") or "").strip(), "0", f"{dname} must have dmg=0")
            self.assertEqual((fd.get("forceclosed") or "").strip(), "0", f"{dname} must have forceclosed=0")
            self.assertGreaterEqual(float(fd.get("speed") or "0"), 500.0, f"{dname} speed < 500")
            self.assertEqual((fd.get("spawnflags") or "0").strip(), "0", f"{dname} spawnflags != 0")
            self.assertIn("door_metal_medium_open", (fd.get("noise1") or "").lower())
            self.assertIn("door_metal_medium_close", (fd.get("noise2") or "").lower())

            # All brush faces must be TOOLS/TOOLSNODRAW
            mats = {
                (side.get("material") or "").upper()
                for s in fd.get_children("solid")
                for side in s.get_children("side")
            }
            self.assertEqual(mats, {"TOOLS/TOOLSNODRAW"}, f"{dname} faces must be TOOLS/TOOLSNODRAW, got {mats}")

            # 192x128u doorway retracting cleanly under Z=640 roof
            dbb = am.entity_bbox(fd)
            self.assertAlmostEqual(dbb[1][1] - dbb[0][1], 192.0, places=1)
            self.assertAlmostEqual(dbb[1][2] - dbb[0][2], 128.0, places=1)
            self.assertLessEqual(dbb[1][2] + (dbb[1][2] - dbb[0][2]), 640.5)

            # Parented real shutter prop_dynamic with solid=0
            self.assertIn(dname, shutter_props, f"Missing parented shutter prop_dynamic for {dname}")
            sp = shutter_props[dname]
            self.assertEqual((sp.get("solid") or "").strip(), "0", f"Shutter prop for {dname} must be solid=0")
            mdl = (sp.get("model") or "").strip().lower().replace("\\", "/")
            self.assertEqual(mdl, "models/props_gameplay/door_slide_large_door.mdl")
            if vpk_data is not None:
                self.assertIn(b"door_slide_large_door", vpk_data)

            # Verify actual door_slide_large_door.mdl VVD leaf (local Y in [-27.08, -25.61], identity root bone)
            # sits strictly INSIDE the 16u-thick func_door wall X-span so it never floats outside the wall!
            ox, oy, oz = [float(v) for v in (sp.get("origin") or "0 0 0").split()]
            yaw = float((sp.get("angles") or "0 0 0").split()[1]) % 360.0
            rad = math.radians(yaw)
            # world_x = ox + local_x*cos(yaw) - local_y*sin(yaw); for local_x=0: world_x = ox - local_y*sin(yaw)
            wx_a = ox - (-27.08) * math.sin(rad)
            wx_b = ox - (-25.61) * math.sin(rad)
            mesh_x0, mesh_x1 = min(wx_a, wx_b), max(wx_a, wx_b)
            self.assertGreaterEqual(
                mesh_x0, dbb[0][0] + 1.0,
                f"{dname} shutter leaf X=[{mesh_x0:.2f},{mesh_x1:.2f}] protrudes outside wall [{dbb[0][0]},{dbb[1][0]}]",
            )
            self.assertLessEqual(
                mesh_x1, dbb[1][0] - 1.0,
                f"{dname} shutter leaf X=[{mesh_x0:.2f},{mesh_x1:.2f}] protrudes outside wall [{dbb[0][0]},{dbb[1][0]}]",
            )
            self.assertAlmostEqual(oy, 0.5 * (dbb[0][1] + dbb[1][1]), delta=0.5)
            self.assertAlmostEqual(oz - 64.0, dbb[0][2], delta=0.5)

    def test_v21_door_triggers_96u_inside_and_outside_with_io(self) -> None:
        fwd_doors = {
            (e.get("targetname") or ""): am.entity_bbox(e)
            for e in self.ents
            if (e.get("classname") or "").lower() == "func_door"
            and "_fwd_door" in (e.get("targetname") or "")
        }
        matched = set()
        for e in self.ents:
            if (e.get("classname") or "").lower() != "trigger_multiple":
                continue
            conns = [
                (k.lower(), v)
                for c in e.get_children("connections")
                for k, v in c.props
            ]
            target_door = None
            for _, v in conns:
                for dn in fwd_doors:
                    if v.startswith(f"{dn},") or v.startswith(f"{dn}\x1b"):
                        target_door = dn
                        break
            if not target_door:
                continue
            matched.add(target_door)
            dbb = fwd_doors[target_door]
            tbb = am.entity_bbox(e)
            is_red = target_door.startswith("red_")
            expected_flt = "filter_red" if is_red else "filter_blue"
            self.assertEqual((e.get("filtername") or "").strip(), expected_flt)
            self.assertEqual((e.get("wait") or "").strip(), "0")

            if is_red:
                inside_depth = dbb[0][0] - tbb[0][0]
                outside_depth = tbb[1][0] - dbb[1][0]
            else:
                inside_depth = tbb[1][0] - dbb[1][0]
                outside_depth = dbb[0][0] - tbb[0][0]

            self.assertGreaterEqual(inside_depth, 96.0, f"{target_door} trigger inside depth {inside_depth} < 96u")
            self.assertGreaterEqual(outside_depth, 96.0, f"{target_door} trigger outside depth {outside_depth} < 96u")

            conn_keys = {k for k, _ in conns}
            self.assertIn("onstarttouch", conn_keys, f"{target_door} trigger missing OnStartTouch")
            self.assertIn("onstarttouchall", conn_keys, f"{target_door} trigger missing OnStartTouchAll")
            self.assertIn("onendtouchall", conn_keys, f"{target_door} trigger missing OnEndTouchAll")

        self.assertEqual(matched, set(fwd_doors.keys()), f"Only matched triggers for {matched}")

    def test_v21_resupply_spawns_exit_corridors_and_zero_teleporters(self) -> None:
        # 0 orphaned trigger_teleport or info_teleport_destination
        teles = [
            e for e in self.ents
            if (e.get("classname") or "").lower() in ("trigger_teleport", "info_teleport_destination")
        ]
        self.assertEqual(len(teles), 0, f"Unexpected teleporter entities: {[e.get('id') for e in teles]}")

        # Forward Spawn resupply lockers + func_regenerate wired cleanly
        lockers_by_name = {
            (e.get("targetname") or ""): tuple(float(v) for v in (e.get("origin") or "0 0 0").split())
            for e in self.ents
            if (e.get("classname") or "").lower() == "prop_dynamic"
            and "resupply_locker" in (e.get("model") or "").lower()
            and (e.get("targetname") or "")
        }
        regens = {
            (e.get("targetname") or ""): e
            for e in self.ents
            if (e.get("classname") or "").lower() == "func_regenerate"
            and (e.get("targetname") or "") in ("resupply_red_fwd", "resupply_blue_fwd")
        }
        self.assertEqual(set(regens.keys()), {"resupply_red_fwd", "resupply_blue_fwd"})
        for rname, rg in regens.items():
            assoc = (rg.get("associatedmodel") or "").strip()
            self.assertIn(assoc, lockers_by_name, f"{rname} associatedmodel '{assoc}' not found among resupply lockers")
            rbb = am.entity_bbox(rg)
            depth = rbb[1][0] - rbb[0][0]
            self.assertGreaterEqual(depth, 64.0, f"{rname} trigger depth {depth} < 64u")

        # All 16 RED + 16 BLU spawns: 0.0u symmetry, facing exits, >= 64u spacing, >= 96u from locker, 0 trigger overlaps
        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        red = [e for e in spawns if (e.get("TeamNum") or e.get("teamnum")) == "2"]
        blu = [e for e in spawns if (e.get("TeamNum") or e.get("teamnum")) == "3"]
        self.assertEqual(len(red), 16)
        self.assertEqual(len(blu), 16)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)

        all_pts = []
        for sp in red:
            self.assertEqual((sp.get("angles") or "").strip(), "0 0 0")
            all_pts.append(tuple(float(v) for v in (sp.get("origin") or "0 0 0").split()))
        for sp in blu:
            self.assertEqual((sp.get("angles") or "").strip(), "0 180 0")
            all_pts.append(tuple(float(v) for v in (sp.get("origin") or "0 0 0").split()))

        fwd_lockers = [lockers_by_name["resupply_red_fwd_prop"], lockers_by_name["resupply_blue_fwd_prop"]]
        for i, (x0, y0, z0) in enumerate(all_pts):
            for lx, ly, _ in fwd_lockers:
                if (x0 < 0) == (lx < 0):
                    self.assertGreaterEqual(math.hypot(x0 - lx, y0 - ly), 96.0)
            for j in range(i + 1, len(all_pts)):
                x1, y1, _ = all_pts[j]
                self.assertGreaterEqual(math.hypot(x0 - x1, y0 - y1), 64.0)

        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn not in ("trigger_push", "trigger_teleport", "trigger_multiple", "func_regenerate"):
                continue
            bb = am.entity_bbox(e)
            if not bb:
                continue
            for sx, sy, sz in all_pts:
                if (bb[0][0] - 24 < sx < bb[1][0] + 24 and
                    bb[0][1] - 24 < sy < bb[1][1] + 24 and
                    bb[0][2] < sz + 72 and sz < bb[1][2]):
                    self.fail(f"Spawn ({sx},{sy},{sz}) overlaps {cn} {e.get('id')} {e.get('targetname')}")

        # Unobstructed >= 112u exit corridor outside Door 1 & Door 2 (X[-2560,-2448] / X[2448,2560])
        for e in self.ents:
            if (e.get("classname") or "").lower() != "func_detail":
                continue
            for s in e.get_children("solid"):
                si = am.analyze_solid(s)
                if not si or si.bbox_min[2] >= 447.5 or si.bbox_max[2] <= 320.5:
                    continue
                for (rx0, rx1, ry0, ry1) in [
                    (-2560, -2448, -736, -560),
                    (-2560, -2448, -336, -144),
                    (2448, 2560, 560, 736),
                    (2448, 2560, 144, 336),
                ]:
                    if (si.bbox_max[0] > rx0 + 0.5 and si.bbox_min[0] < rx1 - 0.5 and
                        si.bbox_max[1] > ry0 + 0.5 and si.bbox_min[1] < ry1 - 0.5):
                        self.fail(f"Solid {s.get('id')} obstructs Forward Spawn exit corridor {si.bbox_min}..{si.bbox_max}")

        # Retired v14 inert pipe air-tube glass frames removed
        retired_ids = {
            *(str(i) for i in range(25794, 25942, 7)),
            *(str(i) for i in range(25984, 26132, 7)),
            *(str(i) for i in range(26202, 26350, 7)),
        }
        for e in self.ents:
            if (e.get("id") or "") == "26748":
                remaining = {s.get("id") or "" for s in e.get_children("solid")} & retired_ids
                self.assertEqual(len(remaining), 0, f"Retired v14 pipe-tube solids still present: {remaining}")

    def test_v21_single_connected_component_zero_floating_props_and_zero_areaportals(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(len(non_gp_crit), 0, f"Unexpected v21 structural CRITICALs: {non_gp_crit}")
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertEqual(len(self.gp["io_issues"]), 0, f"IO issues: {self.gp['io_issues']}")
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX", "TOOLS/TOOLSPLAYERCLIP", "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER", "TOOLS/TOOLSNODRAW", "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []

        def _collect(owner_cn: str, solid_list) -> None:
            for s in solid_list:
                si = am.analyze_solid(s)
                sid = int(s.get("id") or "0")
                bb = (*si.bbox_min, *si.bbox_max)
                mats = [m.upper() for m in si.materials]
                if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                    continue
                static_solids.append((owner_cn, sid, bb))

        _collect("world", self.world.get_children("solid"))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                _collect(cn, e.get_children("solid"))

        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        n = len(static_solids)
        parent = list(range(n))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n):
            ai = static_solids[i][2]
            for j in range(i + 1, n):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        comp_roots = {_find(i) for i in range(n)}
        self.assertEqual(len(comp_roots), 1, f"Static solids in v21 split into {len(comp_roots)} disconnected components")

        # Verify all new v21 shutter frames & doors are grounded flush on Z=320 floor
        for e in self.ents:
            mdl = (e.get("model") or "").lower()
            if "door_slide_large" in mdl:
                _, _, oz = [float(v) for v in (e.get("origin") or "0 0 0").split()]
                self.assertAlmostEqual(oz - 64.0, 320.0, delta=2.0, msg=f"Floating shutter prop {e.get('id')} at Z={oz}")


class TestV22MapQA(unittest.TestCase):
    """v22 Clean v5 Rebirth: 3D Heavy-Hull Spawn->Door1/Door2->Mid CP BFS, Solidity=1 Visualizers,
    Z>=2048 Open Skybox, <=4 Boost Pads, Trapdoor+Tesla+Packed VScript, 0 Floating & 0 CP Sightlines."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.v22_path = REPO_ROOT / "src" / "koth_playtest_v22.vmf"
        cls.v22_prt = REPO_ROOT / "build" / "koth_playtest_v22.prt"
        cls.v22_bsp = REPO_ROOT / "build" / "koth_playtest_v22.bsp"
        if not cls.v22_path.exists():
            raise unittest.SkipTest("src/koth_playtest_v22.vmf not generated")
        prt = cls.v22_prt if cls.v22_prt.exists() else None
        cls.qa_res = qa.audit_vmf_qa(cls.v22_path, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(cls.v22_path)
        cls.world = cls.vmf.get_children("world")[0]
        cls.ents = cls.vmf.get_children("entity")

    def test_v22_heavy_hull_3d_bfs_every_spawn_out_both_doors_to_mid_cp(self) -> None:
        """Real 3D Heavy-hull (48x48x72u) BFS proving all 16 RED + 16 BLU Forward Spawns
        walk cleanly out BOTH Door 1 AND Door 2 all the way to Mid CP (0, 0, 320) with doors open."""
        from collections import deque

        # Collect all blocking static world + func_detail + playerclip convex solids (doors open!)
        obstacles = []
        for s in self.world.get_children("solid"):
            cs = gc.parse_convex_solid(s, "world")
            if cs and not cs.is_skybox and not any("TOOLSTRIGGER" in m.upper() or "WATER" in m.upper() for m in cs.materials):
                obstacles.append(cs)
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn == "func_detail":
                for s in e.get_children("solid"):
                    cs = gc.parse_convex_solid(s, "func_detail")
                    if cs and not cs.is_skybox and not any("TOOLSTRIGGER" in m.upper() or "WATER" in m.upper() for m in cs.materials):
                        obstacles.append(cs)

        # Restrict to playable corridor/arena bounds X[-2768,2768] Y[-1504,1504] Z[48,640]
        arena_obs = [
            o for o in obstacles
            if o.bbox_max[0] > -2784 and o.bbox_min[0] < 2784
            and o.bbox_max[1] > -1520 and o.bbox_min[1] < 1520
            and o.bbox_max[2] > 0 and o.bbox_min[2] < 700
        ]

        # Spatial hash (256u XY buckets) for fast Heavy-hull collision queries
        bucket_size = 256.0
        buckets = {}
        for o in arena_obs:
            bx0 = int(math.floor((o.bbox_min[0] - 32.0) / bucket_size))
            bx1 = int(math.floor((o.bbox_max[0] + 32.0) / bucket_size))
            by0 = int(math.floor((o.bbox_min[1] - 32.0) / bucket_size))
            by1 = int(math.floor((o.bbox_max[1] + 32.0) / bucket_size))
            for bx in range(bx0, bx1 + 1):
                for by in range(by0, by1 + 1):
                    buckets.setdefault((bx, by), []).append(o)

        def _heavy_clear(x: float, y: float, z: float) -> bool:
            # Heavy hull: +-24u XY, z+2..z+72 Z
            pmin = (x - 24.0, y - 24.0, z + 2.0)
            pmax = (x + 24.0, y + 24.0, z + 72.0)
            cand = buckets.get((int(math.floor(x / bucket_size)), int(math.floor(y / bucket_size))), ())
            for o in cand:
                if qa.player_intersects_convex_solid(pmin, pmax, o, eps=0.5):
                    return False
            return True

        def _floor_z_at(x: float, y: float, ref_z: float) -> float:
            """Return highest walkable floor Z within [ref_z - 64, ref_z + 32] supporting Heavy hull."""
            cand = buckets.get((int(math.floor(x / bucket_size)), int(math.floor(y / bucket_size))), ())
            best = -9999.0
            for o in cand:
                if o.bbox_min[0] - 20.0 <= x <= o.bbox_max[0] + 20.0 and o.bbox_min[1] - 20.0 <= y <= o.bbox_max[1] + 20.0:
                    fz = o.bbox_max[2]
                    if ref_z - 64.0 <= fz <= ref_z + 32.0 and fz > best:
                        if _heavy_clear(x, y, fz):
                            best = fz
            return best

        step = 32.0

        def _bfs_reachable(start_xy, blocked_door_y_band=None) -> bool:
            """3D Heavy-hull BFS on 32u grid from start_xy (at Z=320) to Mid CP (|x|<=144, |y|<=144, Z>=304)."""
            sx = round(start_xy[0] / step) * step
            sy = round(start_xy[1] / step) * step
            sz = 320.0
            if not _heavy_clear(sx, sy, sz):
                return False
            q = deque([(sx, sy, sz)])
            visited = {(int(sx), int(sy), int(sz))}
            while q:
                cx, cy, cz = q.popleft()
                if abs(cx) <= 144.0 and abs(cy) <= 144.0 and cz >= 304.0:
                    return True
                for dx, dy in ((step, 0.0), (-step, 0.0), (0.0, step), (0.0, -step)):
                    nx, ny = cx + dx, cy + dy
                    if abs(nx) > 2752.0 or abs(ny) > 1488.0:
                        continue
                    # Optionally block one of the two spawn doors to prove EACH door independently reaches Mid CP
                    if blocked_door_y_band is not None:
                        b_sign, by0, by1 = blocked_door_y_band
                        door_x = -2568.0 if b_sign == 1 else 2568.0
                        if abs(nx - door_x) <= 24.0 and by0 <= ny <= by1:
                            continue
                    nz = _floor_z_at(nx, ny, cz)
                    if nz < 40.0:
                        continue
                    key = (int(nx), int(ny), int(round(nz / 16.0) * 16))
                    if key not in visited:
                        visited.add(key)
                        q.append((nx, ny, nz))
            return False

        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        self.assertEqual(len(spawns), 32)
        for sp in spawns:
            org = am.parse_vec3(sp.get("origin"))
            self.assertIsNotNone(org)
            team = (sp.get("TeamNum") or sp.get("teamnum") or "").strip()
            sign = 1 if team == "2" else -1
            # Test Door 1 open (block Door 2) AND Door 2 open (block Door 1)
            d1_band = (sign, -752.0, -560.0) if sign == 1 else (sign, 560.0, 752.0)
            d2_band = (sign, -336.0, -144.0) if sign == 1 else (sign, 144.0, 336.0)
            self.assertTrue(
                _bfs_reachable((org[0], org[1]), blocked_door_y_band=d2_band),
                f"Spawn {sp.get('id')} (team {team}) at {org} CANNOT walk Heavy-hull out Door 1 to Mid CP!",
            )
            self.assertTrue(
                _bfs_reachable((org[0], org[1]), blocked_door_y_band=d1_band),
                f"Spawn {sp.get('id')} (team {team}) at {org} CANNOT walk Heavy-hull out Door 2 to Mid CP!",
            )

    def test_v22_visualizers_explicit_solidity_1_and_valve_shutter_doors(self) -> None:
        visualizers = [e for e in self.ents if (e.get("classname") or "").lower() == "func_respawnroomvisualizer"]
        self.assertEqual(len(visualizers), 4, f"Expected 4 Forward Spawn visualizers, got {len(visualizers)}")
        for v in visualizers:
            self.assertEqual(
                (v.get("Solidity") or "").strip(),
                "1",
                f"Visualizer {v.get('id')} MUST have explicit Solidity='1' (Never Solid to teammates!)",
            )
            self.assertEqual((v.get("solid_to_enemies") or "").strip(), "1")
            mats = {
                (side.get("material") or "").upper()
                for s in v.get_children("solid")
                for side in s.get_children("side")
            }
            self.assertIn("OVERLAYS/NO_ENTRY", mats)

        fwd_doors = [e for e in self.ents if (e.get("classname") or "").lower() == "func_door"]
        self.assertEqual(len(fwd_doors), 4)
        for fd in fwd_doors:
            self.assertEqual((fd.get("wait") or "").strip(), "-1")
            self.assertEqual((fd.get("dmg") or "").strip(), "0")
            self.assertEqual((fd.get("forceclosed") or "").strip(), "0")
            self.assertGreaterEqual(float(fd.get("speed") or "0"), 500.0)

        # All 4 triggers must be >= 96u inside & >= 96u outside
        trigs = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_multiple"]
        self.assertEqual(len(trigs), 4)
        for tr in trigs:
            tbb = am.entity_bbox(tr)
            self.assertGreaterEqual(tbb[1][0] - tbb[0][0], 208.0)

    def test_v22_open_skybox_2048_zero_tall_clips_and_max_4_boost_pads(self) -> None:
        # Skybox lid 686 >= Z=2048
        lid_z = None
        for s in self.world.get_children("solid"):
            if (s.get("id") or "") == "686":
                lid_z = am.analyze_solid(s).bbox_min[2]
        self.assertIsNotNone(lid_z)
        self.assertGreaterEqual(lid_z, 2048.0, f"Skybox lid 686 at Z={lid_z} < 2048")

        # 0 tall non-sloped invisible playerclip walls (>= 112u)
        tall_clips = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            if si and any("PLAYERCLIP" in m.upper() or "TOOLSCLIP" in m.upper() for m in si.materials):
                if si.size[2] >= 112.0:
                    tall_clips.append(s.get("id"))
        self.assertEqual(tall_clips, [], f"Found tall invisible clip walls: {tall_clips}")

        # <= 4 trigger_push boost pads (4 clean Underpass -> Mid/Flank Air-Boost Pads)
        pushes = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_push"]
        self.assertLessEqual(len(pushes), 4, f"Expected <= 4 trigger_push boost pads, got {len(pushes)}")
        self.assertEqual(len(pushes), 4)

        # 0 Biodome / Monorail / overhead gantry clutter
        for e in self.ents:
            tn = (e.get("targetname") or "").lower()
            cn = (e.get("classname") or "").lower()
            self.assertNotIn("monorail", tn)
            self.assertNotIn("biodome", tn)
            self.assertNotEqual(tn, "gantry_beam")
            self.assertNotEqual(cn, "func_tracktrain")

    def test_v22_trapdoor_tesla_vscript_packed_and_zero_cp_sightlines(self) -> None:
        tnames = {(e.get("targetname") or "").lower() for e in self.ents}
        for req in (
            "cp_trapdoor_west", "cp_trapdoor_east", "cp_trapdoor_nobuild",
            "cp_trapdoor_relay", "cp_trapdoor_warn_snd",
            "vault_tesla_hurt", "vault_tesla_fx", "vault_tesla_ambient",
            "vault_power_core", "v22_scale_mgr",
        ):
            self.assertIn(req, tnames, f"Missing required v22 entity: {req}")

        # Pure 7-bit ASCII VScript file
        nut_path = REPO_ROOT / "scripts" / "v22_adaptive_scale.nut"
        self.assertTrue(nut_path.exists())
        raw = nut_path.read_bytes()
        self.assertTrue(all(b < 128 for b in raw), "v22_adaptive_scale.nut must be pure 7-bit ASCII")

        # Verify VScript packed inside compiled .bsp (when .bsp exists)
        if self.v22_bsp.exists():
            bsp_bytes = self.v22_bsp.read_bytes()
            self.assertIn(b"v22_adaptive_scale.nut", bsp_bytes, "v22_adaptive_scale.nut not packed in koth_playtest_v22.bsp")

        # Zero >= 1600u CP Sniper sightlines in human playability audit report
        rep_path = REPO_ROOT / "reports" / "human_playability_audit_v22.md"
        if rep_path.exists():
            rep_txt = rep_path.read_text(encoding="utf-8")
            self.assertIn("| Sniper Long Sightlines onto CP (`>=1600u`) | 0 | PASS |", rep_txt)
            self.assertIn("| Spawn-Exit Sniper Exposure (`>=1400u`) | 0 | PASS |", rep_txt)

    def test_v22_zero_structural_criticals_single_component_and_zero_floating(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(len(non_gp_crit), 0, f"Unexpected v22 structural CRITICALs: {non_gp_crit}")
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

        # Single connected static-solid component (0 floating static solids)
        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX", "TOOLS/TOOLSPLAYERCLIP", "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER", "TOOLS/TOOLSNODRAW", "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            if not si:
                continue
            mats = [m.upper() for m in si.materials]
            if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                continue
            static_solids.append(("world", int(s.get("id") or "0"), (*si.bbox_min, *si.bbox_max)))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    if not si:
                        continue
                    mats = [m.upper() for m in si.materials]
                    if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                        continue
                    static_solids.append((cn, int(s.get("id") or "0"), (*si.bbox_min, *si.bbox_max)))

        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        n = len(static_solids)
        parent = list(range(n))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n):
            ai = static_solids[i][2]
            for j in range(i + 1, n):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        comp_roots = {_find(i) for i in range(n)}
        self.assertEqual(len(comp_roots), 1, f"Static solids in v22 split into {len(comp_roots)} disconnected components")

        # Verify 0 floating pickups (every item_* within 24u of floor below)
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn.startswith("item_"):
                org = am.parse_vec3(e.get("origin"))
                self.assertIsNotNone(org)
                floors = [
                    bb[5] for _, _, bb in static_solids
                    if bb[0] - 8.0 <= org[0] <= bb[3] + 8.0
                    and bb[1] - 8.0 <= org[1] <= bb[4] + 8.0
                    and bb[5] <= org[2] + 2.0
                ]
                self.assertTrue(floors, f"Pickup {e.get('id')} at {org} has no floor underneath")
                self.assertLessEqual(org[2] - max(floors), 24.0, f"Floating pickup {e.get('id')} at {org}")

        # Verify 0 floating props (every prop_static / prop_dynamic grounded on floor below)
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("prop_static", "prop_dynamic"):
                org = am.parse_vec3(e.get("origin"))
                self.assertIsNotNone(org)
                mdl = (e.get("model") or "").lower()
                expected_base_z = org[2] - 64.0 if "door_slide_large" in mdl else org[2]
                if "cap_point_base" in mdl:
                    continue
                floors = [
                    bb[5] for _, _, bb in static_solids
                    if bb[0] - 16.0 <= org[0] <= bb[3] + 16.0
                    and bb[1] - 16.0 <= org[1] <= bb[4] + 16.0
                    and bb[5] <= expected_base_z + 2.0
                ]
                self.assertTrue(floors, f"Prop {e.get('id')} ({mdl}) at {org} has no floor underneath")
                self.assertLessEqual(
                    expected_base_z - max(floors),
                    4.0,
                    f"Floating prop {e.get('id')} ({mdl}) at {org} (nearest floor Z={max(floors)})",
                )

    def test_v22_boost_pad_ballistic_landings_and_zero_tall_interior_monoliths(self) -> None:
        """All 4 Underpass Air-Boost Pads must ballistically land on Z=320 Mid CP deck or Flank Bridges,
        and zero tall Z>560 interior monoliths or asymmetric flank blocker walls may exist."""
        # 1. Zero removed monoliths / asymmetric flank blockers
        world_ids = {s.get("id") or "" for s in self.world.get_children("solid")}
        for banned in ("12866", "14362", "12876", "14351", "12915", "14341"):
            self.assertNotIn(banned, world_ids, f"Banned tall/asymmetric v5 solid {banned} still in v22")

        # 2. Ballistic Heavy-hull (48x48x72u) trajectory check for all 4 trigger_push boost pads
        solids = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            if si and not any("SKYBOX" in m.upper() or "CLIP" in m.upper() for m in si.materials):
                solids.append((si.bbox_min, si.bbox_max))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    if si and not any("CLIP" in m.upper() for m in si.materials):
                        solids.append((si.bbox_min, si.bbox_max))

        def _hits(x: float, y: float, z: float):
            return [
                (mn, mx) for mn, mx in solids
                if x + 24.0 > mn[0] and x - 24.0 < mx[0]
                and y + 24.0 > mn[1] and y - 24.0 < mx[1]
                and z + 72.0 > mn[2] and z < mx[2]
            ]

        pushes = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_push"]
        self.assertEqual(len(pushes), 4)
        for p in pushes:
            tname = (p.get("targetname") or "").lower()
            bb = am.entity_bbox(p)
            cx = 0.5 * (bb[0][0] + bb[1][0])
            cy = 0.5 * (bb[0][1] + bb[1][1])
            pdir = [float(v) for v in (p.get("pushdir") or "0 0 0").split()]
            spd = float(p.get("speed") or "0")
            pitch, yaw = math.radians(pdir[0]), math.radians(pdir[1])
            vx = spd * math.cos(pitch) * math.cos(yaw)
            vy = spd * math.cos(pitch) * math.sin(yaw)
            vz = -spd * math.sin(pitch)
            landed = None
            for step in range(5, 200):
                t = step * 0.02
                nx = cx + vx * t
                ny = cy + vy * t
                nz = 66.0 + vz * t - 400.0 * t * t
                h = _hits(nx, ny, nz)
                if h:
                    landed = (nx, ny, nz, h[0][1][2])
                    break
            self.assertIsNotNone(landed, f"Boost pad {tname} never landed on a solid surface")
            lx, ly, lz, surf_z = landed
            self.assertAlmostEqual(surf_z, 320.0, delta=2.0, msg=f"Boost pad {tname} landed at Z={surf_z} instead of Z=320 deck (pos={lx:.0f},{ly:.0f},{lz:.0f})")
            if "mid" in tname:
                self.assertTrue(abs(lx) <= 352.0 and abs(ly) <= 240.0, f"Mid boost pad {tname} missed Mid CP deck: ({lx:.0f},{ly:.0f})")
            else:
                self.assertTrue(abs(lx) <= 352.0 and 768.0 <= abs(ly) <= 1024.0, f"Flank boost pad {tname} missed Flank Bridge: ({lx:.0f},{ly:.0f})")


class TestV23MapQA(unittest.TestCase):
    """v23 Sleek Modern Sunlit Polish: Zero Chokes, Vibrant Daylight + Sky_Upward,
    RED/BLU Architectural Trim, Glowing Boost/Trapdoor Signposting, VPK-Verified Props,
    0 Overlaps, 0 Floating, 3D Heavy-Hull Spawn->Door1/Door2->Mid CP BFS & Packed VScript."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.v23_path = REPO_ROOT / "src" / "koth_playtest_v23.vmf"
        cls.v23_prt = REPO_ROOT / "build" / "koth_playtest_v23.prt"
        cls.v23_bsp = REPO_ROOT / "build" / "koth_playtest_v23.bsp"
        if not cls.v23_path.exists():
            raise unittest.SkipTest("src/koth_playtest_v23.vmf not generated")
        prt = cls.v23_prt if cls.v23_prt.exists() else None
        cls.qa_res = qa.audit_vmf_qa(cls.v23_path, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(cls.v23_path)
        cls.world = cls.vmf.get_children("world")[0]
        cls.ents = cls.vmf.get_children("entity")

    def test_v23_heavy_hull_3d_bfs_every_spawn_out_both_doors_to_mid_cp(self) -> None:
        from collections import deque

        obstacles = []
        for s in self.world.get_children("solid"):
            cs = gc.parse_convex_solid(s, "world")
            if cs and not cs.is_skybox and not any("TOOLSTRIGGER" in m.upper() or "WATER" in m.upper() for m in cs.materials):
                obstacles.append(cs)
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    cs = gc.parse_convex_solid(s, "func_detail")
                    if cs and not cs.is_skybox and not any("TOOLSTRIGGER" in m.upper() or "WATER" in m.upper() for m in cs.materials):
                        obstacles.append(cs)

        arena_obs = [
            o for o in obstacles
            if o.bbox_max[0] > -2784 and o.bbox_min[0] < 2784
            and o.bbox_max[1] > -1520 and o.bbox_min[1] < 1520
            and o.bbox_max[2] > 0 and o.bbox_min[2] < 700
        ]
        bucket_size = 256.0
        buckets = {}
        for o in arena_obs:
            bx0 = int(math.floor((o.bbox_min[0] - 32.0) / bucket_size))
            bx1 = int(math.floor((o.bbox_max[0] + 32.0) / bucket_size))
            by0 = int(math.floor((o.bbox_min[1] - 32.0) / bucket_size))
            by1 = int(math.floor((o.bbox_max[1] + 32.0) / bucket_size))
            for bx in range(bx0, bx1 + 1):
                for by in range(by0, by1 + 1):
                    buckets.setdefault((bx, by), []).append(o)

        def _heavy_clear(x: float, y: float, z: float) -> bool:
            pmin = (x - 24.0, y - 24.0, z + 2.0)
            pmax = (x + 24.0, y + 24.0, z + 72.0)
            cand = buckets.get((int(math.floor(x / bucket_size)), int(math.floor(y / bucket_size))), ())
            for o in cand:
                if qa.player_intersects_convex_solid(pmin, pmax, o, eps=0.5):
                    return False
            return True

        def _floor_z_at(x: float, y: float, ref_z: float) -> float:
            cand = buckets.get((int(math.floor(x / bucket_size)), int(math.floor(y / bucket_size))), ())
            best = -9999.0
            for o in cand:
                if o.bbox_min[0] - 20.0 <= x <= o.bbox_max[0] + 20.0 and o.bbox_min[1] - 20.0 <= y <= o.bbox_max[1] + 20.0:
                    fz = o.bbox_max[2]
                    if ref_z - 64.0 <= fz <= ref_z + 32.0 and fz > best:
                        if _heavy_clear(x, y, fz):
                            best = fz
            return best

        step = 32.0

        def _bfs_reachable(start_xy, blocked_door_y_band=None) -> bool:
            sx = round(start_xy[0] / step) * step
            sy = round(start_xy[1] / step) * step
            sz = 320.0
            if not _heavy_clear(sx, sy, sz):
                return False
            q = deque([(sx, sy, sz)])
            visited = {(int(sx), int(sy), int(sz))}
            while q:
                cx, cy, cz = q.popleft()
                if abs(cx) <= 144.0 and abs(cy) <= 144.0 and cz >= 304.0:
                    return True
                for dx, dy in ((step, 0.0), (-step, 0.0), (0.0, step), (0.0, -step)):
                    nx, ny = cx + dx, cy + dy
                    if abs(nx) > 2752.0 or abs(ny) > 1488.0:
                        continue
                    if blocked_door_y_band is not None:
                        b_sign, by0, by1 = blocked_door_y_band
                        door_x = -2568.0 if b_sign == 1 else 2568.0
                        if abs(nx - door_x) <= 24.0 and by0 <= ny <= by1:
                            continue
                    nz = _floor_z_at(nx, ny, cz)
                    if nz < 40.0:
                        continue
                    key = (int(nx), int(ny), int(round(nz / 16.0) * 16))
                    if key not in visited:
                        visited.add(key)
                        q.append((nx, ny, nz))
            return False

        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        self.assertEqual(len(spawns), 32)
        for sp in spawns:
            org = am.parse_vec3(sp.get("origin"))
            self.assertIsNotNone(org)
            team = (sp.get("TeamNum") or sp.get("teamnum") or "").strip()
            sign = 1 if team == "2" else -1
            d1_band = (sign, -752.0, -560.0) if sign == 1 else (sign, 560.0, 752.0)
            d2_band = (sign, -336.0, -144.0) if sign == 1 else (sign, 144.0, 336.0)
            self.assertTrue(
                _bfs_reachable((org[0], org[1]), blocked_door_y_band=d2_band),
                f"v23 Spawn {sp.get('id')} (team {team}) at {org} CANNOT walk Heavy-hull out Door 1 to Mid CP!",
            )
            self.assertTrue(
                _bfs_reachable((org[0], org[1]), blocked_door_y_band=d1_band),
                f"v23 Spawn {sp.get('id')} (team {team}) at {org} CANNOT walk Heavy-hull out Door 2 to Mid CP!",
            )

    def test_v23_visualizers_solidity_1_valve_shutters_open_skybox_and_boost_pads(self) -> None:
        visualizers = [e for e in self.ents if (e.get("classname") or "").lower() == "func_respawnroomvisualizer"]
        self.assertEqual(len(visualizers), 4)
        for v in visualizers:
            self.assertEqual((v.get("Solidity") or "").strip(), "1")
            self.assertEqual((v.get("solid_to_enemies") or "").strip(), "1")
            mats = {(side.get("material") or "").upper() for s in v.get_children("solid") for side in s.get_children("side")}
            self.assertIn("OVERLAYS/NO_ENTRY", mats)

        fwd_doors = [e for e in self.ents if (e.get("classname") or "").lower() == "func_door"]
        self.assertEqual(len(fwd_doors), 4)
        for fd in fwd_doors:
            self.assertEqual((fd.get("wait") or "").strip(), "-1")
            self.assertEqual((fd.get("dmg") or "").strip(), "0")
            self.assertEqual((fd.get("forceclosed") or "").strip(), "0")
            self.assertGreaterEqual(float(fd.get("speed") or "0"), 500.0)

        trigs = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_multiple"]
        self.assertEqual(len(trigs), 4)
        for tr in trigs:
            tbb = am.entity_bbox(tr)
            self.assertGreaterEqual(tbb[1][0] - tbb[0][0], 208.0)

        lid_z = None
        for s in self.world.get_children("solid"):
            if (s.get("id") or "") == "686":
                lid_z = am.analyze_solid(s).bbox_min[2]
        self.assertIsNotNone(lid_z)
        self.assertGreaterEqual(lid_z, 2048.0)

        tall_clips = [
            s.get("id") for s in self.world.get_children("solid")
            if (si := am.analyze_solid(s))
            and any("PLAYERCLIP" in m.upper() or "TOOLSCLIP" in m.upper() for m in si.materials)
            and si.size[2] >= 112.0
        ]
        self.assertEqual(tall_clips, [])

        pushes = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_push"]
        self.assertEqual(len(pushes), 4)

    def test_v23_trapdoor_tesla_vscript_packed_zero_chokes_and_zero_sightlines(self) -> None:
        tnames = {(e.get("targetname") or "").lower() for e in self.ents}
        for req in (
            "cp_trapdoor_west", "cp_trapdoor_east", "cp_trapdoor_nobuild",
            "cp_trapdoor_relay", "cp_trapdoor_warn_snd",
            "vault_tesla_hurt", "vault_tesla_fx", "vault_tesla_ambient",
            "vault_power_core", "v22_scale_mgr",
        ):
            self.assertIn(req, tnames, f"Missing required v23 entity: {req}")

        nut_path = REPO_ROOT / "scripts" / "v22_adaptive_scale.nut"
        self.assertTrue(nut_path.exists())
        self.assertTrue(all(b < 128 for b in nut_path.read_bytes()))
        if self.v23_bsp.exists():
            self.assertIn(b"v22_adaptive_scale.nut", self.v23_bsp.read_bytes(), "v22_adaptive_scale.nut not packed in koth_playtest_v23.bsp")

        rep_path = REPO_ROOT / "reports" / "human_playability_audit_v23.md"
        if rep_path.exists():
            rep_txt = rep_path.read_text(encoding="utf-8")
            self.assertIn("| Narrow Choke Corridors (`<128u` wide) | 0 clusters (0 tiles) | PASS |", rep_txt)
            self.assertIn("| Sniper Long Sightlines onto CP (`>=1600u`) | 0 | PASS |", rep_txt)
            self.assertIn("| Spawn-Exit Sniper Exposure (`>=1400u`) | 0 | PASS |", rep_txt)
            self.assertIn("| Elevated Buildable Sentry Perches Overlooking CP (`<=1100u`) | 0 clusters (0 tiles) | PASS |", rep_txt)

    def test_v23_zero_structural_criticals_single_component_zero_floating_and_zero_overlaps(self) -> None:
        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(len(non_gp_crit), 0, f"Unexpected v23 structural CRITICALs: {non_gp_crit}")
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX", "TOOLS/TOOLSPLAYERCLIP", "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER", "TOOLS/TOOLSNODRAW", "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            if not si:
                continue
            mats = [m.upper() for m in si.materials]
            if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                continue
            static_solids.append(("world", int(s.get("id") or "0"), (*si.bbox_min, *si.bbox_max)))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    if not si:
                        continue
                    mats = [m.upper() for m in si.materials]
                    if all(any(m.startswith(p) for p in tool_prefixes) or "WATER" in m for m in mats):
                        continue
                    static_solids.append((cn, int(s.get("id") or "0"), (*si.bbox_min, *si.bbox_max)))

        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        n = len(static_solids)
        parent = list(range(n))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n):
            ai = static_solids[i][2]
            for j in range(i + 1, n):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        comp_roots = {_find(i) for i in range(n)}
        self.assertEqual(len(comp_roots), 1, f"Static solids in v23 split into {len(comp_roots)} disconnected components")

        # Zero overlaps between newly added v23 brushes and v22 solids
        v22_path = REPO_ROOT / "src" / "koth_playtest_v22.vmf"
        if v22_path.exists():
            import build_v5 as b5
            v22_max_id = b5.max_id_in_tree(am.parse_vmf(v22_path))
            old_solids = [x for x in static_solids if x[1] <= v22_max_id]
            new_solids = [x for x in static_solids if x[1] > v22_max_id]
            overlaps = []
            for _, nid, nb in new_solids:
                for _, oid, ob in old_solids:
                    ox = min(nb[3], ob[3]) - max(nb[0], ob[0])
                    oy = min(nb[4], ob[4]) - max(nb[1], ob[1])
                    oz = min(nb[5], ob[5]) - max(nb[2], ob[2])
                    if ox > 1.0 and oy > 1.0 and oz > 1.0:
                        overlaps.append((nid, oid))
            self.assertEqual(overlaps, [], f"New v23 brushes overlap v22 solids: {overlaps}")

        # Zero floating pickups
        for e in self.ents:
            if (e.get("classname") or "").lower().startswith("item_"):
                org = am.parse_vec3(e.get("origin"))
                self.assertIsNotNone(org)
                floors = [
                    bb[5] for _, _, bb in static_solids
                    if bb[0] - 8.0 <= org[0] <= bb[3] + 8.0
                    and bb[1] - 8.0 <= org[1] <= bb[4] + 8.0
                    and bb[5] <= org[2] + 2.0
                ]
                self.assertTrue(floors, f"Pickup {e.get('id')} at {org} has no floor underneath")
                self.assertLessEqual(org[2] - max(floors), 24.0, f"Floating pickup {e.get('id')} at {org}")

        # Zero floating props (floor-mounted OR ceiling-mounted fixtures flush on ceiling!)
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("prop_static", "prop_dynamic"):
                org = am.parse_vec3(e.get("origin"))
                self.assertIsNotNone(org)
                mdl = (e.get("model") or "").lower()
                if "cap_point_base" in mdl:
                    continue
                if "light_fluorescent_basement" in mdl:
                    ceilings = [
                        bb[2] for _, _, bb in static_solids
                        if bb[0] - 16.0 <= org[0] <= bb[3] + 16.0
                        and bb[1] - 16.0 <= org[1] <= bb[4] + 16.0
                        and bb[2] >= org[2] - 2.0
                    ]
                    self.assertTrue(ceilings, f"Ceiling fixture {e.get('id')} at {org} has no ceiling above")
                    self.assertLessEqual(min(ceilings) - org[2], 4.0, f"Floating ceiling fixture {e.get('id')} at {org}")
                    continue
                expected_base_z = org[2] - 64.0 if "door_slide_large" in mdl else org[2]
                floors = [
                    bb[5] for _, _, bb in static_solids
                    if bb[0] - 16.0 <= org[0] <= bb[3] + 16.0
                    and bb[1] - 16.0 <= org[1] <= bb[4] + 16.0
                    and bb[5] <= expected_base_z + 2.0
                ]
                self.assertTrue(floors, f"Prop {e.get('id')} ({mdl}) at {org} has no floor underneath")
                self.assertLessEqual(expected_base_z - max(floors), 4.0, f"Floating prop {e.get('id')} ({mdl}) at {org}")

    def test_v23_boost_pad_ballistics_sunlit_sky_and_modern_signposting(self) -> None:
        # Vibrant sunlit skybox + generous cubemaps
        self.assertEqual((self.world.get("skyname") or "").strip(), "sky_upward")
        cubemaps = [e for e in self.ents if (e.get("classname") or "").lower() == "env_cubemap"]
        self.assertGreaterEqual(len(cubemaps), 20)

        # Glowing cyan boost pad frames & chrome CP trapdoor collar present
        all_mats = set()
        for s in self.world.get_children("solid"):
            for side in s.get_children("side"):
                all_mats.add((side.get("material") or "").upper())
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    for side in s.get_children("side"):
                        all_mats.add((side.get("material") or "").upper())
        self.assertIn("LIGHTS/BLUE001", all_mats)
        self.assertIn("METAL/METALCHROME001", all_mats)

        # Ballistic Heavy-hull trajectory check for all 4 Underpass Air-Boost Pads
        solids = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            if si and not any("SKYBOX" in m.upper() or "CLIP" in m.upper() for m in si.materials):
                solids.append((si.bbox_min, si.bbox_max))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    if si and not any("CLIP" in m.upper() for m in si.materials):
                        solids.append((si.bbox_min, si.bbox_max))

        def _hits(x: float, y: float, z: float):
            return [
                (mn, mx) for mn, mx in solids
                if x + 24.0 > mn[0] and x - 24.0 < mx[0]
                and y + 24.0 > mn[1] and y - 24.0 < mx[1]
                and z + 72.0 > mn[2] and z < mx[2]
            ]

        pushes = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_push"]
        self.assertEqual(len(pushes), 4)
        for p in pushes:
            tname = (p.get("targetname") or "").lower()
            bb = am.entity_bbox(p)
            cx = 0.5 * (bb[0][0] + bb[1][0])
            cy = 0.5 * (bb[0][1] + bb[1][1])
            pdir = [float(v) for v in (p.get("pushdir") or "0 0 0").split()]
            spd = float(p.get("speed") or "0")
            pitch, yaw = math.radians(pdir[0]), math.radians(pdir[1])
            vx = spd * math.cos(pitch) * math.cos(yaw)
            vy = spd * math.cos(pitch) * math.sin(yaw)
            vz = -spd * math.sin(pitch)
            landed = None
            for step in range(5, 200):
                t = step * 0.02
                nx = cx + vx * t
                ny = cy + vy * t
                nz = 66.0 + vz * t - 400.0 * t * t
                h = _hits(nx, ny, nz)
                if h:
                    landed = (nx, ny, nz, h[0][1][2])
                    break
            self.assertIsNotNone(landed, f"Boost pad {tname} never landed on a solid surface")
            lx, ly, lz, surf_z = landed
            self.assertAlmostEqual(surf_z, 320.0, delta=2.0, msg=f"Boost pad {tname} landed at Z={surf_z}")
            if "mid" in tname:
                self.assertTrue(abs(lx) <= 352.0 and abs(ly) <= 240.0)
            else:
                self.assertTrue(abs(lx) <= 352.0 and 768.0 <= abs(ly) <= 1024.0)

    def test_v23_new_props_zero_wall_penetration_and_shutter_open_travel_clearance(self) -> None:
        """Guard against oversized/misaligned v23 props clipping walls & trim blocking open shutter travel."""
        import struct
        import build_v5 as b5

        v22_path = REPO_ROOT / "src" / "koth_playtest_v22.vmf"
        vpk_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")
        if not v22_path.exists() or not vpk_dir.exists():
            self.skipTest("v22 VMF or TF2 VPK not available")

        v22_max_id = b5.max_id_in_tree(am.parse_vmf(v22_path))

        # Index .mdl entries in tf2_misc_dir.vpk
        data = vpk_dir.read_bytes()
        pos = 28
        vpk_idx = {}

        def _read_cstr(buf: bytes, p: int):
            end = buf.index(0, p)
            return buf[p:end].decode("ascii", errors="replace"), end + 1

        while pos < len(data):
            ext, pos = _read_cstr(data, pos)
            if not ext:
                break
            while True:
                path, pos = _read_cstr(data, pos)
                if not path:
                    break
                while True:
                    fn, pos = _read_cstr(data, pos)
                    if not fn:
                        break
                    _crc, pl, ai, eo, el, _term = struct.unpack_from("<IHHIHH", data, pos)
                    pos += 18 + pl
                    if ext == "mdl":
                        vpk_idx[f"{path}/{fn}.{ext}".lower()] = (ai, eo, el, pl)

        hull_cache = {}

        def _get_hull(model_path: str):
            k = model_path.replace("\\", "/").lower()
            if k in hull_cache:
                return hull_cache[k]
            ai, eo, _el, _pl = vpk_idx[k]
            with (vpk_dir.parent / f"tf2_misc_{ai:03d}.vpk").open("rb") as f:
                f.seek(eo)
                hdr = f.read(160)
            res = (struct.unpack_from("<3f", hdr, 104), struct.unpack_from("<3f", hdr, 116))
            hull_cache[k] = res
            return res

        def _rot_bbox(orig, ang, hmin, hmax):
            p, y, r = [math.radians(a) for a in ang]
            cp, sp = math.cos(p), math.sin(p)
            cy, sy = math.cos(y), math.sin(y)
            cr, sr = math.cos(r), math.sin(r)
            xs, ys, zs = [], [], []
            for vx in (hmin[0], hmax[0]):
                for vy in (hmin[1], hmax[1]):
                    for vz in (hmin[2], hmax[2]):
                        y1 = vy * cr - vz * sr
                        z1 = vy * sr + vz * cr
                        x1 = vx
                        x2 = x1 * cp + z1 * sp
                        z2 = -x1 * sp + z1 * cp
                        y2 = y1
                        xs.append(x2 * cy - y2 * sy + orig[0])
                        ys.append(x2 * sy + y2 * cy + orig[1])
                        zs.append(z2 + orig[2])
            return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

        solids = []
        new_trim = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            if si and not any("SKYBOX" in m.upper() or "CLIP" in m.upper() for m in si.materials):
                solids.append(("world", int(s.get("id") or 0), si.bbox_min, si.bbox_max))
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    if si and not any("CLIP" in m.upper() for m in si.materials):
                        sid = int(s.get("id") or 0)
                        solids.append(("func_detail", sid, si.bbox_min, si.bbox_max))
                        if sid > v22_max_id:
                            new_trim.append(("func_detail", sid, si.bbox_min, si.bbox_max))

        # 1. All new v23 props have 0 wall/brush penetration (>2.0u on all 3 axes)
        prop_overlaps = []
        new_point_ents = []
        for e in self.ents:
            eid = int(e.get("id") or 0)
            if eid <= v22_max_id:
                continue
            cn = (e.get("classname") or "").lower()
            if cn != "func_detail":
                new_point_ents.append(e)
            if not cn.startswith("prop_"):
                continue
            mdl = e.get("model") or ""
            orig = am.parse_vec3(e.get("origin"))
            ang = am.parse_vec3(e.get("angles")) or (0.0, 0.0, 0.0)
            hmin, hmax = _get_hull(mdl)
            bb = _rot_bbox(orig, ang, hmin, hmax)
            for scn, sid, smn, smx in solids:
                ox = min(bb[3], smx[0]) - max(bb[0], smn[0])
                oy = min(bb[4], smx[1]) - max(bb[1], smn[1])
                oz = min(bb[5], smx[2]) - max(bb[2], smn[2])
                if ox > 2.0 and oy > 2.0 and oz > 2.0:
                    prop_overlaps.append((eid, mdl, f"{scn}:{sid}", round(ox, 1), round(oy, 1), round(oz, 1)))
        self.assertEqual(prop_overlaps, [], f"v23 props penetrate brushes (>2u): {prop_overlaps}")

        # 2. All 4 Forward Spawn shutter doors clear all v23 trim in BOTH closed (Z+0) and open (Z+128) states
        shutter_overlaps = []
        for e in self.ents:
            if (e.get("classname") or "").lower() == "prop_dynamic" and "door_slide_large_door" in (e.get("model") or "").lower():
                orig = am.parse_vec3(e.get("origin"))
                ang = am.parse_vec3(e.get("angles")) or (0.0, 0.0, 0.0)
                hmin, hmax = _get_hull(e.get("model") or "")
                for dz in (0.0, 128.0):
                    bb = _rot_bbox((orig[0], orig[1], orig[2] + dz), ang, hmin, hmax)
                    for _scn, sid, smn, smx in new_trim:
                        ox = min(bb[3], smx[0]) - max(bb[0], smn[0])
                        oy = min(bb[4], smx[1]) - max(bb[1], smn[1])
                        oz = min(bb[5], smx[2]) - max(bb[2], smn[2])
                        if ox > 1.0 and oy > 1.0 and oz > 1.0:
                            shutter_overlaps.append((e.get("id"), dz, sid, round(ox, 1), round(oy, 1), round(oz, 1)))
        self.assertEqual(shutter_overlaps, [], f"Forward Spawn shutters clip v23 trim: {shutter_overlaps}")

        # 3. 0.0u 180-deg rotational symmetry across all new v23 point entities (props, lights, cubemaps)
        for e in new_point_ents:
            cn = (e.get("classname") or "").lower()
            org = am.parse_vec3(e.get("origin"))
            if not org:
                continue
            torg = (-org[0], -org[1], org[2])
            best = min(
                (
                    max(abs(torg[i] - o2[i]) for i in range(3))
                    for e2 in new_point_ents
                    if (e2.get("classname") or "").lower() == cn and (o2 := am.parse_vec3(e2.get("origin"))) is not None
                ),
                default=99999.0,
            )
            self.assertLessEqual(best, 0.1, f"Asymmetric v23 entity {e.get('id')} ({cn}) at {org} (err={best:.2f}u)")


class TestV24MapQA(unittest.TestCase):
    """v24 Competitive KOTH Benchmark Polish (17-Map REA Study P0/P1 Upgrades):
    Tier-1 Upper-Plane Pickup Economy (>=60% Z>=304), 512x448 Cap Zone (area_time_to_cap=4)
    + Fallback & VScript Respawn Waves, 3rd Orthogonal Valve Shutter Exit + 2nd Resupply Locker
    per Spawn, Upper-Deck Sightline Breaks (<1600u CP rays), 6 Observer Cameras, 26 VPK-Verified
    Overlays, 3D Heavy-Hull BFS out ALL 3 Doors per Spawn, 0 Floating & 0 Wall Penetrations."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.v24_path = REPO_ROOT / "src" / "koth_playtest_v24.vmf"
        cls.v24_prt = REPO_ROOT / "build" / "koth_playtest_v24.prt"
        cls.v24_bsp = REPO_ROOT / "build" / "koth_playtest_v24.bsp"
        if not cls.v24_path.exists():
            raise unittest.SkipTest("src/koth_playtest_v24.vmf not generated")
        prt = cls.v24_prt if cls.v24_prt.exists() else None
        cls.qa_res = qa.audit_vmf_qa(cls.v24_path, prt_path=prt, out_report=None)
        cls.gp = cls.qa_res["gameplay"]
        cls.vmf = am.parse_vmf(cls.v24_path)
        cls.world = cls.vmf.get_children("world")[0]
        cls.ents = cls.vmf.get_children("entity")

    def test_v24_heavy_hull_3d_bfs_every_spawn_out_all_3_doors_to_mid_cp(self) -> None:
        from collections import deque

        obstacles = []
        for s in self.world.get_children("solid"):
            cs = gc.parse_convex_solid(s, "world")
            if cs and not cs.is_skybox and not any("TOOLSTRIGGER" in m.upper() or "WATER" in m.upper() for m in cs.materials):
                obstacles.append(cs)
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    cs = gc.parse_convex_solid(s, "func_detail")
                    if cs and not cs.is_skybox and not any("TOOLSTRIGGER" in m.upper() or "WATER" in m.upper() for m in cs.materials):
                        obstacles.append(cs)

        arena_obs = [
            o for o in obstacles
            if o.bbox_max[0] > -2784 and o.bbox_min[0] < 2784
            and o.bbox_max[1] > -1520 and o.bbox_min[1] < 1520
            and o.bbox_max[2] > 0 and o.bbox_min[2] < 700
        ]
        bucket_size = 256.0
        buckets = {}
        for o in arena_obs:
            bx0 = int(math.floor((o.bbox_min[0] - 32.0) / bucket_size))
            bx1 = int(math.floor((o.bbox_max[0] + 32.0) / bucket_size))
            by0 = int(math.floor((o.bbox_min[1] - 32.0) / bucket_size))
            by1 = int(math.floor((o.bbox_max[1] + 32.0) / bucket_size))
            for bx in range(bx0, bx1 + 1):
                for by in range(by0, by1 + 1):
                    buckets.setdefault((bx, by), []).append(o)

        def _heavy_clear(x: float, y: float, z: float) -> bool:
            pmin = (x - 24.0, y - 24.0, z + 2.0)
            pmax = (x + 24.0, y + 24.0, z + 72.0)
            cand = buckets.get((int(math.floor(x / bucket_size)), int(math.floor(y / bucket_size))), ())
            for o in cand:
                if qa.player_intersects_convex_solid(pmin, pmax, o, eps=0.5):
                    return False
            return True

        def _floor_z_at(x: float, y: float, ref_z: float) -> float:
            cand = buckets.get((int(math.floor(x / bucket_size)), int(math.floor(y / bucket_size))), ())
            best = -9999.0
            for o in cand:
                if o.bbox_min[0] - 20.0 <= x <= o.bbox_max[0] + 20.0 and o.bbox_min[1] - 20.0 <= y <= o.bbox_max[1] + 20.0:
                    fz = o.bbox_max[2]
                    if ref_z - 64.0 <= fz <= ref_z + 32.0 and fz > best:
                        if _heavy_clear(x, y, fz):
                            best = fz
            return best

        step = 32.0

        def _bfs_reachable(start_xy, blocked_gates) -> bool:
            """blocked_gates: list of (x0, x1, y0, y1) rectangles that cannot be crossed."""
            sx = round(start_xy[0] / step) * step
            sy = round(start_xy[1] / step) * step
            sz = 320.0
            if not _heavy_clear(sx, sy, sz):
                return False
            q = deque([(sx, sy, sz)])
            visited = {(int(sx), int(sy), int(sz))}
            while q:
                cx, cy, cz = q.popleft()
                if abs(cx) <= 144.0 and abs(cy) <= 144.0 and cz >= 304.0:
                    return True
                for dx, dy in ((step, 0.0), (-step, 0.0), (0.0, step), (0.0, -step)):
                    nx, ny = cx + dx, cy + dy
                    if abs(nx) > 2752.0 or abs(ny) > 1488.0:
                        continue
                    blocked = False
                    for gx0, gx1, gy0, gy1 in blocked_gates:
                        if gx0 <= nx <= gx1 and gy0 <= ny <= gy1:
                            blocked = True
                            break
                    if blocked:
                        continue
                    nz = _floor_z_at(nx, ny, cz)
                    if nz < 40.0:
                        continue
                    key = (int(nx), int(ny), int(round(nz / 16.0) * 16))
                    if key not in visited:
                        visited.add(key)
                        q.append((nx, ny, nz))
            return False

        spawns = [e for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        self.assertEqual(len(spawns), 32)
        for sp in spawns:
            org = am.parse_vec3(sp.get("origin"))
            self.assertIsNotNone(org)
            team = (sp.get("TeamNum") or sp.get("teamnum") or "").strip()
            if team == "2":
                g1 = (-2592.0, -2544.0, -752.0, -560.0)
                g2 = (-2592.0, -2544.0, -336.0, -144.0)
                g3 = (-2768.0, -2576.0, -16.0, 32.0)
            else:
                g1 = (2544.0, 2592.0, 560.0, 752.0)
                g2 = (2544.0, 2592.0, 144.0, 336.0)
                g3 = (2576.0, 2768.0, -32.0, 16.0)
            for door_idx, blk in [(1, [g2, g3]), (2, [g1, g3]), (3, [g1, g2])]:
                self.assertTrue(
                    _bfs_reachable((org[0], org[1]), blk),
                    f"v24 Spawn {sp.get('id')} (team {team}) at {org} CANNOT walk Heavy-hull out Door {door_idx} to Mid CP!",
                )

    def test_v24_pickup_economy_upper_plane_ratio_symmetry_and_zero_floating(self) -> None:
        hps = []
        ammos = []
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn.startswith("item_healthkit_"):
                hps.append((cn, am.parse_vec3(e.get("origin")), e.get("id")))
            elif cn.startswith("item_ammopack_"):
                ammos.append((cn, am.parse_vec3(e.get("origin")), e.get("id")))

        self.assertGreaterEqual(len(hps), 8)
        self.assertLessEqual(len(hps), 11)
        self.assertGreaterEqual(len(ammos), 8)
        self.assertLessEqual(len(ammos), 10)
        self.assertEqual([x for x in hps + ammos if x[0].endswith("_full")], [], "No full packs allowed in v24 comp economy")

        hp_upper = sum(1 for _, org, _ in hps if org and org[2] >= 304.0)
        ammo_upper = sum(1 for _, org, _ in ammos if org and org[2] >= 304.0)
        self.assertGreaterEqual(hp_upper / len(hps), 0.60, f"HP upper ratio {hp_upper}/{len(hps)} < 60%")
        self.assertGreaterEqual(ammo_upper / len(ammos), 0.60, f"Ammo upper ratio {ammo_upper}/{len(ammos)} < 60%")
        self.assertEqual(self.gp["pickup_flagged_count"], 0)
        self.assertIn("0 unmatched", self.gp["report_text"])

    def test_v24_capture_zone_512x448_cap_time_4_fallback_io_and_cp_floor_fix(self) -> None:
        caps = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_capture_area"]
        self.assertEqual(len(caps), 1)
        cap = caps[0]
        self.assertEqual((cap.get("area_time_to_cap") or "").strip(), "4")
        bb = am.entity_bbox(cap)
        self.assertIsNotNone(bb)
        self.assertAlmostEqual(bb[1][0] - bb[0][0], 512.0, delta=0.5)
        self.assertAlmostEqual(bb[1][1] - bb[0][1], 448.0, delta=0.5)
        self.assertAlmostEqual(bb[0][2], 304.0, delta=0.5)
        self.assertAlmostEqual(bb[1][2], 496.0, delta=0.5)

        conns = [(c.output.lower(), c.target.lower(), c.input_name.lower(), c.param, float(c.delay or 0.0)) for c in gc.parse_connections(cap)]
        self.assertIn(("oncapteam1", "koth_gamerules", "setredteamrespawnwavetime", "8", 0.0), conns)
        self.assertIn(("oncapteam1", "koth_gamerules", "setblueteamrespawnwavetime", "4", 0.0), conns)
        self.assertIn(("oncapteam2", "koth_gamerules", "setblueteamrespawnwavetime", "8", 0.0), conns)
        self.assertIn(("oncapteam2", "koth_gamerules", "setredteamrespawnwavetime", "4", 0.0), conns)
        self.assertIn(("oncapteam1", "v22_scale_mgr", "runscriptcode", "OnCapTeam1()", 0.05), conns)
        self.assertIn(("oncapteam2", "v22_scale_mgr", "runscriptcode", "OnCapTeam2()", 0.05), conns)

        # Verify gameplay_check.py CP-floor bug fix (uses 304 -> 1744u clearance, not 64 -> 1984u!)
        self.assertAlmostEqual(self.gp["cp_ceiling_clearance"], 1744.0, delta=1.0)
        self.assertIn("CP floor `Z=304`", self.gp["report_text"])
        # Verify upper CP deck 360-deg eye-level rays at Z=368 and Z=384 are < 1,600u!
        solids = []
        for s in self.world.get_children("solid"):
            cs = gc.parse_convex_solid(s, "world")
            if cs and not cs.is_skybox and not cs.is_non_vis_tool:
                solids.append(cs)
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    cs = gc.parse_convex_solid(s, "func_detail")
                    if cs and not cs.is_skybox and not cs.is_non_vis_tool:
                        solids.append(cs)
        for eye_z in (368.0, 384.0):
            max_d = max(
                gc.cast_ray((0.0, 0.0, eye_z), (math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0), solids, 6000.0)[0]
                for a in range(360)
            )
            self.assertLess(max_d, 1600.0, f"Upper CP (Z={eye_z}) max sightline {max_d:.0f}u >= 1600u")

    def test_v24_observers_overlays_6_shutters_4_lockers_and_spawn_clearance(self) -> None:
        obs = [e for e in self.ents if (e.get("classname") or "").lower() == "info_observer_point"]
        self.assertGreaterEqual(len(obs), 6)
        self.assertGreaterEqual(sum(1 for o in obs if (o.get("defaultwelcome") or "0") == "1"), 1)

        # Verify every info_observer_point has >= 32u wall clearance and >= 400u unobstructed LOS
        obs_solids = []
        for s in self.world.get_children("solid"):
            cs = gc.parse_convex_solid(s, "world")
            if cs and not cs.is_skybox and not cs.is_non_vis_tool:
                obs_solids.append(cs)
        for e in self.ents:
            if (e.get("classname") or "").lower() in ("func_detail", "func_brush", "func_door"):
                for s in e.get_children("solid"):
                    cs = gc.parse_convex_solid(s, "func_detail")
                    if cs and not cs.is_skybox and not cs.is_non_vis_tool:
                        obs_solids.append(cs)
        for o in obs:
            oorg = am.parse_vec3(o.get("origin"))
            self.assertIsNotNone(oorg)
            min_clr = min(
                math.sqrt(
                    max(cs.bbox_min[0] - oorg[0], 0.0, oorg[0] - cs.bbox_max[0]) ** 2
                    + max(cs.bbox_min[1] - oorg[1], 0.0, oorg[1] - cs.bbox_max[1]) ** 2
                    + max(cs.bbox_min[2] - oorg[2], 0.0, oorg[2] - cs.bbox_max[2]) ** 2
                )
                for cs in obs_solids
            )
            self.assertGreaterEqual(min_clr, 32.0, f"info_observer_point {o.get('id')} at {oorg} too close to solid ({min_clr:.1f}u)")
            ang = [float(v) for v in (o.get("angles") or "0 0 0").split()]
            pitch, yaw = math.radians(ang[0]), math.radians(ang[1])
            fdir = (math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch))
            hit_d = gc.cast_ray(oorg, fdir, obs_solids, 3000.0)[0]
            self.assertGreaterEqual(hit_d, 400.0, f"info_observer_point {o.get('id')} at {oorg} obstructed at {hit_d:.0f}u")

        overlays = [e for e in self.ents if (e.get("classname") or "").lower() == "info_overlay"]
        self.assertGreaterEqual(len(overlays), 20)
        all_side_ids = set()
        for s in self.world.get_children("solid"):
            for side in s.get_children("side"):
                all_side_ids.add(side.get("id") or "")
        for e in self.ents:
            if (e.get("classname") or "").lower() == "func_detail":
                for s in e.get_children("solid"):
                    for side in s.get_children("side"):
                        all_side_ids.add(side.get("id") or "")
        for ov in overlays:
            sids = (ov.get("sides") or "").split()
            self.assertTrue(sids, f"info_overlay {ov.get('id')} has empty sides")
            for sid in sids:
                self.assertIn(sid, all_side_ids, f"info_overlay {ov.get('id')} references missing side {sid}")
            # Guard against upside-down vertical overlays in Source doverlay_t
            bn = am.parse_vec3(ov.get("BasisNormal"))
            bu = am.parse_vec3(ov.get("BasisU"))
            if bn and bu and abs(bn[2]) < 0.1:
                cross_z = bn[0] * bu[1] - bn[1] * bu[0]
                if cross_z > 0.5:
                    self.assertEqual((ov.get("StartV") or "").strip(), "1", f"Overlay {ov.get('id')} ({ov.get('material')}) upside-down (StartV!=1)")
                    self.assertEqual((ov.get("EndV") or "").strip(), "0", f"Overlay {ov.get('id')} ({ov.get('material')}) upside-down (EndV!=0)")

        # 6 real Valve shutters, 6 Solidity=1 visualizers, 6 deep trigger_multiples
        doors = [e for e in self.ents if (e.get("classname") or "").lower() == "func_door"]
        self.assertEqual(len(doors), 6)
        for fd in doors:
            self.assertEqual((fd.get("wait") or "").strip(), "-1")
            self.assertEqual((fd.get("dmg") or "").strip(), "0")
            self.assertEqual((fd.get("forceclosed") or "").strip(), "0")
        vis = [e for e in self.ents if (e.get("classname") or "").lower() == "func_respawnroomvisualizer"]
        self.assertEqual(len(vis), 6)
        for v in vis:
            self.assertEqual((v.get("Solidity") or "").strip(), "1")
            self.assertEqual((v.get("solid_to_enemies") or "").strip(), "1")
        trigs = [e for e in self.ents if (e.get("classname") or "").lower() == "trigger_multiple"]
        self.assertEqual(len(trigs), 6)
        for tr in trigs:
            tbb = am.entity_bbox(tr)
            self.assertGreaterEqual(max(tbb[1][0] - tbb[0][0], tbb[1][1] - tbb[0][1]), 208.0)

        # 2 animated resupply lockers per spawn (4 total), associatedmodel wired, >=96u from all 32 spawns
        regens = [e for e in self.ents if (e.get("classname") or "").lower() == "func_regenerate"]
        self.assertEqual(len(regens), 4)
        lockers = [
            e for e in self.ents
            if (e.get("classname") or "").lower() == "prop_dynamic"
            and "resupply_locker" in (e.get("model") or "").lower()
        ]
        self.assertEqual(len(lockers), 4)
        locker_names = {(l.get("targetname") or "").lower() for l in lockers}
        for r in regens:
            self.assertIn((r.get("associatedmodel") or "").lower(), locker_names)
        spawns = [am.parse_vec3(e.get("origin")) for e in self.ents if (e.get("classname") or "").lower() == "info_player_teamspawn"]
        for l in lockers:
            lo = am.parse_vec3(l.get("origin"))
            for so in spawns:
                self.assertGreaterEqual(math.hypot(lo[0] - so[0], lo[1] - so[1]), 96.0)

    def test_v24_zero_floating_zero_overlaps_zero_penetration_packed_vscript_and_audit_gates(self) -> None:
        import struct
        import build_v5 as b5

        non_gp_crit = [
            f for f in self.qa_res["findings"]
            if f.severity == "CRITICAL" and not f.category.startswith("Gameplay:")
        ]
        self.assertEqual(len(non_gp_crit), 0, f"Unexpected v24 structural CRITICALs: {non_gp_crit}")
        self.assertEqual(self.qa_res["areaportal_count"], 0)
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        for la in [e for e in self.ents if (e.get("classname") or "").lower() == "logic_auto"]:
            self.assertEqual((la.get("spawnflags") or "0").strip(), "0")

        if self.v24_bsp.exists():
            self.assertIn(b"v22_adaptive_scale.nut", self.v24_bsp.read_bytes(), "v22_adaptive_scale.nut not packed in koth_playtest_v24.bsp")

        rep_path = REPO_ROOT / "reports" / "human_playability_audit_v24.md"
        if rep_path.exists():
            rep_txt = rep_path.read_text(encoding="utf-8")
            self.assertIn("| Narrow Choke Corridors (`<128u` wide) | 0 clusters (0 tiles) | PASS |", rep_txt)
            self.assertIn("| Sniper Long Sightlines onto CP (`>=1600u`) | 0 | PASS |", rep_txt)
            self.assertIn("| Spawn-Exit Sniper Exposure (`>=1400u`) | 0 | PASS |", rep_txt)
            self.assertIn("| Elevated Buildable Sentry Perches Overlooking CP (`<=1100u`) | 0 clusters (0 tiles) | PASS |", rep_txt)

        tool_prefixes = (
            "TOOLS/TOOLSSKYBOX", "TOOLS/TOOLSPLAYERCLIP", "TOOLS/TOOLSCLIP",
            "TOOLS/TOOLSTRIGGER", "TOOLS/TOOLSNODRAW", "TOOLS/TOOLSBLOCKBULLETS",
        )
        static_solids = []
        for s in self.world.get_children("solid"):
            si = am.analyze_solid(s)
            if si and not all(any(m.upper().startswith(p) for p in tool_prefixes) or "WATER" in m.upper() for m in si.materials):
                static_solids.append(("world", int(s.get("id") or "0"), (*si.bbox_min, *si.bbox_max)))
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn in ("func_detail", "func_brush", "func_illusionary"):
                for s in e.get_children("solid"):
                    si = am.analyze_solid(s)
                    if si and not all(any(m.upper().startswith(p) for p in tool_prefixes) or "WATER" in m.upper() for m in si.materials):
                        static_solids.append((cn, int(s.get("id") or "0"), (*si.bbox_min, *si.bbox_max)))

        # Single connected static-solid component (0 floating solids)
        def _face_contact(a, b, eps: float = 1.0) -> bool:
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            if ox < -eps or oy < -eps or oz < -eps:
                return False
            return sum(1 for o in (ox, oy, oz) if o > 0.5) >= 2

        n = len(static_solids)
        parent = list(range(n))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(n):
            ai = static_solids[i][2]
            for j in range(i + 1, n):
                if _face_contact(ai, static_solids[j][2]):
                    ri, rj = _find(i), _find(j)
                    if ri != rj:
                        parent[ri] = rj
        self.assertEqual(len({_find(i) for i in range(n)}), 1, "Static solids in v24 have disconnected floating components")

        # Zero floating pickups & props
        for e in self.ents:
            cn = (e.get("classname") or "").lower()
            if cn.startswith("item_"):
                org = am.parse_vec3(e.get("origin"))
                floors = [bb[5] for _, _, bb in static_solids if bb[0] - 8.0 <= org[0] <= bb[3] + 8.0 and bb[1] - 8.0 <= org[1] <= bb[4] + 8.0 and bb[5] <= org[2] + 2.0]
                self.assertTrue(floors and (org[2] - max(floors)) <= 24.0, f"Floating pickup {e.get('id')} at {org}")
            elif cn in ("prop_static", "prop_dynamic"):
                org = am.parse_vec3(e.get("origin"))
                mdl = (e.get("model") or "").lower()
                if "cap_point_base" in mdl:
                    continue
                if "light_fluorescent_basement" in mdl:
                    ceils = [bb[2] for _, _, bb in static_solids if bb[0] - 16.0 <= org[0] <= bb[3] + 16.0 and bb[1] - 16.0 <= org[1] <= bb[4] + 16.0 and bb[2] >= org[2] - 2.0]
                    self.assertTrue(ceils and (min(ceils) - org[2]) <= 4.0, f"Floating ceiling fixture {e.get('id')}")
                    continue
                exp_z = org[2] - 64.0 if "door_slide_large" in mdl else org[2]
                floors = [bb[5] for _, _, bb in static_solids if bb[0] - 16.0 <= org[0] <= bb[3] + 16.0 and bb[1] - 16.0 <= org[1] <= bb[4] + 16.0 and bb[5] <= exp_z + 2.0]
                self.assertTrue(floors and (exp_z - max(floors)) <= 4.0, f"Floating prop {e.get('id')} ({mdl}) at {org}")

        # Zero overlaps between new v24 brushes and v23 solids + zero wall penetration for new v24 props
        v23_path = REPO_ROOT / "src" / "koth_playtest_v23.vmf"
        vpk_dir = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\tf2_misc_dir.vpk")
        if v23_path.exists():
            v23_max_id = b5.max_id_in_tree(am.parse_vmf(v23_path))
            old_s = [x for x in static_solids if x[1] <= v23_max_id]
            new_s = [x for x in static_solids if x[1] > v23_max_id]
            overlaps = [
                (nid, oid) for _, nid, nb in new_s for _, oid, ob in old_s
                if min(nb[3], ob[3]) - max(nb[0], ob[0]) > 1.0
                and min(nb[4], ob[4]) - max(nb[1], ob[1]) > 1.0
                and min(nb[5], ob[5]) - max(nb[2], ob[2]) > 1.0
            ]
            self.assertEqual(overlaps, [], f"New v24 brushes overlap v23 solids: {overlaps}")

            if vpk_dir.exists():
                data = vpk_dir.read_bytes()
                pos = 28
                vpk_idx = {}

                def _rc(buf: bytes, p: int):
                    end = buf.index(0, p)
                    return buf[p:end].decode("ascii", errors="replace"), end + 1

                while pos < len(data):
                    ext, pos = _rc(data, pos)
                    if not ext:
                        break
                    while True:
                        path, pos = _rc(data, pos)
                        if not path:
                            break
                        while True:
                            fn, pos = _rc(data, pos)
                            if not fn:
                                break
                            _, pl, ai, eo, el, _ = struct.unpack_from("<IHHIHH", data, pos)
                            pos += 18 + pl
                            if ext == "mdl":
                                vpk_idx[f"{path}/{fn}.{ext}".lower()] = (ai, eo)

                def _hull(m: str):
                    ai, eo = vpk_idx[m.replace("\\", "/").lower()]
                    with (vpk_dir.parent / f"tf2_misc_{ai:03d}.vpk").open("rb") as f:
                        f.seek(eo)
                        hdr = f.read(160)
                    return struct.unpack_from("<3f", hdr, 104), struct.unpack_from("<3f", hdr, 116)

                def _rb(orig, ang, hmin, hmax):
                    p, y, r = [math.radians(a) for a in ang]
                    cp, sp, cy, sy, cr, sr = math.cos(p), math.sin(p), math.cos(y), math.sin(y), math.cos(r), math.sin(r)
                    xs, ys, zs = [], [], []
                    for vx in (hmin[0], hmax[0]):
                        for vy in (hmin[1], hmax[1]):
                            for vz in (hmin[2], hmax[2]):
                                y1, z1 = vy * cr - vz * sr, vy * sr + vz * cr
                                x2, z2 = vx * cp + z1 * sp, -vx * sp + z1 * cp
                                xs.append(x2 * cy - y1 * sy + orig[0])
                                ys.append(x2 * sy + y1 * cy + orig[1])
                                zs.append(z2 + orig[2])
                    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

                for e in self.ents:
                    eid = int(e.get("id") or 0)
                    cn = (e.get("classname") or "").lower()
                    if eid <= v23_max_id or not cn.startswith("prop_"):
                        continue
                    mdl = e.get("model") or ""
                    if "door_slide_large" in mdl.lower():
                        # Check open shutter travel clears all new trim
                        if "door_slide_large_door" in mdl.lower():
                            orig = am.parse_vec3(e.get("origin"))
                            ang = am.parse_vec3(e.get("angles")) or (0.0, 0.0, 0.0)
                            hmin, hmax = _hull(mdl)
                            for dz in (0.0, 128.0):
                                bb = _rb((orig[0], orig[1], orig[2] + dz), ang, hmin, hmax)
                                for scn, nid, nb in new_s:
                                    if scn != "func_detail":
                                        continue
                                    if min(bb[3], nb[3]) - max(bb[0], nb[0]) > 1.0 and min(bb[4], nb[4]) - max(bb[1], nb[1]) > 1.0 and min(bb[5], nb[5]) - max(bb[2], nb[2]) > 1.0:
                                        self.fail(f"v24 shutter {eid} (dz={dz}) clips new trim {nid}")
                        continue
                    orig = am.parse_vec3(e.get("origin"))
                    ang = am.parse_vec3(e.get("angles")) or (0.0, 0.0, 0.0)
                    bb = _rb(orig, ang, *_hull(mdl))
                    for scn, sid, sb in static_solids:
                        if min(bb[3], sb[3]) - max(bb[0], sb[0]) > 2.0 and min(bb[4], sb[4]) - max(bb[1], sb[1]) > 2.0 and min(bb[5], sb[5]) - max(bb[2], sb[2]) > 2.0:
                            self.fail(f"New v24 prop {eid} ({mdl}) penetrates {scn}:{sid}")


if __name__ == "__main__":
    unittest.main()
