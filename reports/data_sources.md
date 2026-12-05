# Data sources and provenance

## Education indicators

| Dataset | Publisher | Academic year | Download URL | Local original | Downloaded |
|---|---|---:|---|---|---:|
| AISHE Final Report 2022–23 (Excel) | Ministry of Education, Government of India | 2022–23 | [Official AISHE Excel report](https://he.nic.in/aishereport/assets/excel/2022-23.xlsx) | `data/raw/AISHE_Final_Report_2022-23.xlsx` | 2026-11-18 |
| AISHE Final Report 2023–24 (Excel) | Ministry of Education, Government of India | 2023–24 | [Official AISHE Excel report](https://he.nic.in/aishereport/assets/excel/2023-24.xlsx) | `data/raw/AISHE_Final_Report_2023-24.xlsx` | 2026-11-18 |

AISHE's [official portal](https://aishe.gov.in/) describes the survey as an annual, web-based collection covering higher-education institutions, students, teachers, programmes, and related indicators. The two workbook links above are exposed by the official Department of Higher Education AISHE report interface. The source workbooks are retained unmodified in `data/raw/`; extracted and standardized state-year observations are saved separately in `data/processed/state_year_indicators.csv`.

The application uses these source tables:

- Table 1: state/UT- and type-wise number of universities.
- Table 5: private and government college counts, based on actual responses.
- Table 6: state/UT-wise estimated enrollment, including male, female, and grand total.
- Table 19: GER for ages 18–23, all categories, based on the 2011 population basis.
- Table 20: published GPI for all categories.
- Table 25: pupil–teacher ratio for all institutions, regular and distance modes.

The table numbers and sheet names are read from the downloaded workbooks. The loader matches named state rows and excludes report totals, column labels, and serial-number rows. Enrollment is estimated in AISHE; college management counts are explicitly based on actual responses. The combined institution measure adds university counts to college counts and should be interpreted with the college-response caveat.

## Geographic boundaries

The map downloads state geometry on demand from the [geohacker/india state-boundary GeoJSON](https://github.com/geohacker/india/blob/master/state/india_state.geojson), which identifies [GADM](https://gadm.org/license.html) as the geographic data source. Coordinates are simplified in memory; no boundary file is bundled or written into the project. The GADM terms permit academic and other non-commercial use, but not redistribution or commercial use without permission. The map contributes no education statistics. If the boundary source cannot be reached, the dashboard shows a labeled state-location map instead.

## Scope and known limitations

- The selected sources cover two recent academic years, 2022–23 and 2023–24. They support an adjacent-year comparison, not a long-run historical analysis or a reliable forecast.
- The GER and GPI tables use the 2011 population basis stated in AISHE. Do not interpret them as a population projection updated to the report year.
- Table 5's college management counts are response-based; differences may reflect reporting coverage as well as institution change.
- University public/private categories are not presented in the same form in both source years. The application does not compare a public/private university series across them.
- An unweighted average of state/UT GER or GPI is a descriptive average, not a population-weighted national indicator.
- No synthetic education figures are used in the application. Automated tests use small in-memory fixtures only.
