"""Authentication and role-based access control."""
import logging

import mysql.connector
import streamlit as st

from audit import log_action, record
from db import get_connection
from security import hash_password, verify_password

PERMISSIONS = {
    "admin": {"view_raw", "view_masked", "anonymize", "edit_patients", "view_audit_log", "backup"},
    "doctor": {"view_masked"},
    "receptionist": {"edit_patients"},
    # used by init_db.py to add sample data, not a role anyone can log in with
    "system": {"view_raw", "edit_patients"},
}
SYSTEM_USER = {"user_id": None, "role": "system"}

# checked when the username is unknown, so both kinds of failure take the same time
_DUMMY_HASH = hash_password("dummy")


def authenticate(username: str, password: str) -> dict | None:
    """Check the credentials and log the attempt. Return the user, or None if they are wrong."""
    # shortcut: no lockout after failed attempts, add one before real use
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT user_id, username, password, role FROM users WHERE username = %s",
            (username.strip(),),
        )
        user = cursor.fetchone()
        stored = user.pop("password") if user else _DUMMY_HASH
        success = verify_password(password, stored) and user is not None
        if success:
            log_action(cursor, user, "login")
        else:
            # the typed username is not stored: it is sometimes a password typed in the wrong box
            log_action(cursor, user, "login_failed", "wrong password" if user else "unknown username")
    # only reached if the log row was committed
    return user if success else None


def login(username: str, password: str) -> bool:
    """Check the credentials and, if they are right, store the user in the session."""
    user = authenticate(username, password)
    if user:
        st.session_state["user"] = user
    return user is not None


def logout():
    try:
        record(current_user(), "logout")
    except mysql.connector.Error:
        logging.exception("Could not log the logout")
    finally:
        st.session_state.clear()  # signing out must work even if the database is down


def current_user() -> dict | None:
    return st.session_state.get("user")


def allowed(user: dict | None, permission: str) -> bool:
    return user is not None and permission in PERMISSIONS.get(user["role"], ())


def can(permission: str) -> bool:
    return allowed(current_user(), permission)


def authorize(user: dict | None, permission: str):
    """Check used by the data functions, so a mistake in a page cannot bypass the roles."""
    if not allowed(user, permission):
        raise PermissionError(f"This user may not perform '{permission}'")


def require(*permissions: str):
    """Stop the page unless the user has at least one of the permissions."""
    if not any(can(permission) for permission in permissions):
        st.error("You do not have access to this page.")
        st.stop()
