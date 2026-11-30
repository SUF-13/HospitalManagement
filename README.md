# Hospital Management Dashboard

Privacy-centric hospital dashboard built with Streamlit, Python and MySQL.

## Setup (PowerShell, from the project folder)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml   # only if it does not exist
```

Fill in the MySQL password and the Fernet key in `.streamlit\secrets.toml` (not in the `.example`
file, which is meant to be shared), then:

```powershell
python init_db.py
streamlit run app.py
```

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

The **Anonymize Data** button on the Patients page fills the masked columns, and the page shows only
those:

| Data | Masked form |
|---|---|
| Name | `ANON_<1000 + patient ID>` |
| Contact | `XXX-XXX-` plus the last 4 digits; fully hidden if fewer than 7 digits |
| Diagnosis | Category from a keyword list in `security.py`, otherwise `Other` |

Masked data is pseudonymised, not anonymous, so it is still personal data under GDPR.
After pulling schema changes, run `python init_db.py` again.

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
| `views/` | Dashboard pages |

## Status

- [x] Project skeleton, database schema, default users
- Confidentiality
  - [x] Encrypt personal data
  - [x] Mask names, contacts, diagnoses
  - [ ] Role-based access (admin, doctor, receptionist)
  - [ ] Login page
- Integrity
  - [ ] Activity logs
  - [ ] Prevent unauthorized changes
  - [ ] Integrity Audit Log (admin only)
- Availability
  - [ ] Error handling for failed logins and database errors (only the startup connection check exists)
  - [ ] CSV backup/export
  - [ ] Uptime / last sync footer
