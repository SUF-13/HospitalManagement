"""Password hashing, patient data encryption and masking."""
import hashlib
import hmac
import os
import re

import streamlit as st
from cryptography.fernet import Fernet, InvalidToken

# shortcut: short keyword list, use diagnosis codes (ICD-10) for real clinical data
DIAGNOSIS_CATEGORIES = {
    "Cardiovascular": ("hypertension", "cardiac", "heart disease", "heart failure", "angina", "stroke"),
    "Endocrine": ("diabet", "thyroid", "hypothyroid", "hyperthyroid"),
    "Respiratory": ("asthma", "pneumonia", "bronchitis", "copd"),
    "Neurological": ("migraine", "epilepsy", "parkinson"),
    "Musculoskeletal": ("arthritis", "osteoarthritis", "osteoporosis", "fracture"),
}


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
    """Pseudonym built from the ID only, so it reveals nothing about the name."""
    return f"ANON_{1000 + patient_id}"


def mask_contact(contact: str) -> str:
    digits = re.sub(r"\D", "", contact)
    # in a short number the last 4 digits would be most or all of it
    return "XXX-XXX-" + (digits[-4:] if len(digits) >= 7 else "XXXX")


def mask_diagnosis(diagnosis: str) -> str:
    for category, keywords in DIAGNOSIS_CATEGORIES.items():
        if re.search(rf"\b({'|'.join(keywords)})", diagnosis, re.IGNORECASE):
            return category
    return "Other"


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

    assert mask_name(21) == "ANON_1021"
    assert mask_contact("0300-5554592") == "XXX-XXX-4592"
    assert mask_contact("+92 (300) 555 4592") == "XXX-XXX-4592"
    for hidden in ("4592", "123456", "jane@example.com", ""):
        assert mask_contact(hidden) == "XXX-XXX-XXXX", hidden
    assert mask_diagnosis("Type 2 Diabetes") == "Endocrine"
    assert mask_diagnosis("Chronic asthma") == "Respiratory"
    assert mask_diagnosis("Heartburn") == "Other"
    assert mask_diagnosis("Heatstroke") == "Other"
    print("security.py self-check passed")
