"""Load official AISHE Excel reports and build a tidy state-year dataset."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook

from src.preprocessing import clean_state_year_data, normalize_state_name

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_FILE = PROCESSED_DIR / "state_year_indicators.csv"
SOURCES_FILE = ROOT / "reports" / "data_sources.md"

REPORTS = {
    "2022-23": {
        "filename": "AISHE_Final_Report_2022-23.xlsx",
        "url": "https://he.nic.in/aishereport/assets/excel/2022-23.xlsx",
        "university_total_column": 14,
        "college_sheet": "5ManagementCollegeNo",
    },
    "2023-24": {
        "filename": "AISHE_Final_Report_2023-24.xlsx",
        "url": "https://he.nic.in/aishereport/assets/excel/2023-24.xlsx",
        "university_total_column": 13,
        "college_sheet": "5ManagementCollegeNo",
    },
}


def _value(sheet: Any, row: int, column: int) -> Any:
    value = sheet.cell(row=row, column=column).value
    if isinstance(value, str):
        return value.strip() or None
    return value


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None
    return number if pd.notna(number) else None


def _read_state_column(sheet: Any, column: int = 2) -> list[tuple[int, str]]:
    rows = []
    for row in range(1, sheet.max_row + 1):
        state = normalize_state_name(_value(sheet, row, column))
        if state is not None:
            rows.append((row, state))
    return rows


def _indicator_by_state(sheet: Any, value_column: int) -> dict[str, float]:
    values: dict[str, float] = {}
    for row, state in _read_state_column(sheet):
        number = _number(_value(sheet, row, value_column))
        if number is not None:
            values[state] = number
    return values


def _university_counts(workbook: Any, year: str) -> dict[str, dict[str, float | None]]:
    sheet = workbook["1.UniNo"]
    total_column = REPORTS[year]["university_total_column"]
    output: dict[str, dict[str, float | None]] = {}
    for row, state in _read_state_column(sheet):
        total = _number(_value(sheet, row, total_column))
        if total is None:
            continue
        if year == "2023-24":
            private = _number(_value(sheet, row, 14))
            public = _number(_value(sheet, row, 15))
        else:
            # AISHE 2022-23 reports institution types rather than a public/private split.
            public_columns = (3, 4, 5, 6, 7, 8, 11, 12)
            private_columns = (9, 10, 13)
            public = sum(_number(_value(sheet, row, col)) or 0 for col in public_columns)
            private = sum(_number(_value(sheet, row, col)) or 0 for col in private_columns)
        output[state] = {
            "universities": total,
            "private_universities": private,
            "public_universities": public,
        }
    return output


def _college_counts(workbook: Any) -> dict[str, dict[str, float | None]]:
    sheet = workbook[REPORTS["2022-23"]["college_sheet"]]
    result: dict[str, dict[str, float | None]] = {}
    for row, state in _read_state_column(sheet):
        result[state] = {
            "private_colleges": _number(_value(sheet, row, 5)),
            "government_colleges": _number(_value(sheet, row, 6)),
            "colleges": _number(_value(sheet, row, 7)),
        }
    return result


def _enrollment_by_state(sheet: Any) -> dict[str, dict[str, float | None]]:
    result: dict[str, dict[str, float | None]] = {}
    for row, state in _read_state_column(sheet):
        male = _number(_value(sheet, row, 27))
        female = _number(_value(sheet, row, 28))
        total = _number(_value(sheet, row, 29))
        if any(value is not None for value in (male, female, total)):
            result[state] = {
                "enrollment_male": male,
                "enrollment_female": female,
                "enrollment_total": total,
            }
    return result


def _extract_report(path: Path, year: str) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Official AISHE workbook missing: {path}. "
            "Download it from the official links in reports/data_sources.md."
        )
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        university = _university_counts(workbook, year)
        college = _college_counts(workbook)
        enrollment = _enrollment_by_state(workbook["6TotalEnr"])
        ger = _indicator_by_state(workbook["19GER(2011)"], 5)
        gpi = _indicator_by_state(workbook["20GPI2011"], 3)
        ptr = _indicator_by_state(workbook["25PTR"], 3)
        states = set(university) | set(college) | set(enrollment) | set(ger) | set(gpi) | set(ptr)
        records = []
        for state in sorted(states):
            record: dict[str, Any] = {
                "academic_year": year,
                "state": state,
                **university.get(state, {}),
                **college.get(state, {}),
                **enrollment.get(state, {}),
                "ger_percent": ger.get(state),
                "gender_parity_index": gpi.get(state),
                "pupil_teacher_ratio": ptr.get(state),
                "source_file": path.name,
            }
            university_count = record.get("universities")
            college_count = record.get("colleges")
            record["total_institutions"] = (
                university_count + college_count
                if university_count is not None and college_count is not None
                else None
            )
            records.append(record)
        return pd.DataFrame.from_records(records)
    finally:
        workbook.close()


def build_state_year_dataset(write: bool = True) -> pd.DataFrame:
    """Extract, clean and optionally save all available official report years."""
    frames = [
        _extract_report(RAW_DIR / details["filename"], year)
        for year, details in REPORTS.items()
    ]
    data = clean_state_year_data(pd.concat(frames, ignore_index=True))
    if write:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        data.to_csv(PROCESSED_FILE, index=False)
    return data


def load_state_year_dataset() -> pd.DataFrame:
    """Load processed data, rebuilding it from the original reports when needed."""
    if PROCESSED_FILE.exists():
        raw_paths = [RAW_DIR / details["filename"] for details in REPORTS.values()]
        if all(path.exists() for path in raw_paths) and max(
            path.stat().st_mtime for path in raw_paths
        ) > PROCESSED_FILE.stat().st_mtime:
            return build_state_year_dataset(write=True)
        return clean_state_year_data(pd.read_csv(PROCESSED_FILE))
    return build_state_year_dataset(write=True)


def dataset_metadata() -> list[dict[str, str]]:
    """Return provenance records for official source workbooks."""
    return [
        {
            "dataset": f"AISHE Final Report {year}",
            "source_url": details["url"],
            "academic_year": year,
            "download_date": "2026-11-18",
            "local_file": f"data/raw/{details['filename']}",
        }
        for year, details in REPORTS.items()
    ]


def write_source_manifest() -> None:
    """Write machine-readable source metadata alongside the human-readable report."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / "source_metadata.json").write_text(
        json.dumps(dataset_metadata(), indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    frame = build_state_year_dataset()
    write_source_manifest()
    from src.eda import write_analysis_report

    write_analysis_report(frame, ROOT / "reports" / "analysis_report.md")
    print(f"Processed {len(frame)} state-year rows to {PROCESSED_FILE}")
