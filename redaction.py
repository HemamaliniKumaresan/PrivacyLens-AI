"""
redaction.py
Produces a REDACTED COPY of an uploaded document in its own format:

  PDF   -> real redaction with PyMuPDF: the text (and, on scanned pages, the image
           pixels) under each detected identifier is removed and covered by a black
           box. Page layout is preserved. Scanned pages are located via OCR boxes.
  DOCX  -> identifiers are replaced inside the existing runs, so paragraphs, tables,
           headers/footers and formatting stay intact. Hyperlink targets and field
           codes that contain an identifier, and author metadata, are cleaned too.
  TXT   -> identifiers replaced in the text.
  PNG / JPG / JPEG -> OCR finds the text; boxes over identifiers are painted black.

The output is always a valid file of the same type (never extracted text saved under a
.pdf/.docx name). After redacting, the copy is re-read and re-scanned; the number of
identifiers still detected is reported so the user can see whether anything was missed.

Limits (reported to the user in `notes`): text inside images embedded in a DOCX, or in
images on a PDF page that already has a text layer, is not scanned; OCR can misread
characters, so scanned/photographed documents should still be checked by eye.
"""
import io
import re
from dataclasses import dataclass, field
from itertools import groupby
from typing import List, Optional

from src.detection.pii_detector import detect_extended, guess_name, replacement_text
from src.detection.doc_extract import extract_document, ExtractedDocument, PageText, load_image

MIME = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
}
BUTTON_LABEL = {
    "pdf": "Download Redacted PDF",
    "docx": "Download Redacted DOCX",
    "txt": "Download Redacted TXT",
    "png": "Download Redacted Image",
    "jpg": "Download Redacted Image",
    "jpeg": "Download Redacted Image",
}


@dataclass
class Span:
    start: int
    end: int
    kind: str
    label: str


@dataclass
class RedactionResult:
    data: bytes
    mime: str
    filename: str
    button_label: str
    count: int                       # identifiers redacted
    notes: List[str] = field(default_factory=list)
    residual: Optional[int] = None   # identifiers still detected in the output (None = not checked)


# ---------------------------------------------------------------- spans

def find_spans(text: str, name: Optional[str] = None) -> List[Span]:
    """Everything that should be redacted in `text`: validated + heuristic identifiers,
    plus every occurrence of the best-effort name guess."""
    validated, heuristic = detect_extended(text)
    spans = [Span(f.start, f.end, f.kind, f.label) for f in validated + heuristic]
    if name:
        for m in re.finditer(re.escape(name), text):
            if all(m.end() <= s.start or m.start() >= s.end for s in spans):
                spans.append(Span(m.start(), m.end(), "name_guess", "Name"))
    return sorted(spans, key=lambda s: s.start)


def redact_text(text: str, spans: List[Span]) -> str:
    out, last = [], 0
    for sp in spans:
        out.append(text[last:sp.start])
        out.append(replacement_text(sp.kind, sp.label, text[sp.start:sp.end]))
        last = sp.end
    out.append(text[last:])
    return "".join(out)


def preview_rows(text: str, spans: List[Span], limit: int = 10, context: int = 36):
    """Before/after examples for the UI. The value under inspection is shown three ways:
    hidden (bullets), original, and redacted. Any OTHER identifier that happens to sit in
    the same context window is always shown redacted, so a preview never leaks a neighbour."""
    rows = []
    for sp in spans[:limit]:
        ls = text.rfind("\n", 0, sp.start) + 1
        le = text.find("\n", sp.end)
        le = len(text) if le == -1 else le
        a, b = max(ls, sp.start - context), min(le, sp.end + context)

        def build(focus_text, boxed_neighbours=False):
            out, cur = [], a
            for o in spans:
                if o.end <= a or o.start >= b:
                    continue
                s0, e0 = max(o.start, a), min(o.end, b)
                out.append(text[cur:s0])
                if o is sp:
                    out.append(focus_text)
                elif boxed_neighbours:
                    out.append("\u2588" * min(max(e0 - s0, 4), 14))
                else:
                    out.append(replacement_text(o.kind, o.label, text[o.start:o.end]))
                cur = e0
            out.append(text[cur:b])
            return ("..." if a > ls else "") + "".join(out) + ("..." if b < le else "")

        raw = text[sp.start:sp.end]
        rows.append({
            "type": sp.label,
            "hidden": build("\u2022" * min(len(raw), 14)),
            "original": build(raw),
            "text_redacted": build(replacement_text(sp.kind, sp.label, raw)),
            "boxed": build("\u2588" * min(max(len(raw), 4), 14), boxed_neighbours=True),
        })
    return rows


