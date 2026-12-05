"""Reusable data-cleaning and validation helpers."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


STATE_ALIASES = {
    "a & n islands": "Andaman and Nicobar Islands",
    "a&n islands": "Andaman and Nicobar Islands",
    "andaman & nicobar islands": "Andaman and Nicobar Islands",
    "andaman and nicobar islands": "Andaman and Nicobar Islands",
    "chhatisgarh": "Chhattisgarh",
    "nct of delhi": "Delhi",
    "orissa": "Odisha",
    "pondicherry": "Puducherry",
    "lakshdweep": "Lakshadweep",
    "uttrakhand": "Uttarakhand",
    "jammu & kashmir": "Jammu and Kashmir",
    "jammu and kashmir": "Jammu and Kashmir",
    "d & n haveli and daman & diu": "Dadra and Nagar Haveli and Daman and Diu",
    "d & n haveli & daman & diu": "Dadra and Nagar Haveli and Daman and Diu",
    "dadra & nagar haveli": "Dadra and Nagar Haveli and Daman and Diu",
    "daman & diu": "Dadra and Nagar Haveli and Daman and Diu",
    "dadra and nagar haveli and daman and diu": "Dadra and Nagar Haveli and Daman and Diu",
    "a & n": "Andaman and Nicobar Islands",
}
NON_STATE_LABELS = {
    "all india",
    "india",
    "total",
    "grand total",
    "state/ut",
    "state/uts",
    "states/ut",
    "states/uts",
    "states/uts & type",
    "sl. no.",
}


def normalize_state_name(value: object) -> str | None:
    """Normalize state/UT labels while leaving unknown labels readable."""
    if pd.isna(value):
        return None
    name = re.sub(r"\s+", " ", str(value)).strip().strip("*")
    if (
        not name
        or name.casefold() in NON_STATE_LABELS
        or re.fullmatch(r"(?:table\s*)?\d+(?:\.\d+)?\.?", name, flags=re.IGNORECASE)
        or re.match(r"^states?\s*/\s*uts?(?:\b|[&\s])", name, flags=re.IGNORECASE)
    ):
        return None
    key = name.casefold()
    if key in STATE_ALIASES:
        return STATE_ALIASES[key]
    return name.title()


def normalize_academic_year(value: object) -> str | None:
    """Return a consistent YYYY-YY academic-year label."""
    if pd.isna(value):
        return None
    text = str(value).strip().replace("/", "-").replace("–", "-").replace("—", "-")
    match = re.search(r"((?:19|20)\d{2})\s*-\s*(\d{4}|\d{2})", text)
    if not match:
        return text or None
    start = int(match.group(1))
    end = match.group(2)[-2:]
    return f"{start}-{end}"


def read_tabular_file(path: str | Path, **kwargs: object) -> pd.DataFrame:
    """Load a CSV or Excel file with a clear error for unsupported inputs."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(file_path, **kwargs)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(file_path, **kwargs)
    raise ValueError(f"Unsupported dataset format '{suffix}' for {file_path.name}")


def clean_state_year_data(data: pd.DataFrame) -> pd.DataFrame:
    """Standardize labels and numeric measures and remove duplicate rows."""
    cleaned = data.copy()
    if "state" in cleaned:
        cleaned["state"] = cleaned["state"].map(normalize_state_name)
    if "academic_year" in cleaned:
        cleaned["academic_year"] = cleaned["academic_year"].map(normalize_academic_year)
    numeric_columns = [
        column
        for column in cleaned.columns
        if column not in {"state", "academic_year", "source_file"}
    ]
    for column in numeric_columns:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
    cleaned = cleaned.dropna(subset=["state", "academic_year"])
    cleaned = cleaned.drop_duplicates(subset=["state", "academic_year"], keep="last")
    return cleaned.sort_values(["academic_year", "state"]).reset_index(drop=True)


def detect_iqr_outliers(data: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    """Return a long-form list of non-null values outside 1.5×IQR fences."""
    records: list[dict[str, object]] = []
    for column in columns:
        if column not in data:
            continue
        values = pd.to_numeric(data[column], errors="coerce").dropna()
        if values.empty:
            continue
        q1, q3 = values.quantile([0.25, 0.75])
        spread = q3 - q1
        if spread == 0:
            continue
        low, high = q1 - 1.5 * spread, q3 + 1.5 * spread
        mask = data[column].notna() & ((data[column] < low) | (data[column] > high))
        for _, row in data.loc[mask].iterrows():
            records.append(
                {
                    "state": row.get("state"),
                    "academic_year": row.get("academic_year"),
                    "indicator": column,
                    "value": row[column],
                    "lower_fence": low,
                    "upper_fence": high,
                }
            )
    return pd.DataFrame(
        records,
        columns=[
            "state",
            "academic_year",
            "indicator",
            "value",
            "lower_fence",
            "upper_fence",
        ],
    )


def validate_state_year_data(data: pd.DataFrame) -> list[str]:
    """Describe data-quality issues without silently hiding the affected rows."""
    issues: list[str] = []
    if data.empty:
        return ["No state-year observations were loaded."]
    if data.duplicated(["state", "academic_year"]).any():
        issues.append("Duplicate state and academic-year keys are present.")
    for column in ("universities", "colleges", "enrollment_total"):
        if column in data and (data[column].dropna() < 0).any():
            issues.append(f"{column} contains negative values.")
    if {"enrollment_male", "enrollment_female", "enrollment_total"}.issubset(data):
        reported = data[["enrollment_male", "enrollment_female"]].sum(axis=1, min_count=1)
        mismatch = data["enrollment_total"].notna() & reported.notna()
        mismatch &= ~np.isclose(reported, data["enrollment_total"], rtol=0.01, atol=1)
        if mismatch.any():
            issues.append(
                f"Gender enrollment components differ from total in {int(mismatch.sum())} "
                "state-year rows (tolerance: 1%)."
            )
    return issues
