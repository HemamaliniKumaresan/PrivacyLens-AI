"""
report_store.py
Keeps the inputs of the PDF reports generated during THIS browser session so the
Reports page can offer them for download again. Only masked/derived data is kept,
in session memory; nothing is written to disk.
"""
import datetime
from types import SimpleNamespace

import streamlit as st

MAX_REPORTS = 25


def add_report(kind, title, scenario, result, findings, rec,
               document_name=None, redaction=None):
    """kind: 'Assessment' | 'PII scan' | 'Document scan'. findings is None for scenario-only."""
    store = st.session_state.setdefault("reports", [])
    red = None
    if redaction is not None:       # keep only the light summary, not the redacted file bytes
        red = SimpleNamespace(filename=redaction.filename, count=redaction.count,
                              residual=redaction.residual)
    store.append({"kind": kind, "title": title, "scenario": scenario, "result": result,
                  "findings": findings, "rec": rec, "document_name": document_name,
                  "redaction": red, "time": datetime.datetime.now()})
    del store[:-MAX_REPORTS]


def list_reports():
    """Newest first."""
    return list(reversed(st.session_state.get("reports", [])))
