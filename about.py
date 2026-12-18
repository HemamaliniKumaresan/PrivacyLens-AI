"""
views/about.py
Explains the hybrid methodology — kept as a real 3-step sequence (so
numbering the steps is warranted) plus honest notes on limitations
and the deployed-vs-research distinction, for transparency in front of evaluators.
"""
import streamlit as st
from app.ui_kit import icon, INK, ACCENT


def render():

    st.markdown(
        f"<div style='display:flex; align-items:center; gap:0.6rem;'>"
        f"{icon('layers', 26, INK)}<h1 style='margin:0;'>How the framework works</h1></div>",
        unsafe_allow_html=True,
    )

    st.markdown("""
    <p class="muted" style="max-width:70ch;">
    A Hybrid AI Framework for Context-Aware Personal Data Privacy Risk
    Assessment scores a data-sharing scenario using two independent
    components, then blends the results.
    </p>
    """, unsafe_allow_html=True)

    rows = [
        ("shield", "Rule-based policy engine",
         "Deterministic, explainable risk-factor checks inspired by privacy principles "
         "such as those in GDPR and India's DPDP Act, 2023 — e.g. high-sensitivity data, "
         "weak consent, cross-border transfer, long retention. Every triggered rule is "
         "listed with the principle it draws on. A triggered rule is a risk factor, not "
         "a finding of non-compliance."),
        ("chart", "ML classifier",
         "A Logistic Regression model trained on scenario-labelled data captures "
         "patterns across attribute combinations that fixed rules may "
         "not fully anticipate — e.g. which combinations of recipient "
         "and purpose tend to co-occur with higher-risk outcomes."),
        ("layers", "Fusion",
         "The final score blends both (55% Logistic Regression / 45% rules by default, "
         "configurable in config.py), so the result is explainable "
         "(rules) and adaptive (ML) at the same time."),
    ]
    for ic, title, body in rows:
        st.markdown(
            f"""<div class="panel">
                <div style="display:flex; align-items:center; gap:0.5rem;">
                    {icon(ic, 19, ACCENT)}<strong>{title}</strong>
                </div>
                <p style="margin:0.4rem 0 0 0; font-size:0.94rem;">{body}</p>
            </div>""", unsafe_allow_html=True)

    st.markdown("<hr class='hr-thin'>", unsafe_allow_html=True)
    st.markdown("### Deployed prototype vs. research models")
    st.markdown("""
- **This application** uses the rule engine plus a **Logistic Regression** (one-hot encoded) trained on a 12,000-row
  synthetic CSV, fused 55% Logistic Regression / 45% rules. It does **not** use conformal prediction, the
  stacked / disagreement-fusion model, or the exact counterfactual search.
- **The `research/` package** holds those advanced models and the experiments behind the
  paper (semi-synthetic benchmark, conformal risk sets, cost-optimal counterfactuals,
  enforcement-case validation). They are run from the command line and are not wired into
  the app. See `research/README.md`.
""")
    st.markdown("### Notes for reviewers")
    st.markdown("""
- **Not legal advice.** Scores are a research-oriented privacy risk assessment. They do not
  constitute legal advice or a legal compliance determination.
- **"High-sensitivity" is the author's own grouping**, loosely inspired by GDPR Art.9. India's
  DPDP Act, 2023 does not use an Art.9-style special-category scheme.
- **Training labels are synthetic** (see `data/generate_data.py`), generated from domain
  heuristics with random noise, since no public scenario-level ground-truth dataset exists
  at this granularity. Real or expert-annotated data is future work.
- **Rule weights are author-defined**, not derived from a formal legal risk-quantification
  standard.
- **Detection limits.** Aadhaar, PAN and card numbers are checksum/format validated; passport
  numbers are format-only (one letter + 7 digits); DOB, address (pincode) and name are
  heuristic. OCR can misread characters.
""")
