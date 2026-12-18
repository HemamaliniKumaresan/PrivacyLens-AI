"""
views/document_scan.py  --  Document Privacy Scanner
Upload a PDF, DOCX, TXT or PNG/JPG/JPEG. The app finds personal identifiers (OCR is used
page by page for scanned pages and for images), scores the exposure of sharing the file in
the chosen context, shows a before/after redaction preview, and offers a REDACTED COPY in
the original format plus a PDF risk report.

Results are kept in st.session_state: Streamlit reruns the script when any download
button is clicked, and without this the results would vanish after the first download.
"""
import hashlib

import pandas as pd
import streamlit as st

from config import RECIPIENT_TYPES, PURPOSES, LOCATIONS, RETENTION_PERIODS, CONSENT_STATUS
from src.detection.doc_extract import (extract_document, ExtractionError, SUPPORTED_EXTENSIONS)
from src.detection.pii_detector import (detect_extended, guess_name, Finding, category_summary,
                                        SEVERITY_ICON, SEVERITY_ORDER)
from src.detection.redaction import redact_document, find_spans, preview_rows
from src.utils.schema import Scenario
from src.core.risk_engine import HybridRiskEngine
from src.core.recommender import recommend
from src.reports.pdf_report import build_report
from app.report_store import add_report
from app.ui_kit import (icon, render_recommendations, stat_item, category_cards,
                        exposure_panel, INK)

FILE_LABEL = {"pdf": "PDF", "docx": "DOCX", "txt": "TXT", "png": "PNG image",
              "jpg": "JPEG image", "jpeg": "JPEG image"}


@st.cache_resource
def get_engine():
    return HybridRiskEngine()


def _process(data: bytes, name: str):
    """Heavy, file-only work (OCR, detection, redaction, verification). Independent of the
    sharing-context selectors, so it is cached per file and not repeated on a re-scan."""
    doc = extract_document(data, name)
    validated, heuristic = detect_extended(doc.text)
    guess = guess_name(doc.text)
    if guess:
        heuristic.append(Finding("name_guess", "Name (best-effort guess)", "Name",
                                 "*" * len(guess), 0, 0))
    findings = validated + heuristic
    out = {"doc": doc, "validated": validated, "findings": findings,
           "spans": find_spans(doc.text, guess), "redaction": None}
    if findings:
        out["redaction"] = redact_document(data, name, doc)
    return out


def _assess(engine, findings, ctx):
    results = []
    for dt in dict.fromkeys(f.data_type for f in findings):
        s = Scenario(dt, *ctx)
        results.append((s, engine.assess(s)))
    results.sort(key=lambda x: x[1]["final_score"], reverse=True)
    return results


def _pages_label(doc):
    if doc.page_count:
        return str(doc.page_count)
    return "n/a" if doc.ext in ("txt", "docx") else "-"


def _why_risky(findings, cats, worst_r):
    top = cats[0]
    lines = [f"The document contains {len(findings)} personal identifier(s) in {len(cats)} "
             f"categor{'y' if len(cats) == 1 else 'ies'}; the most sensitive type found is "
             f"**{top[1]}**."]
    for r in worst_r["triggered_rules"]:
        lines.append(f"{r['explanation']} (+{r['points']} pts)")
    if not worst_r["triggered_rules"]:
        lines.append("No sharing-context risk factor was triggered, so the exposure comes mainly "
                     "from the identifiers themselves.")
    return lines


