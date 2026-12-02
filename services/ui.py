"""Small UI helpers shared by all pages (badges and a version-safe table)."""
import streamlit as st

BADGE = {"Normal": "normal", "Low": "low", "Critical": "crit"}


def badge(status: str) -> str:
    """HTML status badge (CSS classes live in assets/styles.css)."""
    return f'<span class="jalsathi-badge-{BADGE.get(status, "normal")}">{status}</span>'


def table(data):
    """Show a table across the page width on old and new Streamlit versions."""
    try:
        st.dataframe(data, use_container_width=True, hide_index=True)
    except TypeError:          # newest releases replaced the argument
        st.dataframe(data, width="stretch", hide_index=True)
