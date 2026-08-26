import sqlite3
import unittest
from datetime import date, datetime

from relapse import (create_post_use_tables, load_periods, migrate_legacy_start,
                     pending_next_day_episode, record_use_episode,
                     save_post_use_checkin, sobriety_metrics)


class PostUsePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE sobriety_profile (id INTEGER PRIMARY KEY, start_date TEXT)")
        self.conn.execute("INSERT INTO sobriety_profile VALUES (1, '2026-07-01')")
        create_post_use_tables(self.conn)
        migrate_legacy_start(self.conn)

    def tearDown(self):
        self.conn.close()

    def record(self, occurred=datetime(2026, 8, 4, 20, 30), new_start=date(2026, 8, 4)):
        return record_use_episode(self.conn, {
            "occurred_at": occurred, "triggers": ["стресс", "свой вариант"],
            "circumstances": "Трудный вечер", "craving_before": 8,
            "stress_before": 7, "mood_before": 3, "sleep_hours": 4.5,
            "support_attempts": ["написал близкому"], "comment": "Комментарий",
            "next_actions": ["связаться с человеком поддержки"],
            "end_reason": "эпизод употребления",
        }, True, new_start)

    def test_episode_closes_period_and_preserves_history(self):
        episode_id = self.record()
        periods = load_periods(self.conn)
        self.assertEqual(len(periods), 2)
        active = next(row for row in periods if row["is_active"])
        previous = next(row for row in periods if not row["is_active"])
        self.assertEqual(active["start_date"], "2026-08-04")
        self.assertEqual(previous["start_date"], "2026-07-01")
        self.assertEqual(previous["end_date"], "2026-08-03")
        self.assertEqual(previous["duration_days"], 34)
        stored = self.conn.execute(
            "SELECT triggers_json, support_attempts_json, next_actions_json FROM use_episodes WHERE id=?",
            (episode_id,),
        ).fetchone()
        self.assertIn("свой вариант", stored[0])
        self.assertIn("написал близкому", stored[1])
        self.assertIn("связаться", stored[2])

    def test_last_30_days_counts_both_periods_without_episode_day(self):
        self.record()
        metrics = sobriety_metrics(self.conn, date(2026, 8, 10))
        self.assertEqual(metrics["current_days"], 6)
        self.assertEqual(metrics["previous_days"], 34)
        self.assertEqual(metrics["last_30_days"], 29)

    def test_followup_survives_restart_and_is_only_requested_once(self):
        episode_id = self.record()
        self.assertEqual(pending_next_day_episode(self.conn, date(2026, 8, 5)), episode_id)
        save_post_use_checkin(self.conn, episode_id, {
            "wellbeing": 5, "mood": 4, "stress": 6, "craving": 2, "needs_help": "Да",
        })
        self.conn.commit()
        self.assertIsNone(pending_next_day_episode(self.conn, date(2026, 8, 5)))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM post_use_checkins").fetchone()[0], 1)

    def test_optional_fields_can_be_empty(self):
        record_use_episode(self.conn, {"occurred_at": datetime(2026, 8, 2, 12)}, False)
        row = self.conn.execute(
            "SELECT craving_before, stress_before, mood_before, sleep_hours FROM use_episodes"
        ).fetchone()
        self.assertEqual(row, (None, None, None, None))
        self.assertEqual(len(load_periods(self.conn)), 1)
        self.assertFalse(load_periods(self.conn)[0]["is_active"])

    def test_future_dates_are_rejected_without_changing_history(self):
        before = load_periods(self.conn)
        with self.assertRaises(ValueError):
            self.record(datetime(2999, 1, 1, 12), date(2999, 1, 1))
        self.assertEqual(load_periods(self.conn), before)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM use_episodes").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
