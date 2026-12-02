"""Resident overview: active alerts, tank status cards and quick facts."""
import streamlit as st
from database.db import fetch_all, fetch_one
from services.auth import require_role
from services.alert_rules import classify_tank_level, is_reading_stale
from services.ui import badge


def render(user: dict):
    require_role(("resident", "admin"))
    st.markdown(
        f'<div class="jalsathi-banner"><h2>Resident Water Dashboard</h2>'
        f'<p>{user["society_name"]} &nbsp;|&nbsp; {user["full_name"]} '
        f'&nbsp;|&nbsp; Flat/Unit: {user["flat_no"]}</p></div>',
        unsafe_allow_html=True)
    sid = user["society_id"]
    soc = fetch_one(
        "SELECT low_threshold, critical_threshold FROM societies"
        " WHERE society_id = ?;", (sid,))
    low_t = soc["low_threshold"] if soc else 25.0
    crit_t = soc["critical_threshold"] if soc else 10.0

    my_open = fetch_one(
        "SELECT COUNT(*) AS c FROM complaints WHERE user_id = ?"
        " AND status NOT IN ('Resolved', 'Rejected');", (user["user_id"],))["c"]
    queue = fetch_one(
        "SELECT COUNT(*) AS c FROM tanker_requests WHERE society_id = ?"
        " AND status IN ('Pending', 'Approved', 'Scheduled');", (sid,))["c"]
    c1, c2, c3 = st.columns(3)
    c1.metric("My open complaints", my_open)
    c2.metric("Tanker requests in progress", queue)
    c3.metric("Low/critical alerts", fetch_one(
        "SELECT COUNT(*) AS c FROM notifications WHERE society_id = ?"
        " AND is_active = 1;", (sid,))["c"])

    st.subheader("Active Water Alerts and Notices")
    alerts = fetch_all(
        """SELECT title, message, severity, created_at
           FROM notifications WHERE society_id = ? AND is_active = 1
           ORDER BY notification_id DESC;""", (sid,))
    if not alerts:
        st.success("No active water shortage alerts. All monitored "
                   "tanks are within normal thresholds.")
    for a in alerts:
        banner = (f"**{a['title']}** ({a['created_at']} UTC) - "
                  f"{a['message']}")
        (st.error if a["severity"] == "Critical" else st.warning)(banner)

    st.subheader("Storage Tank Status Overview")
    tanks = fetch_all(
        """SELECT tank_id, tank_name, tank_type, capacity_litres,
                  location FROM tanks WHERE society_id = ?
           ORDER BY tank_id;""", (sid,))
    if not tanks:
        st.info("No storage tanks are registered yet.")
        return
    cols = st.columns(min(len(tanks), 3))
    for idx, tank in enumerate(tanks):
        latest = fetch_one(
            """SELECT level_percent, source, recorded_at
               FROM tank_readings WHERE tank_id = ?
               ORDER BY reading_id DESC LIMIT 1;""", (tank["tank_id"],))
        with cols[idx % len(cols)]:
            st.markdown(f"**{tank['tank_name']}**")
            st.caption(f"{tank['tank_type']} | {tank['location']} | "
                       f"{tank['capacity_litres']:,.0f} L")
            if not latest:
                st.info("No readings recorded yet.")
                continue
            lvl = latest["level_percent"]
            status = classify_tank_level(lvl, low_t, crit_t)
            litres = lvl / 100.0 * tank["capacity_litres"]
            st.markdown(f'<span class="jalsathi-big">{lvl:.1f}%</span> '
                        f'&nbsp;{badge(status)}', unsafe_allow_html=True)
            st.progress(min(max(lvl / 100.0, 0.0), 1.0))
            st.markdown(
                f'<span class="jalsathi-source-tag">approx. {litres:,.0f} L '
                f'| Source: {latest["source"]} | {latest["recorded_at"]} UTC'
                f'</span>', unsafe_allow_html=True)
            stale, age = is_reading_stale(latest["recorded_at"])
            if stale:
                st.warning(f"Reading is {age} h old and may be outdated.")
