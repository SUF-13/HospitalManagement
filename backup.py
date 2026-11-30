"""Backups (admin only): CSV exports, and restoring patients from a backup.

Restore from the project folder: python backup.py <patients_backup.csv>
"""
import csv
import getpass
import io
import sys
from datetime import datetime
from pathlib import Path

import mysql.connector

from audit import get_logs, log_action, record
from auth import allowed, authenticate, authorize
from db import get_connection
from security import decrypt

# the masked columns are exported but not restored: they are recomputed by "Anonymize Data"
RESTORE_COLUMNS = ("patient_id", "name", "contact", "diagnosis", "date_added")


def _to_csv(columns, rows) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(columns)
    writer.writerows(rows)
    return buffer.getvalue()


def export_patients(user: dict) -> str:
    """Every column as stored, so name, contact and diagnosis stay encrypted in the file."""
    authorize(user, "backup")
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM patients ORDER BY patient_id")
        columns, rows = cursor.column_names, cursor.fetchall()
        # no file is returned unless this log row is committed
        log_action(cursor, user, "export", f"patient backup: {len(rows)} record(s)")
    return _to_csv(columns, rows)


def export_logs(user: dict) -> str:
    """The whole audit log, including the entry for this export."""
    authorize(user, "backup")
    record(user, "export", "audit log")
    rows = get_logs(limit=None)
    return _to_csv(rows[0].keys(), [row.values() for row in rows])


def _parse_backup(text: str) -> list[tuple]:
    """Return the rows to restore, or raise ValueError if anything in the file is wrong."""
    reader = csv.DictReader(io.StringIO(text))
    if not set(RESTORE_COLUMNS) <= set(reader.fieldnames or ()):
        raise ValueError("This is not a patient backup file")
    rows = []
    for line in reader:
        try:
            patient_id, name, contact, diagnosis, date_added = (line[c] for c in RESTORE_COLUMNS)
            if int(patient_id) < 1:
                raise ValueError("patient_id must be positive")
            for token in (name, contact, diagnosis):
                decrypt(token)  # proves the value is unaltered and was made with our key
            rows.append((int(patient_id), name, contact, diagnosis, datetime.fromisoformat(date_added)))
        # TypeError / AttributeError: a short line leaves values as None
        except (ValueError, TypeError, AttributeError) as error:
            raise ValueError(f"Line {reader.line_num}: {error}") from error
    return rows


def restore_patients(user: dict, text: str) -> tuple[int, list[int]]:
    """Add the missing patients. Return (number added, IDs kept as they are although they differ)."""
    authorize(user, "backup")
    rows = _parse_backup(text)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT patient_id, name, contact, diagnosis FROM patients")
        stored = {row[0]: tuple(row[1:]) for row in cursor.fetchall()}
        missing = [row for row in rows if row[0] not in stored]
        differing = [row[0] for row in rows if row[0] in stored and stored[row[0]] != row[1:4]]
        if missing:
            cursor.executemany(
                "INSERT INTO patients (patient_id, name, contact, diagnosis, date_added) "
                "VALUES (%s, %s, %s, %s, %s)",
                missing,
            )
        log_action(
            cursor,
            user,
            "restore",
            f"{len(missing)} patient record(s) added, {len(differing)} differing record(s) kept",
        )
    return len(missing), differing


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python backup.py <patients_backup.csv>")
    try:
        text = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
        user = authenticate(input("Admin username: "), getpass.getpass("Password: "))
        if not allowed(user, "backup"):
            sys.exit("Nothing was restored: an admin login is required.")
        added, differing = restore_patients(user, text)
    except (OSError, ValueError, csv.Error, mysql.connector.Error) as error:
        sys.exit(f"Nothing was restored: {error}")
    print(f"Restored {added} patient record(s).")
    if differing:
        print(f"Kept the database version of these IDs, which differ from the backup: {differing}")
    if added:
        print("Click 'Anonymize Data' in the dashboard to mask the restored records.")


if __name__ == "__main__":
    main()
