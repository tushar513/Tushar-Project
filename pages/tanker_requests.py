"""Tanker request submission and administrator scheduling."""
from datetime import date, datetime, timezone
import streamlit as st
from database.db import fetch_all, execute_write
from services.auth import require_role
from services.validation import (validate_positive_volume,
                                 validate_preferred_date)
from services.ui import table

NEXT_STATUS = {
    "Pending": ["Approved", "Cancelled"],
    "Approved": ["Scheduled", "Cancelled"],
    "Scheduled": ["Delivered", "Cancelled"],
    "Delivered": [],
    "Cancelled": [],
}


def render(user: dict):
    require_role(("resident", "admin"))
    st.header("Water Tanker Replenishment Coordination")
    st.caption("Coordinate emergency or scheduled tanker deliveries "
               "when municipal or borewell supply is insufficient.")
    with st.form("tanker_request_form"):
        st.subheader("Create New Tanker Request")
        qty = st.selectbox("Standard Tanker Capacity (Litres)",
                           [3000.0, 5000.0, 10000.0, 15000.0, 20000.0],
                           index=1)
        pref = st.date_input("Preferred Delivery Date", value=date.today())
        notes = st.text_input(
            "Delivery Instructions / Remarks",
            placeholder="e.g., Unload into Central Sump Gate 2")
        go = st.form_submit_button("Submit Tanker Request")
    if go:
        ok_v, err_v = validate_positive_volume(
            qty, min_val=1000.0, max_val=30000.0)
        ok_d, err_d = validate_preferred_date(pref)
        if not ok_v:
            st.error(err_v)
        elif not ok_d:
            st.error(err_d)
        else:
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            execute_write(
                """INSERT INTO tanker_requests (society_id, requested_by,
                     quantity_litres, preferred_date, notes, status,
                     created_at)
                   VALUES (?, ?, ?, ?, ?, 'Pending', ?);""",
                (user["society_id"], user["user_id"], qty,
                 pref.isoformat(), notes.strip(), now))
            st.success(f"Tanker request for {qty:,.0f} L on "
                       f"{pref.isoformat()} submitted with Pending status.")
    history = fetch_all(
        """SELECT tr.request_id, tr.quantity_litres, tr.preferred_date,
                  tr.status, tr.notes, tr.created_at, u.full_name
           FROM tanker_requests tr
           JOIN users u ON tr.requested_by = u.user_id
           WHERE tr.society_id = ? ORDER BY tr.request_id DESC;""",
        (user["society_id"],))
    st.subheader("Society Tanker Request Log")
    if not history:
        st.info("No tanker requests have been recorded yet.")
        return
    table(history)
    if user["role"] == "admin":
        active = [h for h in history if NEXT_STATUS[h["status"]]]
        if active:
            st.subheader("Advance a Request")
            pick = {f"#{h['request_id']} {h['quantity_litres']:,.0f} L"
                    f" - {h['status']}": h for h in active}
            sel = pick[st.selectbox("Request", list(pick.keys()))]
            new = st.selectbox("New Status", NEXT_STATUS[sel["status"]])
            if st.button("Update Status"):
                execute_write(
                    "UPDATE tanker_requests SET status = ?"
                    " WHERE request_id = ?;", (new, sel["request_id"]))
                st.rerun()
