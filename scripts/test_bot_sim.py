#!/usr/bin/env python3
"""
Unit & Integration Tests for the Headless TF2 Bot Simulation, Telemetry
Analyzer, Overhead Heatmap Renderer, and Autonomous Optimization Loop
(`scripts/test_bot_sim.py`).

Run with:
    python -m unittest scripts/test_bot_sim.py -v
"""

from __future__ import annotations

import json
import socket
import struct
import sys
import tempfile
import threading
import unittest
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import analyze_bot_telemetry as abt  # noqa: E402
import audit_map as am  # noqa: E402
import auto_optimize_loop as aol  # noqa: E402
import rcon_client as rc  # noqa: E402

REPO_ROOT = _SCRIPT_DIR.parent
V8_VMF = REPO_ROOT / "src" / "koth_playtest_v8.vmf"


class TestAsciiCompliance(unittest.TestCase):
    def test_ps1_and_vscript_are_pure_7bit_ascii(self) -> None:
        for rel in ("scripts/run_bot_sim.ps1", "scripts/bot_sim_telemetry.nut"):
            raw = (REPO_ROOT / rel).read_bytes()
            non_ascii = [b for b in raw if b > 127]
            self.assertEqual(non_ascii, [], f"{rel} contains non-ASCII bytes")


class TestSourceRconClient(unittest.TestCase):
    def test_packet_roundtrip_over_loopback(self) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", 0))
        port = srv.getsockname()[1]
        srv.listen(1)

        def _serve() -> None:
            conn, _ = srv.accept()
            try:
                # Read AUTH packet
                hdr = conn.recv(4)
                (plen,) = struct.unpack("<i", hdr)
                payload = conn.recv(plen)
                req_id, ptype = struct.unpack("<ii", payload[:8])
                pwd = payload[8:-2].decode("utf-8")
                # Reply empty RESPONSE_VALUE + AUTH_RESPONSE
                conn.sendall(rc.SourceRconClient.encode_packet(req_id, rc.SERVERDATA_RESPONSE_VALUE, ""))
                ok_id = req_id if pwd == "secret123" else -1
                conn.sendall(rc.SourceRconClient.encode_packet(ok_id, rc.SERVERDATA_AUTH_RESPONSE, ""))
                if ok_id == -1:
                    return
                # Read command + sentinel
                for _ in range(2):
                    hdr2 = conn.recv(4)
                    if not hdr2:
                        break
                    (plen2,) = struct.unpack("<i", hdr2)
                    p2 = conn.recv(plen2)
                    rid2, pt2 = struct.unpack("<ii", p2[:8])
                    if pt2 == rc.SERVERDATA_EXECCOMMAND:
                        conn.sendall(rc.SourceRconClient.encode_packet(rid2, rc.SERVERDATA_RESPONSE_VALUE, "hostname: tf2"))
                    else:
                        conn.sendall(rc.SourceRconClient.encode_packet(rid2, rc.SERVERDATA_RESPONSE_VALUE, ""))
            finally:
                conn.close()
                srv.close()

        t = threading.Thread(target=_serve, daemon=True)
        t.start()
        with rc.SourceRconClient("127.0.0.1", port, "secret123", timeout=3.0) as client:
            out = client.command("status")
            self.assertIn("hostname: tf2", out)
        t.join(timeout=3.0)


