"""Indian higher-education analytics application."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="India Higher Education | AISHE",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

pages = {
    "EXPLORE": [
        st.Page("pages/1_Overview.py", title="Overview", icon="🏠", default=True),
        st.Page("pages/2_Enrollment_Analysis.py", title="Enrollment Analysis", icon="📈"),
        st.Page("pages/3_State_Analysis.py", title="State Analysis", icon="🗺️"),
        st.Page("pages/4_Gender_Analysis.py", title="Gender Analysis", icon="⚖️"),
        st.Page("pages/5_Institution_Analysis.py", title="Institution Analysis", icon="🏛️"),
    ],
    "INSIGHTS & DATA": [
        st.Page("pages/6_Insights_Recommendations.py", title="Insights & Recommendations", icon="💡"),
        st.Page("pages/7_Data_Explorer.py", title="Data Explorer", icon="🧾"),
    ],
}

navigation = st.navigation(pages, position="sidebar", expanded=True)
with st.sidebar:
    st.markdown(
        '<div class="sidebar-note">'
        "<strong>About this dashboard</strong><br>"
        "Explore participation, institutions, and gender parity across Indian states and UTs."
        "</div>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Source: AISHE Final Reports 2022–23 and 2023–24. "
        "Two years show a comparison, not a long-term trend."
    )

navigation.run()