# ---------------------------------------------------------------- word boxes

def _span_boxes(pt: PageText, sp: Span):
    """Rectangles (x0, y0, x1, y1) covering a span, one per text line. Words fully inside
    the span are covered whole. At partial words on an unrotated page the box is trimmed by
    character position; on rotated pages the whole word is covered (safe over-redaction)."""
    ws = [w for w in pt.words if w.end > sp.start and w.start < sp.end]
    trim = pt.rotation == 0
    boxes = []
    for _, grp in groupby(ws, key=lambda w: w.line):
        g = list(grp)
        first, last = g[0], g[-1]
        x0, x1 = min(w.x0 for w in g), max(w.x1 for w in g)
        if trim and sp.start > first.start:
            x0 = first.x0 + (first.x1 - first.x0) * (sp.start - first.start) / max(len(first.text), 1)
        if trim and sp.end < last.end:
            x1 = last.x0 + (last.x1 - last.x0) * (sp.end - last.start) / max(len(last.text), 1)
        boxes.append((x0, min(w.y0 for w in g), x1, max(w.y1 for w in g)))
    return boxes


def _is_partial(pt: PageText, sp: Span) -> bool:
    ws = [w for w in pt.words if w.end > sp.start and w.start < sp.end]
    return bool(ws) and (ws[0].start < sp.start or ws[-1].end > sp.end)


# ---------------------------------------------------------------- TXT

def _redact_txt(doc: ExtractedDocument, name):
    spans = find_spans(doc.text, name)
    return redact_text(doc.text, spans).encode("utf-8"), len(spans), []


# ---------------------------------------------------------------- PDF

def _redact_pdf(file_bytes: bytes, doc: ExtractedDocument, name):
    import pymupdf
    pdf = pymupdf.open(stream=file_bytes, filetype="pdf")
    count, links_removed, annots_seen = 0, 0, False
    with pdf:
        for pt in doc.pages:
            page = pdf[pt.number - 1]
            spans = find_spans(pt.text, name)
            count += len(spans)
            rects = []
            for sp in spans:
                boxes = _span_boxes(pt, sp)
                if pt.method == "text" and _is_partial(pt, sp):
                    # Exact glyph positions beat proportional estimates on a real text layer.
                    union = pymupdf.Rect(boxes[0]) if boxes else None
                    for b in boxes[1:]:
                        union |= pymupdf.Rect(b)
                    if union is not None:
                        hits = page.search_for(pt.text[sp.start:sp.end], clip=union + (-3, -3, 3, 3))
                        if hits:
                            rects += [pymupdf.Rect(h) for h in hits]
                            continue
                rects += [pymupdf.Rect(b) for b in boxes]
            pad = 2.0 if pt.method == "ocr" else 1.0
            for link in page.get_links():
                uri = link.get("uri") or ""
                if uri and find_spans(uri, name):
                    page.delete_link(link)
                    links_removed += 1
            if any(a.type[0] != pymupdf.PDF_ANNOT_LINK for a in page.annots() or []) or list(page.widgets() or []):
                annots_seen = True
            if rects:
                for r in rects:
                    page.add_redact_annot(r + (-pad, -pad, pad, pad), fill=(0, 0, 0))
                page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS)
        pdf.set_metadata({})
        out = pdf.tobytes(garbage=3, deflate=True)
    notes = []
    if links_removed:
        notes.append(f"{links_removed} link(s) pointing to a detected identifier were removed.")
    if annots_seen:
        notes.append("This PDF has annotations or form fields; their contents were not scanned. "
                     "Review them manually.")
    return out, count, notes


# ---------------------------------------------------------------- DOCX

def _apply_spans_to_runs(ts, spans, text):
    """Rewrite the <w:t> elements of one paragraph so every span is replaced, keeping each
    run's formatting. The replacement goes into the run where the span starts."""
    from src.detection.docx_utils import set_t_text
    pos = 0
    for t in ts:
        s = t.text or ""
        a, b = pos, pos + len(s)
        pos = b
        if a == b:
            continue
        new, cur = [], a
        for sp in spans:
            if sp.end <= a or sp.start >= b:
                continue
            if sp.start > cur:
                new.append(text[cur:sp.start])
            if a <= sp.start < b:
                new.append(replacement_text(sp.kind, sp.label, text[sp.start:sp.end]))
            cur = max(cur, min(sp.end, b))
        if cur < b:
            new.append(text[cur:b])
        set_t_text(t, "".join(new))


