"""
pdf_report.py
Builds the downloadable PDF risk report for one assessment: product and project title,
assessment time, document name (for document scans), detected PII categories, context,
ML / rule-based / final scores, risk level, explanation, risk factors, recommended
actions, a redaction recommendation, and a before/after score when a safer alternative
was computed. Detected identifiers appear MASKED only; raw values are never printed.
"""
import io
import datetime
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, HRFlowable, KeepTogether)

from config import ML_WEIGHT, RULE_WEIGHT
from src.detection.pii_detector import category_summary

PRODUCT = "PrivacyLens AI"
PROJECT_TITLE = "A Hybrid AI Framework for Context-Aware Personal Data Privacy Risk Assessment"
DISCLAIMER = ("This report provides a research-oriented privacy risk assessment and does not "
              "constitute legal advice or a legal compliance determination.")

INK = colors.HexColor("#101B2E")
ACCENT = colors.HexColor("#158577")
LINE = colors.HexColor("#E1E5EA")
MUTED = colors.HexColor("#5B6B7A")
RISK_COLORS = {"High": colors.HexColor("#C4453D"), "Medium": colors.HexColor("#C98A1B"),
               "Low": colors.HexColor("#2F8F5B")}


def _styles():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle("Brand", parent=s["Title"], textColor=INK, fontSize=22, spaceAfter=2, alignment=0))
    s.add(ParagraphStyle("Project", parent=s["Normal"], fontSize=9.5, textColor=MUTED, leading=13))
    s.add(ParagraphStyle("ReportTitle", parent=s["Heading2"], textColor=ACCENT, fontSize=14, spaceBefore=10, spaceAfter=2))
    s.add(ParagraphStyle("H2c", parent=s["Heading2"], textColor=INK, fontSize=12.5, spaceBefore=8, spaceAfter=4))
    s.add(ParagraphStyle("Body", parent=s["Normal"], fontSize=10, leading=14))
    s.add(ParagraphStyle("Muted", parent=s["Normal"], fontSize=8.5, leading=12, textColor=MUTED))
    s.add(ParagraphStyle("Disclaimer", parent=s["Normal"], fontSize=9, leading=13, textColor=INK,
                         borderColor=LINE, borderWidth=0.8, borderPadding=7, backColor=colors.HexColor("#F6F7F9")))
    return s


def _p(text, style):
    """Escape dynamic text so characters like < or & cannot break reportlab's markup parser."""
    return Paragraph(escape(str(text)).replace("\u2022", "&bull;"), style)


def _kv_table(rows):
    t = Table([[_cell(k, True), _cell(v)] for k, v in rows], colWidths=[46 * mm, 116 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
    ]))
    return t


def _cell(text, muted=False):
    st = ParagraphStyle("c", fontName="Helvetica", fontSize=9.5, leading=12,
                        textColor=MUTED if muted else INK)
    return Paragraph(escape(str(text)), st)


