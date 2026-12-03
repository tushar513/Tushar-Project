"""Leakage complaint ticketing with an audit trail."""
from datetime import datetime, timezone
import streamlit as st
from database.db import fetch_all, fetch_one, execute_write
from services.auth import require_role
from services.validation import validate_complaint_input
from services.ui import table

ALLOWED_TRANSITIONS = {
    "Submitted": ["Acknowledged", "In Progress", "Rejected"],
    "Acknowledged": ["In Progress", "Resolved", "Rejected"],
    "In Progress": ["Resolved", "Rejected"],
    "Resolved": [],
    "Rejected": [],
}


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def generate_ref_code() -> str:
    row = fetch_one("SELECT COUNT(*) AS cnt FROM complaints;")
    seq = (row["cnt"] if row else 0) + 1
    return f"JAL-{datetime.now(timezone.utc).year}-{seq:04d}"


def render(user: dict):
    require_role(("resident", "admin"))
    st.header("Leakage and Water Issue Ticketing")
    if user["role"] == "resident":
        with st.form("new_complaint_form"):
            st.subheader("Submit New Water Complaint")
            category = st.selectbox("Issue Category", [
                "Pipe Leakage", "Tank Overflow", "Low Pressure",
                "Water Quality", "Other"])
            location = st.text_input(
                "Exact Location",
                placeholder="e.g., Block B Ground Floor Pump Shaft")
            description = st.text_area(
                "Issue Description",
                placeholder="Describe severity, duration, water loss")
            submitted = st.form_submit_button("Submit Complaint")
        if submitted:
            ok, err = validate_complaint_input(
                category, location, description)
            if not ok:
                st.error(err)
            else:
                ref, now = generate_ref_code(), _now()
                cid = execute_write(
                    """INSERT INTO complaints (ref_code, society_id,
                         user_id, category, location, description,
                         status, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, 'Submitted', ?);""",
                    (ref, user["society_id"], user["user_id"], category,
                     location.strip(), description.strip(), now))
                execute_write(
                    """INSERT INTO complaint_updates (complaint_id,
                         updated_by, new_status, note, updated_at)
                       VALUES (?, ?, 'Submitted',
                               'Complaint registered by resident.', ?);""",
                    (cid, user["user_id"], now))
                st.success(f"Complaint registered. Reference ID: {ref}")

    if user["role"] == "resident":
        st.subheader("My Complaints")
        where, params = "c.user_id = ?", (user["user_id"],)
    else:
        st.subheader("Society Complaint Records")
        where, params = "c.society_id = ?", (user["society_id"],)
    records = fetch_all(
        f"""SELECT c.complaint_id, c.ref_code, c.category, c.location,
                   c.status, c.created_at, u.flat_no
            FROM complaints c JOIN users u ON c.user_id = u.user_id
            WHERE {where} ORDER BY c.complaint_id DESC;""", params)
    if not records:
        st.info("No complaints have been recorded yet.")
        return
    table([{k: v for k, v in r.items() if k != "complaint_id"}
           for r in records])

    st.subheader("Ticket History (audit trail)")
    labels = {f"{r['ref_code']} - {r['status']}": r for r in records}
    pick = labels[st.selectbox("Select ticket", list(labels.keys()),
                               key="history_pick")]
    history = fetch_all(
        """SELECT cu.updated_at, cu.new_status, cu.note, u.full_name
           FROM complaint_updates cu JOIN users u ON cu.updated_by = u.user_id
           WHERE cu.complaint_id = ? ORDER BY cu.update_id;""",
        (pick["complaint_id"],))
    table(history)

    if user["role"] == "admin":
        st.subheader("Update Ticket Status")
        open_items = [r for r in records if ALLOWED_TRANSITIONS[r["status"]]]
        if not open_items:
            st.success("All tickets are closed.")
            return
        open_labels = {f"{r['ref_code']} - {r['status']}": r
                       for r in open_items}
        chosen = open_labels[st.selectbox(
            "Ticket to update", list(open_labels.keys()), key="update_pick")]
        with st.form("update_ticket_form"):
            new_status = st.selectbox(
                "New Status", ALLOWED_TRANSITIONS[chosen["status"]])
            note = st.text_input("Resolution / Audit Note")
            go = st.form_submit_button("Apply Update")
        if go:
            if len(note.strip()) < 3:
                st.error("An audit note is mandatory.")
            else:
                execute_write(
                    "UPDATE complaints SET status = ?"
                    " WHERE complaint_id = ?;",
                    (new_status, chosen["complaint_id"]))
                execute_write(
                    """INSERT INTO complaint_updates (complaint_id,
                         updated_by, new_status, note, updated_at)
                       VALUES (?, ?, ?, ?, ?);""",
                    (chosen["complaint_id"], user["user_id"],
                     new_status, note.strip(), _now()))
                st.success(f"{chosen['ref_code']} moved to {new_status}.")
                st.rerun()