def _redact_docx(file_bytes: bytes, doc: ExtractedDocument, name):
    import docx
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from src.detection import docx_utils as du
    d = docx.Document(io.BytesIO(file_bytes))
    count, links_removed = 0, 0
    for part, root, is_xml in du.iter_text_parts(d):
        for p, ts in du.paragraph_units(root, include_fallback=True):
            text = du.paragraph_text(ts)
            spans = find_spans(text, name)
            if not spans:
                continue
            _apply_spans_to_runs(ts, spans, text)
            if not du.in_fallback(p):          # text boxes are stored twice; count once
                count += len(spans)
        for it in root.iter(du.q("instrText")):   # field codes, e.g. HYPERLINK "mailto:..."
            spans = find_spans(it.text or "", name)
            if spans:
                du.set_t_text(it, redact_text(it.text, spans))
        du.commit_part(part, root, is_xml)
    for part in d.part.package.iter_parts():       # hyperlink targets live in relationships
        rels = getattr(part, "rels", None)
        if not rels:
            continue
        for rel in rels.values():
            if getattr(rel, "is_external", False) and rel.reltype == RT.HYPERLINK:
                if find_spans(rel.target_ref or "", name):
                    rel._target = "about:blank"
                    links_removed += 1
    cp = d.core_properties
    for attr in ("author", "last_modified_by", "title", "subject", "comments", "keywords", "category"):
        try:
            setattr(cp, attr, "")
        except Exception:
            pass
    buf = io.BytesIO()
    d.save(buf)
    notes = ["Author and document properties were cleared."]
    if links_removed:
        notes.append(f"{links_removed} hyperlink target(s) containing an identifier were removed.")
    return buf.getvalue(), count, notes


# ---------------------------------------------------------------- images

def _redact_image(file_bytes: bytes, doc: ExtractedDocument, name):
    from PIL import ImageDraw
    img = load_image(file_bytes)
    pt = doc.pages[0]
    draw = ImageDraw.Draw(img)
    spans = find_spans(pt.text, name)
    heights = sorted(w.y1 - w.y0 for w in pt.words) or [12]
    pad = max(2, int(0.2 * heights[len(heights) // 2]))
    for sp in spans:
        for x0, y0, x1, y1 in _span_boxes(pt, sp):
            draw.rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], fill=(0, 0, 0))
    buf = io.BytesIO()
    if doc.ext == "png":
        img.save(buf, format="PNG")
    else:
        img.save(buf, format="JPEG", quality=95)
    return buf.getvalue(), len(spans), ["Image metadata (EXIF) was not carried over to the redacted copy."]


# ---------------------------------------------------------------- verification

def count_residual(data: bytes, filename: str) -> Optional[int]:
    """Re-read the redacted file and count identifiers that are still detectable."""
    try:
        out = extract_document(data, filename)
    except Exception:
        return None
    texts = [p.text for p in out.pages] if out.pages else [out.text]
    n = 0
    for t in texts:
        v, h = detect_extended(t)
        n += len(v) + len(h)
    return n


# ---------------------------------------------------------------- entry point

def redact_document(file_bytes: bytes, filename: str, doc: ExtractedDocument,
                    verify: bool = True) -> RedactionResult:
    ext = doc.ext
    name = guess_name(doc.text)
    stem = filename.rsplit(".", 1)[0]
    out_name = f"redacted_{stem}.{ext}"
    if ext == "txt":
        data, count, notes = _redact_txt(doc, name)
    elif ext == "pdf":
        data, count, notes = _redact_pdf(file_bytes, doc, name)
    elif ext == "docx":
        data, count, notes = _redact_docx(file_bytes, doc, name)
    else:
        data, count, notes = _redact_image(file_bytes, doc, name)
    res = RedactionResult(data, MIME[ext], out_name, BUTTON_LABEL[ext], count,
                          list(doc.warnings) + notes)
    if verify:
        res.residual = count_residual(data, out_name)
    return res
