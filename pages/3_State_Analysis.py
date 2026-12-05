import streamlit as st

from src.analytics import add_region
from src.ui import format_count, page_header, require_data, scope_note, year_selector
from src.visualizations import state_bar, state_choropleth, top_bottom_bar

data = require_data()
page_header(
    "PLACE & ACCESS",
    "State-wise analysis",
    "Compare state/UT enrollment scale with access and capacity indicators. GER is more suitable than raw totals for comparing participation.",
)
year = year_selector(data, key="state_analysis_year")
metric = st.selectbox(
    "Map indicator",
    ["ger_percent", "enrollment_total", "total_institutions", "gender_parity_index", "pupil_teacher_ratio"],
    format_func=lambda value: value.replace("_", " ").title(),
)
left, right = st.columns([1.1, 0.9], gap="large")
with left:
    st.plotly_chart(state_choropleth(data, year, metric), width="stretch", theme=None)
    st.caption(
        "State boundaries are geographic context; blank states have no matched value. "
        "GADM boundaries are used for academic/non-commercial mapping only."
    )
with right:
    st.plotly_chart(state_bar(data, year, metric, f"Leading states/UTs | {metric.replace('_', ' ').title()} • {year}"), width="stretch", theme=None)
    st.caption("Rankings include only rows with a reported value; raw enrollment favors more populous states.")
st.plotly_chart(top_bottom_bar(data, year, metric), width="stretch", theme=None)
st.caption("The horizontal comparison places the highest and lowest reported state/UT values side by side.")
st.subheader("Regional comparison")
regional = add_region(data.loc[data["academic_year"].eq(year)])
region_summary = (
    regional.groupby("region", as_index=False)
    .agg(
        states_reported=("state", "nunique"),
        mean_ger_percent=("ger_percent", "mean"),
        mean_gender_parity_index=("gender_parity_index", "mean"),
        total_enrollment=("enrollment_total", "sum"),
        universities=("universities", "sum"),
        colleges=("colleges", "sum"),
    )
    .sort_values("mean_ger_percent")
)
region_summary["total_institutions"] = region_summary["universities"] + region_summary["colleges"]
region_summary = region_summary.drop(columns=["universities", "colleges"])
st.dataframe(
    region_summary,
    width="stretch",
    hide_index=True,
    column_config={
        "mean_ger_percent": st.column_config.NumberColumn("Mean GER (%)", format="%.2f"),
        "mean_gender_parity_index": st.column_config.NumberColumn("Mean GPI", format="%.3f"),
        "total_enrollment": st.column_config.NumberColumn("Enrollment (estimated)", format="%,.0f"),
        "total_institutions": st.column_config.NumberColumn("Universities + colleges", format="%,.0f"),
    },
)
st.caption(
    "Broad regions are used for descriptive grouping only. GER/GPI are unweighted state/UT means; "
    "region totals are not adjusted for population."
)
scope_note()
