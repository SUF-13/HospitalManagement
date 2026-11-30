"""Create the database, tables, app account, default users and sample patients. Safe to re-run.

Run from the project folder: python init_db.py
It asks for the MySQL root password (or reads MYSQL_ADMIN_PASSWORD).
Use --no-samples before restoring a backup, so sample patients do not take the old IDs.
"""
import argparse
import getpass
import os
import sys
from pathlib import Path

import streamlit as st

from auth import SYSTEM_USER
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

# everything the running app may do: no DELETE, DROP or ALTER, and logs cannot be changed
APP_GRANTS = {
    "users": "SELECT",
    "patients": "SELECT, INSERT, UPDATE",
    "logs": "SELECT, INSERT",
}


def main():
    parser = argparse.ArgumentParser(description="Set up the database.")
    parser.add_argument("--no-samples", action="store_true", help="do not add sample patients")
    options = parser.parse_args()
    app = st.secrets["mysql"]
    database = app["database"]
    if app["user"] == "root" or not app["password"]:
        sys.exit("In .streamlit/secrets.toml, [mysql] needs the app account (not root) and a password.")
    root_password = os.environ.get("MYSQL_ADMIN_PASSWORD") or getpass.getpass("MySQL root password: ")
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")

    with get_connection(user="root", password=root_password, database=None) as conn:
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

        # the account's host must match how the server sees this machine
        cursor.execute("SELECT SUBSTRING_INDEX(USER(), '@', -1)")
        account = (app["user"], cursor.fetchone()[0])
        cursor.execute("CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s", (*account, app["password"]))
        cursor.execute("ALTER USER %s@%s IDENTIFIED BY %s", (*account, app["password"]))
        for table, privileges in APP_GRANTS.items():
            cursor.execute(f"GRANT {privileges} ON `{database}`.`{table}` TO %s@%s", account)

        # IGNORE keeps existing users (and their passwords) untouched
        cursor.executemany(
            "INSERT IGNORE INTO users (username, password, role) VALUES (%s, %s, %s)",
            [(name, hash_password(password), role) for name, password, role in SEED_USERS],
        )

    # only into an empty table; reading it also fails loudly if the key does not match the data
    if not options.no_samples and not get_patients(SYSTEM_USER):
        for patient in SAMPLE_PATIENTS:
            add_patient(SYSTEM_USER, *patient)

    print(f"Database '{database}' is ready.")


if __name__ == "__main__":
    main()
