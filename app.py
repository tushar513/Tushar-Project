"""JalSathi entry point:  streamlit run app.py"""
from pathlib import Path
import streamlit as st
from database.db import init_database, seed_demo_data
from services.auth import hash_password, authenticate_user
from views import (resident_dashboard, admin_dashboard,
                   tank_management, consumption, complaints,
                   tanker_requests, society_admin)

st.set_page_config(page_title="JalSathi | Community Water Management",
                   page_icon="\U0001F4A7", layout="wide")
css = Path(__file__).parent / "assets" / "styles.css"
st.markdown(f"<style>{css.read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)

# Create the schema and the clearly labelled demo records on first launch
init_database()
seed_demo_data(hash_password)

if "user" not in st.session_state:
    st.session_state["user"] = None


def render_login():
    st.markdown(
        '<div class="jalsathi-banner"><h2>JalSathi - Smart Community Water '
        'Management</h2><p>Academic prototype | Role-based water monitoring, '
        'complaint tracking and tanker coordination</p></div>',
        unsafe_allow_html=True)
    left, right = st.columns([1, 1])
    with left:
        with st.form("login_form"):
            email = st.text_input("Email Address",
                                  placeholder="e.g., resident@jalsathi.demo")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In")
        if submitted:
            user = authenticate_user(email, password)
            if user:
                st.session_state["user"] = user
                st.rerun()
            else:
                st.error("Invalid email or password. Please verify "
                         "your credentials.")
    with right:
        st.info("**Demo accounts** (simulated data only)\n\n"
                "Administrator: `admin@jalsathi.demo` / `Admin@123`\n\n"
                "Resident: `resident@jalsathi.demo` / `Resident@123`")


ADMIN_PAGES = {
    "Admin Dashboard": admin_dashboard,
    "Tank Management": tank_management,
    "Consumption Logs": consumption,
    "Complaints Queue": complaints,
    "Tanker Coordination": tanker_requests,
    "Society Setup": society_admin,
}
RESIDENT_PAGES = {
    "Resident Dashboard": resident_dashboard,
    "Consumption Overview": consumption,
    "Report / Track Leaks": complaints,
    "Tanker Requests": tanker_requests,
}

user = st.session_state["user"]
if not user:
    render_login()
else:
    with st.sidebar:
        st.subheader("\U0001F4A7 JalSathi")
        st.caption(user["society_name"])
        st.write(f"**User:** {user['full_name']} ({user['flat_no']})")
        st.write(f"**Role:** {user['role'].capitalize()}")
        pages = ADMIN_PAGES if user["role"] == "admin" else RESIDENT_PAGES
        menu = st.radio("Navigation", list(pages.keys()))
        if st.button("Sign Out"):
            st.session_state["user"] = None
            st.rerun()
    pages[menu].render(user)
