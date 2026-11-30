import logging

import mysql.connector
import streamlit as st

from audit import log_view
from auth import can, current_user, require
from patient_data import (
    add_patient,
    anonymize_patients,
    get_masked_patients,
    get_patients,
    update_patient,
)


def add_form():
    with st.form("add_patient", clear_on_submit=True):
        name = st.text_input("Name")
        contact = st.text_input("Contact")
        diagnosis = st.text_input("Diagnosis")
        submitted = st.form_submit_button("Add patient")
    if submitted:
        try:
            patient_id = add_patient(current_user(), name, contact, diagnosis)
        except ValueError as error:
            st.error(str(error))
        else:
            st.success(f"Added patient #{patient_id}.")


def edit_form():
    # nothing is pre-filled: editing must not reveal the stored values
    with st.form("edit_patient", clear_on_submit=True):
        patient_id = st.number_input("Patient ID", min_value=1, step=1, value=None)
        st.caption("Leave a field blank to keep its current value.")
        name = st.text_input("New name")
        contact = st.text_input("New contact")
        diagnosis = st.text_input("New diagnosis")
        submitted = st.form_submit_button("Save changes")
    if submitted:
        if patient_id is None:
            st.error("Enter a patient ID.")
            return
        try:
            found = update_patient(current_user(), patient_id, name, contact, diagnosis)
        except ValueError as error:
            st.error(str(error))
        else:
            if found:
                st.success(f"Updated patient #{patient_id}.")
            else:
                st.error(f"No patient with ID {patient_id}.")


require("view_masked", "edit_patients")
st.title("Patients")

try:
    # logged before anything is shown: if logging fails, no data is displayed
    seen = [kind for permission, kind in (("view_raw", "raw"), ("view_masked", "anonymized")) if can(permission)]
    log_view(current_user(), f"Patients page ({' and '.join(seen) or 'no'} patient data)")

    # forms and button come before the tables so the tables show their result
    if can("edit_patients"):
        forms_only = not can("view_masked")
        with st.expander("Add patient", expanded=forms_only):
            add_form()
        with st.expander("Edit patient", expanded=forms_only):
            edit_form()

    if can("anonymize") and st.button("Anonymize Data"):
        st.success(f"Anonymized {anonymize_patients(current_user())} patient record(s).")

    if can("view_raw"):
        st.subheader("Raw data")
        st.dataframe(
            get_patients(current_user()),
            hide_index=True,
            column_order=["patient_id", "name", "contact", "diagnosis", "date_added"],
            column_config={
                "patient_id": "ID",
                "name": "Name",
                "contact": "Contact",
                "diagnosis": "Diagnosis",
                "date_added": "Date added",
            },
        )

    if can("view_masked"):
        st.subheader("Anonymized data")
        patients = get_masked_patients()
        if not patients:
            st.info("No patient records yet.")
        else:
            if any(patient["anonymized_name"] is None for patient in patients):
                st.warning(
                    "Some records are not anonymized yet. "
                    + ("Click 'Anonymize Data'." if can("anonymize") else "Ask an admin to anonymize them.")
                )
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
except (mysql.connector.Error, ValueError, KeyError):
    # ValueError / KeyError: bad or missing encryption key. Details go to the console only
    logging.exception("Patient data operation failed")
    st.error("Could not process patient data. Check the database and the encryption key.")
