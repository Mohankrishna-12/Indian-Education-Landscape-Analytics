"""Statistical measures calculated from the cleaned AISHE observations."""

from __future__ import annotations

import numpy as np
import pandas as pd

REGION_BY_STATE = {
    "Andhra Pradesh": "South",
    "Andaman and Nicobar Islands": "South",
    "Bihar": "East",
    "Chandigarh": "North",
    "Chhattisgarh": "Central",
    "Dadra and Nagar Haveli and Daman and Diu": "West",
    "Delhi": "North",
    "Goa": "West",
    "Gujarat": "West",
    "Haryana": "North",
    "Himachal Pradesh": "North",
    "Jammu and Kashmir": "North",
    "Jharkhand": "East",
    "Karnataka": "South",
    "Kerala": "South",
    "Ladakh": "North",
    "Lakshadweep": "South",
    "Madhya Pradesh": "Central",
    "Maharashtra": "West",
    "Manipur": "Northeast",
    "Meghalaya": "Northeast",
    "Mizoram": "Northeast",
    "Nagaland": "Northeast",
    "Odisha": "East",
    "Puducherry": "South",
    "Punjab": "North",
    "Rajasthan": "North",
    "Sikkim": "Northeast",
    "Tamil Nadu": "South",
    "Telangana": "South",
    "Tripura": "Northeast",
    "Uttar Pradesh": "Central",
    "Uttarakhand": "North",
    "West Bengal": "East",
    "Assam": "Northeast",
    "Arunachal Pradesh": "Northeast",
}


def add_region(data: pd.DataFrame) -> pd.DataFrame:
    """Attach broad geographic regions for descriptive comparisons."""
    frame = data.copy()
    frame["region"] = frame["state"].map(REGION_BY_STATE).fillna("Unclassified")
    return frame


def add_derived_metrics(data: pd.DataFrame) -> pd.DataFrame:
    """Add institution totals, gender shares and year-over-year changes."""
    frame = data.copy()
    if {"enrollment_female", "enrollment_male"}.issubset(frame):
        frame["female_enrollment_share"] = frame["enrollment_female"].div(
            frame["enrollment_total"].where(frame["enrollment_total"].gt(0))
        ) * 100
        frame["calculated_gender_ratio"] = frame["enrollment_female"].div(
            frame["enrollment_male"].where(frame["enrollment_male"].gt(0))
        )
    frame["enrollment_yoy_pct"] = np.nan
    frame["institution_yoy_pct"] = np.nan
    for _, indexes in frame.groupby("state", sort=False).groups.items():
        ordered = frame.loc[indexes].sort_values("academic_year")
        for metric, target in (
            ("enrollment_total", "enrollment_yoy_pct"),
            ("total_institutions", "institution_yoy_pct"),
        ):
            if metric in ordered:
                previous = ordered[metric].shift()
                growth = ordered[metric].div(previous.where(previous.ne(0))).sub(1).mul(100)
                frame.loc[ordered.index, target] = growth.to_numpy()
    return frame


def summarize_national(data: pd.DataFrame) -> pd.DataFrame:
    """Aggregate state rows by academic year without double-counting report totals."""
    aggregations = {
        column: "sum"
        for column in (
            "universities",
            "colleges",
            "total_institutions",
            "enrollment_male",
            "enrollment_female",
            "enrollment_total",
            "private_colleges",
            "government_colleges",
        )
        if column in data
    }
    result = data.groupby("academic_year", as_index=False).agg(aggregations)
    if {"universities", "colleges"}.issubset(result):
        result["total_institutions"] = result["universities"] + result["colleges"]
    for metric in ("ger_percent", "gender_parity_index", "pupil_teacher_ratio"):
        if metric in data:
            result[metric] = data.groupby("academic_year")[metric].mean().values
    result["female_enrollment_share"] = (
        result["enrollment_female"] / result["enrollment_total"] * 100
    )
    return result.sort_values("academic_year").reset_index(drop=True)


def state_rankings(data: pd.DataFrame, metric: str, year: str, ascending: bool = False) -> pd.DataFrame:
    """Rank valid state/UT values for one academic year."""
    if metric not in data:
        return pd.DataFrame(columns=["state", metric, "rank"])
    ranked = data.loc[
        data["academic_year"].eq(year) & data[metric].notna(), ["state", metric]
    ].sort_values(metric, ascending=ascending)
    ranked = ranked.reset_index(drop=True)
    ranked["rank"] = np.arange(1, len(ranked) + 1)
    return ranked


def compound_annual_growth_rate(values: pd.Series, periods: int) -> float | None:
    """Compute CAGR only for positive endpoints and a positive time interval."""
    valid = pd.to_numeric(values, errors="coerce").dropna()
    if periods <= 0 or len(valid) < 2 or valid.iloc[0] <= 0 or valid.iloc[-1] < 0:
        return None
    return float(((valid.iloc[-1] / valid.iloc[0]) ** (1 / periods) - 1) * 100)


def correlation_matrix(data: pd.DataFrame) -> pd.DataFrame:
    """Correlate available numeric indicators, requiring at least two observations."""
    columns = [
        name
        for name in (
            "enrollment_total",
            "universities",
            "colleges",
            "ger_percent",
            "gender_parity_index",
            "pupil_teacher_ratio",
        )
        if name in data and data[name].notna().sum() > 1
    ]
    return data[columns].corr(min_periods=2) if columns else pd.DataFrame()
