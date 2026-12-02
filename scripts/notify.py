import streamlit as st

# Toasts shown right before st.rerun() are cut off by the rerun:
# queue them in the session and display them on the next run instead.
TOAST_DURATION = 6  # seconds


def notify(message, icon=None):
    """Queue a toast to be displayed on the next run (survives st.rerun())."""
    st.session_state.setdefault("pending_toasts", []).append((message, icon))


def show_notifications():
    """Display and clear the queued toasts. Call once near the top of app.py."""
    for message, icon in st.session_state.pop("pending_toasts", []):
        st.toast(message, icon=icon, duration=TOAST_DURATION)
