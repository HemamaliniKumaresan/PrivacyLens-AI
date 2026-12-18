"""
docx_utils.py
Shared DOCX helpers used by both text extraction and redaction, so the scanner
and the redactor always look at exactly the same text.

A DOCX stores text in <w:t> elements inside runs inside paragraphs (<w:p>).
Paragraphs also live inside tables, headers/footers, footnotes, comments and text
boxes, so instead of walking python-docx's high-level objects (which miss several
of those) we walk the XML of every relevant part and group <w:t> by paragraph.
"""
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

_CT_PREFIX = "application/vnd.openxmlformats-officedocument.wordprocessingml."
TEXT_PART_TYPES = {
    _CT_PREFIX + "document.main+xml": 0,
    _CT_PREFIX + "header+xml": 1,
    _CT_PREFIX + "footer+xml": 2,
    _CT_PREFIX + "footnotes+xml": 3,
    _CT_PREFIX + "endnotes+xml": 4,
    _CT_PREFIX + "comments+xml": 5,
}


def q(tag: str) -> str:
    return "{%s}%s" % (W_NS, tag)


def _ancestor(el, tag):
    a = el.getparent()
    while a is not None and a.tag != tag:
        a = a.getparent()
    return a


def in_fallback(el) -> bool:
    a = el.getparent()
    while a is not None:
        if a.tag == MC_FALLBACK:
            return True
        a = a.getparent()
    return False


def paragraph_units(root, include_fallback=True):
    """[(w:p element, [w:t elements])] in document order. Each <w:t> is attached to
    its NEAREST paragraph, so text boxes nested inside a run are not double counted.
    Text boxes are stored twice (modern + VML fallback): extraction skips the
    fallback copy; redaction includes it so neither copy leaks."""
    units, order = {}, []
    p_tag = q("p")
    for t in root.iter(q("t")):
        if not include_fallback and in_fallback(t):
            continue
        p = _ancestor(t, p_tag)
        if p is None:
            continue
        if p not in units:
            units[p] = []
            order.append(p)
        units[p].append(t)
    return [(p, units[p]) for p in order]


def iter_text_parts(document):
    """Yield (part, root_element, is_xml_part) for every part that can hold text,
    main document first. Parts python-docx does not parse (e.g. footnotes) are
    parsed from their blob; callers must call commit_part() after editing those."""
    from lxml import etree
    found = []
    for part in document.part.package.iter_parts():
        order = TEXT_PART_TYPES.get(getattr(part, "content_type", None))
        if order is None:
            continue
        if hasattr(part, "_element"):
            found.append((order, part, part._element, True))
        else:
            found.append((order, part, etree.fromstring(part.blob), False))
    found.sort(key=lambda x: x[0])
    for _, part, root, is_xml in found:
        yield part, root, is_xml


def commit_part(part, root, is_xml_part):
    if not is_xml_part:
        from lxml import etree
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def set_t_text(t, text: str):
    t.text = text
    t.set(XML_SPACE, "preserve")


def paragraph_text(ts) -> str:
    return "".join(t.text or "" for t in ts)