def _render_results(state):
    proc, ctx = state["proc"], state["ctx"]
    doc, findings, red = proc["doc"], proc["findings"], proc["redaction"]
    cats = category_summary(findings)
    results = state["results"]
    worst_s, worst_r = results[0]
    rec = state["rec"]

    st.markdown("<hr class='hr-thin'>", unsafe_allow_html=True)
    # 1-3: name, type, pages
    st.markdown(f"<div class='file-title'>{icon('layers', 22, INK)}"
                f"<span>{_escape(doc.filename)}</span></div>", unsafe_allow_html=True)
    st.markdown(f"""<div class="stat-strip">
        {stat_item(FILE_LABEL.get(doc.ext, doc.ext.upper()), "file type")}
        {stat_item(_pages_label(doc), "pages")}
        {stat_item(str(len(findings)), "personal identifiers")}
        {stat_item(str(len(cats)), "PII categories")}
    </div>""", unsafe_allow_html=True)
    if doc.ocr_pages and doc.ext == "pdf":
        st.caption(f"OCR was used on page(s) {', '.join(map(str, doc.ocr_pages))} (no selectable "
                   "text there); all other pages were read from their text layer.")
    elif doc.ext in ("png", "jpg", "jpeg"):
        st.caption("Text in this image was read with OCR, which can misread characters.")

    # 4-5: headline + category cards
    st.markdown(f"### {len(findings)} personal identifier{'s' if len(findings) != 1 else ''} detected")
    st.markdown(category_cards(cats), unsafe_allow_html=True)

    # 6-7: exposure and score
    st.markdown(exposure_panel(worst_r["risk_level"], worst_r["final_score"], worst_s.data_type),
                unsafe_allow_html=True)

    # 8: why
    st.markdown("**Why this document is risky**")
    for line in _why_risky(findings, cats, worst_r):
        st.markdown(f"- {line}")

    with st.expander("Detection details and risk by data type"):
        validated_ids = {id(f) for f in proc["validated"]}
        st.dataframe(pd.DataFrame([{
            "Type": f.label, "Masked value": f.masked, "Maps to data type": f.data_type,
            "Confidence": "Validated" if id(f) in validated_ids else "Heuristic (verify manually)"}
            for f in findings]), use_container_width=True, hide_index=True)
        st.dataframe(pd.DataFrame([{"Data type": s.data_type, "Score": r["final_score"],
                                    "Level": r["risk_level"]} for s, r in results]),
                     use_container_width=True, hide_index=True)

    # 9: recommended actions
    st.markdown("<hr class='hr-thin'>", unsafe_allow_html=True)
    st.info("Recommended first step: share the redacted copy below instead of the original.")
    render_recommendations(rec)

    # redaction preview
    st.markdown("<hr class='hr-thin'>", unsafe_allow_html=True)
    st.markdown("### Redaction preview")
    boxed = doc.ext in ("pdf", "png", "jpg", "jpeg")
    st.caption("PDFs and images: each identifier is covered by a solid black box (text underneath "
               "is removed)." if boxed else
               "TXT and DOCX: Aadhaar, PAN, card, passport and similar identifiers are replaced "
               "by a [TAG]; phone numbers keep only the last 4 digits; email keeps only the first "
               "letter and domain.")
    reveal = st.checkbox("Show original values in this preview", value=False,
                         key="doc_reveal_original",
                         help="Off by default so full identifiers are not displayed on screen.")
    rows = preview_rows(doc.text, proc["spans"], limit=8)
    st.dataframe(pd.DataFrame([{"Type": r["type"],
                                "Before": r["original"] if reveal else r["hidden"],
                                "After": r["boxed"] if boxed else r["text_redacted"]}
                               for r in rows]),
                 use_container_width=True, hide_index=True,
                 column_config={"Before": st.column_config.TextColumn(width="large"),
                                "After": st.column_config.TextColumn(width="large")})
    if len(proc["spans"]) > len(rows):
        st.caption(f"Showing {len(rows)} of {len(proc['spans'])} redactions.")

    # 10: downloads
    st.markdown("### Download")
    if red.residual == 0:
        st.success("Verified: the redacted copy was re-read and no detectable identifiers remain.")
    elif red.residual:
        st.warning(f"The redacted copy still contains {red.residual} possible identifier(s) "
                   "(OCR or formatting can hide text from the detector). Review it manually "
                   "before sharing.")
    n_doc_notes = len(doc.warnings)
    for note in red.notes[:n_doc_notes]:
        st.warning(note)
    for note in red.notes[n_doc_notes:]:
        st.caption(note)
    d1, d2 = st.columns(2)
    d1.download_button(red.button_label, data=red.data, file_name=red.filename,
                       mime=red.mime, use_container_width=True, type="primary")
    d2.download_button("Download PDF risk report", data=state["report_pdf"],
                       file_name="document_privacy_risk_report.pdf",
                       mime="application/pdf", use_container_width=True)


