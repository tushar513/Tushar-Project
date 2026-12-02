"""Future ESP32 / ultrasonic telemetry adapter (prototype, not used by the UI)."""
from datetime import datetime, timezone
from database.db import fetch_one, execute_write
from services.validation import validate_tank_level
from services.alert_rules import evaluate_and_trigger_alert


def distance_cm_to_percent(measured_distance_cm: float,
                           total_height_cm: float,
                           dead_zone_cm: float = 15.0) -> float:
    """Convert ultrasonic air gap (cm) to a level percentage."""
    if total_height_cm <= dead_zone_cm:
        raise ValueError("Tank height must exceed the sensor dead zone.")
    usable = total_height_cm - dead_zone_cm
    column = max(0.0, min(usable, total_height_cm - measured_distance_cm))
    return round((column / usable) * 100.0, 1)


def ingest_device_packet(payload: dict,
                         system_user_id: int) -> tuple[bool, str]:
    """Validate and store a telemetry JSON packet."""
    required = {"tank_id", "level_percent", "device_id"}
    if not required.issubset(payload.keys()):
        return False, "Malformed telemetry payload: missing fields."
    tank = fetch_one(
        "SELECT tank_id, society_id, tank_name FROM tanks"
        " WHERE tank_id = ?;", (payload["tank_id"],))
    if not tank:
        return False, "Unknown tank_id referenced in telemetry packet."
    ok, err = validate_tank_level(payload["level_percent"])
    if not ok:
        return False, err
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    level = float(payload["level_percent"])
    execute_write(
        """INSERT INTO tank_readings (tank_id, level_percent, source,
                                      recorded_by, recorded_at)
           VALUES (?, ?, 'Device', ?, ?);""",
        (tank["tank_id"], level, system_user_id, now))
    status = evaluate_and_trigger_alert(
        tank["society_id"], tank["tank_id"], tank["tank_name"], level,
        f"Device ({payload['device_id']})")
    return True, (f"Telemetry accepted for {tank['tank_name']}: "
                  f"{level:.1f}% ({status}).")
