"""Database integration tests against an isolated temporary SQLite file."""
import tempfile
import unittest
from pathlib import Path

from tests import _stub
_stub.install()

import database.db as db
from services.auth import hash_password, authenticate_user
from services.alert_rules import evaluate_and_trigger_alert


class TestJalSathiDatabaseIntegration(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db.DB_PATH = Path(self.tmp.name) / "test_jalsathi.db"
        db.init_database()
        db.seed_demo_data(hash_password)

    def tearDown(self):
        self.tmp.cleanup()

    def _tank(self, name="Overhead Tank B"):
        return db.fetch_one("SELECT tank_id, society_id, tank_name FROM tanks"
                            " WHERE tank_name = ?;", (name,))

    def test_demo_seed_authentication_and_roles(self):
        admin = authenticate_user("admin@jalsathi.demo", "Admin@123")
        res = authenticate_user("resident@jalsathi.demo", "Resident@123")
        self.assertEqual(admin["role"], "admin")
        self.assertEqual(res["role"], "resident")
        self.assertIsNone(
            authenticate_user("admin@jalsathi.demo", "InvalidPass"))
        self.assertIsNone(authenticate_user("nobody@x.com", "Admin@123"))

    def test_seed_matches_report_dataset(self):
        n = lambda t: db.fetch_one(f"SELECT COUNT(*) AS c FROM {t};")["c"]
        self.assertEqual(n("tanks"), 3)
        self.assertEqual(n("consumption_logs"), 28)
        self.assertEqual(n("tank_readings"), 15)
        weekly = db.fetch_one(
            "SELECT SUM(amount_litres) AS s FROM (SELECT amount_litres FROM"
            " consumption_logs ORDER BY log_date LIMIT 7);")["s"]
        self.assertEqual(weekly, 42000.0)             # Week 1 of Table D.2
        total = db.fetch_one(
            "SELECT SUM(amount_litres) AS s FROM consumption_logs;")["s"]
        self.assertEqual(total / 4, 41850.0)          # weekly average
        refs = [r["ref_code"] for r in db.fetch_all(
            "SELECT ref_code FROM complaints ORDER BY complaint_id;")]
        self.assertTrue(refs[0].endswith("-0001"))
        active = db.fetch_all(
            "SELECT severity FROM notifications WHERE is_active = 1;")
        self.assertEqual(len(active), 2)              # A (22%) and sump (24%)

    def test_threshold_alert_creation_and_deduplication(self):
        tank = self._tank()
        for level in (18.0, 8.5):                     # Low, then Critical
            status = evaluate_and_trigger_alert(
                tank["society_id"], tank["tank_id"],
                tank["tank_name"], level, "Simulated")
        self.assertEqual(status, "Critical")
        active = db.fetch_all(
            "SELECT * FROM notifications"
            " WHERE tank_id = ? AND is_active = 1;", (tank["tank_id"],))
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]["severity"], "Critical")

    def test_normal_reading_clears_alert(self):
        tank = self._tank("Overhead Tank A")          # seeded as Low (22%)
        evaluate_and_trigger_alert(tank["society_id"], tank["tank_id"],
                                   tank["tank_name"], 70.0, "Manual")
        active = db.fetch_all(
            "SELECT * FROM notifications"
            " WHERE tank_id = ? AND is_active = 1;", (tank["tank_id"],))
        self.assertEqual(active, [])

    def test_foreign_key_and_check_constraints(self):
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute_write(
                "INSERT INTO tank_readings (tank_id, level_percent, source,"
                " recorded_by, recorded_at) VALUES (999, 50, 'Manual', 1, 'x');")
        tank = self._tank()
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute_write(
                "INSERT INTO tank_readings (tank_id, level_percent, source,"
                " recorded_by, recorded_at) VALUES (?, 150, 'Manual', 1, 'x');",
                (tank["tank_id"],))

    def test_reset_demo_activity(self):
        db.execute_write("DELETE FROM consumption_logs;")
        db.reset_demo_activity()
        self.assertEqual(db.fetch_one(
            "SELECT COUNT(*) AS c FROM consumption_logs;")["c"], 28)


if __name__ == "__main__":
    unittest.main()
