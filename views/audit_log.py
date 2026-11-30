import streamlit as st

from auth import require

require("view_audit_log")
st.title("Integrity Audit Log")
st.info("Not implemented yet: log view and export.")
