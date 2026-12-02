"""Minimal stand-in for Streamlit so the logic tests run without installing it.

Real Streamlit is used automatically when it is installed; this stub is only
loaded when `import streamlit` fails.
"""
import sys
from unittest.mock import MagicMock


def _col():
    c = MagicMock()
    c.button.return_value = False
    return c


def configure(st):
    """(Re)set every widget behaviour; called before each test."""
    st.session_state = {}
    st.columns.side_effect = lambda spec, *a, **k: [
        _col() for _ in range(spec if isinstance(spec, int) else len(spec))]
    st.tabs.side_effect = lambda labels: [MagicMock() for _ in labels]
    st.selectbox.side_effect = lambda label, options, *a, **k: options[0]
    st.radio.side_effect = lambda label, options, *a, **k: options[0]
    st.form_submit_button.return_value = False
    st.button.return_value = False
    st.stop.side_effect = SystemExit


_STUB = None


def install():
    global _STUB
    if _STUB is not None:
        return _STUB
    try:
        import streamlit  # noqa: F401
        return None
    except ImportError:
        pass
    st = MagicMock(name="streamlit")
    configure(st)
    sys.modules["streamlit"] = st
    _STUB = st
    return st
