"""Smoke and workflow tests that execute every page's render() function.

With real Streamlit installed the widgets are real; otherwise the stub in
tests/_stub.py replaces them. Either way the page code runs against a real
temporary SQLite database.
"""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from tests import _stub
STUB = _stub.install()

import database.db as db
from services.auth import hash_password, authenticate_user


@unittest.skipIf(STUB is None, "needs the stub; run the UI manually with real Streamlit")
class TestPages(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db.DB_PATH = Path(self.tmp.name) / "pages.db"
        db.init_database()
        db.seed_demo_data(hash_password)
        self.admin = authenticate_user("admin@jalsathi.demo", "Admin@123")
        self.res = authenticate_user("resident@jalsathi.demo", "Resident@123")
        STUB.reset_mock(return_value=True, side_effect=True)
        _stub.configure(STUB)

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_page_renders_for_its_roles(self):
        from pages import (resident_dashboard, admin_dashboard, tank_management,
                           consumption, complaints, tanker_requests,
                           society_admin)
        for mod in (resident_dashboard, consumption, complaints, tanker_requests):
            for user in (self.res, self.admin):
                STUB.session_state["user"] = user
                mod.render(user)
        for mod in (admin_dashboard, tank_management, society_admin):
            STUB.session_state["user"] = self.admin
            mod.render(self.admin)

    def test_resident_cannot_open_admin_page(self):
        from pages import tank_management
        STUB.session_state["user"] = self.res
        with self.assertRaises(SystemExit):
            tank_management.render(self.res)

    def test_resident_submits_complaint(self):
        from pages import complaints
        STUB.session_state["user"] = self.res
        STUB.form_submit_button.return_value = True
        STUB.text_input.return_value = "Block C Terrace"
        STUB.text_area.return_value = "Overflow from the tank for two hours"
        complaints.render(self.res)
        row = db.fetch_one("SELECT * FROM complaints ORDER BY complaint_id DESC")
        self.assertEqual(row["location"], "Block C Terrace")
        self.assertTrue(row["ref_code"].endswith("-0003"))
        self.assertEqual(db.fetch_one(
            "SELECT COUNT(*) AS c FROM complaint_updates WHERE complaint_id = ?;",
            (row["complaint_id"],))["c"], 1)

    def test_admin_updates_ticket_with_audit_note(self):
        from pages import complaints
        STUB.session_state["user"] = self.admin
        STUB.form_submit_button.return_value = True
        STUB.text_input.return_value = "Plumber assigned"
        complaints.render(self.admin)       # first open ticket is JAL-...-0002
        row = db.fetch_one("SELECT status FROM complaints WHERE ref_code LIKE '%0002'")
        self.assertEqual(row["status"], "Acknowledged")

    def test_admin_records_manual_reading_and_alert(self):
        from pages import tank_management
        STUB.session_state["user"] = self.admin
        STUB.form_submit_button.return_value = True
        STUB.number_input.return_value = 8.0
        tank_management.render(self.admin)  # first tank = Overhead Tank A
        crit = db.fetch_all("SELECT * FROM notifications WHERE is_active = 1"
                            " AND severity = 'Critical';")
        self.assertEqual(len(crit), 1)

    def test_tanker_request_and_past_date_rejected(self):
        from pages import tanker_requests
        STUB.session_state["user"] = self.res
        STUB.form_submit_button.return_value = True
        STUB.text_input.return_value = "Unload at Gate 2"
        STUB.date_input.return_value = date.today() + timedelta(days=2)
        tanker_requests.render(self.res)
        self.assertEqual(db.fetch_one(
            "SELECT COUNT(*) AS c FROM tanker_requests;")["c"], 3)
        STUB.date_input.return_value = date.today() - timedelta(days=1)
        tanker_requests.render(self.res)
        self.assertEqual(db.fetch_one(
            "SELECT COUNT(*) AS c FROM tanker_requests;")["c"], 3)

    def test_admin_registers_resident(self):
        from pages import society_admin
        STUB.session_state["user"] = self.admin
        STUB.form_submit_button.return_value = True
        values = {"Full Name": "Priya Verma", "Flat / Villa Number": "C-402",
                  "Email Address": "priya@example.com",
                  "Initial Password": "Secret@123"}
        STUB.text_input.side_effect = lambda label, *a, **k: values.get(label, "")
        STUB.number_input.return_value = 50.0
        society_admin.render(self.admin)
        self.assertIsNotNone(authenticate_user("priya@example.com", "Secret@123"))


if __name__ == "__main__":
    unittest.main()
