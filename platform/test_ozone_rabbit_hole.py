#!/usr/bin/env python3
"""Unit tests for platform/ozone_rabbit_hole.py (v2)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ozone_rabbit_hole as rh


class TestOzoneRabbitHoleV2(unittest.TestCase):
    def test_50_consecutive_draws_non_repeating(self) -> None:
        eng = rh.RabbitHoleEngine(seed="test-seed-50")
        ids = [eng.next_puzzle().puzzle_id for _ in range(50)]
        self.assertEqual(len(ids), 50)
        self.assertEqual(len(set(ids)), 50)
        self.assertEqual(len(eng.seen_ids), 50)

    def test_answer_verification_and_rejection(self) -> None:
        eng = rh.RabbitHoleEngine(seed="test-answer-check")
        p = eng.next_puzzle()
        self.assertFalse(eng.check_answer(p, "definitely wrong")["ok"])
        self.assertFalse(eng.check_answer(p, "   ")["ok"])
        good = eng.check_answer(p, f"   {p.answer.upper()}  ")
        self.assertTrue(good["ok"])
        self.assertIn(p.puzzle_id, eng.solved_ids)
        self.assertIn(p.reward_id, eng.unlocked_rewards)

    def test_secret_sequences_unlock_rewards(self) -> None:
        eng = rh.RabbitHoleEngine(seed="test-secret")
        p = eng.next_puzzle()
        res = eng.check_answer(p, "  /KONAMI ")
        self.assertTrue(res["ok"])
        self.assertTrue(res["secret"])
        self.assertIn("beat_boombap_90", eng.unlocked_rewards)

    def test_multistage_chain_puzzles_all_modes(self) -> None:
        eng = rh.RabbitHoleEngine(seed="chain-seed-v2")
        for mode_idx, expected_len in ((0, 2), (1, 2), (2, 3)):
            chain = eng.make_chain_puzzle(index=mode_idx)
            self.assertEqual(len(chain.stages), expected_len)
            # Reject wrong answer on stage 1
            bad = eng.check_chain_stage(chain, "wrong-answer")
            self.assertFalse(bad["ok"])
            self.assertFalse(bad["completed"])
            # Solve each stage sequentially
            for s_idx, stage in enumerate(chain.stages):
                res = eng.check_chain_stage(chain, f" {stage.answer.upper()} ")
                self.assertTrue(res["ok"])
                if s_idx < expected_len - 1:
                    self.assertFalse(res["completed"])
                    self.assertIn("next_stage", res)
                else:
                    self.assertTrue(res["completed"])
                    self.assertIn(chain.puzzle_id, eng.solved_ids)
                    self.assertIn(chain.reward_id, eng.unlocked_rewards)

    def test_cross_page_constellation_lock(self) -> None:
        eng = rh.RabbitHoleEngine(seed="constellation-seed")
        r1 = eng.record_relic("relic-logos_os-1111")
        self.assertFalse(r1["constellation"]["unlocked"])
        self.assertEqual(r1["constellation"]["discovered_count"], 1)

        r2 = eng.record_relic("relic-aether_social-2222")
        self.assertFalse(r2["constellation"]["unlocked"])
        self.assertEqual(r2["constellation"]["discovered_count"], 2)

        # Duplicate page should NOT unlock the 3-page lock
        r2_dup = eng.record_relic("relic-logos_os-9999")
        self.assertFalse(r2_dup["constellation"]["unlocked"])

        # Third distinct page unlocks Deep Oracle Constellation reward
        r3 = eng.record_relic("relic-century_lab-3333")
        self.assertTrue(r3["constellation"]["unlocked"])
        self.assertEqual(r3["constellation"]["discovered_count"], 3)
        self.assertIn(rh.CONSTELLATION_REWARD_ID, eng.unlocked_rewards)

    def test_relic_placement_uniqueness_across_pages(self) -> None:
        eng = rh.RabbitHoleEngine(seed="test-relics")
        placements = eng.place_relics(session_nonce="open-1")
        self.assertEqual(len(placements), len(rh.PAGES))
        self.assertEqual({r.page for r in placements}, set(rh.PAGES))
        self.assertEqual(len({r.relic_id for r in placements}), len(rh.PAGES))
        self.assertEqual(len({r.symbol for r in placements}), len(rh.PAGES))
        self.assertEqual(len({r.name for r in placements}), len(rh.PAGES))
        placements_b = eng.place_relics(session_nonce="open-2")
        self.assertNotEqual(
            [r.relic_id for r in placements],
            [r.relic_id for r in placements_b],
        )

    def test_http_headers_and_beacon(self) -> None:
        eng = rh.RabbitHoleEngine(seed="hdr-seed")
        hdrs = eng.http_headers(slug="logos_os", nonce="tick1")
        for key in ("X-OZone-Sigil", "X-OZone-Depth-Hint", "X-OZone-Cipher-Seed"):
            self.assertIn(key, hdrs)
            self.assertTrue(hdrs[key])
        beacon = eng.discovery_beacon()
        self.assertTrue(beacon["ok"])
        self.assertEqual(beacon["clue_endpoint"], "/api/rabbithole/clue")
        self.assertEqual(beacon["solve_endpoint"], "/api/rabbithole/solve")
        self.assertNotIn("cloud", json.dumps(beacon).lower())

    def test_serialization_round_trip(self) -> None:
        eng = rh.RabbitHoleEngine(seed="round-trip-seed")
        p1 = eng.next_puzzle()
        eng.check_answer(p1, p1.answer)
        chain = eng.make_chain_puzzle(index=0)
        eng.check_chain_stage(chain, chain.stages[0].answer)
        eng.record_relic("relic-logos_os-0001")
        eng.record_relic("relic-aether_social-0002")
        eng.record_relic("relic-concierge-0003")

        with tempfile.TemporaryDirectory() as td:
            ledger_path = Path(td) / "rabbit_hole_ledger.json"
            eng.save_ledger(ledger_path)
            loaded = rh.RabbitHoleEngine.load_ledger(ledger_path)

        self.assertEqual(loaded.seed, eng.seed)
        self.assertEqual(loaded.cursor, eng.cursor)
        self.assertEqual(loaded.seen_ids, eng.seen_ids)
        self.assertEqual(loaded.solved_ids, eng.solved_ids)
        self.assertEqual(loaded.relics_found, eng.relics_found)
        self.assertEqual(loaded.chain_progress, eng.chain_progress)
        self.assertTrue(loaded.constellation_status()["unlocked"])
        self.assertNotIn("cloud", json.dumps(loaded.to_dict()).lower())

    def test_zero_forbidden_wording_in_module(self) -> None:
        src = (ROOT / "ozone_rabbit_hole.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("cloud", src)


if __name__ == "__main__":
    unittest.main()
