"""Tank readings: manual entry, simulated generator and recent history."""
import random
from datetime import datetime, timezone
import streamlit as st
from database.db import fetch_all, execute_write
from services.auth import require_role
from services.validation import validate_tank_level
from services.alert_rules import evaluate_and_trigger_alert, is_reading_stale
from services.ui import table


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _save_reading(user, tank, level, source):
    execute_write(
        """INSERT INTO tank_readings (tank_id, level_percent, source,
                                      recorded_by, recorded_at)
           VALUES (?, ?, ?, ?, ?);""",
        (tank["tank_id"], level, source, user["user_id"], _now()))
    return evaluate_and_trigger_alert(
        user["society_id"], tank["tank_id"], tank["tank_name"],
        level, source)


def render(user: dict):
    require_role(("admin",))
    st.header("Tank Registry and Level Monitoring")
    st.info("Transparency Notice: Simulated readings are generated "
            "strictly for classroom demonstration and are tagged.")
    tanks = fetch_all(
        "SELECT * FROM tanks WHERE society_id = ? ORDER BY tank_id;",
        (user["society_id"],))
    if not tanks:
        st.warning("No storage tanks configured for this society.")
        return
    tank_map = {f"{t['tank_name']} ({t['tank_type']} - "
                f"{t['capacity_litres']:,.0f} L)": t for t in tanks}
    label = st.selectbox("Select Storage Tank", list(tank_map.keys()))
    tank = tank_map[label]

    col1, col2 = st.columns(2)
    with col1:
        with st.form("manual_reading_form"):
            st.subheader("Record Tank Reading")
            level = st.number_input("Water Level (%)", min_value=0.0,
                                    max_value=100.0, value=50.0, step=1.0)
            source = st.selectbox("Reading Source", ["Manual", "Simulated"])
            saved = st.form_submit_button("Save Reading")
        if saved:
            ok, err = validate_tank_level(level)
            if not ok:
                st.error(err)
            else:
                status = _save_reading(user, tank, level, source)
                st.success(f"Saved {level:.1f}% ({source}). "
                           f"Evaluated Status: {status}.")
    with col2:
        st.subheader("Quick Demo Simulation")
        st.write("Generate a randomised simulated reading to test "
                 "the threshold alerting rules.")
        if st.button("Generate Simulated Reading"):
            sim = round(random.uniform(5.0, 95.0), 1)
            status = _save_reading(user, tank, sim, "Simulated")
            st.success(f"Simulated {sim:.1f}% saved. Status: {status}.")

    st.subheader("Recent Readings")
    rows = fetch_all(
        """SELECT reading_id, level_percent, source, recorded_at
           FROM tank_readings WHERE tank_id = ?
           ORDER BY reading_id DESC LIMIT 10;""", (tank["tank_id"],))
    for r in rows:
        stale, age = is_reading_stale(r["recorded_at"])
        r["freshness"] = f"STALE ({age} h)" if stale else f"{age} h old"
    if rows:
        table(rows)
    else:
        st.info("No readings recorded for this tank yet.")
