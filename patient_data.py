"""The only way to read and write patients, so personal data is always stored encrypted."""
from db import get_connection
from security import decrypt, encrypt

ENCRYPTED_FIELDS = ("name", "contact", "diagnosis")


def add_patient(name: str, contact: str, diagnosis: str) -> int:
    values = [value.strip() for value in (name, contact, diagnosis)]
    # checked here because an encrypted blank would still satisfy NOT NULL
    if not all(values):
        raise ValueError("Name, contact and diagnosis are required")
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO patients (name, contact, diagnosis) VALUES (%s, %s, %s)",
            [encrypt(value) for value in values],
        )
        return cursor.lastrowid


def get_patients() -> list[dict]:
    """Return DECRYPTED rows. Callers must check the user's role before showing them."""
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM patients ORDER BY patient_id")
        rows = cursor.fetchall()
    for row in rows:
        for field in ENCRYPTED_FIELDS:
            row[field] = decrypt(row[field])
    return rows
