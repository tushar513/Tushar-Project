"""Server-side domain validation helpers."""
import re
from datetime import date

EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_email(email: str) -> tuple[bool, str]:
    if not email or not EMAIL_REGEX.match(email.strip()):
        return False, "Please enter a valid email address."
    return True, ""


def validate_tank_level(level: float) -> tuple[bool, str]:
    try:
        val = float(level)
    except (TypeError, ValueError):
        return False, "Tank level must be a numeric percentage."
    if val < 0.0 or val > 100.0:
        return False, "Tank level must be between 0 and 100 inclusive."
    return True, ""


def validate_positive_volume(litres: float, min_val: float = 1.0,
                             max_val: float = 100000.0
                             ) -> tuple[bool, str]:
    try:
        val = float(litres)
    except (TypeError, ValueError):
        return False, "Volume must be a valid number in litres."
    if val < min_val or val > max_val:
        return False, (f"Volume must be between {min_val:,.0f} and "
                       f"{max_val:,.0f} litres.")
    return True, ""


def validate_complaint_input(category: str, location: str,
                             description: str) -> tuple[bool, str]:
    allowed = {"Pipe Leakage", "Tank Overflow", "Low Pressure",
               "Water Quality", "Other"}
    if category not in allowed:
        return False, "Invalid complaint category selected."
    if not location or len(location.strip()) < 3:
        return False, "Please specify the location (min 3 characters)."
    if not description or len(description.strip()) < 10:
        return False, "Please describe the issue (min 10 characters)."
    return True, ""


def validate_preferred_date(pref_date: date) -> tuple[bool, str]:
    if not isinstance(pref_date, date):
        return False, "Invalid delivery date selected."
    if pref_date < date.today():
        return False, "Delivery date cannot be in the past."
    return True, ""
