"""
doc_extract.py
Extracts text from an uploaded document so it can be fed to the PII detectors.
Supports PDF, DOCX, TXT and PNG/JPG/JPEG (OCR).

PDFs are processed PAGE BY PAGE: a page with a usable text layer uses that text;
a page with little or no extractable text is rendered and OCR'd on its own. This
handles mixed PDFs (normal text pages + scanned pages) correctly. Word boxes are
kept for every page so the redaction module can locate identifiers on the page.

Nothing here writes the uploaded file to disk; everything works on in-memory bytes.
"""
import io
import re
import zipfile
from dataclasses import dataclass, field
from typing import List, Optional

SUPPORTED_EXTENSIONS = {"pdf", "docx", "txt", "png", "jpg", "jpeg"}
IMAGE_EXTENSIONS = {"png", "jpg", "jpeg"}

MIN_TEXT_CHARS_PER_PAGE = 20    # fewer extractable characters than this -> OCR the page
OCR_DPI = 250                   # render resolution for scanned PDF pages
MAX_OCR_PAGES = 40              # safety cap so a huge scan cannot hang the app


class ExtractionError(Exception):
    pass


class OcrUnavailableError(ExtractionError):
    pass


@dataclass
class Word:
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    line: tuple
    start: int = 0      # character offsets inside the page text
    end: int = 0


@dataclass
class PageText:
    number: int                       # 1-based
    text: str
    method: str                       # "text" (text layer) or "ocr"
    words: List[Word] = field(default_factory=list)
    image_count: int = 0              # embedded images on a text-layer page (not scanned)
    rotation: int = 0                 # page /Rotate value; boxes are in unrotated page space


@dataclass
class ExtractedDocument:
    filename: str
    ext: str
    text: str
    pages: List[PageText] = field(default_factory=list)
    page_count: Optional[int] = None  # None where pages do not apply (TXT) or are unknown (DOCX)
    warnings: List[str] = field(default_factory=list)

    @property
    def ocr_pages(self):
        return [p.number for p in self.pages if p.method == "ocr"]


# ---------------------------------------------------------------- helpers

def words_to_text(raw_words):
    """raw_words: iterable of (x0, y0, x1, y1, text, line_key) in reading order.
    Returns (page_text, [Word]) with character offsets so a regex match can be
    mapped back to word boxes. Words on one line are joined by a space, lines by \\n."""
    parts, words, pos, prev = [], [], 0, None
    for x0, y0, x1, y1, t, line in raw_words:
        t = t.strip()
        if not t:
            continue
        if prev is not None:
            parts.append("\n" if line != prev else " ")
            pos += 1
        words.append(Word(x0, y0, x1, y1, t, line, pos, pos + len(t)))
        parts.append(t)
        pos += len(t)
        prev = line
    return "".join(parts), words


def ocr_available() -> bool:
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def ocr_words(img, scale_back: float = 1.0):
    """Run Tesseract on a PIL image. Returns raw word tuples (see words_to_text) with
    coordinates multiplied by scale_back (to convert pixels to PDF points, etc.)."""
    try:
        import pytesseract
        from pytesseract import Output
        data = pytesseract.image_to_data(img, output_type=Output.DICT)
    except Exception as e:
        if e.__class__.__name__ == "TesseractNotFoundError":
            raise OcrUnavailableError(
                "OCR needs the Tesseract program, which was not found on this machine. "
                "Install it (see README) or upload a text-based file.")
        raise ExtractionError(f"OCR failed: {e}")
    out = []
    for i, t in enumerate(data["text"]):
        if not t or not t.strip():
            continue
        try:
            if float(data["conf"][i]) < 0:
                continue
        except (TypeError, ValueError):
            pass
        x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
        line = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        out.append((x * scale_back, y * scale_back, (x + w) * scale_back,
                    (y + h) * scale_back, t, line))
    return out


def load_image(file_bytes: bytes):
    """Open an uploaded image as RGB with EXIF rotation applied, so OCR coordinates
    match what a person sees and the redacted copy is not rotated."""
    from PIL import Image, ImageOps
    img = Image.open(io.BytesIO(file_bytes))
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


# ---------------------------------------------------------------- public API

