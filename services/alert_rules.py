"""Deterministic threshold classifier, freshness check and alert generator."""
from datetime import datetime, timezone
from database.db import fetch_one, execute_write

FRESHNESS_LIMIT_HOURS = 12.0


def classify_tank_level(level_percent: float,
                        low_threshold: float = 25.0,
                        critical_threshold: float = 10.0) -> str:
    """Return Critical, Low or Normal for a percentage level."""
    if level_percent < 0.0 or level_percent > 100.0:
        raise ValueError("Tank level out of bounds [0, 100].")
    if level_percent <= critical_threshold:
        return "Critical"
    if level_percent <= low_threshold:
        return "Low"
    return "Normal"


def is_reading_stale(recorded_at_iso: str,
                     max_age_hours: float = FRESHNESS_LIMIT_HOURS
                     ) -> tuple[bool, float]:
    """Return (is_stale, age_in_hours) for a stored timestamp."""
    recorded = datetime.strptime(
        recorded_at_iso, "%Y-%m-%d %H:%M:%S"
    ).replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    age = max(0.0, (now - recorded).total_seconds() / 3600.0)
    return (age > max_age_hours), round(age, 1)


def evaluate_and_trigger_alert(society_id: int, tank_id: int,
                               tank_name: str, level_percent: float,
                               source: str) -> str:
    """Classify a new reading and refresh the tank's notification."""
    soc = fetch_one(
        "SELECT low_threshold, critical_threshold FROM societies"
        " WHERE society_id = ?;", (society_id,))
    if not soc:
        return "Normal"
    status = classify_tank_level(
        level_percent, soc["low_threshold"], soc["critical_threshold"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    # replace any earlier active alert of this tank (no duplicates)
    execute_write(
        "UPDATE notifications SET is_active = 0"
        " WHERE tank_id = ? AND is_active = 1;", (tank_id,))
    if status in ("Low", "Critical"):
        severity = "Critical" if status == "Critical" else "Warning"
        title = f"{status} Water Level: {tank_name} ({level_percent:.1f}%)"
        message = (f"Recorded level for {tank_name} is "
                   f"{level_percent:.1f}% [Source: {source}]. "
                   f"Threshold breached ({status}). Please inspect "
                   "storage and plan replenishment.")
        execute_write(
            "INSERT INTO notifications (society_id, tank_id, title,"
            " message, severity, is_active, created_at)"
            " VALUES (?, ?, ?, ?, ?, 1, ?);",
            (society_id, tank_id, title, message, severity, now))
    return status
