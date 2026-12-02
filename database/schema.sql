PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS societies (
  society_id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  address TEXT NOT NULL,
  low_threshold REAL NOT NULL DEFAULT 25.0
    CHECK (low_threshold > 0 AND low_threshold < 100),
  critical_threshold REAL NOT NULL DEFAULT 10.0
    CHECK (critical_threshold >= 0 AND critical_threshold < low_threshold),
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
  user_id INTEGER PRIMARY KEY AUTOINCREMENT,
  society_id INTEGER NOT NULL,
  full_name TEXT NOT NULL,
  flat_no TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('resident','admin')),
  created_at TEXT NOT NULL,
  FOREIGN KEY (society_id) REFERENCES societies(society_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tanks (
  tank_id INTEGER PRIMARY KEY AUTOINCREMENT,
  society_id INTEGER NOT NULL,
  tank_name TEXT NOT NULL,
  tank_type TEXT NOT NULL CHECK (tank_type IN ('Overhead','Underground Sump')),
  capacity_litres REAL NOT NULL CHECK (capacity_litres > 0),
  location TEXT NOT NULL,
  FOREIGN KEY (society_id) REFERENCES societies(society_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tank_readings (
  reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
  tank_id INTEGER NOT NULL,
  level_percent REAL NOT NULL CHECK (level_percent >= 0 AND level_percent <= 100),
  source TEXT NOT NULL CHECK (source IN ('Manual','Simulated','Device')),
  recorded_by INTEGER NOT NULL,
  recorded_at TEXT NOT NULL,
  FOREIGN KEY (tank_id) REFERENCES tanks(tank_id) ON DELETE CASCADE,
  FOREIGN KEY (recorded_by) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS consumption_logs (
  log_id INTEGER PRIMARY KEY AUTOINCREMENT,
  society_id INTEGER NOT NULL,
  logged_by INTEGER NOT NULL,
  amount_litres REAL NOT NULL CHECK (amount_litres > 0),
  log_date TEXT NOT NULL,
  source_note TEXT NOT NULL,
  FOREIGN KEY (society_id) REFERENCES societies(society_id) ON DELETE CASCADE,
  FOREIGN KEY (logged_by) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS complaints (
  complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
  ref_code TEXT NOT NULL UNIQUE,
  society_id INTEGER NOT NULL,
  user_id INTEGER NOT NULL,
  category TEXT NOT NULL CHECK (category IN ('Pipe Leakage','Tank Overflow',
    'Low Pressure','Water Quality','Other')),
  location TEXT NOT NULL,
  description TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Submitted' CHECK (status IN
    ('Submitted','Acknowledged','In Progress','Resolved','Rejected')),
  created_at TEXT NOT NULL,
  FOREIGN KEY (society_id) REFERENCES societies(society_id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS complaint_updates (
  update_id INTEGER PRIMARY KEY AUTOINCREMENT,
  complaint_id INTEGER NOT NULL,
  updated_by INTEGER NOT NULL,
  new_status TEXT NOT NULL,
  note TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE CASCADE,
  FOREIGN KEY (updated_by) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS tanker_requests (
  request_id INTEGER PRIMARY KEY AUTOINCREMENT,
  society_id INTEGER NOT NULL,
  requested_by INTEGER NOT NULL,
  quantity_litres REAL NOT NULL CHECK (quantity_litres > 0),
  preferred_date TEXT NOT NULL,
  notes TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN
    ('Pending','Approved','Scheduled','Delivered','Cancelled')),
  created_at TEXT NOT NULL,
  FOREIGN KEY (society_id) REFERENCES societies(society_id) ON DELETE CASCADE,
  FOREIGN KEY (requested_by) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS notifications (
  notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
  society_id INTEGER NOT NULL,
  tank_id INTEGER,
  title TEXT NOT NULL,
  message TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('Info','Warning','Critical')),
  is_active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  FOREIGN KEY (society_id) REFERENCES societies(society_id) ON DELETE CASCADE,
  FOREIGN KEY (tank_id) REFERENCES tanks(tank_id) ON DELETE CASCADE
);
