"""Entry point: streamlit run app.py"""
import logging
import time
from datetime import datetime, timedelta

import mysql.connector
import streamlit as st

from auth import can, current_user, logout
from db import get_connection


@st.cache_resource
def server_state() -> dict:
    """Shared by all sessions; starts with the first page load after Streamlit starts."""
    return {"started": datetime.now(), "last_sync": None}


st.set_page_config(page_title="Hospital Management Dashboard", page_icon="🏥", layout="wide")

# only pages registered here can be opened, including by URL
user = current_user()
if user is None:
    pages = [st.Page("views/login.py", title="Login")]
else:
    pages = [st.Page("views/patients.py", title="Patients")]
    if can("view_audit_log"):
        pages.append(st.Page("views/audit_log.py", title="Integrity Audit Log"))
page = st.navigation(pages)

state = server_state()
try:
    begun = time.perf_counter()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchall()
    response_ms = (time.perf_counter() - begun) * 1000
    state["last_sync"] = datetime.now()
    connected = True
except (mysql.connector.Error, KeyError, FileNotFoundError):
    # details go to the server console only, not to the browser
    logging.exception("Database connection failed")
    connected = False

# the footer is written before the page runs, so it stays even if the page stops or fails
body = st.container()
st.divider()
uptime = timedelta(seconds=int((datetime.now() - state["started"]).total_seconds()))
last_sync = f"{state['last_sync']:%Y-%m-%d %H:%M:%S}" if state["last_sync"] else "never"
if connected:
    database_status = f"Last database sync: {last_sync} ({response_ms:.0f} ms)"
else:
    database_status = f"Database unavailable. Last successful sync: {last_sync}"
st.caption(f"System uptime: {uptime} · {database_status}")

with body:
    if not connected:
        st.error(
            "Cannot connect to the database. Check that MySQL is running, "
            "that .streamlit/secrets.toml is filled in and that init_db.py has been run."
        )
        st.button("Retry")  # any click reruns the script, which checks again
    else:
        st.sidebar.success("Database connected")
        if user:
            st.sidebar.write(f"Signed in as **{user['username']}** ({user['role']})")
            st.sidebar.button("Log out", on_click=logout)
        try:
            page.run()
        # last resort; st.stop and st.rerun are not Exceptions and pass through
        except Exception:
            logging.exception("Unhandled error on page %s", page.title)
            st.error("Something went wrong. Please try again; details are in the server log.")
