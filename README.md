# The Indian Education Landscape: Trends in Higher Education

An interactive, source-traceable analytics application exploring higher education participation, institutions, gender parity, and differences among Indian states and union territories.

## Problem statement

India has a large and diverse higher-education system. National totals can obscure differences in access, enrollment, gender participation, faculty availability, and institutional presence. This project uses official All India Survey on Higher Education (AISHE) final reports to compare state/UT indicators and explain what can—and cannot—be concluded from the available data.

## Project objectives

- Compare estimated student enrollment and gender composition across states/UTs.
- Examine university and college counts and college management mix.
- Compare Gross Enrollment Ratio (GER), Gender Parity Index (GPI), and pupil–teacher ratio.
- Identify state-level and broad regional variation without treating raw totals as access rates.
- Make source years, data coverage, definitions, and limitations visible to users.

## Data sources and coverage

The application uses genuine AISHE final-report Excel workbooks for **2022–23** and **2023–24**, obtained from the Ministry of Education's [official report interface](https://aishe.gov.in/). Original files are stored in `data/raw/`; a provenance table and the exact links are in [reports/data_sources.md](reports/data_sources.md).

| AISHE table | Measures used |
|---|---|
| 1 | Universities by state/UT and institution type |
| 5 | Government/private college counts (actual-response basis) |
| 6 | Estimated enrollment by state/UT, including gender |
| 19 | GER for ages 18–23 (2011 population basis) |
| 20 | GPI (2011 population basis) |
| 25 | Pupil–teacher ratio |

No sample or fabricated education statistics are included. The two years support adjacent-year comparisons only; they are not enough for a defensible long-range trend or forecast. College counts are based on actual responses, and GER/GPI are based on the population basis stated by AISHE. See [reports/data_sources.md](reports/data_sources.md) for additional limitations.

## Technology

Python 3, Pandas, NumPy, OpenPyXL, Matplotlib, Seaborn, Plotly, Streamlit, Requests, and pytest. Plotly powers interactive dashboard charts; Matplotlib/Seaborn provide a static exploratory correlation view.

## Data pipeline and preprocessing

`src/data_loader.py` reads the named AISHE workbook tabs and extracts state-level observations into a tidy state-year table. It retains source workbooks unchanged and writes standardized values to `data/processed/state_year_indicators.csv`.

The reusable functions in `src/preprocessing.py`:

- Load CSV and Excel inputs, with an explicit error for missing/unsupported files.
- Normalize state/UT labels and academic-year formats.
- Convert metric columns to numeric values and remove duplicate state-year keys.
- Exclude summary rows and workbook headers from state observations.
- Check nonnegative counts and compare male/female enrollment components with totals.
- Flag IQR outliers for review rather than silently deleting valid extreme states.

Missing source values remain missing. They are never replaced with fabricated figures. `src/eda.py` provides descriptive summaries, missingness, correlation, outlier, and validation outputs.

## Exploratory analysis and measures

- National state/UT aggregates are calculated by summing reported state rows; no workbook total row is added a second time.
- Female enrollment share is female estimated enrollment divided by total estimated enrollment.
- GPI is the published parity indicator; it is not the ratio of female to male headcounts.
- Year-over-year percentage changes are computed only where both years are reported.
- CAGR is exposed as a reusable function but is not presented as a long-run result.
- State/UT GER and GPI averages and broad-region averages are unweighted descriptive comparisons.
- Correlations are descriptive associations, not causal findings.

## Visualizations

The dashboard includes more than eight interactive views:

1. Enrollment trend across the included AISHE reports.
2. Top states/UTs by estimated enrollment.
3. Government/private college management donut.
4. Male/female enrollment comparison.
5. State-level choropleth using simplified GeoJSON boundaries.
6. State-level indicator correlation heatmap (Plotly) and static EDA heatmap (Seaborn).
7. GER trend comparison.
8. Highest/lowest state/UT comparisons by selected indicators.
9. University and college counts by year, plus state/UT pupil–teacher-ratio comparison.
10. Regional summary table for GER, GPI, enrollment, and institutions.

Charts update from page-specific academic-year, state, and indicator controls. Tooltips show the underlying state/UT and values; captions explain key interpretation caveats.

State boundaries are fetched on demand from a source identified as GADM and simplified in memory. GADM permits academic/non-commercial use but not redistribution or commercial use without permission; no boundary file is bundled. If the boundary source is unavailable, the map uses a clearly labeled state-location fallback.

## Dashboard pages

Run the app and use the grouped sidebar navigation:

1. **Overview** — introduction, national KPIs, institutional mix, and key findings.
2. **Enrollment Analysis** — year, state/UT, gender, and enrollment comparisons.
3. **State Analysis** — interactive map, rankings, and broad regional differences.
4. **Gender Analysis** — gender shares and published GPI comparisons.
5. **Institution Analysis** — university/college totals and college management mix.
6. **Insights & Recommendations** — calculated findings, practical actions, and interpretation guardrails.
7. **Data Explorer** — filter and export cleaned rows, inspect sources, and review the EDA heatmap.

The sidebar groups the analysis pages under **Explore** and the evidence/data pages under **Insights & Data**. It also shows the report coverage and a reminder that two adjacent years are not a long-term trend.

## Key findings and recommendations

Findings are dynamically generated from the loaded official rows and shown in **Insights & Recommendations**; no analytical result is hardcoded into dashboard KPI calculations. The application makes cross-state differences visible while cautioning that raw enrollment is not access-adjusted and that regional means are unweighted.

Recommended policy directions include focusing expansion on low-GER areas while considering eligible-age populations, addressing state-specific gender-parity gaps with retention and safety supports, reviewing faculty allocation where pupil–teacher ratios are high, and improving comparable survey reporting. These are practical directions for further evaluation, not causal effects estimated by this analysis.

## Project structure

```text
app.py
requirements.txt
README.md
data/
  raw/                 # Original AISHE Excel reports
  processed/           # Tidy state-year observations and source metadata
  sample/              # No synthetic education values are used
src/
  data_loader.py
  preprocessing.py
  eda.py
  analytics.py
  visualizations.py
  insights.py
  ui.py
pages/                 # Seven Streamlit dashboard pages
reports/
  analysis_report.md
  data_sources.md
assets/
  style.css
tests/
```

## Installation

Python 3.10 or later is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The original report workbooks are included in `data/raw/`. If they are moved or deleted, restore them from the official links in `reports/data_sources.md`.

## Process data and run the dashboard

From the project root:

```powershell
python -m src.data_loader
streamlit run app.py
```

The dashboard can also build the processed CSV on first launch when the raw workbooks are present. It reports a clear error if a required workbook is missing or unreadable.

## Tests

```powershell
python -m pytest
```

Tests cover state/year normalization, validation behavior, metric derivation, and extraction from the included official workbooks.
