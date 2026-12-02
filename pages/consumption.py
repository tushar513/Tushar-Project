"""Volumetric consumption logging with daily and weekly charts."""
from datetime import date
import pandas as pd
import streamlit as st
from database.db import fetch_all, execute_write
from services.auth import require_role
from services.validation import validate_positive_volume
from services.ui import table


def render(user: dict):
    require_role(("resident", "admin"))
    st.header("Society Water Consumption Records")
    if user["role"] == "admin":
        with st.form("consumption_form"):
            log_date = st.date_input("Observation Date", value=date.today())
            litres = st.number_input("Recorded Consumption (Litres)",
                                     min_value=100.0, max_value=500000.0,
                                     value=12000.0, step=500.0)
            note = st.selectbox("Data Source", [
                "Simulated Daily Estimate", "Manual Sump Meter Log"])
            saved = st.form_submit_button("Record Consumption")
        if saved:
            ok, err = validate_positive_volume(
                litres, min_val=1.0, max_val=500000.0)
            if ok:
                execute_write(
                    """INSERT INTO consumption_logs (society_id, logged_by,
                         amount_litres, log_date, source_note)
                       VALUES (?, ?, ?, ?, ?);""",
                    (user["society_id"], user["user_id"], litres,
                     log_date.isoformat(), note))
                st.success(f"Logged {litres:,.0f} litres for "
                           f"{log_date.isoformat()}.")
            else:
                st.error(err)
    rows = fetch_all(
        """SELECT log_date, SUM(amount_litres) AS amount_litres,
                  MAX(source_note) AS source_note
           FROM consumption_logs WHERE society_id = ?
           GROUP BY log_date ORDER BY log_date ASC;""",
        (user["society_id"],))
    if not rows:
        st.info("No consumption has been logged yet.")
        return
    df = pd.DataFrame(rows)
    df["log_date"] = pd.to_datetime(df["log_date"])
    total = df["amount_litres"].sum()
    c1, c2, c3 = st.columns(3)
    c1.metric("Days recorded", len(df))
    c2.metric("Average per day", f"{df['amount_litres'].mean():,.0f} L")
    c3.metric("Total volume", f"{total:,.0f} L")
    view = st.radio("Chart view", ["Daily", "Weekly"], horizontal=True)
    if view == "Daily":
        st.line_chart(df.set_index("log_date")["amount_litres"])
    else:
        weekly = df.set_index("log_date")["amount_litres"].resample("W").sum()
        st.bar_chart(weekly)
    st.caption("Values are litres per day; entries marked 'Simulated' are "
               "illustrative classroom data, not meter readings.")
    show = df.copy()
    show["log_date"] = show["log_date"].dt.strftime("%Y-%m-%d")
    table(show)
