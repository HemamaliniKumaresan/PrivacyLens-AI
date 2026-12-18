"""
pii_detector.py
Detects Indian and common personal identifiers in free text and maps each
to the framework's DATA_TYPES vocabulary, so a pasted text can be turned
directly into a Scenario for risk assessment.

Detection is validated, not regex-only, to cut false positives:
  - Aadhaar: 12 digits, first digit 2-9, Verhoeff checksum must pass
  - PAN: AAAAA9999A format with a valid 4th-letter holder-type code
  - Card numbers: Luhn checksum
  - Phone: Indian mobile (starts 6-9), optional +91 / 0 prefix
  - Passport / Travel ID: one letter + 7 digits (format check only; no checksum exists)
Matched values are always returned MASKED; Finding objects never carry raw values.
Masking policy (see mask_value): Aadhaar, PAN, card and passport numbers are masked
completely; phone keeps the last 4 digits; email keeps the first character and domain.
"""
import re
from dataclasses import dataclass

# ---- Verhoeff (used by Aadhaar) ----
_D = [
    [0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],
    [3,4,0,1,2,8,9,5,6,7],[4,0,1,2,3,9,5,6,7,8],[5,9,8,7,6,0,4,3,2,1],
    [6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],[8,7,6,5,9,3,2,1,0,4],
    [9,8,7,6,5,4,3,2,1,0],
]
_P = [
    [0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],
    [8,9,1,6,0,4,3,5,2,7],[9,4,5,3,1,2,6,8,7,0],[4,2,8,6,5,7,3,9,0,1],
    [2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8],
]
_INV = [0,4,3,2,1,5,6,7,8,9]


def verhoeff_valid(number: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_generate_check_digit(number: str) -> str:
    """Used by the test-suite / data generator to build valid sample IDs."""
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _D[c][_P[(i + 1) % 8][int(ch)]]
    return str(_INV[c])


def luhn_valid(number: str) -> bool:
    total, alt = 0, False
    for ch in reversed(number):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


PAN_HOLDER_CODES = set("PCHFATBLJG")  # 4th char: person, company, HUF, firm...

PATTERNS = {
    "aadhaar": re.compile(r"(?<!\d)([2-9]\d{3})[ -]?(\d{4})[ -]?(\d{4})(?!\d)"),
    "pan": re.compile(r"\b([A-Z]{3})([PCHFATBLJG])([A-Z])(\d{4})([A-Z])\b"),
    "phone": re.compile(r"(?<!\d)(?:\+91[ -]?|0)?([6-9]\d{4}[ -]?\d{5})(?!\d)"),
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "card": re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)"),
    "ifsc": re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),
    "passport": re.compile(r"\b[A-PR-WY][1-9]\d{6}\b"),
}

# label shown in UI, framework DATA_TYPE it maps to
TYPE_INFO = {
    "aadhaar": ("Aadhaar number", "Aadhaar / National ID"),
    "pan": ("PAN number", "PAN / Tax ID"),
    "phone": ("Phone number", "Phone Number"),
    "email": ("Email address", "Email Address"),
    "card": ("Payment card number", "Financial / Bank Details"),
    "ifsc": ("Bank IFSC code", "Financial / Bank Details"),
    "passport": ("Passport / Travel ID", "Passport / Travel ID"),
}


@dataclass
class Finding:
    kind: str
    label: str
    data_type: str
    masked: str
    start: int
    end: int


def _mask(value: str, keep: int = 4) -> str:
    v = value.strip()
    if keep <= 0 or len(v) <= keep:
        return "*" * len(v)
    return "*" * (len(v) - keep) + v[-keep:]


FULL_MASK_KINDS = {"aadhaar", "pan", "card", "passport"}


def mask_value(kind: str, raw: str, keep=None) -> str:
    """Per-type masking used for everything shown in the UI and reports.
    Highly sensitive identifiers are masked completely; lower-sensitivity ones
    keep a little context so the user can recognise what was found."""
    raw = raw.strip()
    if kind in FULL_MASK_KINDS:
        return "*" * len(raw)
    if kind == "phone":
        digits = re.sub(r"\D", "", raw)
        return "*" * 6 + digits[-4:] if len(digits) >= 4 else "*" * len(digits)
    if kind == "email":
        local, _, domain = raw.partition("@")
        return local[:1] + "*" * max(len(local) - 1, 3) + "@" + domain
    return _mask(raw, 4 if keep is None else keep)


def replacement_text(kind: str, label: str, raw: str) -> str:
    """What replaces a detected value in a redacted TXT / DOCX / text view.
    Phone and email keep a partial mask; everything else becomes a [LABEL] tag
    so that nothing of the original value remains."""
    if kind in ("phone", "email"):
        return mask_value(kind, raw)
    return f"[{label.upper()}]"


# Display severity per identifier type. This is a simple, author-defined
# sensitivity ranking for the UI; it is NOT the risk score (which also
# depends on recipient, purpose, jurisdiction, retention and consent).
SEVERITY = {
    "aadhaar": "high", "passport": "high", "card": "high", "pan": "high",
    "phone": "medium", "address": "medium", "dob": "medium", "ifsc": "medium",
    "email": "low", "linkedin": "low", "github": "low", "name_guess": "low",
}
SEVERITY_ICON = {"high": "\U0001F534", "medium": "\U0001F7E0", "low": "\U0001F7E1"}
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

# Short names used on the category cards in the document scanner.
CATEGORY_NAME = {
    "aadhaar": "Aadhaar", "pan": "PAN", "passport": "Passport / Travel ID",
    "card": "Payment Card", "phone": "Phone Number", "email": "Email",
    "address": "Address", "dob": "Date of Birth", "ifsc": "Bank IFSC",
    "linkedin": "LinkedIn Profile", "github": "GitHub Profile",
    "name_guess": "Name (best guess)",
}


