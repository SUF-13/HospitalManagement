"""Authentication and role-based access control."""
import streamlit as st

from db import get_connection
from security import hash_password, verify_password

PERMISSIONS = {
    "admin": {"view_raw", "view_masked", "anonymize", "edit_patients", "view_audit_log"},
    "doctor": {"view_masked"},
    "receptionist": {"edit_patients"},
}

# checked when the username is unknown, so both kinds of failure take the same time
_DUMMY_HASH = hash_password("dummy")


def login(username: str, password: str) -> bool:
    """Check the credentials and, if they are right, store the user in the session."""
    # shortcut: no lockout after failed attempts, add one before real use
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT user_id, username, password, role FROM users WHERE username = %s",
            (username.strip(),),
        )
        user = cursor.fetchone()
    stored = user.pop("password") if user else _DUMMY_HASH
    if not verify_password(password, stored) or user is None:
        return False
    st.session_state["user"] = user
    return True


def logout():
    st.session_state.clear()


def current_user() -> dict | None:
    return st.session_state.get("user")


def can(permission: str) -> bool:
    user = current_user()
    return user is not None and permission in PERMISSIONS.get(user["role"], ())


def require(*permissions: str):
    """Stop the page unless the user has at least one of the permissions."""
    if not any(can(permission) for permission in permissions):
        st.error("You do not have access to this page.")
        st.stop()
