import json

import pandas as pd
import streamlit as st

from src.data_loader import dataset_metadata
from src.eda import correlation_heatmap
from src.ui import page_header, require_data, scope_note

data = require_data()
page_header(
    "TRANSPARENCY & REUSE",
    "Data explorer",
    "Filter the cleaned state-year table, inspect provenance, and export the selected observations.",
)
with st.sidebar:
    years = sorted(data["academic_year"].dropna().unique())
    selected_years = st.multiselect("Academic years", years, default=years, key="explorer_years")
    states = sorted(data["state"].dropna().unique())
    selected_states = st.multiselect("States / UTs", states, default=states, key="explorer_states")
    columns = list(data.columns)
    selected_columns = st.multiselect(
        "Columns", columns, default=columns, key="explorer_columns"
    )
filtered = data.loc[
    data["academic_year"].isin(selected_years) & data["state"].isin(selected_states),
    selected_columns,
]
st.caption(f"{len(filtered):,} state-year records • {len(filtered.columns)} selected columns")
st.dataframe(filtered, width="stretch", hide_index=True)
csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download filtered data (CSV)",
    data=csv,
    file_name="aishe_state_year_indicators.csv",
    mime="text/csv",
)
st.subheader("Dataset provenance")
metadata = pd.DataFrame(dataset_metadata())
st.dataframe(metadata, width="stretch", hide_index=True)
st.subheader("Exploratory correlation view")
correlation_rows = data.loc[
    data["academic_year"].isin(selected_years) & data["state"].isin(selected_states)
]
st.pyplot(correlation_heatmap(correlation_rows), width="stretch")
st.caption("Pairwise Pearson correlations are descriptive and do not imply causation.")
with st.expander("Indicator definitions and source coverage"):
    st.markdown(
        "- **Enrollment:** State/UT-wise estimated total and male/female enrollment from AISHE table 6.\n"
        "- **GER:** Gross Enrollment Ratio for ages 18–23, all categories, based on the 2011 population projection.\n"
        "- **GPI:** Published Gender Parity Index for all categories; near 1 indicates approximate parity in GER.\n"
        "- **PTR:** AISHE pupil–teacher ratio for all institutions, regular and distance mode.\n"
        "- **Institutions:** University totals from table 1 plus college counts from table 5. College counts are based on actual responses."
    )
    st.json(dataset_metadata())
scope_note()
