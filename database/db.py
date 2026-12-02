"""SQLite connection manager, query helpers and demo-data seeding."""
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "jalsathi.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


@contextmanager
def get_connection():
    """Transactional SQLite connection with foreign keys enabled."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_database():
    """Run the DDL script to create tables if they do not exist."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as conn:
        conn.executescript(schema_sql)


def fetch_all(query: str, params: tuple = ()) -> list[dict]:
    """Run a parameterised SELECT and return rows as dictionaries."""
    with get_connection() as conn:
        cursor = conn.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def fetch_one(query: str, params: tuple = ()) -> dict | None:
    """Run a parameterised SELECT and return one row or None."""
    with get_connection() as conn:
        row = conn.execute(query, params).fetchone()
        return dict(row) if row else None


def execute_write(query: str, params: tuple = ()) -> int:
    """Run INSERT/UPDATE/DELETE and return lastrowid."""
    with get_connection() as conn:
        cursor = conn.execute(query, params)
        return cursor.lastrowid


def _ts(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


# ---- illustrative data taken from the report (Appendix D) ----
# Tank levels (%) for Day 1..5 of the 7-day simulated dataset (Table D.1).
OVERHEAD_A = [78.0, 64.0, 49.0, 31.0, 22.0]
SUMP = [84.0, 72.0, 58.0, 41.0, 24.0]
OVERHEAD_B = [80.0, 72.0, 63.0, 55.0, 47.0]
# Four weeks of simulated daily consumption in litres (Tables D.1 and D.2).
DAILY_LITRES = [
    5800, 6100, 5950, 6400, 6250, 5600, 5900,
    5700, 5900, 5800, 5850, 5750, 5900, 5700,
    6300, 6400, 6500, 6700, 6600, 6550, 6450,
    5700, 5650, 5600, 5550, 5600, 5550, 5650,
]


def seed_demo_data(hash_password_fn):
    """Insert a labelled demo society, users and tanks if empty."""
    existing = fetch_one("SELECT COUNT(*) AS cnt FROM societies;")
    if existing and existing["cnt"] > 0:
        return
    now = _ts(datetime.now(timezone.utc))
    soc_id = execute_write(
        "INSERT INTO societies (name, address, low_threshold,"
        " critical_threshold, created_at) VALUES (?, ?, ?, ?, ?);",
        ("Green View Apartments (Demo Society)",
         "Sector 12, Aligarh, UP", 25.0, 10.0, now),
    )
    demo_users = [
        ("Society Admin (Demo)", "Office", "admin@jalsathi.demo",
         "Admin@123", "admin"),
        ("Resident (Demo)", "A-101", "resident@jalsathi.demo",
         "Resident@123", "resident"),
    ]
    for name, flat, email, pw, role in demo_users:
        execute_write(
            "INSERT INTO users (society_id, full_name, flat_no, email,"
            " password_hash, role, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?);",
            (soc_id, name, flat, email, hash_password_fn(pw), role, now),
        )
    demo_tanks = [
        ("Overhead Tank A", "Overhead", 10000.0, "Block A Terrace"),
        ("Overhead Tank B", "Overhead", 10000.0, "Block B Terrace"),
        ("Central Underground Sump", "Underground Sump", 25000.0,
         "Main Gate Basement"),
    ]
    for name, ttype, cap, loc in demo_tanks:
        execute_write(
            "INSERT INTO tanks (society_id, tank_name, tank_type,"
            " capacity_litres, location) VALUES (?, ?, ?, ?, ?);",
            (soc_id, name, ttype, cap, loc),
        )
    seed_demo_activity()


def reset_demo_activity():
    """Delete all operational records and load the illustrative dataset again."""
    for table in ("notifications", "complaint_updates", "complaints",
                  "tanker_requests", "consumption_logs", "tank_readings"):
        execute_write(f"DELETE FROM {table};")
    seed_demo_activity()


def seed_demo_activity():
    """Load simulated readings, consumption, tickets and tanker requests."""
    from services.alert_rules import evaluate_and_trigger_alert
    soc = fetch_one("SELECT society_id FROM societies ORDER BY society_id LIMIT 1;")
    admin = fetch_one("SELECT user_id FROM users WHERE role = 'admin' LIMIT 1;")
    res = fetch_one("SELECT user_id FROM users WHERE role = 'resident' LIMIT 1;")
    if not (soc and admin and res):
        return
    sid, aid, rid = soc["society_id"], admin["user_id"], res["user_id"]
    now = datetime.now(timezone.utc)
    tanks = {t["tank_name"]: t for t in fetch_all(
        "SELECT * FROM tanks WHERE society_id = ?;", (sid,))}
    series = {"Overhead Tank A": OVERHEAD_A, "Central Underground Sump": SUMP,
              "Overhead Tank B": OVERHEAD_B}
    for name, levels in series.items():
        tank = tanks.get(name)
        if not tank:
            continue
        for i, level in enumerate(levels):           # Day 1 .. Day 5
            when = now - timedelta(days=len(levels) - 1 - i, hours=1)
            execute_write(
                "INSERT INTO tank_readings (tank_id, level_percent, source,"
                " recorded_by, recorded_at) VALUES (?, ?, 'Simulated', ?, ?);",
                (tank["tank_id"], level, aid, _ts(when)))
        evaluate_and_trigger_alert(sid, tank["tank_id"], name, levels[-1],
                                   "Simulated")
    for i, litres in enumerate(DAILY_LITRES):         # 28 days ending today
        day = (now - timedelta(days=len(DAILY_LITRES) - 1 - i)).date()
        execute_write(
            "INSERT INTO consumption_logs (society_id, logged_by, amount_litres,"
            " log_date, source_note) VALUES (?, ?, ?, ?, ?);",
            (sid, aid, float(litres), day.isoformat(), "Simulated Daily Estimate"))
    year = now.year
    leak_time = now - timedelta(days=2)
    cid = execute_write(
        "INSERT INTO complaints (ref_code, society_id, user_id, category,"
        " location, description, status, created_at)"
        " VALUES (?, ?, ?, 'Pipe Leakage', ?, ?, 'Resolved', ?);",
        (f"JAL-{year}-0001", sid, rid, "Block B Basement Pump Shaft",
         "Steady drip from the pump shaft flange, wet floor around the base.",
         _ts(leak_time)))
    for status, note, who, delta in [
            ("Submitted", "Complaint registered by resident.", rid, 0),
            ("Acknowledged", "Maintenance staff dispatched.", aid, 3),
            ("Resolved", "Flange gasket replaced and pressure tested.", aid, 26)]:
        execute_write(
            "INSERT INTO complaint_updates (complaint_id, updated_by,"
            " new_status, note, updated_at) VALUES (?, ?, ?, ?, ?);",
            (cid, who, status, note, _ts(leak_time + timedelta(hours=delta))))
    cid2 = execute_write(
        "INSERT INTO complaints (ref_code, society_id, user_id, category,"
        " location, description, status, created_at)"
        " VALUES (?, ?, ?, 'Low Pressure', ?, ?, 'Submitted', ?);",
        (f"JAL-{year}-0002", sid, rid, "Block A third floor",
         "Water pressure is very low in the morning between 7 and 9 AM.",
         _ts(now - timedelta(hours=5))))
    execute_write(
        "INSERT INTO complaint_updates (complaint_id, updated_by, new_status,"
        " note, updated_at) VALUES (?, ?, 'Submitted',"
        " 'Complaint registered by resident.', ?);",
        (cid2, rid, _ts(now - timedelta(hours=5))))
    execute_write(
        "INSERT INTO tanker_requests (society_id, requested_by, quantity_litres,"
        " preferred_date, notes, status, created_at)"
        " VALUES (?, ?, 5000, ?, ?, 'Delivered', ?);",
        (sid, aid, (now - timedelta(days=1)).date().isoformat(),
         "Unload into Central Underground Sump Gate 2", _ts(now - timedelta(days=2))))
    execute_write(
        "INSERT INTO tanker_requests (society_id, requested_by, quantity_litres,"
        " preferred_date, notes, status, created_at)"
        " VALUES (?, ?, 5000, ?, ?, 'Pending', ?);",
        (sid, rid, (now + timedelta(days=1)).date().isoformat(),
         "Unload into Central Underground Sump Gate 2", _ts(now - timedelta(hours=1))))
