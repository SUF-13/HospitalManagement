"""Password hashing, patient data encryption, and masking (to be implemented)."""
import hashlib
import hmac
import os

import streamlit as st
from cryptography.fernet import Fernet, InvalidToken


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    return f"{salt.hex()}${_scrypt(password, salt).hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = (bytes.fromhex(part) for part in stored.split("$"))
    except ValueError:  # not a hash produced by hash_password
        return False
    return hmac.compare_digest(_scrypt(password, salt), digest)


def mask_name(patient_id: int) -> str:
    """e.g. ANON_1021"""
    raise NotImplementedError


def mask_contact(contact: str) -> str:
    """e.g. XXX-XXX-4592"""
    raise NotImplementedError


def _fernet() -> Fernet:
    return Fernet(st.secrets["security"]["fernet_key"])


def encrypt(text: str) -> str:
    return _fernet().encrypt(text.encode()).decode()


def decrypt(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as error:
        raise ValueError("Cannot decrypt: wrong key, or the value is plaintext or altered") from error


if __name__ == "__main__":
    hashed = hash_password("secret")
    assert verify_password("secret", hashed)
    assert not verify_password("wrong", hashed)
    assert hash_password("secret") != hashed, "salt must differ"
    assert not verify_password("secret", "secret"), "plaintext must be rejected"

    token = encrypt("Jane Doe")
    assert decrypt(token) == "Jane Doe"
    assert "Jane" not in token
    assert encrypt("Jane Doe") != token, "same text must give different tokens"
    tampered = token[:30] + ("A" if token[30] != "A" else "B") + token[31:]
    for bad in (tampered, "Jane Doe", ""):
        try:
            decrypt(bad)
        except ValueError:
            continue
        raise AssertionError(f"decrypt accepted {bad!r}")
    print("security.py self-check passed")
