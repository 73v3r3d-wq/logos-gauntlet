#!/usr/bin/env python3
"""Unit tests for LOGOS Gauntlet — Learn to Earn Lifetime Edition."""
from __future__ import annotations

import pathlib
import sys
import unittest

BASE = pathlib.Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import ozone_gauntlet_academy as ga  # noqa: E402


class TestOzoneGauntletAcademy(unittest.TestCase):
    def test_base_bank_covers_all_twelve_domains_and_tiers(self) -> None:
        self.assertEqual(len(ga.DOMAINS), 12)
        self.assertGreaterEqual(len(ga.BASE_BANK), 112)
        for domain in ga.DOMAINS:
            items = [q for q in ga.BASE_BANK if q.domain == domain]
            self.assertGreaterEqual(len(items), 8, f"Expected >=8 questions for {domain}")
            tiers = {q.tier for q in items}
            self.assertEqual(tiers, {1, 2, 3, 4, 5}, f"Expected tiers 1-5 for {domain}")

    def test_zero_cloud_wording_in_module(self) -> None:
        src = (BASE / "ozone_gauntlet_academy.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("cloud", src)

    def test_procedural_generators_all_domains(self) -> None:
        for domain in ga.DOMAINS:
            for tier in (1, 3, 5):
                q = ga.generate_procedural_question(domain, tier, seq=tier + 10)
                self.assertEqual(q.domain, domain)
                self.assertEqual(q.tier, tier)
                self.assertTrue(q.procedural)
                self.assertTrue(q.answer)
                self.assertTrue(q.hint_1 and q.hint_2 and q.explanation)

    def test_strict_three_attempt_wrong_reveal_and_next_question(self) -> None:
        eng = ga.GauntletEngine(seed="test-3-wrong")
        q = eng.next_question("physics")
        r1 = eng.submit_answer(q.qid, "wrong_answer_1")
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["outcome"], "retry")
        self.assertEqual(r1["attempts_used"], 1)
        self.assertEqual(r1["attempts_remaining"], 2)
        self.assertNotIn("hint", r1)
        self.assertNotIn("revealed_answer", r1)

        r2 = eng.submit_answer(q.qid, "wrong_answer_2")
        self.assertEqual(r2["outcome"], "retry")
        self.assertEqual(r2["attempts_used"], 2)
        self.assertEqual(r2["attempts_remaining"], 1)
        self.assertNotIn("hint", r2)
        self.assertNotIn("revealed_answer", r2)

        r3 = eng.submit_answer(q.qid, "wrong_answer_3")
        self.assertEqual(r3["outcome"], "revealed")
        self.assertEqual(r3["attempts_used"], 3)
        self.assertEqual(r3["attempts_remaining"], 0)
        self.assertEqual(r3["revealed_answer"], q.answer)
        self.assertEqual(r3["explanation"], q.explanation)
        self.assertIn("next_question", r3)
        self.assertNotEqual(r3["next_question"]["qid"], q.qid)

    def test_solve_on_second_attempt_reveals_and_advances(self) -> None:
        eng = ga.GauntletEngine(seed="test-2-solve")
        q = eng.next_question("scripture")
        r1 = eng.submit_answer(q.qid, "nope")
        self.assertEqual(r1["outcome"], "retry")
        r2 = eng.submit_answer(q.qid, q.answer)
        self.assertEqual(r2["outcome"], "correct")
        self.assertEqual(r2["attempts_used"], 2)
        self.assertGreater(r2["points_earned"], 0)
        self.assertEqual(r2["revealed_answer"], q.answer)
        self.assertEqual(r2["explanation"], q.explanation)
        self.assertNotEqual(r2["next_question"]["qid"], q.qid)

    def test_difficulty_scaling_and_procedural_continuation(self) -> None:
        eng = ga.GauntletEngine(seed="test-scale")
        q = eng.next_question("coding")
        seen_procedural = False
        for _ in range(15):
            real_q = eng.active_questions[q["qid"]] if isinstance(q, dict) else q
            if real_q.procedural:
                seen_procedural = True
            res = eng.submit_answer(real_q.qid, real_q.answer, next_domain="coding")
            self.assertEqual(res["outcome"], "correct")
            q = res["next_question"]
        self.assertEqual(eng.domain_tiers["coding"], 5)
        self.assertTrue(seen_procedural)

    def test_achievement_gates_100_to_500_and_144000_license(self) -> None:
        eng = ga.GauntletEngine(seed="test-gates")
        self.assertEqual(eng.unlocked_gates, [])
        for target in (100, 200, 300, 400, 500):
            newly = eng.grant_bonus_points(100)
            self.assertEqual(len(newly), 1)
            self.assertEqual(newly[0]["points"], target)
            self.assertIn(target, eng.unlocked_gates)
        # 500 points unlocks Ascendant Rank, NOT the lifetime license certificate
        self.assertFalse(eng.status()["certificate_ready"])
        self.assertEqual(eng.status()["license_unlock_solves"], 144000)

        # 143,999 solves is still 1 short
        eng.grant_preview_solves(143999)
        self.assertFalse(eng.status()["certificate_ready"])
        self.assertEqual(eng.status()["license_progress"]["remaining_solves"], 1)

        # 144,000th correct answer unlocks the lifetime license certificate
        newly_lic = eng.grant_preview_solves(1)
        self.assertEqual(len(newly_lic), 1)
        self.assertEqual(newly_lic[0]["points"], 144000)
        self.assertTrue(eng.status()["certificate_ready"])
        self.assertEqual(eng.status()["license_progress"]["progress_pct"], 100.0)

    def test_lifetime_certificate_sign_verify_and_tamper_reject(self) -> None:
        eng = ga.GauntletEngine(seed="test-cert")
        eng.grant_bonus_points(500)
        blocked = eng.generate_certificate("Dylan")
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["error"], "license_144000_solves_not_reached")

        eng.grant_preview_solves(144000)
        out = eng.generate_certificate("Dylan")
        self.assertTrue(out["ok"])
        cert = out["certificate"]
        self.assertEqual(cert["payload"]["schema"], ga.CERTIFICATE_SCHEMA)
        self.assertEqual(cert["payload"]["required_solves"], 144000)
        self.assertTrue(ga.verify_lifetime_certificate(cert)["valid"])

        tampered = {
            **cert,
            "payload": {**cert["payload"], "player_name": "Attacker"},
        }
        res = ga.verify_lifetime_certificate(tampered)
        self.assertFalse(res["valid"])
        self.assertEqual(res["error"], "signature_mismatch")

    def test_gumroad_offers_and_sovereignty_disclosures(self) -> None:
        urls = {o["url"] for o in ga.GUMROAD_OFFERS}
        self.assertIn("https://dylvelops.gumroad.com/l/aoisst", urls)
        self.assertIn("https://dylvelops.gumroad.com/l/tzceha", urls)
        self.assertIn("https://dylvelops.gumroad.com/l/glkdhzz", urls)
        self.assertIn("https://dylvelops.gumroad.com/l/klhcfz", urls)
        personal = next(o for o in ga.GUMROAD_OFFERS if o["id"] == "personal_edition")
        self.assertEqual(personal["monthly_url"], "https://dylvelops.gumroad.com/l/mqbnyf")
        self.assertEqual(ga.STOREFRONT_URL, "https://dylvelops.gumroad.com")
        self.assertEqual(len(ga.SOVEREIGNTY_GUARANTEES), 3)
        self.assertIn("automatically renew every month after six months", ga.COMMERCIAL_DISCLOSURES["auto_renew"])
        self.assertIn("Promotional prices are subject to change", ga.COMMERCIAL_DISCLOSURES["promo_pricing"])
        self.assertIn("AS-IS", ga.COMMERCIAL_DISCLOSURES["terms"])
        for u in urls:
            self.assertNotIn("_gl=", u)
            self.assertNotIn("_ga=", u)

    def test_boost_pack_metadata_and_sandbox_redemption(self) -> None:
        pack = ga.ANSWER_BOOST_PACK
        self.assertEqual(pack["id"], "boost_100")
        self.assertEqual(pack["answers"], 100)
        self.assertEqual(pack["price_usd"], 10.0)

        eng = ga.GauntletEngine(seed="test-boost")
        rejected = eng.redeem_boost_pack(confirm_sandbox=False, code="")
        self.assertFalse(rejected["ok"])
        self.assertEqual(rejected["error"], "sandbox_confirmation_or_code_required")

        res1 = eng.redeem_boost_pack(confirm_sandbox=True)
        self.assertTrue(res1["ok"])
        self.assertEqual(res1["answers_added"], 100)
        self.assertEqual(eng.solves, 100)
        self.assertEqual(eng.points, 100)
        self.assertEqual(eng.boost_answers_purchased, 100)
        self.assertIn(100, eng.unlocked_gates)
        self.assertFalse(eng.status()["certificate_ready"])

        # One-time redemption code cannot be replayed
        res2 = eng.redeem_boost_pack(confirm_sandbox=False, code="OZONE-BOOST-001")
        self.assertTrue(res2["ok"])
        self.assertEqual(eng.boost_answers_purchased, 200)
        replay = eng.redeem_boost_pack(confirm_sandbox=False, code="OZONE-BOOST-001")
        self.assertFalse(replay["ok"])
        self.assertEqual(replay["error"], "code_already_redeemed")

    def test_three_passes_triggers_six_hour_lock_and_auto_unlocks(self) -> None:
        now = [1_700_000_000.0]
        eng = ga.GauntletEngine(seed="test-lock", clock=lambda: now[0])
        self.assertEqual(ga.APP_LOCK_SECONDS, 21600)

        # Correct answer within 3 passes must NOT lock
        q0 = eng.next_question("coding")
        r_ok = eng.submit_answer(q0.qid, q0.answer)
        self.assertEqual(r_ok["outcome"], "correct")
        self.assertFalse(eng.status()["locked"])
        self.assertEqual(eng.lock_count, 0)

        # Wrong #1 and #2 give hints and do NOT lock
        q = eng.active_questions[r_ok["next_question"]["qid"]]
        r1 = eng.submit_answer(q.qid, "bad1")
        self.assertEqual(r1["outcome"], "retry")
        self.assertFalse(eng.status()["locked"])
        r2 = eng.submit_answer(q.qid, "bad2")
        self.assertEqual(r2["outcome"], "retry")
        self.assertFalse(eng.status()["locked"])

        # Wrong #3 reveals answer + explanation AND triggers 6-hour lock
        r3 = eng.submit_answer(q.qid, "bad3")
        self.assertEqual(r3["outcome"], "revealed")
        self.assertEqual(r3["revealed_answer"], q.answer)
        self.assertTrue(r3["explanation"])
        self.assertTrue(r3["locked"])
        self.assertEqual(r3["lock_until"], now[0] + 21600)
        self.assertEqual(r3["lock_remaining_seconds"], 21600)
        self.assertEqual(eng.lock_count, 1)

        # Submitting while locked is rejected
        nxt_id = r3["next_question"]["qid"]
        blocked = eng.submit_answer(nxt_id, "anything")
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["error"], "app_locked")
        self.assertTrue(blocked["locked"])

        # Advance clock past 6 hours -> lock lifts automatically
        now[0] += 21601
        st_after = eng.status()
        self.assertFalse(st_after["locked"])
        self.assertEqual(st_after["lock_remaining_seconds"], 0)

        # Play resumes normally
        nxt_q = eng.active_questions[nxt_id]
        resumed = eng.submit_answer(nxt_q.qid, nxt_q.answer)
        self.assertTrue(resumed["ok"])
        self.assertEqual(resumed["outcome"], "correct")

        # reset_state clears lock_until
        eng.lock_until = now[0] + 21600
        eng.reset_state()
        self.assertFalse(eng.status()["locked"])
        self.assertEqual(eng.lock_until, 0.0)

    def test_passes_pack_redeem_and_unlock_six_hour_lock(self) -> None:
        pack = ga.PASSES_PACK
        self.assertEqual(pack["id"], "passes_100")
        self.assertEqual(pack["passes"], 100)
        self.assertEqual(pack["price_usd"], 10.0)

        now = [1_700_000_000.0]
        eng = ga.GauntletEngine(seed="test-passes", clock=lambda: now[0])

        # Fails cleanly with 0 bonus passes
        no_pass = eng.use_bonus_pass()
        self.assertFalse(no_pass["ok"])
        self.assertEqual(no_pass["error"], "no_bonus_passes")

        # Requires confirmation or code
        bad = eng.redeem_passes_pack(confirm_sandbox=False, code="")
        self.assertFalse(bad["ok"])

        # Sandbox redeem adds +100 passes
        r = eng.redeem_passes_pack(confirm_sandbox=True)
        self.assertTrue(r["ok"])
        self.assertEqual(eng.bonus_passes, 100)
        self.assertEqual(eng.bonus_passes_purchased, 100)

        # Replay code rejected
        c1 = eng.redeem_passes_pack(confirm_sandbox=False, code="PASS-CODE-1")
        self.assertTrue(c1["ok"])
        c2 = eng.redeem_passes_pack(confirm_sandbox=False, code="PASS-CODE-1")
        self.assertFalse(c2["ok"])
        self.assertEqual(c2["error"], "code_already_redeemed")

        # Trigger 6-hour lock and spend 1 pass to unlock immediately
        q = eng.next_question("history")
        eng.submit_answer(q.qid, "w1")
        eng.submit_answer(q.qid, "w2")
        eng.submit_answer(q.qid, "w3")
        self.assertTrue(eng.status()["locked"])

        used = eng.use_bonus_pass()
        self.assertTrue(used["ok"])
        self.assertEqual(used["action"], "unlocked_app")
        self.assertFalse(eng.status()["locked"])
        self.assertEqual(eng.bonus_passes, 199)

    def test_system_random_anti_repeat_and_mixed_no_back_to_back(self) -> None:
        import secrets
        eng = ga.GauntletEngine(seed="test-rng")
        self.assertIsInstance(eng._rng, secrets.SystemRandom)
        prev_domain = None
        for _ in range(40):
            q = eng.next_question(None)
            if prev_domain is not None:
                self.assertNotEqual(q.domain, prev_domain, "Mixed mode repeated domain back-to-back")
            prev_domain = q.domain
        self.assertEqual(len(eng.recent_ids), 24)
        self.assertEqual(len(eng.recent_fingerprints), 32)
        self.assertEqual(len(set(eng.recent_ids)), 24)

    def test_procedural_variation_all_twelve_domains(self) -> None:
        for domain in ga.DOMAINS:
            prompts = set()
            for i in range(6):
                q = ga.generate_procedural_question(domain, tier=3, seq=i)
                self.assertEqual(q.domain, domain)
                self.assertTrue(q.procedural)
                prompts.add(q.prompt)
            self.assertGreaterEqual(len(prompts), 2, f"Expected variation for {domain}")

    def test_arcade_top10_persistence_and_silent_benchmark_rule(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            state_file = pathlib.Path(td) / "arcade.json"
            now = [1_700_000_000.0]
            eng = ga.GauntletEngine(clock=lambda: now[0], arcade_state_path=state_file)

            # First positive score beats 0 -> awards +1 free pass & raises bar to 500
            r1 = eng.record_arcade_score(500, wave=2, bosses_defeated=1, player="Ace")
            self.assertTrue(r1["ok"])
            self.assertTrue(r1["free_pass_awarded"])
            self.assertEqual(r1["arcade_high_score"], 500)
            self.assertEqual(r1["bonus_passes"], 1)
            self.assertEqual(r1["passes_earned_from_arcade"], 1)

            # Tie (500 == 500) -> NO free pass
            r_tie = eng.record_arcade_score(500, wave=2, bosses_defeated=1, player="Ace")
            self.assertFalse(r_tie["free_pass_awarded"])
            self.assertEqual(r_tie["bonus_passes"], 1)

            # Lower score (300 < 500) -> NO free pass
            r_low = eng.record_arcade_score(300, wave=1, bosses_defeated=0, player="Ace")
            self.assertFalse(r_low["free_pass_awarded"])
            self.assertEqual(r_low["bonus_passes"], 1)

            # Higher score (900 > 500) -> awards +1 free pass & raises bar to 900
            r2 = eng.record_arcade_score(900, wave=3, bosses_defeated=2, player="Ace")
            self.assertTrue(r2["free_pass_awarded"])
            self.assertEqual(r2["arcade_high_score"], 900)
            self.assertEqual(r2["bonus_passes"], 2)
            self.assertEqual(r2["passes_earned_from_arcade"], 2)

            # Fill beyond 10 entries -> Top 10 cap enforced & persisted to JSON
            for s in (100, 110, 120, 130, 140, 150, 160, 170):
                eng.record_arcade_score(s, wave=1, bosses_defeated=0, player="Bot")
            self.assertEqual(len(eng.arcade_highscores()["arcade_top_scores"]), 10)
            self.assertTrue(state_file.exists())

            # Reload from disk preserves Top 10 and high score
            reloaded = ga.GauntletEngine(clock=lambda: now[0], arcade_state_path=state_file)
            self.assertEqual(reloaded.arcade_high_score, 900)
            self.assertEqual(reloaded.passes_earned_from_arcade, 2)
            self.assertEqual(len(reloaded.arcade_top_scores), 10)

    def test_earn_free_pass_while_six_hour_locked(self) -> None:
        now = [1_700_000_000.0]
        eng = ga.GauntletEngine(clock=lambda: now[0])
        q = eng.next_question("coding")
        eng.submit_answer(q.qid, "x1")
        eng.submit_answer(q.qid, "x2")
        eng.submit_answer(q.qid, "x3")
        self.assertTrue(eng.status()["locked"])

        # Arcade run still works during lock and awards a free pass
        ar = eng.record_arcade_score(750, wave=2, bosses_defeated=1, player="LockedPilot")
        self.assertTrue(ar["ok"])
        self.assertTrue(ar["free_pass_awarded"])
        self.assertEqual(eng.bonus_passes, 1)

        # Spend earned pass to unlock immediately
        un = eng.use_bonus_pass()
        self.assertTrue(un["ok"])
        self.assertEqual(un["action"], "unlocked_app")
        self.assertFalse(eng.status()["locked"])
        self.assertEqual(eng.bonus_passes, 0)

    def test_three_hints_limit_and_earn_every_ten_questions(self) -> None:
        now = [1_700_000_000.0]
        eng = ga.GauntletEngine(clock=lambda: now[0])
        self.assertEqual(eng.hints_remaining, 3)
        self.assertEqual(eng.status()["max_hints"], 3)
        self.assertEqual(eng.status()["next_hint_in"], 10)

        # Spend hint 1 on question 1; repeat call on same question must NOT double-charge
        q1 = eng.next_question("coding")
        h1 = eng.use_hint()
        self.assertTrue(h1["ok"])
        self.assertEqual(h1["hints_remaining"], 2)
        self.assertFalse(h1["already_revealed"])
        h1_dup = eng.use_hint()
        self.assertTrue(h1_dup["ok"])
        self.assertTrue(h1_dup["already_revealed"])
        self.assertEqual(h1_dup["hints_remaining"], 2)

        # Spend hints 2 and 3 on next questions -> drops to 0
        eng.submit_answer(q1.qid, q1.answer)
        h2 = eng.use_hint()
        self.assertTrue(h2["ok"])
        self.assertEqual(h2["hints_remaining"], 1)
        q2 = eng.active_questions[eng.current_qid]
        eng.submit_answer(q2.qid, q2.answer)
        h3 = eng.use_hint()
        self.assertTrue(h3["ok"])
        self.assertEqual(h3["hints_remaining"], 0)

        # Move to question 4 with 0 hints -> rejected cleanly
        q3 = eng.active_questions[eng.current_qid]
        eng.submit_answer(q3.qid, q3.answer)
        empty = eng.use_hint()
        self.assertFalse(empty["ok"])
        self.assertEqual(empty["error"], "no_hints_remaining")
        self.assertEqual(empty["next_hint_in"], 7)

        # Complete questions 4..10 (7 more) -> awards +1 hint at 10 total!
        earned_flag = False
        for _ in range(7):
            cur = eng.active_questions[eng.current_qid]
            res = eng.submit_answer(cur.qid, cur.answer)
            if res.get("hint_earned"):
                earned_flag = True
        self.assertTrue(earned_flag)
        self.assertEqual(eng.questions_answered, 10)
        self.assertEqual(eng.hints_remaining, 1)
        self.assertEqual(eng.hints_earned, 1)

        # Earning while already at MAX_HINTS (3) stays capped at 3
        eng.hints_remaining = 3
        for _ in range(10):
            cur = eng.active_questions[eng.current_qid]
            eng.submit_answer(cur.qid, cur.answer)
        self.assertEqual(eng.hints_remaining, 3)

        # Spending a hint while 6-hour locked is blocked
        cur = eng.active_questions[eng.current_qid]
        eng.submit_answer(cur.qid, "bad1")
        eng.submit_answer(cur.qid, "bad2")
        eng.submit_answer(cur.qid, "bad3")
        self.assertTrue(eng.status()["locked"])
        blocked = eng.use_hint()
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["error"], "app_locked")


if __name__ == "__main__":
    unittest.main()
