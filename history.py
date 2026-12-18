"""
views/history.py
Shows the running log of assessments made this session/machine, with a
small stats strip (total / high-risk count) above the table.
"""
import os
import pandas as pd
import streamlit as st

from config import LOG_PATH
from app.ui_kit import icon, stat_item, INK


def render():

    st.markdown(
        f"<div style='display:flex; align-items:center; gap:0.6rem;'>"
        f"{icon('chart', 24, INK)}<h1 style='margin:0;'>Risk History</h1></div>",
        unsafe_allow_html=True,
    )

    if not os.path.exists(LOG_PATH):
        st.info("No assessments logged yet. Run one from the Assess Privacy Risk page.")
        return

    df = pd.read_csv(LOG_PATH)
    total = len(df)
    high = int((df["risk_level"] == "High").sum())
    med = int((df["risk_level"] == "Medium").sum())
    low = int((df["risk_level"] == "Low").sum())

    st.markdown(
        f"""<div class="stat-strip">
            {stat_item(str(total), "total assessments")}
            {stat_item(str(high), "high risk")}
            {stat_item(str(med), "medium risk")}
            {stat_item(str(low), "low risk")}
        </div>""", unsafe_allow_html=True)

    st.dataframe(df.tail(200), use_container_width=True)
    st.download_button(
        "Download full log as CSV",
        data=df.to_csv(index=False),
        file_name="privacy_risk_assessment_log.csv",
        mime="text/csv",
    )
