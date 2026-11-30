from contextlib import contextmanager

import mysql.connector
import streamlit as st

# a slow or stuck database must end in an error, not in a hanging dashboard (seconds)
TIMEOUTS = {
    "connection_timeout": 5,
    "read_timeout": 15,
    "write_timeout": 15,
    "init_command": "SET SESSION innodb_lock_wait_timeout = 5",
}


@contextmanager
def get_connection(**overrides):
    """Yield a MySQL connection. Commits on success; an error leaves nothing committed.

    Uses the app account from secrets.toml unless overridden (init_db.py connects as root).
    """
    config = {**TIMEOUTS, **st.secrets["mysql"], **overrides}
    # shortcut: one new connection per operation, add pooling if many users make this slow
    conn = mysql.connector.connect(**config)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()  # closing discards any uncommitted transaction
