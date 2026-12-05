"""Overview-page content shared by the app landing page and its named page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.analytics import summarize_national
from src.insights import generate_insights
from src.ui import format_count, format_percent, kpi_row, page_header, scope_note
from src.visualizations import enrollment_trend, institutional_mix


def render_overview(data: pd.DataFrame) -> None:
    page_header(
        "AISHE • NATIONAL SNAPSHOT",
        "The Indian Education Landscape",
        "A data story about how higher education participation and institutional capacity "
        "vary across states and union territories.",
    )
    st.markdown(
        "### A larger system. Uneven opportunities."
        "\nIndia's higher education system is vast, but national totals can hide important "
        "differences in access, participation, gender parity, and institutional capacity. "
        "This application compares two recent AISHE final reports and keeps each indicator's "
        "coverage and limitations visible."
    )
    national = summarize_national(data)
    years = sorted(data["academic_year"].dropna().unique())
    year = years[-1]
    latest = national.loc[national["academic_year"].eq(year)].iloc[0]
    state_rows = data.loc[data["academic_year"].eq(year)]
    ger_mean = state_rows["ger_percent"].mean()
    parity_mean = state_rows["gender_parity_index"].mean()
    kpi_row(
        [
            ("UNIVERSITIES + COLLEGES", format_count(latest["total_institutions"]), f"State/UT aggregate • {year}"),
            ("ESTIMATED ENROLLMENT", format_count(latest["enrollment_total"]), f"State/UT aggregate • {year}"),
            ("FEMALE ENROLLMENT", format_percent(latest["female_enrollment_share"]), "Share of estimated students"),
            ("MEAN STATE/UT GER", format_percent(ger_mean, 2), "Unweighted mean • ages 18–23"),
        ]
    )
    st.caption(
        f"Gender parity index unweighted mean: {parity_mean:.3f}. "
        "Enrollment is an AISHE estimate; college counts reflect actual responses."
    )
    left, right = st.columns([1.3, 0.9], gap="large")
    with left:
        st.plotly_chart(enrollment_trend(data), width="stretch", theme=None)
        st.caption("How the state/UT aggregate of estimated enrollment differs across the two reports.")
    with right:
        st.plotly_chart(institutional_mix(data, year), width="stretch", theme=None)
        st.caption("Private/government split covers colleges reporting management category, not universities.")

    st.subheader("What stands out")
    findings, _ = generate_insights(data)
    for finding in findings[:3]:
        st.markdown(f'<div class="story-card">{finding}</div>', unsafe_allow_html=True)
    scope_note()
