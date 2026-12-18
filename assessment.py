"""
views/assessment.py
The core tool: scenario input form + hybrid risk result, redesigned with
icons, grouped sections, and a risk badge/gauge instead of plain widgets.
"""
import os
import datetime
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config import (
    DATA_TYPES, RECIPIENT_TYPES, PURPOSES, LOCATIONS, RETENTION_PERIODS,
    CONSENT_STATUS, LOG_PATH,
)
from src.utils.schema import Scenario
from src.core.risk_engine import HybridRiskEngine
from app.ui_kit import icon, risk_badge, render_recommendations, INK, ACCENT, RISK_COLORS
from src.core.recommender import recommend
from src.reports.pdf_report import build_report
from app.report_store import add_report


@st.cache_resource
def get_engine():
    return HybridRiskEngine()


def log_assessment(scenario, result):
    row = {**scenario.to_dict(),
           "final_score": result["final_score"],
           "risk_level": result["risk_level"],
           "timestamp": datetime.datetime.now().isoformat(timespec="seconds")}
    df_row = pd.DataFrame([row])
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    if os.path.exists(LOG_PATH):
        df_row.to_csv(LOG_PATH, mode="a", header=False, index=False)
    else:
        df_row.to_csv(LOG_PATH, index=False)


def gauge_chart(score, level):
    color = RISK_COLORS.get(level, "#888")
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={"suffix": " / 100"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": color},
            "bgcolor": "white",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 33], "color": "#eafaf1"},
                {"range": [33, 66], "color": "#fef5e7"},
                {"range": [66, 100], "color": "#fdedec"},
            ],
        },
    ))
    fig.update_layout(height=240, margin=dict(t=10, b=10, l=20, r=20),
                       paper_bgcolor="rgba(0,0,0,0)")
    return fig


def section_header(icon_name, title):
    st.markdown(
        f"<div style='display:flex; align-items:center; gap:0.5rem; margin:0.4rem 0 0.2rem 0;'>"
        f"{icon(icon_name, 18, ACCENT)}<strong>{title}</strong></div>",
        unsafe_allow_html=True,
    )


def render():
    engine = get_engine()

    st.markdown(
        f"<div style='display:flex; align-items:center; gap:0.6rem;'>"
        f"{icon('shield', 26, INK)}<h1 style='margin:0;'>Assess Privacy Risk</h1></div>",
        unsafe_allow_html=True,
    )
    st.markdown("<p class='muted'>Describe the data-sharing scenario below.</p>",
                 unsafe_allow_html=True)

    with st.container():
        section_header("database", "What data & who's involved")
        c1, c2, c3 = st.columns(3)
        data_type = c1.selectbox("Data type", DATA_TYPES)
        recipient_type = c2.selectbox("Recipient", RECIPIENT_TYPES)
        purpose = c3.selectbox("Purpose", PURPOSES)

        section_header("globe", "Where & how long")
        c4, c5 = st.columns(2)
        location = c4.selectbox("Jurisdiction", LOCATIONS)
        retention_period = c5.selectbox("Retention period", RETENTION_PERIODS)

        section_header("key", "Consent basis")
        consent_status = st.selectbox("Consent status", CONSENT_STATUS)

        st.write("")
        run = st.button("Assess risk", type="primary", use_container_width=True)

    if run:
        scenario = Scenario(
            data_type=data_type, recipient_type=recipient_type, purpose=purpose,
            location=location, retention_period=retention_period,
            consent_status=consent_status,
        )
        result = engine.assess(scenario)
        log_assessment(scenario, result)

        st.markdown("<hr class='hr-thin'>", unsafe_allow_html=True)
        st.markdown(risk_badge(result["risk_level"]), unsafe_allow_html=True)
        st.write("")

        c1, c2 = st.columns([1, 1.3], gap="large")
        with c1:
            st.plotly_chart(gauge_chart(result["final_score"], result["risk_level"]),
                             use_container_width=True)
            m1, m2 = st.columns(2)
            m1.metric("ML score (LR)", f"{result['ml_score']}/100",
                       help=f"Predicted: {result['ml_predicted_label']}")
            m2.metric("Rule score", f"{result['rule_score']}/100")

        with c2:
            section_header("check", "Explanation")
            for line in result["explanation"]:
                st.markdown(f"<p style='margin:0.25rem 0; font-size:0.94rem;'>{line}</p>",
                             unsafe_allow_html=True)
            with st.expander("Logistic Regression class probabilities"):
                st.bar_chart(pd.Series(result["ml_class_probabilities"]))

        rec = recommend(engine, scenario, result)
        render_recommendations(rec)

        add_report("Assessment", f"Assessment - {scenario.data_type}", scenario, result, None, rec)
        st.write("")
        pdf_bytes = build_report(scenario, result, recommendation=rec)
        st.download_button("Download PDF report", data=pdf_bytes,
                           file_name="privacy_risk_assessment_report.pdf",
                           mime="application/pdf", use_container_width=True)
