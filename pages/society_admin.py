"""Society administration: accounts, tanks, thresholds and demo data."""
from datetime import datetime, timezone
import streamlit as st
from database.db import (fetch_all, fetch_one, execute_write,
                         reset_demo_activity)
from services.auth import require_role, hash_password
from services.validation import validate_email, validate_positive_volume
from services.ui import table


def render(user: dict):
    require_role(("admin",))
    sid = user["society_id"]
    st.header("Society, Resident and Tank Configuration")
    tab_u, tab_t, tab_a, tab_d = st.tabs(
        ["Resident Accounts", "Register Storage Tank", "Alert Thresholds",
         "Demo Data"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    with tab_u:
        with st.form("create_user_form"):
            name = st.text_input("Full Name", placeholder="e.g., Priya Verma")
            flat = st.text_input("Flat / Villa Number", placeholder="e.g., C-402")
            email = st.text_input("Email Address")
            pw = st.text_input("Initial Password", type="password")
            role = st.selectbox("Assigned Role", ["resident", "admin"])
            go = st.form_submit_button("Register Account")
        if go:
            ok_e, err_e = validate_email(email)
            if not name.strip() or not flat.strip():
                st.error("Full name and flat number are mandatory.")
            elif not ok_e:
                st.error(err_e)
            elif len(pw) < 8:
                st.error("Password must be at least 8 characters.")
            elif fetch_one("SELECT user_id FROM users"
                           " WHERE LOWER(email) = ?;",
                           (email.strip().lower(),)):
                st.error("An account with this email already exists.")
            else:
                execute_write(
                    """INSERT INTO users (society_id, full_name, flat_no,
                         email, password_hash, role, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?);""",
                    (sid, name.strip(), flat.strip(),
                     email.strip().lower(), hash_password(pw), role, now))
                st.success(f"Account registered for {name.strip()} "
                           f"({flat.strip()}).")
        table(fetch_all(
            "SELECT full_name, flat_no, email, role, created_at"
            " FROM users WHERE society_id = ? ORDER BY flat_no;", (sid,)))

    with tab_t:
        with st.form("add_tank_form"):
            t_name = st.text_input("Tank Identifier Name")
            t_type = st.selectbox("Tank Type", ["Overhead", "Underground Sump"])
            t_cap = st.number_input("Capacity (Litres)", min_value=500.0,
                                    max_value=200000.0, value=10000.0)
            t_loc = st.text_input("Location")
            go = st.form_submit_button("Add Tank")
        if go:
            ok, err = validate_positive_volume(t_cap, 500.0, 200000.0)
            if not ok:
                st.error(err)
            elif not t_name.strip() or not t_loc.strip():
                st.error("Tank name and location are mandatory.")
            else:
                execute_write(
                    """INSERT INTO tanks (society_id, tank_name, tank_type,
                         capacity_litres, location) VALUES (?, ?, ?, ?, ?);""",
                    (sid, t_name.strip(), t_type, t_cap, t_loc.strip()))
                st.success("Tank registered.")
        table(fetch_all(
            "SELECT tank_name, tank_type, capacity_litres, location"
            " FROM tanks WHERE society_id = ?;", (sid,)))

    with tab_a:
        soc = fetch_one("SELECT low_threshold, critical_threshold"
                        " FROM societies WHERE society_id = ?;", (sid,))
        with st.form("threshold_form"):
            low = st.number_input("Low threshold (%)", 1.0, 99.0,
                                  float(soc["low_threshold"]))
            crit = st.number_input("Critical threshold (%)", 0.0, 98.0,
                                   float(soc["critical_threshold"]))
            go = st.form_submit_button("Save Thresholds")
        if go:
            if crit >= low:
                st.error("Critical must be lower than Low.")
            else:
                execute_write(
                    "UPDATE societies SET low_threshold = ?,"
                    " critical_threshold = ? WHERE society_id = ?;",
                    (low, crit, sid))
                st.success("Thresholds updated.")

    with tab_d:
        st.write("Reload the illustrative simulated dataset of the report "
                 "(tank readings, 28 days of consumption, two complaints and "
                 "two tanker requests). User accounts and tanks are kept.")
        if st.button("Reload demo data"):
            reset_demo_activity()
            st.success("Demo data reloaded.")
