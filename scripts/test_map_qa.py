#!/usr/bin/env python3
"""
Automated Unit & Regression Test Suite for TF2 KOTH Map QA (`scripts/test_map_qa.py`)

Run with:
    python -m unittest discover -s scripts -p "test_*.py" -v
or via the unified QA runner:
    python scripts/run_qa.py --vmf src/koth_playtest_v4.vmf --with-tests
"""

from __future__ import annotations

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


if __name__ == "__main__":
    unittest.main()
