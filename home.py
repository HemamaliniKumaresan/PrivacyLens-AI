"""
views/home.py
Dashboard (landing page): hero section, stat strip, and a 3-step "how it works"
explainer. This is the first page every visitor sees.
"""
import streamlit as st
from app.ui_kit import icon, hero_illustration, stat_item, INK, ACCENT


def render():

    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown(
            "<div style='margin-top:1.2rem'></div>"
            "<h1 style='font-size:2.6rem; line-height:1.15; margin-bottom:0.6rem;'>"
            "Know your data's risk<br>before you share it.</h1>"
            f"<p style='font-size:1.05rem; color:#5B6B7A; max-width:44ch;'>"
            "A hybrid AI framework that scores any personal-data-sharing "
            "scenario for privacy risk — combining a trained ML classifier "
            "with rules inspired by privacy principles such as those in GDPR and India's DPDP Act, 2023."
            "</p>",
            unsafe_allow_html=True,
        )
        st.write("")
        c1, c2 = st.columns([1, 1])
        with c1:
            if st.button("Assess privacy risk", type="primary", use_container_width=True):
                st.switch_page(assessment_page())
        with c2:
            if st.button("How it works", use_container_width=True):
                st.switch_page(about_page())

        st.markdown(
            f"""
            <div class="stat-strip">
                {stat_item("6", "context factors scored")}
                {stat_item("8", "principle-based rules")}
                {stat_item("3", "risk levels (Low / Med / High)")}
                {stat_item("LR", "ML model (Logistic Regression)")}
            </div>
            """, unsafe_allow_html=True)

    with right:
        st.markdown(f"<div style='padding:1rem 2rem'>{hero_illustration()}</div>",
                     unsafe_allow_html=True)

    st.markdown("<hr class='hr-thin'>", unsafe_allow_html=True)
    st.markdown("### How it works")
    s1, s2, s3 = st.columns(3)
    steps = [
        ("01", "database", "Describe the scenario",
         "Pick the data type, recipient, purpose, jurisdiction, retention "
         "period, and consent basis for a real or hypothetical sharing event."),
        ("02", "layers", "Hybrid scoring",
         "A rule engine checks it against principle-based risk factors while a "
         "Logistic Regression model scores it from learned patterns — independently."),
        ("03", "check", "Get an explained result",
         "The two scores are blended into one risk level, with every "
         "contributing rule listed and cited so the result is auditable."),
    ]
    for col, (num, ic, title, body) in zip([s1, s2, s3], steps):
        with col:
            st.markdown(
                f"""
                <div class="panel-quiet" style="min-height:190px">
                    <div class="step-num">{num}</div>
                    <div style="display:flex; align-items:center; gap:0.5rem; margin:0.3rem 0 0.4rem 0;">
                        {icon(ic, 20, ACCENT)}
                        <strong>{title}</strong>
                    </div>
                    <div class="muted" style="font-size:0.92rem;">{body}</div>
                </div>
                """, unsafe_allow_html=True)


def assessment_page():
    return st.session_state.get("_page_assessment")


def about_page():
    return st.session_state.get("_page_about")
