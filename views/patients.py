import logging

import mysql.connector
import streamlit as st

from patient_data import anonymize_patients, get_masked_patients

st.title("Patients")

try:
    # not restricted yet: becomes admin-only with role-based access
    if st.button("Anonymize Data"):
        st.success(f"Anonymized {anonymize_patients()} patient record(s).")
    patients = get_masked_patients()
except (mysql.connector.Error, ValueError, KeyError):
    # ValueError / KeyError: bad or missing encryption key. Details go to the console only
    logging.exception("Patient data operation failed")
    st.error("Could not process patient data. Check the database and the encryption key.")
    st.stop()

if not patients:
    st.info("No patient records yet.")
else:
    if any(patient["anonymized_name"] is None for patient in patients):
        st.warning("Some records are not anonymized yet. Click 'Anonymize Data'.")
    st.dataframe(
        patients,
        hide_index=True,
        column_config={
            "patient_id": "ID",
            "anonymized_name": "Name",
            "anonymized_contact": "Contact",
            "anonymized_diagnosis": "Diagnosis category",
            "date_added": "Date added",
        },
    )

st.caption("Adding, editing and CSV export are not implemented yet.")