def extract_document(file_bytes: bytes, filename: str) -> ExtractedDocument:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED_EXTENSIONS:
        raise ExtractionError(
            f"Unsupported file type '.{ext}'. Supported: "
            f"{', '.join(sorted(SUPPORTED_EXTENSIONS))}.")
    try:
        if ext == "txt":
            return ExtractedDocument(filename, ext, file_bytes.decode("utf-8-sig", errors="replace"))
        if ext == "docx":
            return _extract_docx(file_bytes, filename)
        if ext == "pdf":
            return _extract_pdf(file_bytes, filename)
        return _extract_image(file_bytes, filename, ext)
    except ExtractionError:
        raise
    except Exception as e:
        raise ExtractionError(f"Could not read this {ext.upper()} file: {e}")


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Plain-text convenience wrapper around extract_document()."""
    return extract_document(file_bytes, filename).text


# ---------------------------------------------------------------- DOCX

def _extract_docx(file_bytes: bytes, filename: str) -> ExtractedDocument:
    import docx
    from src.detection.docx_utils import iter_text_parts, paragraph_units, paragraph_text
    d = docx.Document(io.BytesIO(file_bytes))
    lines = []
    for _, root, _ in iter_text_parts(d):
        for _, ts in paragraph_units(root, include_fallback=False):
            lines.append(paragraph_text(ts))
    doc = ExtractedDocument(filename, "docx", "\n".join(lines))
    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
            m = re.search(rb"<Pages>(\d+)</Pages>", z.read("docProps/app.xml"))
            doc.page_count = int(m.group(1)) if m else None
            n_img = sum(1 for n in z.namelist() if n.startswith("word/media/"))
            if n_img:
                doc.warnings.append(
                    f"This DOCX contains {n_img} embedded image(s). Text inside images is "
                    "not scanned or redacted; review them manually.")
    except Exception:
        pass
    return doc


# ---------------------------------------------------------------- PDF

def _render_page(page):
    from PIL import Image
    pix = page.get_pixmap(dpi=OCR_DPI)
    return Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")


def _ocr_pdf_page(page):
    """OCR one PDF page. Word boxes are returned in PDF points (page coordinates)."""
    import pymupdf
    img = _render_page(page)
    raw = ocr_words(img, scale_back=72.0 / OCR_DPI)
    if page.rotation:
        # The render shows the page as displayed (rotated); text-layer coordinates and
        # redaction annotations use the unrotated page space. Map the boxes back.
        m = page.derotation_matrix
        fixed = []
        for x0, y0, x1, y1, t, line in raw:
            r = (pymupdf.Rect(x0, y0, x1, y1) * m).normalize()
            fixed.append((r.x0, r.y0, r.x1, r.y1, t, line))
        raw = fixed
    return words_to_text(raw)


def _extract_pdf(file_bytes: bytes, filename: str) -> ExtractedDocument:
    import pymupdf
    try:
        pdf = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception as e:
        raise ExtractionError(f"Could not open this PDF: {e}")
    if pdf.needs_pass:
        raise ExtractionError("This PDF is password-protected. Remove the password and try again.")

    pages, ocr_failed, ocr_done = [], [], 0
    ocr_error = None
    with pdf:
        for i, page in enumerate(pdf):
            raw = [(w[0], w[1], w[2], w[3], w[4], (w[5], w[6])) for w in page.get_text("words")]
            text, words = words_to_text(raw)
            n_images = len(page.get_images(full=True))
            if len(text.strip()) >= MIN_TEXT_CHARS_PER_PAGE:
                pages.append(PageText(i + 1, text, "text", words, n_images, page.rotation))
                continue
            # Little or no extractable text on this page -> OCR this page only.
            if ocr_done >= MAX_OCR_PAGES:
                ocr_failed.append(i + 1)
                ocr_error = ocr_error or f"more than {MAX_OCR_PAGES} pages need OCR"
                pages.append(PageText(i + 1, text, "text", words, n_images, page.rotation))
                continue
            try:
                o_text, o_words = _ocr_pdf_page(page)
                ocr_done += 1
            except ExtractionError as e:
                ocr_failed.append(i + 1)
                ocr_error = ocr_error or str(e)
                pages.append(PageText(i + 1, text, "text", words, n_images, page.rotation))
                continue
            if len(o_text.strip()) > len(text.strip()):
                pages.append(PageText(i + 1, o_text, "ocr", o_words, 0, page.rotation))
            else:
                pages.append(PageText(i + 1, text, "text", words, n_images, page.rotation))

    doc = ExtractedDocument(filename, "pdf", "\n".join(p.text for p in pages if p.text),
                            pages, page_count=len(pages))
    if ocr_failed:
        if not doc.text.strip():
            raise ExtractionError(
                "This looks like a scanned PDF with no selectable text, and OCR could not "
                f"process it ({ocr_error}). Try a text-based PDF or a clearer scan.")
        doc.warnings.append(
            f"Page(s) {', '.join(map(str, ocr_failed))} have little or no selectable text and "
            f"could not be OCR'd ({ocr_error}); they were not scanned.")
    img_pages = [p.number for p in pages if p.method == "text" and p.image_count]
    if img_pages:
        doc.warnings.append(
            f"Embedded images on page(s) {', '.join(map(str, img_pages))} were not scanned for "
            "text (those pages have a normal text layer). Review any ID photos manually.")
    return doc


# ---------------------------------------------------------------- images

def _extract_image(file_bytes: bytes, filename: str, ext: str) -> ExtractedDocument:
    img = load_image(file_bytes)
    # Small images OCR poorly; upscale for recognition and map boxes back to the original.
    scale = 2.0 if max(img.size) < 1200 else 1.0
    ocr_img = img.resize((int(img.width * scale), int(img.height * scale))) if scale != 1.0 else img
    raw = ocr_words(ocr_img, scale_back=1.0 / scale)
    text, words = words_to_text(raw)
    page = PageText(1, text, "ocr", words)
    return ExtractedDocument(filename, ext, text, [page], page_count=1)
