"""Activity logging. The logs table is append-only (grants in init_db.py, triggers in schema.sql)."""
import streamlit as st

from db import get_connection


def log_action(cursor, user: dict | None, action: str, details: str = ""):
    """Add a log row in the caller's transaction, so a change and its log commit together."""
    user = user or {}  # nobody is known for a login with an unknown username
    cursor.execute(
        "INSERT INTO logs (user_id, role, action, details) VALUES (%s, %s, %s, %s)",
        (user.get("user_id"), user.get("role"), action, details),
    )


def record(user: dict | None, action: str, details: str = ""):
    """Log something that is not part of another database change."""
    with get_connection() as conn:
        log_action(conn.cursor(), user, action, details)


def log_view(user: dict, what: str):
    """Log a view once per page visit, not on every Streamlit rerun."""
    if st.session_state.get("last_view") != what:
        record(user, "view", what)
        st.session_state["last_view"] = what


def get_logs(limit: int | None = 1000) -> list[dict]:
    """Newest first, all rows if limit is None. Callers must check the user's role."""
    # shortcut: the page shows the latest 1000 rows, add date filters or paging when that is too few
    query = (
        "SELECT l.log_id, l.timestamp, u.username, l.role, l.action, l.details "
        "FROM logs l LEFT JOIN users u USING (user_id) ORDER BY l.log_id DESC"
    )
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        if limit is None:
            cursor.execute(query)
        else:
            cursor.execute(query + " LIMIT %s", (limit,))
        return cursor.fetchall()
