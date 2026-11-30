"""Entry point: streamlit run app.py"""
import logging

import mysql.connector
import streamlit as st

from auth import can, current_user, logout
from db import get_connection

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

try:
    with get_connection():
        pass
except (mysql.connector.Error, KeyError, FileNotFoundError):
    # details go to the server console only, not to the browser
    logging.exception("Database connection failed")
    st.error(
        "Cannot connect to the database. Check that MySQL is running, "
        "that .streamlit/secrets.toml is filled in and that init_db.py has been run."
    )
    st.stop()

st.sidebar.success("Database connected")
if user:
    st.sidebar.write(f"Signed in as **{user['username']}** ({user['role']})")
    st.sidebar.button("Log out", on_click=logout)
page.run()

st.divider()
st.caption("System uptime / last synchronization: not implemented yet")
