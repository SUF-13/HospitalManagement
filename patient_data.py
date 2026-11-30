"""The only way to read and write patients: encrypts, checks permissions, validates and logs."""
import re

from audit import log_action
from auth import allowed
from db import get_connection
from security import decrypt, encrypt, mask_contact, mask_diagnosis, mask_name

ENCRYPTED_FIELDS = ("name", "contact", "diagnosis")


def _authorize(user: dict, permission: str):
    # checked here too, so a mistake in a page cannot bypass the roles
    if not allowed(user, permission):
        raise PermissionError(f"This user may not perform '{permission}'")


def validate(field: str, value: str):
    """Raise ValueError if a non-blank, stripped value is not acceptable."""
    if field == "name" and (len(value) > 100 or not any(c.isalpha() for c in value)):
        raise ValueError("Name must contain letters and be at most 100 characters")
    if field == "contact" and not (
        re.fullmatch(r"[0-9+() -]{7,25}", value) and 7 <= len(re.sub(r"[^0-9]", "", value)) <= 15
    ):
        raise ValueError("Contact must be a phone number with 7 to 15 digits")
    if field == "diagnosis" and len(value) > 500:
        raise ValueError("Diagnosis must be at most 500 characters")


def add_patient(user: dict, name: str, contact: str, diagnosis: str) -> int:
    _authorize(user, "edit_patients")
    values = [value.strip() for value in (name, contact, diagnosis)]
    # checked here because an encrypted blank would still satisfy NOT NULL
    if not all(values):
        raise ValueError("Name, contact and diagnosis are required")
    for field, value in zip(ENCRYPTED_FIELDS, values):
        validate(field, value)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO patients (name, contact, diagnosis) VALUES (%s, %s, %s)",
            [encrypt(value) for value in values],
        )
        patient_id = cursor.lastrowid
        log_action(cursor, user, "add", f"patient #{patient_id}")
        return patient_id


def update_patient(
    user: dict, patient_id: int, name: str = "", contact: str = "", diagnosis: str = ""
) -> bool:
    """Change only the non-blank fields. Return False if there is no such patient."""
    _authorize(user, "edit_patients")
    changes = {
        field: value.strip()
        for field, value in zip(ENCRYPTED_FIELDS, (name, contact, diagnosis))
        if value.strip()
    }
    if not changes:
        raise ValueError("Enter at least one field to change")
    for field, value in changes.items():
        validate(field, value)
    # column names come from ENCRYPTED_FIELDS, never from user input
    assignments = ", ".join(f"{field} = %s" for field in changes)
    with get_connection() as conn:
        cursor = conn.cursor()
        # masks are cleared so they can never describe the old values
        cursor.execute(
            f"UPDATE patients SET {assignments}, anonymized_name = NULL, "
            "anonymized_contact = NULL, anonymized_diagnosis = NULL WHERE patient_id = %s",
            [*(encrypt(value) for value in changes.values()), patient_id],
        )
        # a new token always differs from the old one, so a matched row is always counted
        found = cursor.rowcount == 1
        if found:
            # field names only: the log must not hold personal data
            log_action(cursor, user, "update", f"patient #{patient_id}: {', '.join(changes)}")
        return found


def get_patients(user: dict) -> list[dict]:
    """Return DECRYPTED rows. Pages log the view with audit.log_view."""
    _authorize(user, "view_raw")
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM patients ORDER BY patient_id")
        rows = cursor.fetchall()
    for row in rows:
        for field in ENCRYPTED_FIELDS:
            row[field] = decrypt(row[field])
    return rows


def anonymize_patients(user: dict) -> int:
    """Recompute the masked columns of every patient, all or nothing. Return the patient count."""
    _authorize(user, "anonymize")
    with get_connection() as conn:
        cursor = conn.cursor()
        # FOR UPDATE: no row can change between reading it and saving its masks
        cursor.execute("SELECT patient_id, contact, diagnosis FROM patients FOR UPDATE")
        masks = [
            (
                mask_name(patient_id),
                mask_contact(decrypt(contact)),
                mask_diagnosis(decrypt(diagnosis)),
                patient_id,
            )
            for patient_id, contact, diagnosis in cursor.fetchall()
        ]
        if masks:
            cursor.executemany(
                "UPDATE patients SET anonymized_name = %s, anonymized_contact = %s, "
                "anonymized_diagnosis = %s WHERE patient_id = %s",
                masks,
            )
        log_action(cursor, user, "anonymize", f"{len(masks)} patient record(s)")
    return len(masks)


def get_masked_patients() -> list[dict]:
    """Return masked columns only. The encrypted columns are never read."""
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT patient_id, anonymized_name, anonymized_contact, anonymized_diagnosis, "
            "date_added FROM patients ORDER BY patient_id"
        )
        return cursor.fetchall()


if __name__ == "__main__":
    for field, good in [("name", "Ali Raza"), ("contact", "+92 (300) 555-4592"), ("diagnosis", "Asthma")]:
        validate(field, good)
    for field, bad in [
        ("name", "1234"),
        ("name", "a" * 101),
        ("contact", "123456"),
        ("contact", "1" * 16),
        ("contact", "0300-555abc4"),
        ("contact", "-------"),
        ("diagnosis", "a" * 501),
    ]:
        try:
            validate(field, bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {field} {bad!r}")
    print("patient_data.py self-check passed")
