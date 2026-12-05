import pandas as pd
import pytest

from src.analytics import add_derived_metrics, compound_annual_growth_rate, summarize_national
from src.preprocessing import (
    clean_state_year_data,
    normalize_academic_year,
    normalize_state_name,
    validate_state_year_data,
)


def test_normalizers_handle_official_variants_and_table_noise():
    assert normalize_state_name("Chhatisgarh") == "Chhattisgarh"
    assert normalize_state_name("A & N Islands") == "Andaman and Nicobar Islands"
    assert normalize_state_name("All India") is None
    assert normalize_state_name("State/UTs") is None
    assert normalize_state_name("2") is None
    assert normalize_academic_year("2023/2024") == "2023-24"
    assert normalize_academic_year("2022–23") == "2022-23"


def test_cleaning_standardizes_types_and_deduplicates_state_year():
    raw = pd.DataFrame(
        {
            "state": ["chhatisgarh", "Chhattisgarh"],
            "academic_year": ["2022/23", "2022-23"],
            "enrollment_total": ["1,000", "1200"],
        }
    )
    cleaned = clean_state_year_data(raw)
    assert len(cleaned) == 1
    assert cleaned.loc[0, "state"] == "Chhattisgarh"
    assert cleaned.loc[0, "academic_year"] == "2022-23"
    assert cleaned.loc[0, "enrollment_total"] == 1200


def test_derived_growth_and_validation_are_explicit():
    data = pd.DataFrame(
        {
            "state": ["Example", "Example"],
            "academic_year": ["2022-23", "2023-24"],
            "enrollment_total": [100, 125],
            "enrollment_female": [45, 60],
            "enrollment_male": [55, 65],
            "total_institutions": [10, 12],
        }
    )
    derived = add_derived_metrics(data)
    assert derived.loc[1, "enrollment_yoy_pct"] == 25
    assert derived.loc[1, "female_enrollment_share"] == 48
    assert validate_state_year_data(data) == []
    assert compound_annual_growth_rate(pd.Series([100, 121]), 2) == pytest.approx(10.0)


def test_gender_total_mismatch_is_reported():
    data = pd.DataFrame(
        {
            "state": ["Example"],
            "academic_year": ["2023-24"],
            "enrollment_male": [60],
            "enrollment_female": [40],
            "enrollment_total": [200],
        }
    )
    assert any("Gender enrollment components differ" in issue for issue in validate_state_year_data(data))


def test_national_institution_total_uses_each_available_count():
    data = pd.DataFrame(
        {
            "academic_year": ["2023-24", "2023-24"],
            "universities": [5, 2],
            "colleges": [20, None],
            "total_institutions": [25, None],
            "enrollment_male": [50, 25],
            "enrollment_female": [50, 25],
            "enrollment_total": [100, 50],
        }
    )
    national = summarize_national(data).iloc[0]
    assert national["total_institutions"] == 27


def test_official_workbooks_extract_real_state_year_rows():
    from src.data_loader import build_state_year_dataset

    data = build_state_year_dataset(write=False)
    assert set(data["academic_year"]) == {"2022-23", "2023-24"}
    assert data["state"].nunique() >= 30
    assert data["state"].notna().all()
    assert (data["enrollment_total"].dropna() >= 0).all()
    assert {"ger_percent", "gender_parity_index", "pupil_teacher_ratio"}.issubset(data.columns)
    assert data.duplicated(["state", "academic_year"]).sum() == 0
