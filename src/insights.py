"""Generate evidence-linked observations and practical recommendations."""

from __future__ import annotations

import pandas as pd

from src.analytics import summarize_national


def generate_insights(data: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Create plain-language findings from the selected official observations."""
    findings: list[str] = []
    recommendations: list[str] = []
    if data.empty:
        return ["No observations match the selected filters."], []

    years = sorted(data["academic_year"].dropna().unique())
    current = years[-1]
    latest = data.loc[data["academic_year"].eq(current)]
    national = summarize_national(data)
    latest_total = national.loc[national["academic_year"].eq(current)]
    if not latest_total.empty:
        row = latest_total.iloc[0]
        findings.append(
            f"In {current}, the report's state/UT rows sum to "
            f"{row['enrollment_total']:,.0f} enrolled students across "
            f"{row['total_institutions']:,.0f} universities and colleges."
        )
        findings.append(
            f"Women account for {row['female_enrollment_share']:.1f}% of enrollment "
            "in the reported estimated-enrollment table."
        )

    for metric, label in (
        ("enrollment_total", "enrollment"),
        ("ger_percent", "GER"),
        ("gender_parity_index", "gender parity index"),
    ):
        valid = latest.dropna(subset=[metric]) if metric in latest else pd.DataFrame()
        if not valid.empty:
            high = valid.loc[valid[metric].idxmax()]
            low = valid.loc[valid[metric].idxmin()]
            format_value = ",.0f" if metric == "enrollment_total" else ".2f"
            findings.append(
                f"{high['state']} has the highest observed {label} "
                f"({high[metric]:{format_value}}); {low['state']} has the lowest "
                f"({low[metric]:{format_value}}) among states/UTs with reported values."
            )

    if len(years) > 1:
        prior = years[-2]
        comparison = (
            data.loc[data["academic_year"].isin([prior, current])]
            .pivot(index="state", columns="academic_year", values="enrollment_total")
            .dropna(subset=[prior, current])
        )
        if not comparison.empty:
            national_change = (
                national.set_index("academic_year")["enrollment_total"].get(current)
                / national.set_index("academic_year")["enrollment_total"].get(prior)
                - 1
            ) * 100
            findings.append(
                f"Aggregate enrollment across the included state/UT rows changed by "
                f"{national_change:+.1f}% between {prior} and {current}. This is a "
                "two-report comparison, not a long-run trend."
            )
            change = (comparison[current] / comparison[prior] - 1) * 100
            findings.append(
                f"Across states/UTs with both years reported, {int(change.gt(0).sum())} "
                f"showed higher estimated enrollment and {int(change.lt(0).sum())} showed lower."
            )

    ger = latest.dropna(subset=["ger_percent"])
    parity = latest.dropna(subset=["gender_parity_index"])
    if not ger.empty:
        below_national = int((ger["ger_percent"] < ger["ger_percent"].mean()).sum())
        findings.append(
            f"{below_national} of {len(ger)} state/UT observations have GER below the "
            "unweighted mean of reported state/UT GER values."
        )
    if not parity.empty:
        near_parity = int(parity["gender_parity_index"].between(0.95, 1.05).sum())
        findings.append(
            f"{near_parity} of {len(parity)} reported state/UT GPI values fall between "
            "0.95 and 1.05; GPI near 1 indicates approximate parity in the GER measure."
        )

    recommendations.extend(
        [
            "Prioritize capacity and student-support planning in states with both low GER and large eligible-age populations; enrollment totals alone do not measure access rates.",
            "Use state-specific gender-parity gaps to target scholarships, safe transport, accommodation, mentoring, and retention support, then monitor participation and completion separately.",
            "Review faculty deployment and hiring plans where reported pupil–teacher ratios are high, while checking discipline mix and institution type before setting staffing targets.",
            "Strengthen comparable state reporting and publish clear coverage notes so changes in survey response or estimation are not mistaken for real system growth.",
        ]
    )
    return findings[:8], recommendations
