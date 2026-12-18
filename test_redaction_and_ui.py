import io
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest

from src.detection.pii_detector import detect, detect_extended, verhoeff_generate_check_digit
from src.detection.doc_extract import extract_document, ocr_available
from src.detection.redaction import redact_document

AADHAAR = "23412341234" + verhoeff_generate_check_digit("23412341234")
needs_ocr = pytest.mark.skipif(not ocr_available(), reason="tesseract not installed")


def _scan_image(lines, w=1400, h=500):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default(size=44)
    for i, l in enumerate(lines):
        d.text((40, 40 + i * 80), l, fill="black", font=f)
    return im


def _png(im):
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


# ---- Passport / Travel ID
def test_passport_detected_as_travel_id_not_aadhaar():
    f = [x for x in detect("Passport No: J8369854") if x.kind == "passport"]
    assert len(f) == 1
    assert f[0].label == "Passport / Travel ID"
    assert f[0].data_type == "Passport / Travel ID"
    assert f[0].data_type != "Aadhaar / National ID"
    assert "J8369854" not in f[0].masked


def test_passport_is_a_known_risk_data_type_and_scores():
    from config import DATA_TYPES, HIGH_SENSITIVITY_DATA
    from src.core.risk_engine import HybridRiskEngine
    from src.utils.schema import Scenario
    assert "Passport / Travel ID" in DATA_TYPES and "Passport / Travel ID" in HIGH_SENSITIVITY_DATA
    r = HybridRiskEngine().assess(Scenario("Passport / Travel ID", "Employer", "Service Delivery",
                                           "Within India", "< 30 days", "Explicit informed consent given"))
    assert any("Passport" in x["explanation"] for x in r["triggered_rules"])


def test_research_vocabulary_unchanged_by_passport_type():
    from research import space_gt
    assert "Passport / Travel ID" not in space_gt.LISTS["data_type"]
    assert len(space_gt.LISTS["data_type"]) == 16


def test_masking_policy_stronger_for_sensitive_ids():
    f = {x.kind: x for x in detect(f"Aadhaar {AADHAAR} phone 9876543210 mail priya@example.in")}
    assert set(f["aadhaar"].masked) == {"*"}
    assert f["phone"].masked == "******3210"
    assert f["email"].masked.endswith("@example.in") and "priya" not in f["email"].masked


def test_band_has_no_gaps_for_fractional_scores():
    from src.core.risk_engine import HybridRiskEngine
    e = HybridRiskEngine()
    assert [e._band(x) for x in (33.4, 66.4)] == ["Low", "Medium"]


# ---- mixed PDF
@needs_ocr
def test_mixed_pdf_uses_text_layer_and_ocr_per_page():
    import pymupdf
    pdf = pymupdf.open()
    p = pdf.new_page(); p.insert_text((72, 100), "Page one has a normal text layer. Email: a.b@example.in", fontsize=12)
    p = pdf.new_page(); p.insert_image(pymupdf.Rect(36, 36, 559, 230),
                                       stream=_png(_scan_image([f"Scanned Aadhaar {AADHAAR}", "Phone 9876543210"])))
    p = pdf.new_page(); p.insert_text((72, 100), "Page three is plain text without anything sensitive.", fontsize=12)
    doc = extract_document(pdf.tobytes(), "mixed.pdf")
    assert doc.page_count == 3
    assert [pg.method for pg in doc.pages] == ["text", "ocr", "text"]
    assert "a.b@example.in" in doc.text                     # from the text layer
    kinds = {f.kind for f in detect(doc.text)}
    assert {"aadhaar", "phone", "email"} <= kinds           # aadhaar+phone only exist on the scanned page


# ---- PDF redaction
def test_pdf_redaction_outputs_valid_pdf_without_the_values():
    import pymupdf
    pdf = pymupdf.open()
    p = pdf.new_page()
    p.insert_text((72, 100), f"Name block. Aadhaar: {AADHAAR} and mail priya.k@example.in end.", fontsize=12)
    p.insert_text((72, 140), "Keep this sentence intact.", fontsize=12)
    src = pdf.tobytes()
    doc = extract_document(src, "a.pdf")
    res = redact_document(src, "a.pdf", doc)
    assert res.data[:5] == b"%PDF-" and res.mime == "application/pdf"
    assert res.button_label == "Download Redacted PDF" and res.filename == "redacted_a.pdf"
    out = pymupdf.open(stream=res.data, filetype="pdf")
    assert len(out) == 1
    txt = out[0].get_text()
    assert AADHAAR not in txt.replace(" ", "") and "priya.k" not in txt
    assert "Keep this sentence intact." in txt              # layout/text elsewhere preserved
    assert res.count == 2 and res.residual == 0


