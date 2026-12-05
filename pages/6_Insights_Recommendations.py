import streamlit as st

from src.insights import generate_insights
from src.preprocessing import validate_state_year_data
from src.ui import page_header, require_data, scope_note

data = require_data()
page_header(
    "WHAT THE EVIDENCE SAYS",
    "Insights & recommendations",
    "Findings are recalculated from the included official state/UT observations. They describe patterns and do not establish causes.",
)
findings, recommendations = generate_insights(data)
st.subheader("Evidence-led findings")
for index, finding in enumerate(findings, 1):
    st.markdown(f'<div class="story-card"><b>{index:02d}</b> &nbsp; {finding}</div>', unsafe_allow_html=True)
st.subheader("Practical policy directions")
for index, recommendation in enumerate(recommendations, 1):
    st.markdown(
        f'<div class="recommendation-card"><b>RECOMMENDATION {index:02d}</b><br>{recommendation}</div>',
        unsafe_allow_html=True,
    )
st.subheader("Interpretation guardrails")
st.markdown(
    "- A state's total enrollment is affected by its population and is not, by itself, a measure of access.\n"
    "- GER and GPI in these reports are based on the 2011 population basis; use with that caveat.\n"
    "- College management counts are based on actual responses, whereas enrollment is estimated.\n"
    "- Two adjacent reports can describe year-to-year change, not a durable trend or causal impact.\n"
    "- Regional summaries use broad geographic groupings and unweighted state/UT averages."
)
issues = validate_state_year_data(data)
if issues:
    st.warning("Data validation notes: " + " ".join(issues))
scope_note()
