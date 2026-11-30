from contextlib import contextmanager

import mysql.connector
import streamlit as st


@contextmanager
def get_connection(**overrides):
    """Yield a MySQL connection. Commits on success; an error leaves nothing committed.

    Uses the app account from secrets.toml unless overridden (init_db.py connects as root).
    """
    config = {**st.secrets["mysql"], **overrides}
    conn = mysql.connector.connect(connection_timeout=5, **config)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()  # closing discards any uncommitted transaction
