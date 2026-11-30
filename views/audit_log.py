import logging
from datetime import datetime

import mysql.connector
import streamlit as st

from audit import get_logs, log_view
from auth import current_user, require
from backup import export_logs

require("view_audit_log")
st.title("Integrity Audit Log")
st.button("Refresh")  # any click reruns the page and reloads the log
user = current_user()

try:
    log_view(user, "Integrity Audit Log")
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
    # the file is only generated (and the export logged) when the button is clicked
    st.download_button(
        "Download audit log (CSV)",
        data=lambda: export_logs(user),
        file_name=f"audit_log_{datetime.now():%Y%m%d_%H%M%S}.csv",
        mime="text/csv",
        on_click="ignore",
    )