# ---- DOCX redaction
def test_docx_redaction_keeps_structure_and_removes_values():
    import docx
    d = docx.Document()
    para = d.add_paragraph("Contact: ")
    run = para.add_run(f"Aadhaar {AADHAAR[:4]} "); run.bold = True
    para.add_run(f"{AADHAAR[4:]} and phone 9876543210.")    # identifier split across runs
    t = d.add_table(rows=1, cols=2); t.rows[0].cells[0].text = "Mail"; t.rows[0].cells[1].text = "priya.k@example.in"
    d.sections[0].header.paragraphs[0].text = "Header PAN ABCPE1234F"
    d.core_properties.author = "Priya K"
    buf = io.BytesIO(); d.save(buf); src = buf.getvalue()
    doc = extract_document(src, "a.docx")
    res = redact_document(src, "a.docx", doc)
    assert res.button_label == "Download Redacted DOCX"
    out = docx.Document(io.BytesIO(res.data))             # valid DOCX
    assert len(out.tables) == 1 and out.paragraphs[0].runs[1].bold is True
    all_text = "\n".join([p.text for p in out.paragraphs] + [out.tables[0].rows[0].cells[1].text,
                                                              out.sections[0].header.paragraphs[0].text])
    assert AADHAAR not in all_text.replace(" ", "") and "9876543210" not in all_text
    assert "ABCPE1234F" not in all_text and "priya.k@" not in all_text
    assert "******3210" in all_text                         # phone keeps last 4 only
    assert out.core_properties.author == ""
    assert res.count == 4 and res.residual == 0


# ---- TXT redaction
def test_txt_redaction():
    src = f"Aadhaar {AADHAAR}, phone 9876543210, passport J8369854.".encode()
    doc = extract_document(src, "a.txt")
    res = redact_document(src, "a.txt", doc)
    out = res.data.decode()
    assert res.button_label == "Download Redacted TXT" and res.mime == "text/plain"
    assert AADHAAR not in out and "J8369854" not in out and "9876543210" not in out
    assert "[PASSPORT / TRAVEL ID]" in out and "******3210" in out


# ---- image redaction
@needs_ocr
def test_image_redaction_blackens_detected_text_and_stays_valid_image():
    from PIL import Image
    src = _png(_scan_image([f"Aadhaar {AADHAAR}", "Mobile 9876543210", "Nothing secret here"], w=1100, h=420))
    doc = extract_document(src, "id.png")
    res = redact_document(src, "id.png", doc)
    assert res.button_label == "Download Redacted Image" and res.mime == "image/png"
    out = Image.open(io.BytesIO(res.data)); out.load()
    assert out.size == Image.open(io.BytesIO(src)).size
    assert res.count == 2 and res.residual == 0
    assert out.convert("L").resize((1100, 420)).getpixel((400, 70)) < 30   # black box over the Aadhaar


# ---- preview never leaks neighbours
def test_preview_hides_original_by_default_and_redacts_neighbours():
    from src.detection.redaction import find_spans, preview_rows
    text = f"Aadhaar {AADHAAR} phone 9876543210"
    spans = find_spans(text)
    rows = preview_rows(text, spans)
    assert all(AADHAAR not in r["hidden"] and "9876543210" not in r["hidden"] for r in rows)
    first = next(r for r in rows if r["type"].startswith("Aadhaar"))
    assert "9876543210" not in first["original"]            # neighbour stays masked


# ---- no-login startup
def test_app_starts_on_dashboard_without_login():
    from streamlit.testing.v1 import AppTest
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    cwd = os.getcwd(); os.chdir(root)
    try:
        at = AppTest.from_file("app/streamlit_app.py", default_timeout=60).run()
        assert not at.exception
        assert "Know your data" in " ".join(m.value for m in at.markdown)
        assert not any("Sign in" in m.value or "demo123" in m.value for m in at.markdown)
    finally:
        os.chdir(cwd)
    assert not os.path.exists(os.path.join(root, "app", "views", "login.py"))
    import config
    assert not hasattr(config, "DEMO_USERS")


def test_every_page_renders_without_login():
    from streamlit.testing.v1 import AppTest
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    cwd = os.getcwd(); os.chdir(root)
    try:
        for mod in ("assessment", "scan", "document_scan", "history", "reports", "about", "home"):
            src = f"import sys; sys.path.insert(0, r'{root}')\nfrom app.views import {mod}\n{mod}.render()\n"
            at = AppTest.from_string(src, default_timeout=60).run()
            assert not at.exception, (mod, at.exception)
    finally:
        os.chdir(cwd)


def test_preview_boxed_column_boxes_neighbours_too():
    from src.detection.redaction import find_spans, preview_rows
    text = f"Aadhaar {AADHAAR} phone 9876543210"
    r = preview_rows(text, find_spans(text))[0]
    assert "\u2588" in r["boxed"] and "******3210" not in r["boxed"] and "[" not in r["boxed"]