class TestTelemetryParserAndConvergence(unittest.TestCase):
    def test_parse_vscript_logs_and_stuck_clustering(self) -> None:
        sample_con = "\n".join(
            [
                "[BOTSIM_INIT] telemetry_ready host=tf_gamerules t=1.0",
                "[BOTSIM_KILL] t=12.50 a_uid=2 a_team=RED a_class=sniper a_pos=(-1400.0 100.0 384.0) v_uid=3 v_team=BLU v_class=scout v_pos=(400.0 -50.0 320.0) weapon=sniperrifle",
                "[BOTSIM_KILL] t=15.00 a_uid=2 a_team=RED a_class=sniper a_pos=(-1420.0 120.0 384.0) v_uid=4 v_team=BLU v_class=medic v_pos=(380.0 -40.0 320.0) weapon=sniperrifle",
                "[BOTSIM_KILL] t=20.00 a_uid=5 a_team=BLU a_class=soldier a_pos=(100.0 0.0 320.0) v_uid=2 v_team=RED v_class=sniper v_pos=(-100.0 0.0 320.0) weapon=tf_projectile_rocket",
                "[BOTSIM_CAP] t=35.00 team=RED cp=0 cpname=Mid",
                "[BOTSIM_CAP] t=55.00 team=BLU cp=0 cpname=Mid",
                "[BOTSIM_WIN] t=85.00 winner=RED reason=1",
                "[BOTSIM_STUCK] t=40.00 idx=7 team=RED class=heavy pos=(-800.0 400.0 320.0) dur=8.0",
                "[BOTSIM_STUCK] t=48.00 idx=7 team=RED class=heavy pos=(-810.0 405.0 320.0) dur=16.0",
                "[BOTSIM_STUCK] t=50.00 idx=9 team=BLU class=scout pos=(4900.0 0.0 560.0) dur=8.0",
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "con.log"
            p.write_text(sample_con, encoding="utf-8")
            spawn_boxes = [((4600.0, -500.0, 500.0), (5400.0, 500.0, 700.0))]
            mm = abt.parse_mode_logs("6v6", p, None, {"bot_quota": 12, "duration_seconds": 90}, spawn_boxes)
            self.assertEqual(mm.total_kills, 3)
            self.assertEqual(mm.red_kills, 2)
            self.assertEqual(mm.blu_kills, 1)
            self.assertEqual(mm.sniper_kills, 2)
            self.assertEqual(mm.total_caps, 2)
            self.assertEqual(mm.cap_flips, 1)
            self.assertEqual(mm.red_wins, 1)
            self.assertEqual(len(mm.stuck_clusters_outside_spawn), 1)
            self.assertEqual(mm.stuck_clusters_outside_spawn[0].count, 2)
            self.assertEqual(len(mm.stuck_clusters_in_spawn), 1)
            self.assertEqual(len(mm.sniper_corridors), 2)

            health = abt.evaluate_telemetry_health([mm])
            self.assertFalse(health["converged"])
            issue_types = {i["type"] for i in health["issues"]}
            self.assertIn("stuck_bot_clusters", issue_types)

    def test_empty_logs_do_not_crash_and_never_falsely_converge(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "empty.log"
            p.write_text("", encoding="utf-8")
            mm = abt.parse_mode_logs("12v12", p, None, {"bot_quota": 24, "duration_seconds": 30}, [])
            self.assertEqual(mm.total_kills, 0)
            self.assertEqual(mm.total_caps, 0)
            self.assertEqual(mm.stuck_events_total, 0)
            health = abt.evaluate_telemetry_health([mm])
            self.assertFalse(health["converged"])
            issue_types = {i["type"] for i in health["issues"]}
            self.assertIn("no_telemetry_recorded", issue_types)

    def test_stationary_sniper_not_flagged_as_stuck_and_cross_log_dedup(self) -> None:
        sample = "\n".join(
            [
                "L 12/13/2026 - 23:42:39: [BOTSIM_KILL] t=23.89 a_uid=1 a_team=RED a_class=scout a_pos=(-200.0 0.0 320.0) v_uid=2 v_team=BLU v_class=scout v_pos=(200.0 0.0 320.0) weapon=scattergun",
                "L 12/13/2026 - 23:42:45: [BOTSIM_CAP] t=30.00 team=RED cp=0 cpname=Mid",
                "L 12/13/2026 - 23:42:50: [BOTSIM_STUCK] t=35.10 idx=21 team=RED class=sniper pos=(-832.0 -200.0 584.0) dur=14.8",
                "L 12/13/2026 - 23:42:57: [BOTSIM_STUCK] t=42.50 idx=21 team=RED class=sniper pos=(-832.0 -200.0 584.0) dur=22.2",
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            con = Path(td) / "con.log"
            srv = Path(td) / "srv.log"
            con.write_text(sample, encoding="utf-8")
            srv.write_text(sample, encoding="utf-8")
            mm = abt.parse_mode_logs("12v12", con, srv, {"bot_quota": 24, "duration_seconds": 75}, [])
            # Deduplicated across console.log and server.log
            self.assertEqual(mm.total_kills, 1)
            self.assertEqual(mm.total_caps, 1)
            self.assertEqual(len(mm.stuck_clusters_outside_spawn), 1)
            # Stationary sniper (<60s) should NOT trigger stuck_bot_clusters failure
            health = abt.evaluate_telemetry_health([mm])
            self.assertTrue(health["converged"], f"Unexpected issues: {health['issues']}")

    def test_standard_tf2_server_log_fallback(self) -> None:
        srv_log = "\n".join(
            [
                'L 12/13/2026 - 23:40:01: "BotA<2><BOT><Red>" killed "BotB<3><BOT><Blue>" with "scattergun" (attacker_position "-200 100 320") (victim_position "50 20 320")',
                'L 12/13/2026 - 23:40:10: Team "Red" triggered "pointcaptured" (cp "0")',
                'L 12/13/2026 - 23:41:00: World triggered "Round_Win" (winner "Red")',
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            sp = Path(td) / "srv.log"
            sp.write_text(srv_log, encoding="utf-8")
            mm = abt.parse_mode_logs("6v6", None, sp, {"bot_quota": 12, "duration_seconds": 60}, [])
            self.assertEqual(mm.total_kills, 1)
            self.assertEqual(mm.red_kills, 1)
            self.assertEqual(mm.total_caps, 1)
            self.assertEqual(mm.red_wins, 1)
            self.assertEqual(mm.kills[0].v_pos, (50.0, 20.0, 320.0))


class TestAutonomousPatcher(unittest.TestCase):
    def test_non_destructive_symmetric_16u_snapped_fixes(self) -> None:
        if not V8_VMF.exists():
            self.skipTest("koth_playtest_v8.vmf not present")
        orig_bytes = V8_VMF.read_bytes()

        fake_summary = {
            "health": {
                "converged": False,
                "issues": [
                    {
                        "type": "stuck_bot_clusters",
                        "mode": "12v12",
                        "severity": "HIGH",
                        "detail": "test stuck",
                        "clusters": [{"x": -803.2, "y": 411.7, "z": 325.0, "count": 4}],
                    },
                    {
                        "type": "sniper_dominance",
                        "mode": "12v12",
                        "severity": "HIGH",
                        "detail": "test sniper",
                        "corridors": [{"mid_pos": [-1105.0, 293.0, 330.0], "dist": 1600.0}],
                    },
                    {
                        "type": "unused_flanks",
                        "mode": "6v6",
                        "severity": "LOW",
                        "detail": "test flank",
                    },
                ],
            }
        }
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / "koth_playtest_v8_iter1.vmf"
            # Refuses in-place overwrite
            with self.assertRaises(ValueError):
                aol.apply_autonomous_fixes(V8_VMF, V8_VMF, fake_summary, 1)

            patches = aol.apply_autonomous_fixes(V8_VMF, dst, fake_summary, 1)
            self.assertGreaterEqual(len(patches), 2)
            self.assertTrue(dst.exists())
            # Source VMF untouched
            self.assertEqual(V8_VMF.read_bytes(), orig_bytes)

            # Parse generated VMF and verify it is valid KeyValues
            parsed = am.parse_vmf(dst)
            self.assertGreaterEqual(len(parsed.get_children("world")), 1)

            # QA regression gate must pass on clean 16u-snapped patch
            qa_gate = aol.evaluate_qa_gate(V8_VMF, dst)
            self.assertTrue(qa_gate["passed"], f"QA gate failed unexpectedly: {qa_gate['regressions']}")

    def test_qa_gate_rejects_off_grid_regression(self) -> None:
        if not V8_VMF.exists():
            self.skipTest("koth_playtest_v8.vmf not present")
        import build_v4 as b4

        root = am.parse_vmf(V8_VMF)
        world = root.get_children("world")[0]
        ids = b4.IDAllocator(root)
        # Inject an intentionally off-grid world solid (not divisible by 16)
        bad_solid = b4.make_box_solid(ids, 103.0, 103.0, 320.0, 167.0, 167.0, 384.0, b4.MAT_PLAYERCLIP)
        world.children.append(bad_solid)
        with tempfile.TemporaryDirectory() as td:
            bad_vmf = Path(td) / "bad_offgrid.vmf"
            bad_vmf.write_text(b4.serialize_vmf(root), encoding="utf-8")
            qa_gate = aol.evaluate_qa_gate(V8_VMF, bad_vmf)
            self.assertFalse(qa_gate["passed"])
            self.assertTrue(any("off-grid" in r for r in qa_gate["regressions"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