def _escape(s):
    from html import escape
    return escape(s)


def render():
    engine = get_engine()

    st.markdown(f"<div style='display:flex; align-items:center; gap:0.6rem;'>"
                f"{icon('layers', 26, INK)}<h1 style='margin:0;'>Document Privacy Scanner</h1></div>",
                unsafe_allow_html=True)
    st.markdown(
        "<p class='muted'>Upload a resume, form, scanned ID, bank statement extract or any other "
        "document. The scanner finds personal identifiers, estimates the privacy exposure of "
        "sharing it, and gives you a redacted copy in the same format. "
        f"Supported: {', '.join(sorted(e.upper() for e in SUPPORTED_EXTENSIONS))}.</p>",
        unsafe_allow_html=True)
    st.caption("Nothing is stored on disk; the file is processed in memory for this session. "
               "OCR on scans and photos can misread characters, so check redacted copies by eye.")

    file = st.file_uploader("Upload a document", type=sorted(SUPPORTED_EXTENSIONS))

    c1, c2, c3 = st.columns(3)
    recipient = c1.selectbox("Recipient (if you shared this document)", RECIPIENT_TYPES)
    purpose = c2.selectbox("Purpose", PURPOSES)
    location = c3.selectbox("Jurisdiction", LOCATIONS)
    c4, c5 = st.columns(2)
    retention = c4.selectbox("Retention period", RETENTION_PERIODS)
    consent = c5.selectbox("Consent status", CONSENT_STATUS)
    ctx = (recipient, purpose, location, retention, consent)

    if file is None:
        return
    data = file.getvalue()
    sig = hashlib.sha256(data).hexdigest()

    if st.button("Scan document", type="primary", use_container_width=True):
        cache = st.session_state.setdefault("doc_cache", {})
        if sig not in cache:
            with st.spinner("Reading the document... pages without a text layer are OCR'd one by one."):
                try:
                    cache.clear()                       # keep only the current file in memory
                    cache[sig] = _process(data, file.name)
                except ExtractionError as e:
                    st.error(str(e))
                    return
        proc = cache[sig]
        if not proc["findings"]:
            st.session_state["doc_scan"] = {"sig": sig, "ctx": ctx, "proc": proc, "results": None}
        else:
            results = _assess(engine, proc["findings"], ctx)
            worst_s, worst_r = results[0]
            rec = recommend(engine, worst_s, worst_r)
            title = f"Document Scan - {file.name}"
            pdf = build_report(worst_s, worst_r, pii_findings=proc["findings"], recommendation=rec,
                               title="Document Privacy Scan - Risk Report", document_name=file.name,
                               redaction=proc["redaction"])
            st.session_state["doc_scan"] = {"sig": sig, "ctx": ctx, "proc": proc, "results": results,
                                            "rec": rec, "report_pdf": pdf}
            add_report("Document scan", title, worst_s, worst_r, proc["findings"], rec,
                       document_name=file.name, redaction=proc["redaction"])

    state = st.session_state.get("doc_scan")
    if not state or state["sig"] != sig:
        return
    if state["ctx"] != ctx:
        st.info("The sharing context changed since this scan. Press **Scan document** again to "
                "refresh the risk score (the file is not re-read).")
    if state["results"] is None:
        doc = state["proc"]["doc"]
        st.markdown("<hr class='hr-thin'>", unsafe_allow_html=True)
        st.markdown(f"<div class='file-title'>{icon('layers', 22, INK)}"
                    f"<span>{_escape(doc.filename)}</span></div>", unsafe_allow_html=True)
        st.markdown(f"""<div class="stat-strip">
            {stat_item(FILE_LABEL.get(doc.ext, doc.ext.upper()), "file type")}
            {stat_item(_pages_label(doc), "pages")}
            {stat_item("0", "personal identifiers")}
        </div>""", unsafe_allow_html=True)
        if not doc.text.strip():
            st.warning("No readable text was found in this file.")
        else:
            st.success("No personal identifiers were detected. Detection is automated and can miss "
                       "items, so review the document before sharing.")
        for w in doc.warnings:
            st.warning(w)
        return
    _render_results(state)
