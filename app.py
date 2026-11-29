"""Entry point: streamlit run app.py"""
import logging

import mysql.connector
import streamlit as st

from db import get_connection

st.set_page_config(page_title="Hospital Management Dashboard", page_icon="🏥", layout="wide")

# Every page is visible to everyone until login and RBAC are implemented.
page = st.navigation(
    [
        st.Page("views/login.py", title="Login", default=True),
        st.Page("views/patients.py", title="Patients"),
        st.Page("views/audit_log.py", title="Integrity Audit Log"),
    ]
)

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
page.run()

st.divider()
st.caption("System uptime / last synchronization: not implemented yet")
