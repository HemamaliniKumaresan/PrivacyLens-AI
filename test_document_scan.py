import sys, os, io
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.detection.doc_extract import extract_text, ExtractionError
from src.detection.pii_detector import detect_extended, guess_name, _mask
from src.reports.pdf_report import build_report
from src.utils.schema import Scenario
from src.core.risk_engine import HybridRiskEngine
from src.core.recommender import recommend


def test_txt_extraction_roundtrip():
    assert extract_text(b"hello world", "a.txt") == "hello world"


def test_docx_extraction():
    import docx
    d = docx.Document()
    d.add_paragraph("Aadhaar 234123412346")
    buf = io.BytesIO(); d.save(buf)
    assert "234123412346" in extract_text(buf.getvalue(), "a.docx")


def test_pdf_text_extraction():
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf); c.drawString(50, 750, "PAN ABCPE1234F"); c.save()
    assert "ABCPE1234F" in extract_text(buf.getvalue(), "a.pdf")


def test_unsupported_extension_raises_clean_error():
    try:
        extract_text(b"x", "file.exe")
        assert False, "should have raised"
    except ExtractionError as e:
        assert "Unsupported" in str(e)


def test_mask_keep_zero_never_leaks_value():
    # regression test for the v-minus-zero slicing bug
    assert "12/05/2003" not in _mask("12/05/2003", keep=0)
    assert _mask("12/05/2003", keep=0) == "*" * len("12/05/2003")


def test_detect_extended_finds_linkedin_github_dob_address():
    text = ("DOB: 12/05/2003. linkedin.com/in/someone github.com/someone "
            "Address line, Chennai 600028.")
    validated, heuristic = detect_extended(text)
    kinds = {f.kind for f in heuristic}
    assert {"linkedin", "github", "dob", "address"} <= kinds
    assert all("12/05/2003" not in f.masked and "600028" not in f.masked for f in heuristic)


def test_guess_name_finds_title_case_header_not_section_words():
    assert guess_name("Hemamalini K.\nResume\nPhone: 123") == "Hemamalini K."
    assert guess_name("Resume\nEducation\nPhone: 123") is None


def test_pdf_report_builds_and_is_valid_pdf():
    from pypdf import PdfReader
    engine = HybridRiskEngine()
    s = Scenario("Aadhaar / National ID", "Third-Party Data Broker", "Marketing / Advertising",
                 "Unknown Jurisdiction", "Indefinite / Not Specified", "No consent obtained")
    r = engine.assess(s)
    rec = recommend(engine, s, r)
    pdf_bytes = build_report(s, r, recommendation=rec)
    reader = PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) >= 1