def category_summary(findings):
    """[(kind, display_name, count, severity)] sorted by severity, then count."""
    counts = {}
    for f in findings:
        counts[f.kind] = counts.get(f.kind, 0) + 1
    rows = [(k, CATEGORY_NAME.get(k, k), n, SEVERITY.get(k, "low")) for k, n in counts.items()]
    return sorted(rows, key=lambda r: (SEVERITY_ORDER[r[3]], -r[2], r[1]))


def detect(text: str):
    findings, taken = [], []

    def free(s, e):
        return all(e <= a or s >= b for a, b in taken)

    def add(kind, s, e, raw):
        label, dtype = TYPE_INFO[kind]
        findings.append(Finding(kind, label, dtype, mask_value(kind, raw), s, e))
        taken.append((s, e))

    for m in PATTERNS["aadhaar"].finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if len(digits) == 12 and verhoeff_valid(digits) and free(m.start(), m.end()):
            add("aadhaar", m.start(), m.end(), digits)

    for m in PATTERNS["pan"].finditer(text):
        if free(m.start(), m.end()):
            add("pan", m.start(), m.end(), m.group(0))

    for m in PATTERNS["card"].finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and luhn_valid(digits) and free(m.start(), m.end()):
            add("card", m.start(), m.end(), digits)

    for m in PATTERNS["email"].finditer(text):
        if free(m.start(), m.end()):
            add("email", m.start(), m.end(), m.group(0))

    for m in PATTERNS["ifsc"].finditer(text):
        if free(m.start(), m.end()):
            add("ifsc", m.start(), m.end(), m.group(0))

    for m in PATTERNS["phone"].finditer(text):
        if free(m.start(), m.end()):
            add("phone", m.start(), m.end(), re.sub(r"\D", "", m.group(1)))

    for m in PATTERNS["passport"].finditer(text):
        if free(m.start(), m.end()):
            add("passport", m.start(), m.end(), m.group(0))

    return sorted(findings, key=lambda f: f.start)


def redact(text: str, findings) -> str:
    """Return the text with every finding replaced (see replacement_text)."""
    out, last = [], 0
    for f in findings:
        out.append(text[last:f.start])
        out.append(replacement_text(f.kind, f.label, text[f.start:f.end]))
        last = f.end
    out.append(text[last:])
    return "".join(out)


# ---- Additional detectors for document scanning (lower-confidence) ----
# These are heuristic, unlike the checksum-validated ones above, and are
# labelled as such in the UI rather than treated with equal confidence.

URL_PATTERNS = {
    "linkedin": re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+", re.I),
    "github": re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9\-_]+", re.I),
}
DOB_PATTERN = re.compile(
    r"(?:DOB|D\.O\.B\.?|Date of Birth)\s*[:\-]?\s*(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}|\d{4}[/\-.]\d{1,2}[/\-.]\d{1,2})",
    re.I)
PINCODE_PATTERN = re.compile(r"(?<!\d)([1-9][0-9]{5})(?!\d)")

TYPE_INFO.update({
    "linkedin": ("LinkedIn profile URL", "Login Credentials"),
    "github": ("GitHub profile URL", "Login Credentials"),
    "dob": ("Date of birth", "Health / Medical Records"),
    "address": ("Postal address (pincode found)", "Home Address"),
})


def detect_extended(text: str):
    """Adds lower-confidence, document-oriented findings on top of detect().
    Returns (validated_findings, heuristic_findings) kept separate because
    they carry different confidence levels."""
    validated = detect(text)
    taken = [(f.start, f.end) for f in validated]

    def free(s, e):
        return all(e <= a or s >= b for a, b in taken)

    heuristic = []

    def add(kind, s, e, raw, keep=4):
        label, dtype = TYPE_INFO[kind]
        heuristic.append(Finding(kind, label, dtype, mask_value(kind, raw, keep), s, e))
        taken.append((s, e))

    for kind, pat in URL_PATTERNS.items():
        for m in pat.finditer(text):
            if free(m.start(), m.end()):
                add(kind, m.start(), m.end(), m.group(0), keep=10)

    for m in DOB_PATTERN.finditer(text):
        if free(m.start(), m.end()):
            add("dob", m.start(1), m.end(1), m.group(1), keep=0)

    for m in PINCODE_PATTERN.finditer(text):
        if free(m.start(), m.end()):
            add("address", m.start(), m.end(), m.group(0), keep=0)

    return validated, sorted(heuristic, key=lambda f: f.start)


NAME_LINE = re.compile(r"^[ \t]*([A-Z][a-zA-Z.'\-]+(?:\s+[A-Z][a-zA-Z.'\-]+){0,3})[ \t]*$")
NAME_STOPWORDS = {"Resume", "Curriculum Vitae", "Bio Data", "Profile", "Summary",
                  "Objective", "Education", "Experience", "Skills", "Projects",
                  "Contact", "Address", "Aadhaar", "Personal", "Details"}


def guess_name(text: str):
    """Best-effort heuristic: first short Title-Case line near the top of the
    document that isn't a known section heading. Explicitly low-confidence —
    shown separately in the UI, never scored with the same weight as a
    checksum-validated identifier."""
    for line in text.strip().splitlines()[:8]:
        line = line.strip()
        m = NAME_LINE.match(line)
        if m and m.group(1) not in NAME_STOPWORDS and 2 <= len(line.split()) <= 4:
            return m.group(1)
    return None