def _grid_table(rows, widths, header=True):
    t = Table([[_cell(c) for c in r] for r in rows], colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F6F7F9"))]
    t.setStyle(TableStyle(style))
    return t


def redaction_recommendation(pii_findings, redaction=None, is_document=False):
    """Plain-language redaction advice, reused by the app and the PDF."""
    if pii_findings is None:
        return ("Not applicable: this is a scenario-only assessment and no document or text was "
                "scanned. Share only the fields the purpose needs and mask or tokenise the rest.")
    if not pii_findings:
        return ("No identifiers were detected, so no redaction is suggested. Detection is automated "
                "and can miss items; still share only what the purpose requires.")
    cats = ", ".join(c[1] for c in category_summary(pii_findings))
    what = "document" if is_document else "text"
    out = [f"Redact or mask the detected identifiers ({cats}) and share the redacted copy of this "
           f"{what} instead of the original."]
    if redaction is not None:
        out.append(f"A redacted copy ('{redaction.filename}') covering {redaction.count} item(s) was "
                   "generated in this session.")
        if redaction.residual is not None:
            out.append("A re-scan of that copy found no remaining identifiers."
                       if redaction.residual == 0 else
                       f"A re-scan of that copy still detected {redaction.residual} possible "
                       "identifier(s); review it manually before sharing.")
    out.append("Redaction is automated; OCR and heuristic detection can miss or misread items, so "
               "check the output yourself.")
    return " ".join(out)


def build_report(scenario, result, pii_findings=None, recommendation=None,
                 title="Privacy Risk Assessment Report", document_name=None,
                 redaction=None, generated_at=None) -> bytes:
    """Returns the PDF as bytes, ready for a Streamlit download_button.
    pii_findings: None for a scenario-only assessment, a list (possibly empty) for scans.
    redaction: optional RedactionResult describing the redacted copy produced for a document."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=14 * mm, bottomMargin=14 * mm,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            title=f"{PRODUCT} - {title}", author=PRODUCT)
    s = _styles()
    when = generated_at or datetime.datetime.now()
    level = result["risk_level"]
    lvl_color = RISK_COLORS.get(level, INK).hexval()[2:]

    story = [Paragraph(PRODUCT, s["Brand"]),
             _p(PROJECT_TITLE, s["Project"]),
             Paragraph(escape(title), s["ReportTitle"]),
             HRFlowable(width="100%", color=LINE, thickness=1, spaceBefore=4, spaceAfter=8)]

    meta = [["Assessment date / time", when.strftime("%d %b %Y, %H:%M:%S")]]
    if document_name:
        meta.append(["Document name", document_name])
    meta.append(["Final risk score", f"{result['final_score']} / 100"])
    story.append(_kv_table(meta))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        f"Risk level: <font color='#{lvl_color}'><b>{escape(level.upper())}</b></font>", s["Body"]))

    story.append(Paragraph("Detected PII categories", s["H2c"]))
    if pii_findings is None:
        story.append(_p("No document or text was scanned for this assessment. The score is based on "
                        f"the data type selected by the user: {scenario.data_type}.", s["Body"]))
    elif not pii_findings:
        story.append(_p("No personal identifiers were detected in the scanned content.", s["Body"]))
    else:
        cats = category_summary(pii_findings)
        story.append(_p(f"{len(pii_findings)} personal identifier(s) detected across {len(cats)} "
                        "categor" + ("y." if len(cats) == 1 else "ies."), s["Body"]))
        story.append(Spacer(1, 4))
        story.append(_grid_table(
            [["Category", "Count", "Sensitivity (display ranking)"]] +
            [[name, n, sev.capitalize()] for _, name, n, sev in cats],
            [70 * mm, 25 * mm, 67 * mm]))

    story.append(Paragraph("Context information", s["H2c"]))
    story.append(_kv_table([
        ["Data type driving the score", scenario.data_type], ["Recipient", scenario.recipient_type],
        ["Purpose", scenario.purpose], ["Jurisdiction", scenario.location],
        ["Retention period", scenario.retention_period], ["Consent basis", scenario.consent_status],
    ]))

    story.append(Paragraph("Risk scores", s["H2c"]))
    story.append(_kv_table([
        ["ML risk score (Logistic Regression)", f"{result['ml_score']} / 100 (most likely class: {result['ml_predicted_label']})"],
        ["Rule-based risk score", f"{result['rule_score']} / 100"],
        ["Final risk score", f"{result['final_score']} / 100 "
                             f"({ML_WEIGHT:.0%} Logistic Regression + {RULE_WEIGHT:.0%} rules)"],
        ["Risk level", level],
    ]))

    story.append(Paragraph("Explanation", s["H2c"]))
    story.append(_p(result["explanation"][0], s["Body"]))

    story.append(Paragraph("Detected risk factors", s["H2c"]))
    rules = result.get("triggered_rules", [])
    if rules:
        for r in rules:
            story.append(_p(f"\u2022 {r['explanation']} (+{r['points']} pts)", s["Body"]))
            story.append(_p(f"   Basis: {r['regulation']}", s["Muted"]))
    else:
        story.append(_p("No explicit risk-factor rules were triggered for this context.", s["Body"]))

    if pii_findings:
        story.append(Paragraph("Detected identifiers (masked values only)", s["H2c"]))
        story.append(_grid_table(
            [["Type", "Masked value", "Maps to data type"]] +
            [[f.label, f.masked, f.data_type] for f in pii_findings],
            [55 * mm, 50 * mm, 57 * mm]))

    if recommendation:
        story.append(Paragraph("Recommended actions", s["H2c"]))
        for r in recommendation.get("steps", []):
            story.append(_p(f"\u2022 {r['advice']} - risk {recommendation['base_score']} to "
                            f"{r['new_score']} (-{r['reduction']}), new level: {r['new_level']}", s["Body"]))
        for tip in recommendation.get("static_advice", []):
            story.append(_p(f"\u2022 {tip}", s["Body"]))
        if not recommendation.get("steps") and not recommendation.get("static_advice"):
            story.append(_p("No further mitigations were suggested for this context.", s["Body"]))

    story.append(Paragraph("Redaction recommendation", s["H2c"]))
    story.append(_p(redaction_recommendation(pii_findings, redaction, bool(document_name)), s["Body"]))

    c = (recommendation or {}).get("combined")
    if c:
        before_after = [Paragraph("Before / after (safer alternative)", s["H2c"]),
                        _p("Safer alternative: all recommended changes above applied together.", s["Muted"]),
                        Spacer(1, 3),
                        _grid_table([["Before", "After"],
                                     [f"{recommendation['base_score']} / 100 ({recommendation['base_level']})",
                                      f"{c['new_score']} / 100 ({c['new_level']})"]],
                                    [81 * mm, 81 * mm])]
        story.append(KeepTogether(before_after))

    story.append(Spacer(1, 8))
    story.append(Paragraph(escape(DISCLAIMER), s["Disclaimer"]))
    story.append(Spacer(1, 5))
    story.append(_p("Method note: scores combine a rule engine (author-defined rules inspired by privacy "
                    "principles) with a Logistic Regression classifier trained on synthetic scenario data. "
                    "The research models in the repository (conformal prediction, stacked model) are "
                    "not part of this application.", s["Muted"]))
    doc.build(story)
    return buf.getvalue()
