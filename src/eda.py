"""Exploratory summaries for the AISHE state-year dataset."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from src.analytics import correlation_matrix, summarize_national
from src.insights import generate_insights
from src.preprocessing import detect_iqr_outliers, validate_state_year_data


def exploratory_summary(data: pd.DataFrame) -> dict[str, object]:
    """Return concise data-quality, distribution and association summaries."""
    numeric = data.select_dtypes(include="number")
    return {
        "rows": len(data),
        "states_and_uts": int(data["state"].nunique()) if "state" in data else 0,
        "academic_years": sorted(data["academic_year"].dropna().unique().tolist())
        if "academic_year" in data
        else [],
        "missing_values": data.isna().sum().sort_values(ascending=False),
        "descriptive_statistics": numeric.describe().T,
        "national_by_year": summarize_national(data),
        "correlations": correlation_matrix(data),
        "quality_issues": validate_state_year_data(data),
        "iqr_outliers": detect_iqr_outliers(
            data,
            (
                "enrollment_total",
                "total_institutions",
                "ger_percent",
                "gender_parity_index",
                "pupil_teacher_ratio",
            ),
        ),
    }


def correlation_heatmap(data: pd.DataFrame) -> plt.Figure:
    """Create a publication-friendly static correlation heatmap with seaborn."""
    matrix = correlation_matrix(data)
    figure, axis = plt.subplots(figsize=(8, 5), constrained_layout=True)
    if matrix.empty:
        axis.text(0.5, 0.5, "Not enough paired observations", ha="center", va="center")
        axis.set_axis_off()
        return figure
    labels = [column.replace("_", " ").title() for column in matrix.columns]
    sns.heatmap(
        matrix,
        annot=True,
        fmt=".2f",
        cmap="vlag",
        center=0,
        vmin=-1,
        vmax=1,
        xticklabels=labels,
        yticklabels=labels,
        square=True,
        linewidths=0.5,
        cbar_kws={"label": "Pearson correlation"},
        ax=axis,
    )
    axis.set_title("State-level indicator correlations", loc="left", pad=14, weight="bold")
    axis.tick_params(axis="x", rotation=35)
    axis.tick_params(axis="y", rotation=0)
    return figure


def write_analysis_report(data: pd.DataFrame, path: str | Path) -> Path:
    """Create a Markdown report whose figures and findings come from loaded AISHE rows."""
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    national = summarize_national(data)
    findings, recommendations = generate_insights(data)
    issues = validate_state_year_data(data)
    table_rows = [
        "| " + " | ".join(
            [
                str(row["academic_year"]),
                f"{row.get('universities', float('nan')):,.0f}",
                f"{row.get('colleges', float('nan')):,.0f}",
                f"{row.get('enrollment_total', float('nan')):,.0f}",
                f"{row.get('female_enrollment_share', float('nan')):.1f}%",
            ]
        ) + " |"
        for _, row in national.iterrows()
    ]
    lines = [
        "# AISHE higher-education analysis",
        "",
        f"Generated from the included official report workbooks on {date.today().isoformat()}.",
        "Figures below are calculated from state/UT rows in the source files; report total rows are not added a second time.",
        "",
        "## National state/UT aggregates",
        "",
        "| Academic year | Universities | Colleges* | Estimated enrollment | Female share |",
        "|---|---:|---:|---:|---:|",
        *table_rows,
        "",
        "*College counts are based on actual responses. Enrollment is estimated.",
        "",
        "## Findings",
        "",
        *[f"- {finding}" for finding in findings],
        "",
        "## Recommendations",
        "",
        *[f"- {item}" for item in recommendations],
        "",
        "## Method and limitations",
        "",
        "- Sources: AISHE Final Reports 2022–23 and 2023–24; see `data_sources.md` for exact URLs and table definitions.",
        "- GER and GPI use the 2011 population basis stated in AISHE; state and regional averages are unweighted.",
        "- The included two adjacent years support comparison, not a long-run trend or forecast.",
        "- Observed associations and between-state differences do not establish causal effects.",
        "- Raw enrollment totals are not population-adjusted measures of access.",
        "",
        "## Data-quality checks",
        "",
        *(
            [f"- {issue}" for issue in issues]
            if issues
            else ["- No duplicate state-year keys, negative counts, or material gender-total discrepancies were detected."]
        ),
        "",
    ]
    output.write_text("\n".join(lines), encoding="utf-8")
    return output
