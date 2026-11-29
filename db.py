from contextlib import contextmanager

import mysql.connector
import streamlit as st


@contextmanager
def get_connection(use_database=True):
    """Yield a MySQL connection. Commits on success; an error leaves nothing committed."""
    config = dict(st.secrets["mysql"])
    if not use_database:
        del config["database"]
    conn = mysql.connector.connect(connection_timeout=5, **config)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()  # closing discards any uncommitted transaction
