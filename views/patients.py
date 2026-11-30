import logging
from contextlib import contextmanager
from datetime import datetime

import mysql.connector
import streamlit as st

from audit import log_view
from auth import can, current_user, require
from backup import export_patients
from patient_data import (
    add_patient,
    anonymize_patients,
    get_masked_patients,
    get_patients,
    update_patient,
)

# widget key: value of the empty field
ADD_FIELDS = {"add_name": "", "add_contact": "", "add_diagnosis": ""}
EDIT_FIELDS = {"edit_id": None, "edit_name": "", "edit_contact": "", "edit_diagnosis": ""}


@contextmanager
def handle_errors(message: str):
    """Show a readable message instead of a traceback, so the other sections keep working."""
    try:
        yield
    # ValueError / KeyError: bad or missing encryption key. Details go to the console only
    except (mysql.connector.Error, ValueError, KeyError):
        logging.exception(message)
        st.error(message)


def save_new(name, contact, diagnosis) -> str:
    return f"Added patient #{add_patient(current_user(), name, contact, diagnosis)}."


def save_changes(patient_id, name, contact, diagnosis) -> str:
    if patient_id is None:
        raise ValueError("Enter a patient ID.")
    if not update_patient(current_user(), patient_id, name, contact, diagnosis):
        raise ValueError(f"No patient with ID {patient_id}.")
    return f"Updated patient #{patient_id}."


def submit(result_key: str, fields: dict, save):
    """Button callback: the fields are cleared only after a successful save."""
    try:
        message = save(*(st.session_state[key] for key in fields))
    except ValueError as error:
        st.session_state[result_key] = (st.error, str(error))
    except (mysql.connector.Error, KeyError):
        logging.exception("Saving a patient failed")
        st.session_state[result_key] = (
            st.error,
            "Could not save because of a database or configuration error. "
            "Your entries are kept, please try again.",
        )
    else:
        st.session_state.update(fields)
        st.session_state[result_key] = (st.success, message)


def show_result(result_key: str):
    if result_key in st.session_state:
        show, message = st.session_state.pop(result_key)
        show(message)


def add_form():
    with st.form("add_patient"):
        st.text_input("Name", key="add_name")
        st.text_input("Contact", key="add_contact")
        st.text_input("Diagnosis", key="add_diagnosis")
        st.form_submit_button(
            "Add patient", on_click=submit, args=("add_result", ADD_FIELDS, save_new)
        )
    show_result("add_result")


def edit_form():
    # nothing is pre-filled: editing must not reveal the stored values
    with st.form("edit_patient"):
        st.number_input("Patient ID", min_value=1, step=1, value=None, key="edit_id")
        st.caption("Leave a field blank to keep its current value.")
        st.text_input("New name", key="edit_name")
        st.text_input("New contact", key="edit_contact")
        st.text_input("New diagnosis", key="edit_diagnosis")
        st.form_submit_button(
            "Save changes", on_click=submit, args=("edit_result", EDIT_FIELDS, save_changes)
        )
    show_result("edit_result")


require("view_masked", "edit_patients")
st.title("Patients")
user = current_user()

# logged before anything is shown: if logging fails, no data is displayed
try:
    seen = [kind for permission, kind in (("view_raw", "raw"), ("view_masked", "anonymized")) if can(permission)]
    log_view(user, f"Patients page ({' and '.join(seen) or 'no'} patient data)")
except mysql.connector.Error:
    logging.exception("Could not log the view")
    st.error("Could not record this visit in the audit log, so no patient data is shown.")
    st.stop()

# forms and button come before the tables so the tables show their result
if can("edit_patients"):
    forms_only = not can("view_masked")
    with st.expander("Add patient", expanded=forms_only):
        add_form()
    with st.expander("Edit patient", expanded=forms_only):
        edit_form()

if can("anonymize") and st.button("Anonymize Data"):
    with handle_errors("Could not anonymize the records. Check the database and the encryption key."):
        st.success(f"Anonymized {anonymize_patients(user)} patient record(s).")

if can("view_raw"):
    st.subheader("Raw data")
    with handle_errors("Could not load the raw records. Check the database and the encryption key."):
        st.dataframe(
            get_patients(user),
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
    with handle_errors("Could not load the anonymized records. Check the database."):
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

if can("backup"):
    st.subheader("Backup")
    # the file is only generated (and the export logged) when the button is clicked
    st.download_button(
        "Download patient backup (CSV)",
        data=lambda: export_patients(user),
        file_name=f"patients_backup_{datetime.now():%Y%m%d_%H%M%S}.csv",
        mime="text/csv",
        on_click="ignore",
    )
    st.caption("Names, contacts and diagnoses stay encrypted in the file.")
