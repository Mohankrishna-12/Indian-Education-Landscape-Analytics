import streamlit as st

from src.ui import format_percent, page_header, require_data, scope_note, year_selector
from src.visualizations import gender_bar, state_bar, top_bottom_bar

data = require_data()
page_header(
    "PARTICIPATION & PARITY",
    "Gender analysis",
    "Explore estimated male/female enrollment shares and the published Gender Parity Index (GPI) for the 18–23 age group.",
)
year = year_selector(data, key="gender_year")
selected = data.loc[data["academic_year"].eq(year)]
female_share = selected["enrollment_female"].sum() / selected["enrollment_total"].sum() * 100
gpi = selected["gender_parity_index"].mean()
first, second = st.columns(2)
with first:
    st.metric("Female share of estimated enrollment", format_percent(female_share))
with second:
    st.metric("Mean state/UT GPI", "—" if gpi != gpi else f"{gpi:.3f}")
st.plotly_chart(gender_bar(data, year), width="stretch", theme=None)
st.caption("Enrollment levels are estimated by AISHE; this view compares the ten largest state/UT totals.")
left, right = st.columns(2, gap="large")
with left:
    st.plotly_chart(
        state_bar(data, year, "female_enrollment_share", f"Highest female enrollment shares | {year}"),
        width="stretch",
        theme=None,
    )
    st.caption("Female share divides estimated female enrollment by total estimated enrollment.")
with right:
    st.plotly_chart(
        top_bottom_bar(data, year, "gender_parity_index"),
        width="stretch",
        theme=None,
    )
    st.caption("GPI comparisons use the published all-category gender parity indicator.")
st.info(
    "GPI is the female-to-male Gross Enrollment Ratio, not the ratio of female to male student counts. "
    "Values near 1 indicate approximate parity in GER."
)
scope_note()
