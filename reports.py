"""
views/reports.py  --  Reports
Lists the PDF risk reports generated during this browser session (assessments, PII scans,
document scans) so they can be downloaded again. Session-only: nothing is stored on disk.
"""
import streamlit as st

from app.report_store import list_reports
from app.ui_kit import icon, INK
from src.reports.pdf_report import build_report, DISCLAIMER


def render():
    st.markdown(f"<div style='display:flex; align-items:center; gap:0.6rem;'>"
                f"{icon('layers', 26, INK)}<h1 style='margin:0;'>Reports</h1></div>",
                unsafe_allow_html=True)
    st.markdown("<p class='muted'>PDF risk reports generated in this session. Reports contain masked "
                "values only, and are kept in memory until you close the tab.</p>",
                unsafe_allow_html=True)
    items = list_reports()
    if not items:
        st.info("No reports yet. Run an assessment or a scan, then come back here.")
        return
    for i, r in enumerate(items):
        res = r["result"]
        c1, c2 = st.columns([3, 1])
        c1.markdown(f"**{r['title']}**  \n"
                    f"<span class='muted'>{r['kind']} - {r['time']:%d %b %Y, %H:%M} - "
                    f"{res['risk_level']} ({res['final_score']}/100)</span>", unsafe_allow_html=True)
        pdf = build_report(r["scenario"], res, pii_findings=r["findings"], recommendation=r["rec"],
                           title=f"{r['kind']} - Risk Report", document_name=r["document_name"],
                           redaction=r["redaction"], generated_at=r["time"])
        c2.download_button("Download PDF", data=pdf, file_name=f"privacylens_report_{len(items)-i}.pdf",
                           mime="application/pdf", key=f"rep_dl_{i}", use_container_width=True)
    st.caption(DISCLAIMER)
