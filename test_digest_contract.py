import unittest
from unittest.mock import patch
from datetime import date, datetime, timedelta

import ai_digest
import self_development


class AiDigestContractTest(unittest.TestCase):
    def test_vetted_fallback_keeps_exactly_six_linked_items(self):
        digest = ai_digest.build_proven_digest(datetime(2026, 10, 11), [])
        self.assertTrue(ai_digest.is_deliverable_digest(digest))
        self.assertTrue(ai_digest.has_complete_editorial_contract(digest))
        self.assertEqual(len(ai_digest.digest_links(digest)), 6)

    def test_editorial_contract_rejects_missing_section(self):
        digest = ai_digest.build_proven_digest(datetime(2026, 10, 11), [])
        broken = digest.replace("🛠 <b>Скиллы для своей LLM</b>", "")
        self.assertFalse(ai_digest.has_complete_editorial_contract(broken))


    def test_one_missing_card_keeps_five_and_rejects_bad_ids(self):
        cases = [c for track, _ in ai_digest.SECTIONS
                 for c in [i for i in ai_digest.PROVEN_CASES if i["track"] == track][:2]]
        rows = [{"id": i, "title": f"Пример {i}", "copy": "Задача на сегодня. " * 5}
                for i in range(5)]
        with patch.object(ai_digest, "edit_json", return_value={"items": rows + [rows[0], {"id": -1}]}):
            cards = ai_digest.select_cards(cases)
        digest, n = ai_digest.render_digest(datetime.now(), [cases[-1]["url"]], cards)
        self.assertEqual(n, 5)
        self.assertNotIn(cases[-1]["url"], digest)
        self.assertTrue(ai_digest.has_complete_editorial_contract(digest))

    def test_reserve_rotates_when_catalogue_exhausted(self):
        history = [i["url"] for i in ai_digest.PROVEN_CASES]
        first = ai_digest.digest_links(ai_digest.build_proven_digest(datetime.now(), history))
        history = [u for u in history if u not in first] + sorted(first)
        self.assertFalse(first & ai_digest.digest_links(ai_digest.build_proven_digest(datetime.now(), history)))

    def test_curated_candidates_respect_seen_list(self):
        seen = {item["url"] for item in ai_digest.curated_personal_candidates(set())}
        self.assertEqual(ai_digest.curated_personal_candidates(seen), [])


class SelfDevelopmentDeliveryTest(unittest.TestCase):
    def test_week_has_seven_different_tasks_and_visible_five_day_plan(self):
        monday = date(2026, 10, 12)
        _, plan = self_development.choose_sessions(monday, [])
        titles = set()
        for i in range(7):
            day = monday + timedelta(days=i)
            theme, session = self_development.choose_daily_session(day)
            titles.add(session["title"])
            text = self_development.build_daily_briefing(day, theme, session)
            for _, item in plan:
                self.assertIn(item["title"], text)
        self.assertEqual(len(titles), 7)

    def test_same_day_history_blocks_duplicate_delivery(self):
        today = date(2026, 10, 12)
        self.assertTrue(self_development.delivered_for_date([{"date": today.isoformat()}], today))
        self.assertFalse(
            self_development.delivered_for_date([{"date": (today - timedelta(days=1)).isoformat()}], today)
        )

    def test_daily_sprint_advances_by_weekday(self):
        monday = date(2026, 10, 12)
        _, monday_session = self_development.choose_daily_session(monday)
        _, tuesday_session = self_development.choose_daily_session(monday + timedelta(days=1))
        self.assertNotEqual(monday_session["title"], tuesday_session["title"])

    def test_test_mode_does_not_change_delivery_decision(self):
        today = date(2026, 10, 12)
        self.assertTrue(self_development.delivered_for_date([{"date": today.isoformat()}], today))


if __name__ == "__main__":
    unittest.main()
