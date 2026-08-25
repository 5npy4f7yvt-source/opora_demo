import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta

from patterns import (confirmed_patterns_payload, create_patterns_table,
                      load_patterns, recalculate_patterns, set_pattern_status)


class PatternTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("""CREATE TABLE checkins (
            created_at TEXT, stress INTEGER, craving INTEGER, sleep INTEGER,
            trigger_text TEXT)""")
        self.conn.execute("""CREATE TABLE sos_entries (
            created_at TEXT, completed_at TEXT, actions_json TEXT,
            primary_action TEXT, craving INTEGER, craving_after INTEGER)""")
        self.conn.execute("CREATE TABLE sobriety_plan_contacts (name TEXT)")
        create_patterns_table(self.conn)
        self.now = datetime(2026, 8, 25, 20)

    def tearDown(self):
        self.conn.close()

    def add_checkin(self, days, hour, stress, craving, sleep, trigger=""):
        created = (self.now - timedelta(days=days)).replace(hour=hour).isoformat()
        self.conn.execute("INSERT INTO checkins VALUES (?, ?, ?, ?, ?)",
                          (created, stress, craving, sleep, trigger))

    def test_empty_and_two_cases_produce_no_patterns(self):
        self.assertEqual(recalculate_patterns(self.conn, self.now), 0)
        self.add_checkin(1, 20, 9, 9, 3, "Конфликт")
        self.add_checkin(2, 20, 8, 8, 3, "Конфликт")
        self.assertEqual(recalculate_patterns(self.conn, self.now), 0)
        self.assertEqual(load_patterns(self.conn), [])

    def test_detection_decisions_no_duplicates_and_payload(self):
        for day in range(3):
            self.add_checkin(day, 20, 8, 8, 3, "Конфликт")
        self.add_checkin(4, 10, 2, 2, 8)
        self.add_checkin(5, 11, 3, 3, 7)
        recalculate_patterns(self.conn, self.now)
        first_count = self.conn.execute("SELECT COUNT(*) FROM personal_patterns").fetchone()[0]
        recalculate_patterns(self.conn, self.now + timedelta(hours=1))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM personal_patterns").fetchone()[0],
                         first_count)

        trigger = next(p for p in load_patterns(self.conn) if p["type"] == "confirmed_triggers")
        set_pattern_status(self.conn, trigger["id"], "confirmed", self.now)
        self.conn.commit()
        recalculate_patterns(self.conn, self.now + timedelta(days=1))
        confirmed = load_patterns(self.conn, ("confirmed",))
        self.assertEqual(len([p for p in confirmed if p["id"] == trigger["id"]]), 1)
        payload = confirmed_patterns_payload(self.conn)
        self.assertEqual(payload["confirmed_triggers"][0]["record_count"], 3)

        set_pattern_status(self.conn, trigger["id"], "deleted", self.now)
        recalculate_patterns(self.conn, self.now + timedelta(days=2))
        self.assertFalse(load_patterns(self.conn, ("confirmed",)))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM checkins").fetchone()[0], 5)

    def test_helpful_action_needs_three_improving_episodes(self):
        for day, after in enumerate((4, 5, 4)):
            created = (self.now - timedelta(days=day)).isoformat()
            self.conn.execute("INSERT INTO sos_entries VALUES (?, ?, ?, ?, ?, ?)",
                              (created, created, json.dumps(["Прогулка"]),
                               "Прогулка", 8, after))
        recalculate_patterns(self.conn, self.now)
        actions = [p for p in load_patterns(self.conn) if p["type"] == "helpful_actions"]
        self.assertEqual(len(actions), 1)
        self.assertIn("8.0", actions[0]["evidence"]["explanation"])

    def test_rejected_pattern_stays_rejected_after_recalculation(self):
        for day in range(3):
            self.add_checkin(day, 20, 8, 8, 8, "Одиночество")
        self.add_checkin(4, 10, 2, 2, 8)
        self.add_checkin(5, 10, 2, 2, 8)
        recalculate_patterns(self.conn, self.now)
        pattern = load_patterns(self.conn)[0]
        set_pattern_status(self.conn, pattern["id"], "rejected", self.now)
        recalculate_patterns(self.conn, self.now + timedelta(hours=1))
        self.assertEqual(load_patterns(self.conn, ("rejected",))[0]["id"], pattern["id"])

    def test_confirmation_persists_after_connection_restart(self):
        with tempfile.NamedTemporaryFile(suffix=".db") as database:
            first = sqlite3.connect(database.name)
            create_patterns_table(first)
            first.execute("""INSERT INTO personal_patterns
                (pattern_key, pattern_type, user_text, status, detected_at,
                 confirmed_at, record_count, evidence_json)
                VALUES ('time:test', 'difficult_times', 'Тест', 'confirmed', ?, ?, 3, ?)""",
                (self.now.isoformat(), self.now.isoformat(),
                 json.dumps({"explanation": "Тест"})))
            first.commit()
            first.close()
            reopened = sqlite3.connect(database.name)
            self.assertEqual(load_patterns(reopened, ("confirmed",))[0]["key"], "time:test")
            reopened.close()


if __name__ == "__main__":
    unittest.main()
