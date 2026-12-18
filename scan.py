"""
views/scan.py
PII Scanner page: paste text, detect PAN / Aadhaar / phone / email / card etc.,
map each to a data type, then score the sharing context and show fixes.
Raw identifiers are never displayed: only masked values.
"""
import pandas as pd
import streamlit as st

from config import RECIPIENT_TYPES, PURPOSES, LOCATIONS, RETENTION_PERIODS, CONSENT_STATUS
from src.detection.pii_detector import detect, redact
from src.utils.schema import Scenario
from src.core.risk_engine import HybridRiskEngine
from src.core.recommender import recommend
from src.reports.pdf_report import build_report
from app.report_store import add_report
from app.ui_kit import icon, risk_badge, render_recommendations, INK, ACCENT

SAMPLE = ("Please verify my KYC. Aadhaar: 2341 2341 2346, PAN: ABCPE1234F, "
          "mobile +91 98765 43210, email priya.k@example.in. "
          "Card on file 4111 1111 1111 1111. Passport J8369854.")


@st.cache_resource
def get_engine():
    return HybridRiskEngine()


def render():
    engine = get_engine()

    st.markdown(f"<div style='display:flex; align-items:center; gap:0.6rem;'>"
                f"{icon('database', 26, INK)}<h1 style='margin:0;'>PII Scanner</h1></div>",
                unsafe_allow_html=True)
    st.markdown("<p class='muted'>Paste a message, form or document text. The system finds "
                "identifiers such as PAN and Aadhaar, then scores the risk of sharing it.</p>",
                unsafe_allow_html=True)

    if "scan_text" not in st.session_state:
        st.session_state.scan_text = ""
    if st.button("Load sample text"):
        st.session_state.scan_text = SAMPLE
    text = st.text_area("Text to scan", key="scan_text", height=140)

    c1, c2, c3 = st.columns(3)
    recipient = c1.selectbox("Recipient", RECIPIENT_TYPES)
    purpose = c2.selectbox("Purpose", PURPOSES)
    location = c3.selectbox("Jurisdiction", LOCATIONS)
    c4, c5 = st.columns(2)
    retention = c4.selectbox("Retention period", RETENTION_PERIODS)
    consent = c5.selectbox("Consent status", CONSENT_STATUS)

    if not st.button("Scan and assess", type="primary", use_container_width=True):
        return

    findings = detect(text)
    if not findings:
        st.info("No PAN, Aadhaar, passport, phone, email, card or similar identifiers were detected.")
        return

    st.markdown("<hr class='hr-thin'>", unsafe_allow_html=True)
    st.markdown("### Detected identifiers")
    st.dataframe(pd.DataFrame([{"Type": f.label, "Masked value": f.masked,
                                "Maps to data type": f.data_type} for f in findings]),
                 use_container_width=True, hide_index=True)
    redacted = redact(text, findings)
    st.markdown("**Redacted version (safe to share):**")
    st.code(redacted, language=None)
    st.download_button("Download Redacted TXT", data=redacted, file_name="redacted_text.txt",
                       mime="text/plain")

    results = []
    for dt in dict.fromkeys(f.data_type for f in findings):
        s = Scenario(dt, recipient, purpose, location, retention, consent)
        r = engine.assess(s)
        results.append((s, r))
    results.sort(key=lambda x: x[1]["final_score"], reverse=True)

    st.markdown("### Risk by data type")
    st.dataframe(pd.DataFrame([{"Data type": s.data_type, "Score": r["final_score"],
                                "Level": r["risk_level"]} for s, r in results]),
                 use_container_width=True, hide_index=True)

    worst_s, worst_r = results[0]
    st.markdown(f"Overall exposure is driven by **{worst_s.data_type}**.")
    st.markdown(risk_badge(worst_r["risk_level"]), unsafe_allow_html=True)
    rec = recommend(engine, worst_s, worst_r)
    render_recommendations(rec)

    add_report("PII scan", "PII Scanner - pasted text", worst_s, worst_r, findings, rec)
    st.write("")
    pdf_bytes = build_report(worst_s, worst_r, pii_findings=findings, recommendation=rec,
                             title="PII Scanner - Risk Report")
    st.download_button("Download PDF report", data=pdf_bytes,
                       file_name="text_scan_privacy_report.pdf",
                       mime="application/pdf", use_container_width=True)
