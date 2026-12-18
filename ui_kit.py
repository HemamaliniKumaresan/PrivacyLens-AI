"""
ui_kit.py
Shared design system for the app: color/type tokens (as CSS), a small
hand-drawn icon set (inline SVG, no external image/network dependency),
a hero illustration, and small render helpers used across pages.

Kept as plain functions (not a class) so each page module can import only
what it needs: `from app.ui_kit import load_css, icon, risk_badge, ...`
"""
import streamlit as st

# ---- Design tokens ----
INK = "#101B2E"        # deep navy — primary text / brand
CANVAS = "#F6F7F9"      # neutral off-white background
PANEL = "#FFFFFF"
ACCENT = "#158577"      # muted teal — primary accent
ACCENT_SOFT = "#E6F1EF"
MUTED = "#5B6B7A"
BORDER = "#E1E5EA"

RISK_HIGH = "#C4453D"
RISK_MED = "#C98A1B"
RISK_LOW = "#2F8F5B"

RISK_COLORS = {"High": RISK_HIGH, "Medium": RISK_MED, "Low": RISK_LOW}


def load_css():
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Sora:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', -apple-system, sans-serif;
        color: {INK};
    }}
    h1, h2, h3, .brand-word {{
        font-family: 'Sora', 'Inter', sans-serif;
        letter-spacing: -0.01em;
    }}
    .stApp {{
        background-color: {CANVAS};
    }}
    [data-testid="stSidebar"] {{
        background-color: {INK};
    }}
    [data-testid="stSidebar"] * {{
        color: #F6F7F9 !important;
    }}
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{
        color: #9FB0BE !important;
    }}
    [data-testid="stSidebarNav"] a span {{
        font-family: 'Sora', sans-serif;
        font-weight: 500;
    }}

    /* Buttons */
    .stButton>button, .stFormSubmitButton>button {{
        background-color: {INK};
        color: #fff;
        border: none;
        border-radius: 6px;
        padding: 0.55em 1.4em;
        font-family: 'Sora', sans-serif;
        font-weight: 600;
        font-size: 0.92rem;
    }}
    .stButton>button:hover, .stFormSubmitButton>button:hover {{
        background-color: {ACCENT};
        color: #fff;
    }}

    /* Cards / panels — left-accent style, not uniform shadow cards */
    .panel {{
        background: {PANEL};
        border: 1px solid {BORDER};
        border-left: 3px solid {ACCENT};
        border-radius: 4px;
        padding: 1.1rem 1.3rem;
        margin-bottom: 0.9rem;
    }}
    .panel-quiet {{
        background: {PANEL};
        border: 1px solid {BORDER};
        border-radius: 4px;
        padding: 1.1rem 1.3rem;
        margin-bottom: 0.9rem;
    }}

    /* Brand lockup */
    .brand {{
        display: flex;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.3rem;
    }}
    .brand-word {{
        font-size: 1.05rem;
        font-weight: 700;
        color: #fff;
    }}

    /* Stat strip */
    .stat-strip {{
        display: flex;
        gap: 2.2rem;
        padding: 1rem 0 1.2rem 0;
        border-top: 1px solid {BORDER};
        border-bottom: 1px solid {BORDER};
        margin: 1.4rem 0 1.6rem 0;
        flex-wrap: wrap;
    }}
    .stat-item .stat-value {{
        font-family: 'Sora', sans-serif;
        font-size: 1.6rem;
        font-weight: 700;
        color: {INK};
        line-height: 1.1;
    }}
    .stat-item .stat-label {{
        font-size: 0.82rem;
        color: {MUTED};
        margin-top: 0.15rem;
    }}

    /* Risk badge */
    .risk-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.3rem 0.8rem;
        border-radius: 999px;
        font-family: 'Sora', sans-serif;
        font-weight: 600;
        font-size: 0.85rem;
        color: #fff;
    }}

    /* Step number (real sequence -> numbering is justified here) */
    .step-num {{
        font-family: 'Sora', sans-serif;
        font-weight: 700;
        font-size: 1.4rem;
        color: {ACCENT};
    }}

    /* Document scanner: identifier category cards and exposure panel */
    .cat-grid {{ display: flex; flex-wrap: wrap; gap: 0.6rem; margin: 0.4rem 0 1rem 0; }}
    .cat-card {{
        background: {PANEL}; border: 1px solid {BORDER}; border-left: 4px solid {BORDER};
        border-radius: 4px; padding: 0.5rem 0.9rem; display: flex; align-items: center; gap: 0.5rem;
        font-size: 0.95rem;
    }}
    .cat-card.sev-high {{ border-left-color: {RISK_HIGH}; }}
    .cat-card.sev-medium {{ border-left-color: {RISK_MED}; }}
    .cat-card.sev-low {{ border-left-color: #D9B300; }}
    .cat-n {{ color: {MUTED}; font-size: 0.85rem; }}
    .exposure {{
        font-family: 'Sora', sans-serif; font-weight: 700; font-size: 1.35rem; line-height: 1.5;
    }}
    .file-title {{ display: flex; align-items: center; gap: 0.5rem; font-family: 'Sora', sans-serif;
                  font-weight: 600; font-size: 1.1rem; margin: 0.3rem 0 0.2rem 0; word-break: break-all; }}

    .muted {{ color: {MUTED}; }}
    .hr-thin {{ border: none; border-top: 1px solid {BORDER}; margin: 1.4rem 0; }}
    </style>
    """, unsafe_allow_html=True)


# ---- Icon set (hand-drawn, minimal stroke icons — no external assets) ----

def icon(name: str, size: int = 20, color: str = INK) -> str:
    paths = {
        "shield": '<path d="M12 2 20 5.5V11c0 5-3.4 8.4-8 10-4.6-1.6-8-5-8-10V5.5L12 2z" fill="none" stroke="{c}" stroke-width="1.6"/>',
        "lock": '<rect x="5" y="10" width="14" height="10" rx="2" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M8 10V7a4 4 0 0 1 8 0v3" fill="none" stroke="{c}" stroke-width="1.6"/>',
        "key": '<circle cx="8" cy="15" r="4" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M11 12l9-9M17 6l2 2M14 9l2 2" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round"/>',
        "globe": '<circle cx="12" cy="12" r="9" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18" fill="none" stroke="{c}" stroke-width="1.4"/>',
        "clock": '<circle cx="12" cy="12" r="9" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M12 7v5l3.5 2" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round"/>',
        "check": '<circle cx="12" cy="12" r="9" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M8 12.5l2.6 2.6L16 9.5" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
        "alert": '<path d="M12 3 22 20H2L12 3z" fill="none" stroke="{c}" stroke-width="1.6" stroke-linejoin="round"/><path d="M12 10v4" stroke="{c}" stroke-width="1.8" stroke-linecap="round"/><circle cx="12" cy="17" r="1" fill="{c}"/>',
        "user": '<circle cx="12" cy="8" r="3.4" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M5 20c1.2-4 4-6 7-6s5.8 2 7 6" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round"/>',
        "chart": '<path d="M4 20V10M11 20V4M18 20v-7" stroke="{c}" stroke-width="2" stroke-linecap="round"/>',
        "home": '<path d="M4 11 12 4l8 7" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 10v9h12v-9" fill="none" stroke="{c}" stroke-width="1.6"/>',
        "database": '<ellipse cx="12" cy="6" rx="7" ry="2.6" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M5 6v12c0 1.4 3.1 2.6 7 2.6s7-1.2 7-2.6V6" fill="none" stroke="{c}" stroke-width="1.6"/><path d="M5 12c0 1.4 3.1 2.6 7 2.6s7-1.2 7-2.6" fill="none" stroke="{c}" stroke-width="1.6"/>',
        "layers": '<path d="M12 3 21 8l-9 5-9-5 9-5z" fill="none" stroke="{c}" stroke-width="1.6" stroke-linejoin="round"/><path d="M3 12l9 5 9-5M3 16l9 5 9-5" fill="none" stroke="{c}" stroke-width="1.6" stroke-linejoin="round"/>',
    }
    p = paths.get(name, paths["shield"]).format(c=color)
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">{p}</svg>'


def icon_html(name: str, size: int = 20, color: str = INK) -> str:
    """Convenience wrapper that returns the SVG ready to drop into
    an f-string alongside text (used inline in markdown blocks)."""
    return icon(name, size, color)


def hero_illustration() -> str:
    """Hand-drawn duotone illustration: a shield receiving data from
    several sources, representing context-aware risk assessment."""
    return f"""
    <svg viewBox="0 0 420 420" xmlns="http://www.w3.org/2000/svg">
      <circle cx="210" cy="210" r="200" fill="{ACCENT_SOFT}"/>
      <line x1="70" y1="110" x2="188" y2="188" stroke="{ACCENT}" stroke-width="2" stroke-dasharray="4 7"/>
      <line x1="345" y1="100" x2="235" y2="185" stroke="{ACCENT}" stroke-width="2" stroke-dasharray="4 7"/>
      <line x1="85" y1="325" x2="192" y2="238" stroke="{ACCENT}" stroke-width="2" stroke-dasharray="4 7"/>
      <circle cx="70" cy="110" r="17" fill="{INK}"/>
      <circle cx="345" cy="100" r="13" fill="{RISK_MED}"/>
      <circle cx="85" cy="325" r="15" fill="{RISK_LOW}"/>
      <path d="M210 88 L302 124 V208 C302 274 261 320 210 340 C159 320 118 274 118 208 V124 Z" fill="{INK}"/>
      <path d="M210 104 L286 134 V206 C286 264 250 303 210 322 C170 303 134 264 134 206 V134 Z" fill="{ACCENT}" opacity="0.18"/>
      <rect x="184" y="196" width="52" height="42" rx="6" fill="{CANVAS}"/>
      <path d="M194 196 V180 a16 16 0 0 1 32 0 V196" fill="none" stroke="{CANVAS}" stroke-width="8"/>
      <circle cx="210" cy="216" r="6" fill="{INK}"/>
    </svg>
    """


def risk_badge(level: str) -> str:
    color = RISK_COLORS.get(level, MUTED)
    ic = icon("alert" if level == "High" else ("clock" if level == "Medium" else "check"), 15, "#fff")
    return f'<span class="risk-badge" style="background:{color}">{ic} {level} risk</span>'


def stat_item(value: str, label: str) -> str:
    return f'<div class="stat-item"><div class="stat-value">{value}</div><div class="stat-label">{label}</div></div>'


def sidebar_brand():
    """Brand lockup shown in the sidebar on every page (called once from streamlit_app.py)."""
    with st.sidebar:
        st.markdown(
            f'<div class="brand">{icon("shield", 24, "#fff")}'
            f'<span class="brand-word">PrivacyLens AI</span></div>',
            unsafe_allow_html=True,
        )
        st.caption("Hybrid AI privacy risk assessment")
        st.divider()


def category_cards(cats) -> str:
    """cats: output of pii_detector.category_summary()."""
    from src.detection.pii_detector import SEVERITY_ICON
    from html import escape
    cards = []
    for _, name, n, sev in cats:
        count = f"<span class='cat-n'>&times;{n}</span>" if n > 1 else ""
        cards.append(f"<div class='cat-card sev-{sev}'><span>{SEVERITY_ICON[sev]}</span>"
                     f"<strong>{escape(name)}</strong>{count}</div>")
    return "<div class='cat-grid'>" + "".join(cards) + "</div>"


def exposure_panel(level: str, score: float, driver: str) -> str:
    from html import escape
    color = RISK_COLORS.get(level, MUTED)
    return (f"<div class='panel' style='border-left-color:{color};'>"
            f"<div class='exposure' style='color:{color};'>Privacy Exposure: {escape(level.upper())}</div>"
            f"<div class='exposure'>Risk Score: {score:g}/100</div>"
            f"<div class='muted' style='font-size:0.88rem; margin-top:0.3rem;'>"
            f"Driven by {escape(driver)}. Based on the identifiers found and the sharing context "
            f"selected above.</div></div>")


def render_recommendations(rec):
    """Shared 'what to do about it' panel: ranked fixes with re-scored risk."""
    st.markdown(f"<div style='display:flex; align-items:center; gap:0.5rem; margin:0.6rem 0 0.2rem 0;'>"
                f"{icon('check', 18, ACCENT)}<strong>Recommended actions</strong></div>",
                unsafe_allow_html=True)
    if not rec["steps"] and not rec["static_advice"]:
        st.markdown("<p class='muted'>No further mitigations needed for this scenario.</p>",
                    unsafe_allow_html=True)
        return
    for r in rec["steps"]:
        st.markdown(
            f"<div class='panel'><strong>{r['advice']}</strong>"
            f"<div class='muted' style='font-size:0.88rem; margin-top:0.25rem;'>"
            f"Risk {rec['base_score']} to {r['new_score']} "
            f"(-{r['reduction']}), new level: {r['new_level']}</div></div>",
            unsafe_allow_html=True)
    if rec["combined"]:
        c = rec["combined"]
        st.markdown(
            f"<div class='panel-quiet'><strong>If you apply all of the above:</strong> "
            f"risk drops from {rec['base_score']} ({rec['base_level']}) to "
            f"{c['new_score']} ({c['new_level']}).</div>", unsafe_allow_html=True)
    for tip in rec["static_advice"]:
        st.markdown(f"<p style='margin:0.2rem 0; font-size:0.92rem;'>- {tip}</p>",
                    unsafe_allow_html=True)
