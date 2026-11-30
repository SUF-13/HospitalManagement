import logging

import mysql.connector
import streamlit as st

from audit import get_logs, log_view
from auth import current_user, require

require("view_audit_log")
st.title("Integrity Audit Log")
st.button("Refresh")  # any click reruns the page and reloads the log

try:
    log_view(current_user(), "Integrity Audit Log")
    logs = get_logs()
except mysql.connector.Error:
    logging.exception("Could not read the audit log")
    st.error("Could not load the audit log. Check the database.")
else:
    st.dataframe(
        logs,
        hide_index=True,
        column_config={
            "log_id": "ID",
            "timestamp": "Time",
            "username": "User",
            "role": "Role",
            "action": "Action",
            "details": "Details",
        },
    )
    st.caption("Newest first, latest 1000 entries. Entries cannot be edited or deleted.")
