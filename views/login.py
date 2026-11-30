import logging

import mysql.connector
import streamlit as st

from auth import login

st.title("Login")

with st.form("login"):
    username = st.text_input("Username", max_chars=50)
    password = st.text_input("Password", type="password", max_chars=128)
    submitted = st.form_submit_button("Log in")

if submitted and not (username.strip() and password):
    st.warning("Enter your username and password.")
elif submitted:
    try:
        success = login(username, password)
    except mysql.connector.Error:
        logging.exception("Login failed because of a database error")
        st.error("Login is unavailable because of a database error. Please try again.")
    else:
        if success:
            st.rerun()  # rebuilds the navigation for the user's role
        st.error("Invalid username or password.")
