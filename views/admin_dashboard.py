"""Administrator console: KPIs, alert acknowledgement, stale tanks, tanker queue."""
import streamlit as st
from database.db import fetch_all, fetch_one, execute_write
from services.auth import require_role
from services.alert_rules import classify_tank_level, is_reading_stale
from services.ui import badge, table


def _count(query, params):
    return fetch_one(query, params)["c"]


def render(user: dict):
    require_role(("admin",))
    st.markdown(
        f'<div class="jalsathi-banner"><h2>Administrator Operations Console</h2>'
        f'<p>{user["society_name"]}</p></div>', unsafe_allow_html=True)
    sid = user["society_id"]
    tanks = _count("SELECT COUNT(*) AS c FROM tanks WHERE society_id = ?;", (sid,))
    open_cmp = _count(
        "SELECT COUNT(*) AS c FROM complaints WHERE society_id = ?"
        " AND status NOT IN ('Resolved', 'Rejected');", (sid,))
    queue = _count(
        "SELECT COUNT(*) AS c FROM tanker_requests WHERE society_id = ?"
        " AND status IN ('Pending', 'Approved', 'Scheduled');", (sid,))
    active = _count(
        "SELECT COUNT(*) AS c FROM notifications WHERE society_id = ?"
        " AND is_active = 1;", (sid,))
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Monitored Tanks", tanks)
    m2.metric("Active Alerts", active)
    m3.metric("Open Complaints", open_cmp)
    m4.metric("Active Tanker Queue", queue)

    st.subheader("Active Threshold Notifications")
    alerts = fetch_all(
        """SELECT notification_id, title, message, severity
           FROM notifications WHERE society_id = ? AND is_active = 1;""",
        (sid,))
    if not alerts:
        st.info("No active threshold alerts at this time.")
    for al in alerts:
        txt, btn = st.columns([5, 1])
        txt.warning(f"[{al['severity']}] {al['title']} - {al['message']}")
        if btn.button("Acknowledge", key=f"ack_{al['notification_id']}"):
            execute_write(
                "UPDATE notifications SET is_active = 0"
                " WHERE notification_id = ?;", (al["notification_id"],))
            st.rerun()

    st.subheader("Tank Levels and Reading Freshness")
    soc = fetch_one("SELECT low_threshold, critical_threshold FROM societies"
                    " WHERE society_id = ?;", (sid,))
    rows = []
    for t in fetch_all("SELECT * FROM tanks WHERE society_id = ?;", (sid,)):
        r = fetch_one(
            "SELECT level_percent, source, recorded_at FROM tank_readings"
            " WHERE tank_id = ? ORDER BY reading_id DESC LIMIT 1;",
            (t["tank_id"],))
        if not r:
            rows.append({"Tank": t["tank_name"], "Level %": "-", "Status": "-",
                         "Source": "-", "Freshness": "No reading"})
            continue
        stale, age = is_reading_stale(r["recorded_at"])
        rows.append({
            "Tank": t["tank_name"], "Level %": f"{r['level_percent']:.1f}",
            "Status": classify_tank_level(
                r["level_percent"], soc["low_threshold"],
                soc["critical_threshold"]),
            "Source": r["source"],
            "Freshness": f"STALE ({age} h old)" if stale else f"{age} h old"})
    table(rows)

    st.subheader("Pending Tanker Replenishment Queue")
    pending = fetch_all(
        """SELECT tr.request_id, tr.quantity_litres, tr.preferred_date,
                  tr.status, tr.notes, u.full_name, u.flat_no
           FROM tanker_requests tr
           JOIN users u ON tr.requested_by = u.user_id
           WHERE tr.society_id = ?
             AND tr.status NOT IN ('Delivered', 'Cancelled')
           ORDER BY tr.preferred_date ASC;""", (sid,))
    if pending:
        table(pending)
    else:
        st.info("No pending tanker requests.")
