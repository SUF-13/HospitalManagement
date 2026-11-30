"""The only way to read and write patients, so personal data is always stored encrypted."""
from db import get_connection
from security import decrypt, encrypt, mask_contact, mask_diagnosis, mask_name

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


def anonymize_patients() -> int:
    """Recompute the masked columns of every patient, all or nothing. Return the patient count."""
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
