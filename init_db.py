"""Create the database and tables, then add default users and sample patients. Safe to re-run.

Run from the project folder: python init_db.py
"""
from pathlib import Path

import streamlit as st

from db import get_connection
from patient_data import add_patient, get_patients
from security import hash_password

# Demo credentials from the project brief. Change them before any real use.
SEED_USERS = [
    ("admin", "admin123", "admin"),
    ("Dr. Bob", "doc123", "doctor"),
    ("Alice_recep", "rec123", "receptionist"),
]

# Fictional people
SAMPLE_PATIENTS = [
    ("Ali Raza", "0300-5554592", "Hypertension"),
    ("Sara Khan", "0321-5551187", "Type 2 diabetes"),
    ("John Smith", "0333-5557720", "Asthma"),
]


def main():
    database = st.secrets["mysql"]["database"]
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")

    with get_connection(use_database=False) as conn:
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET utf8mb4")
        cursor.execute(f"USE `{database}`")
        for statement in schema.split(";"):
            if statement.strip():
                cursor.execute(statement)
        # tables created before masking was added lack this column
        cursor.execute(
            "SELECT 1 FROM information_schema.columns WHERE table_schema = %s "
            "AND table_name = 'patients' AND column_name = 'anonymized_diagnosis'",
            (database,),
        )
        if not cursor.fetchall():
            cursor.execute(
                "ALTER TABLE patients ADD COLUMN anonymized_diagnosis VARCHAR(50) "
                "AFTER anonymized_contact"
            )
        # IGNORE keeps existing users (and their passwords) untouched
        cursor.executemany(
            "INSERT IGNORE INTO users (username, password, role) VALUES (%s, %s, %s)",
            [(name, hash_password(password), role) for name, password, role in SEED_USERS],
        )

    # only into an empty table; reading it also fails loudly if the key does not match the data
    if not get_patients():
        for patient in SAMPLE_PATIENTS:
            add_patient(*patient)

    print(f"Database '{database}' is ready.")


if __name__ == "__main__":
    main()
