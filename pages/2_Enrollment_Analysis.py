import streamlit as st

from src.ui import page_header, require_data, scope_note
from src.visualizations import enrollment_trend, gender_bar, state_bar

data = require_data()
page_header(
    "PARTICIPATION",
    "Enrollment analysis",
    "Compare reported estimated enrollment by year, gender, and state/UT. State rankings show scale, not population-adjusted access.",
)
with st.sidebar:
    years = sorted(data["academic_year"].dropna().unique())
    selected_years = st.multiselect("Academic years", years, default=years, key="enrollment_years")
    states = sorted(data["state"].dropna().unique())
    selected_states = st.multiselect("States / UTs", states, default=states, key="enrollment_states")
subset = data.loc[
    data["academic_year"].isin(selected_years) & data["state"].isin(selected_states)
]
st.plotly_chart(enrollment_trend(subset), width="stretch", theme=None)
st.caption("The timeline contains two AISHE reports only; it is not sufficient for a reliable long-range trend.")
if selected_years:
    selected_year = selected_years[-1]
    left, right = st.columns(2, gap="large")
    with left:
        st.plotly_chart(
            state_bar(subset, selected_year, "enrollment_total", f"Top states/UTs by estimated enrollment | {selected_year}"),
            width="stretch",
            theme=None,
        )
        st.caption("Large totals identify where students are enrolled, not how likely a resident is to participate.")
    with right:
        st.plotly_chart(gender_bar(subset, selected_year), width="stretch", theme=None)
        st.caption("The gender split compares estimated headcounts among the selected states/UTs.")
scope_note()
