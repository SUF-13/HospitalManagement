# Hospital Management Dashboard

Privacy-centric hospital dashboard built with Streamlit, Python and MySQL.

## Setup (PowerShell, from the project folder)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml   # only if it does not exist
```

In `.streamlit\secrets.toml` (not in the `.example` file, which is meant to be shared), choose a
password for the `hospital_app` account and add the Fernet key. Then:

```powershell
python init_db.py      # asks for the MySQL root password
streamlit run app.py
```

`init_db.py` uses root to create the database, tables and the `hospital_app` account. The root
password is not stored; the app connects only as `hospital_app`.

Keep the Fernet key safe: data encrypted with it cannot be recovered without it.

## Default users

| Username | Password | Role |
|---|---|---|
| admin | admin123 | admin |
| Dr. Bob | doc123 | doctor |
| Alice_recep | rec123 | receptionist |

Passwords are stored as salted scrypt hashes.

## Data protection

Patient name, contact and diagnosis are encrypted with Fernet before they are written to MySQL.
All patient reads and writes go through `patient_data.py`. Encrypted columns cannot be searched
or sorted in SQL.

The **Anonymize Data** button on the Patients page fills the masked columns:

| Data | Masked form |
|---|---|
| Name | `ANON_<1000 + patient ID>` |
| Contact | `XXX-XXX-` plus the last 4 digits; fully hidden if fewer than 7 digits |
| Diagnosis | Category from a keyword list in `security.py`, otherwise `Other` |

Masked data is pseudonymised, not anonymous, so it is still personal data under GDPR.
After pulling schema changes, run `python init_db.py` again.

## Roles

Users must log in. What they see depends on their role (`PERMISSIONS` in `auth.py`):

| Capability | Admin | Doctor | Receptionist |
|---|:-:|:-:|:-:|
| View raw patient data | yes | no | no |
| View anonymized data | yes | yes | no |
| Anonymize Data | yes | no | no |
| Add / edit patients | yes | no | yes |
| Integrity Audit Log page | yes | no | no |

Editing is done by patient ID without showing the stored values, and clears that record's masks until
an admin anonymizes again. Refreshing the browser logs you out. Only admins can download backups.

## Audit log and integrity

Logged actions: `login`, `login_failed`, `logout`, `view` (once per page visit), `add`, `update`,
`anonymize`, `export` and `restore`, each with user, role and time. Patient values are never written
to the log. A change and its log row are saved in one transaction, so neither happens without the
other. Admins read the log on the Integrity Audit Log page.

| Protection | Effect |
|---|---|
| `hospital_app` account | Can only read users; read, add and edit patients; read and add logs |
| Triggers on `logs` | Updates and deletes are rejected, even for root |
| `patient_data.py` | Checks the user's role and validates input before saving |

Limits: root can still drop the triggers or the table. Downloads from the table toolbar and closed
browser tabs are not logged.

## Backup and recovery

Admins can download:

| Button | Page | File contents |
|---|---|---|
| Download patient backup (CSV) | Patients | All patient columns as stored; name, contact and diagnosis stay encrypted |
| Download audit log (CSV) | Integrity Audit Log | The whole log, for review (it cannot be restored) |

Restore patients (asks for an admin login):

```powershell
python backup.py patients_backup.csv
```

Only patients whose ID is missing are added; existing records are never overwritten. The whole file
is rejected if any row is malformed or cannot be decrypted. Restored records need **Anonymize Data**
again.

If the whole database is lost:

```powershell
python init_db.py --no-samples
python backup.py patients_backup.csv
```

Backups are manual, and useless without the Fernet key: keep a copy of the key apart from them.
Users are recreated by `init_db.py` with the default passwords.

## Availability

- Database calls give up after a few seconds (limits in `db.py`) instead of hanging.
- Errors show a readable message, and details go to the server console. A failed save keeps what was typed.
- The footer shows uptime (from the first page load after Streamlit starts) and the last database sync.
  It refreshes on each interaction.

## Layout

| File | Purpose |
|---|---|
| `app.py` | Entry point, navigation, database check, footer |
| `db.py` | MySQL connection |
| `schema.sql`, `init_db.py` | Tables, default users, sample patients |
| `security.py` | Password hashing, masking and encryption |
| `patient_data.py` | Encrypted patient reads and writes |
| `auth.py` | Login and role checks |
| `audit.py` | Activity logging |
| `backup.py` | CSV exports and restore |
| `views/` | Dashboard pages |

## Status

- [x] Project skeleton, database schema, default users
- Confidentiality
  - [x] Encrypt personal data
  - [x] Mask names, contacts, diagnoses
  - [x] Role-based access (admin, doctor, receptionist)
  - [x] Login page
- Integrity
  - [x] Activity logs
  - [x] Prevent unauthorized changes
  - [x] Integrity Audit Log (admin only)
- Availability
  - [x] Responsive dashboard and database (timeouts)
  - [x] Error handling for failed logins and database errors
  - [x] CSV backup/export
  - [x] Uptime / last sync footer
