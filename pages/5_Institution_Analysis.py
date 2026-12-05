import streamlit as st

from src.analytics import summarize_national
from src.ui import page_header, require_data, scope_note, year_selector
from src.visualizations import institution_growth, institutional_mix, state_bar, top_bottom_bar

data = require_data()
page_header(
    "CAPACITY & PROVIDERS",
    "Institutional analysis",
    "Compare university and college counts and inspect the reported public/private college mix.",
)
year = year_selector(data, key="institution_year")
left, right = st.columns([0.8, 1.2], gap="large")
with left:
    st.plotly_chart(institutional_mix(data, year), width="stretch", theme=None)
    st.caption("College counts are based on actual responses and do not provide a public/private university split for 2022–23.")
with right:
    st.plotly_chart(
        state_bar(data, year, "total_institutions", f"Universities and colleges by state/UT | {year}"),
        width="stretch",
        theme=None,
    )
    st.caption("Institution total combines AISHE university counts with colleges reporting in the college table.")
st.plotly_chart(institution_growth(data), width="stretch", theme=None)
st.caption("Two adjacent reports show a comparison, not a long-term institutional development trend.")
st.plotly_chart(top_bottom_bar(data, year, "pupil_teacher_ratio"), width="stretch", theme=None)
st.caption("The pupil–teacher ratio is a broad capacity indicator; it is not a direct count of available faculty posts.")
annual = summarize_national(data)
st.subheader("Reported institutional counts by year")
st.dataframe(
    annual[["academic_year", "universities", "colleges", "total_institutions", "private_colleges", "government_colleges"]],
    width="stretch",
    hide_index=True,
    column_config={
        "universities": st.column_config.NumberColumn("Universities", format="%,.0f"),
        "colleges": st.column_config.NumberColumn("Colleges", format="%,.0f"),
        "total_institutions": st.column_config.NumberColumn("Combined total", format="%,.0f"),
        "private_colleges": st.column_config.NumberColumn("Private colleges", format="%,.0f"),
        "government_colleges": st.column_config.NumberColumn("Government colleges", format="%,.0f"),
    },
)
scope_note()
