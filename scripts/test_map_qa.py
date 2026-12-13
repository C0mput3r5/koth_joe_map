#!/usr/bin/env python3
"""
Automated Unit & Regression Test Suite for TF2 KOTH Map QA (`scripts/test_map_qa.py`)

Run with:
    python -m unittest discover -s scripts -p "test_*.py" -v
or via the unified QA runner:
    python scripts/run_qa.py --vmf src/koth_playtest_v3.vmf --with-tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_map as am  # noqa: E402
import gameplay_check as gc  # noqa: E402
import run_qa as qa  # noqa: E402

REPO_ROOT = _SCRIPT_DIR.parent
V2_VMF = REPO_ROOT / "src" / "koth_playtest_v2.vmf"
V2_PRT = REPO_ROOT / "build" / "koth_playtest_v2.prt"
V3_VMF = REPO_ROOT / "src" / "koth_playtest_v3.vmf"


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


class TestV3MapQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not V3_VMF.exists():
            raise unittest.SkipTest("src/koth_playtest_v3.vmf not found")
        cls.qa_res = qa.audit_vmf_qa(V3_VMF, prt_path=None, out_report=None)
        cls.gp = cls.qa_res["gameplay"]

    def test_v3_passes_all_critical_qa_gates(self) -> None:
        crit = [f for f in self.qa_res["findings"] if f.severity == "CRITICAL"]
        self.assertEqual(
            len(crit),
            0,
            f"Unexpected CRITICAL QA findings in v3: {[f'{f.category}: {f.message}' for f in crit]}",
        )
        self.assertEqual(self.qa_res["overall"], "PASS")

    def test_v3_zero_symmetry_error(self) -> None:
        self.assertAlmostEqual(self.gp["spawn_max_err"], 0.0, places=3)
        self.assertEqual(self.gp["spawn_flagged_count"], 0)
        self.assertEqual(self.gp["pickup_flagged_count"], 0)
        self.assertEqual(self.gp["door_flagged_count"], 0)
        self.assertEqual(self.gp["ramp_flagged_count"], 0)
        self.assertEqual(self.gp["ramp_unmatched_count"], 0)

    def test_v3_sightlines_and_headroom(self) -> None:
        self.assertLessEqual(self.gp["max_mid_sightline"], 1500.0)
        self.assertGreaterEqual(self.gp["cp_ceiling_clearance"], 1280.0)

    def test_v3_koth_logic_and_optimization(self) -> None:
        self.assertEqual(len(self.gp["io_issues"]), 0)
        self.assertEqual(self.gp["safe_detail_count"], 0)
        self.assertEqual(self.gp["verify_seal_count"], 0)

    def test_v3_all_scorecard_rows_pass(self) -> None:
        statuses = {m: st for m, _, _, st in self.gp["scorecard"]}
        for metric, st in statuses.items():
            self.assertEqual(st, "PASS", f"Scorecard row '{metric}' did not PASS (got {st})")

    def test_v3_gantry_beam_round_reset_reliability(self) -> None:
        vmf = am.parse_vmf(V3_VMF)
        ents = vmf.get_children("entity")
        gantries = [e for e in ents if (e.get("targetname") or "").lower() == "gantry_beam"]
        self.assertEqual(len(gantries), 1, "Expected exactly one gantry_beam entity")
        g = gantries[0]
        self.assertEqual(
            (g.get("classname") or "").lower(),
            "func_door_rotating",
            "gantry_beam must use func_door_rotating (not func_rotating) for TF2 round-reset reliability",
        )
        g_conns = gc.parse_connections(g)
        self.assertTrue(
            any(c.output.lower() == "onfullyopen" and c.input_name.lower() == "close" for c in g_conns),
            "gantry_beam missing OnFullyOpen -> Close oscillation output",
        )
        self.assertTrue(
            any(c.output.lower() == "onfullyclosed" and c.input_name.lower() == "open" for c in g_conns),
            "gantry_beam missing OnFullyClosed -> Open oscillation output",
        )

        logic_autos = [e for e in ents if (e.get("classname") or "").lower() == "logic_auto"]
        self.assertGreaterEqual(len(logic_autos), 1)
        for la in logic_autos:
            self.assertNotEqual(
                (la.get("spawnflags") or "0").strip(),
                "1",
                "logic_auto must not set spawnflags=1 (Remove on fire) or OnMultiNewRound stops working after round 1",
            )
        la_conns = [c for la in logic_autos for c in gc.parse_connections(la)]
        self.assertTrue(
            any(
                c.output.lower() == "onmultinewround"
                and c.target.lower() == "gantry_beam"
                and c.input_name.lower() == "open"
                for c in la_conns
            ),
            "logic_auto missing OnMultiNewRound -> gantry_beam -> Open trigger",
        )


class TestV2BaselineRegression(unittest.TestCase):
    def test_v2_known_baseline_findings(self) -> None:
        if not (V2_VMF.exists() and V2_PRT.exists()):
            self.skipTest("v2 VMF/PRT not present")
        res = gc.run_gameplay_audit(V2_VMF, V2_PRT, report_path=None)
        self.assertAlmostEqual(res["spawn_max_err"], 164.4, delta=0.5)
        self.assertEqual(res["safe_detail_count"], 143)
        self.assertEqual(res["verify_seal_count"], 37)
        self.assertGreaterEqual(len(res["io_issues"]), 8)


if __name__ == "__main__":
    unittest.main()
