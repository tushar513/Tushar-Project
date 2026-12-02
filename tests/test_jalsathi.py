"""Unit tests for the pure functions (classification, hashing, validation)."""
import unittest
from datetime import date, timedelta

from tests import _stub
_stub.install()

from services.auth import hash_password, verify_password
from services.alert_rules import classify_tank_level, is_reading_stale
from services.iot_gateway import distance_cm_to_percent
from services.validation import (validate_tank_level, validate_email,
                                 validate_positive_volume,
                                 validate_complaint_input,
                                 validate_preferred_date)


class TestJalSathiCoreLogic(unittest.TestCase):

    def test_password_hashing_and_verification(self):
        digest = hash_password("SecurePass@2026")
        self.assertTrue(verify_password("SecurePass@2026", digest))
        self.assertFalse(verify_password("WrongPassword", digest))
        self.assertNotEqual(digest, hash_password("SecurePass@2026"))
        self.assertFalse(verify_password("x", "not-a-valid-hash"))

    def test_tank_level_classification_thresholds(self):
        f = classify_tank_level
        self.assertEqual(f(8.5, 25.0, 10.0), "Critical")
        self.assertEqual(f(10.0, 25.0, 10.0), "Critical")
        self.assertEqual(f(10.1, 25.0, 10.0), "Low")
        self.assertEqual(f(18.0, 25.0, 10.0), "Low")
        self.assertEqual(f(25.0, 25.0, 10.0), "Low")
        self.assertEqual(f(25.1, 25.0, 10.0), "Normal")
        self.assertEqual(f(62.0, 25.0, 10.0), "Normal")
        with self.assertRaises(ValueError):
            f(120.0)

    def test_tank_level_range_validation(self):
        self.assertTrue(validate_tank_level(0.0)[0])
        self.assertTrue(validate_tank_level(100.0)[0])
        self.assertFalse(validate_tank_level(-1.0)[0])
        self.assertFalse(validate_tank_level(120.0)[0])
        self.assertFalse(validate_tank_level("abc")[0])

    def test_consumption_and_tanker_validation(self):
        self.assertFalse(validate_positive_volume(-500.0)[0])
        self.assertTrue(validate_positive_volume(
            5000.0, min_val=1000.0, max_val=30000.0)[0])
        self.assertFalse(validate_positive_volume(
            999.0, min_val=1000.0, max_val=30000.0)[0])
        yesterday = date.today() - timedelta(days=1)
        tomorrow = date.today() + timedelta(days=1)
        self.assertFalse(validate_preferred_date(yesterday)[0])
        self.assertTrue(validate_preferred_date(tomorrow)[0])

    def test_complaint_and_email_validation(self):
        self.assertFalse(validate_complaint_input(
            "Pipe Leakage", "", "Valid detailed leak note")[0])
        self.assertTrue(validate_complaint_input(
            "Pipe Leakage", "Block B Pump Room",
            "Water dripping from main riser valve")[0])
        self.assertTrue(validate_email("priya.verma@example.com")[0])
        self.assertFalse(validate_email("not-an-email")[0])

    def test_stale_reading_detection(self):
        stale, age = is_reading_stale("2000-01-01 00:00:00")
        self.assertTrue(stale)
        self.assertGreater(age, 12.0)

    def test_ultrasonic_distance_conversion(self):
        self.assertEqual(distance_cm_to_percent(15.0, 115.0), 100.0)
        self.assertEqual(distance_cm_to_percent(115.0, 115.0), 0.0)
        self.assertEqual(distance_cm_to_percent(65.0, 115.0), 50.0)


if __name__ == "__main__":
    unittest.main()
