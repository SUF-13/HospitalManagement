"""Authentication and role-based access control (to be implemented)."""


def login(username: str, password: str):
    """Check credentials with security.verify_password and store the user in st.session_state."""
    raise NotImplementedError


def logout():
    raise NotImplementedError


def require_role(*roles: str):
    """Stop the page unless the logged-in user has one of the given roles."""
    raise NotImplementedError
