"""
streamlit_app.py
Entry point for the multi-page app. Uses st.navigation (Streamlit >= 1.36) to register
pages as plain Python functions (app/views/*.py). There is no login: the app opens
directly on the Dashboard.

Run from the project root:
    streamlit run app/streamlit_app.py
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
from app.ui_kit import load_css, sidebar_brand
from app.views import home, assessment, history, about, scan, document_scan, reports

st.set_page_config(
    page_title="PrivacyLens AI — Privacy Risk Assessment",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)
load_css()

home_page = st.Page(home.render, title="Dashboard", icon="🏠", url_path="dashboard", default=True)
assessment_page = st.Page(assessment.render, title="Assess Privacy Risk", icon="🔍", url_path="assess")
doc_scan_page = st.Page(document_scan.render, title="Document Privacy Scanner", icon="📎", url_path="document-scanner")
scan_page = st.Page(scan.render, title="PII Scanner", icon="🛡️", url_path="pii-scanner")
history_page = st.Page(history.render, title="Risk History", icon="📊", url_path="history")
reports_page = st.Page(reports.render, title="Reports", icon="📄", url_path="reports")
about_page = st.Page(about.render, title="About", icon="ℹ️", url_path="about")

# Pages call st.switch_page(...) on each other through these references.
st.session_state["_page_assessment"] = assessment_page
st.session_state["_page_about"] = about_page

nav = st.navigation([home_page, assessment_page, doc_scan_page, scan_page,
                     history_page, reports_page, about_page], position="sidebar")
sidebar_brand()
nav.run()
