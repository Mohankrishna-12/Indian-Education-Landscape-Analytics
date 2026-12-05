"""Shared Streamlit components and dashboard styling."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.analytics import add_derived_metrics
from src.data_loader import load_state_year_dataset

ROOT = Path(__file__).resolve().parents[1]


@st.cache_data(show_spinner="Loading and validating official AISHE reports…")
def load_dashboard_data() -> pd.DataFrame:
    return add_derived_metrics(load_state_year_dataset())


def apply_styles() -> None:
    stylesheet = ROOT / "assets" / "style.css"
    if stylesheet.exists():
        st.markdown(
            f"<style>{stylesheet.read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True,
        )


def require_data() -> pd.DataFrame:
    apply_styles()
    try:
        return load_dashboard_data()
    except (FileNotFoundError, ValueError, OSError) as exc:
        st.error(f"Unable to load the official AISHE data: {exc}")
        st.info("See reports/data_sources.md for the source workbooks and download links.")
        st.stop()
    raise RuntimeError("Streamlit stopped after a data-loading error.")


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(f'<p class="eyebrow">{eyebrow}</p>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="page-subtitle">{subtitle}</p>', unsafe_allow_html=True)


def year_selector(data: pd.DataFrame, key: str = "year") -> str:
    years = sorted(data["academic_year"].dropna().unique())
    return st.selectbox("Academic year", years, index=len(years) - 1, key=key)


def state_selector(data: pd.DataFrame, key: str = "states") -> list[str]:
    states = sorted(data["state"].dropna().unique())
    return st.multiselect("State / UT", states, default=states, key=key)


def format_count(value: object) -> str:
    if pd.isna(value):
        return "—"
    return f"{float(value):,.0f}"


def format_percent(value: object, decimals: int = 1) -> str:
    if pd.isna(value):
        return "—"
    return f"{float(value):.{decimals}f}%"


def kpi_row(items: list[tuple[str, str, str]]) -> None:
    columns = st.columns(len(items))
    for column, (label, value, note) in zip(columns, items):
        with column:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
                f'<div class="kpi-value">{value}</div>'
                f'<div class="kpi-note">{note}</div></div>',
                unsafe_allow_html=True,
            )


def filtered_data(data: pd.DataFrame, key: str) -> tuple[pd.DataFrame, str]:
    with st.sidebar:
        st.markdown("### Explore the data")
        selected_year = year_selector(data, key=f"{key}_year")
        selected_states = state_selector(data, key=f"{key}_states")
    filtered = data.loc[
        data["academic_year"].eq(selected_year) & data["state"].isin(selected_states)
    ]
    return filtered, selected_year


def scope_note() -> None:
    st.caption(
        "Coverage: AISHE Final Reports 2022–23 and 2023–24. Enrollment is estimated; "
        "college management counts are based on actual responses. GER and GPI use the "
        "2011 population basis stated in the reports. Two years are not a long-run trend."
    )


def empty_chart_note(frame: pd.DataFrame, metric: str) -> None:
    if frame.empty or metric not in frame or frame[metric].notna().sum() == 0:
        st.info(f"No reported values are available for {metric.replace('_', ' ')} under these filters.")
