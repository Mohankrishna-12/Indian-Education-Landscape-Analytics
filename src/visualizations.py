"""Interactive Plotly charts for higher-education indicators."""

from __future__ import annotations

from functools import lru_cache
import math

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests

from src.analytics import correlation_matrix, summarize_national

PALETTE = {
    "navy": "#15324B",
    "teal": "#168C87",
    "coral": "#E77B5D",
    "gold": "#D9A441",
    "blue": "#4E79A7",
    "purple": "#8073AC",
    "muted": "#667784",
}
MAP_URL = "https://raw.githubusercontent.com/geohacker/india/master/state/india_state.geojson"
MAP_NAME_ALIASES = {
    "Andaman and Nicobar Islands": "Andaman and Nicobar",
    "Dadra and Nagar Haveli and Daman and Diu": "Dadra and Nagar Haveli",
    "Jammu and Kashmir": "Jammu and Kashmir",
    "Odisha": "Orissa",
    "Uttarakhand": "Uttaranchal",
}
STATE_CENTROIDS = {
    "Andhra Pradesh": (16.5, 80.6), "Arunachal Pradesh": (28.2, 94.7),
    "Assam": (26.2, 92.9), "Bihar": (25.9, 85.4), "Chhattisgarh": (21.3, 82.0),
    "Goa": (15.4, 74.0), "Gujarat": (22.7, 71.5), "Haryana": (29.0, 76.1),
    "Himachal Pradesh": (31.8, 77.3), "Jharkhand": (23.6, 85.3),
    "Karnataka": (15.3, 75.7), "Kerala": (10.4, 76.3), "Madhya Pradesh": (23.5, 78.5),
    "Maharashtra": (19.8, 75.7), "Manipur": (24.7, 93.9), "Meghalaya": (25.5, 91.3),
    "Mizoram": (23.2, 92.8), "Nagaland": (26.1, 94.5), "Odisha": (20.5, 84.4),
    "Punjab": (31.0, 75.3), "Rajasthan": (26.8, 73.8), "Sikkim": (27.5, 88.5),
    "Tamil Nadu": (11.0, 78.5), "Telangana": (17.9, 79.0), "Tripura": (23.8, 91.3),
    "Uttar Pradesh": (27.0, 80.9), "Uttarakhand": (30.0, 79.0), "West Bengal": (22.9, 87.8),
    "Delhi": (28.6, 77.2), "Jammu and Kashmir": (33.7, 76.0), "Ladakh": (34.2, 77.6),
    "Puducherry": (11.9, 79.8), "Chandigarh": (30.7, 76.8),
    "Andaman and Nicobar Islands": (11.7, 92.7), "Lakshadweep": (10.5, 72.6),
}


def _point_segment_distance(point: list[float], start: list[float], end: list[float]) -> float:
    dx, dy = end[0] - start[0], end[1] - start[1]
    if dx == 0 and dy == 0:
        return math.hypot(point[0] - start[0], point[1] - start[1])
    position = max(
        0,
        min(
            1,
            ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy)
            / (dx * dx + dy * dy),
        ),
    )
    return math.hypot(
        point[0] - (start[0] + position * dx),
        point[1] - (start[1] + position * dy),
    )


def _simplify_line(points: list[list[float]], tolerance: float = 0.025) -> list[list[float]]:
    if len(points) < 3:
        return points
    distances = [
        _point_segment_distance(point, points[0], points[-1])
        for point in points[1:-1]
    ]
    if not distances:
        return [points[0], points[-1]]
    index = max(range(len(distances)), key=distances.__getitem__) + 1
    if distances[index - 1] > tolerance:
        left = _simplify_line(points[: index + 1], tolerance)
        right = _simplify_line(points[index:], tolerance)
        return left[:-1] + right
    return [points[0], points[-1]]


def _simplify_ring(ring: list[list[float]]) -> list[list[float]]:
    points = ring[:-1] if ring and ring[0] == ring[-1] else ring
    if len(points) < 4:
        return ring
    pivot = max(
        range(1, len(points)),
        key=lambda index: math.dist(points[index], points[0]),
    )
    simplified = _simplify_line(points[: pivot + 1])
    simplified += _simplify_line(points[pivot:] + [points[0]])[1:]
    if simplified[0] != simplified[-1]:
        simplified.append(simplified[0])
    return simplified


def _simplify_polygon(polygon: list[list[list[float]]]) -> list[list[list[float]]]:
    return [_simplify_ring(ring) for ring in polygon]


@lru_cache(maxsize=1)
def _load_map_boundaries() -> dict[str, object]:
    try:
        response = requests.get(MAP_URL, timeout=30)
        response.raise_for_status()
        source = response.json()
    except (requests.RequestException, ValueError):
        return {"type": "FeatureCollection", "features": []}
    if not isinstance(source, dict):
        return {"type": "FeatureCollection", "features": []}
    features = []
    for feature in source.get("features", []):
        properties = feature.get("properties", {})
        name = properties.get("NAME_1")
        geometry = feature.get("geometry", {})
        if not name or geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            continue
        if geometry["type"] == "Polygon":
            geometry["coordinates"] = _simplify_polygon(geometry["coordinates"])
        else:
            geometry["coordinates"] = [
                _simplify_polygon(polygon) for polygon in geometry["coordinates"]
            ]
        features.append(
            {
                "type": "Feature",
                "id": name,
                "properties": {"NAME_1": name},
                "geometry": geometry,
            }
        )
    return {"type": "FeatureCollection", "features": features}


def _layout(fig: go.Figure, height: int = 430) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=PALETTE["navy"]),
        margin=dict(l=12, r=12, t=64, b=24),
        title=dict(x=0.02, xanchor="left", font=dict(size=17)),
        hoverlabel=dict(bgcolor="white", font_size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    fig.update_xaxes(showgrid=False, linecolor="#DCE4E8")
    fig.update_yaxes(gridcolor="#E9EEF0", zeroline=False)
    return fig


def enrollment_trend(data: pd.DataFrame) -> go.Figure:
    national = summarize_national(data)
    fig = px.line(
        national,
        x="academic_year",
        y="enrollment_total",
        markers=True,
        title="Higher education enrollment | national state/UT aggregate",
        labels={"academic_year": "Academic year", "enrollment_total": "Enrolled students"},
        color_discrete_sequence=[PALETTE["teal"]],
        custom_data=["enrollment_female", "enrollment_male"],
    )
    fig.update_traces(
        line_width=3,
        marker_size=10,
        hovertemplate=(
            "<b>%{x}</b><br>Total: %{y:,.0f}<br>Female: %{customdata[0]:,.0f}"
            "<br>Male: %{customdata[1]:,.0f}<extra></extra>"
        ),
    )
    return _layout(fig)


def state_bar(data: pd.DataFrame, year: str, metric: str, title: str, top_n: int = 10) -> go.Figure:
    subset = data.loc[
        data["academic_year"].eq(year) & data[metric].notna(), ["state", metric]
    ].nlargest(top_n, metric).sort_values(metric)
    fig = px.bar(
        subset,
        x=metric,
        y="state",
        orientation="h",
        title=title,
        labels={metric: metric.replace("_", " ").title(), "state": "State / UT"},
        color=metric,
        color_continuous_scale=["#B6DAD7", PALETTE["teal"]],
        hover_data={metric: ":,.0f" if "enrollment" in metric else ":.2f"},
    )
    fig.update_layout(coloraxis_showscale=False)
    return _layout(fig, max(360, 28 * len(subset) + 110))


def institutional_mix(data: pd.DataFrame, year: str) -> go.Figure:
    national = summarize_national(data)
    selected = national.loc[national["academic_year"].eq(year)]
    if selected.empty:
        return _layout(go.Figure().update_layout(title="Institution management split unavailable"))
    row = selected.iloc[0]
    labels = ["Government colleges", "Private colleges"]
    values = [row.get("government_colleges", 0), row.get("private_colleges", 0)]
    fig = px.pie(
        names=labels,
        values=values,
        hole=0.62,
        title=f"College management mix | {year}",
        color=labels,
        color_discrete_map={labels[0]: PALETTE["navy"], labels[1]: PALETTE["coral"]},
    )
    fig.update_traces(textposition="inside", textinfo="percent+label", hovertemplate="%{label}: %{value:,.0f}<extra></extra>")
    return _layout(fig)


def institution_growth(data: pd.DataFrame) -> go.Figure:
    national = summarize_national(data)
    long = national.melt(
        id_vars="academic_year",
        value_vars=["universities", "colleges"],
        var_name="institution_type",
        value_name="institutions",
    )
    long["institution_type"] = long["institution_type"].map(
        {"universities": "Universities", "colleges": "Colleges"}
    )
    fig = px.line(
        long,
        x="academic_year",
        y="institutions",
        color="institution_type",
        markers=True,
        title="Reported universities and colleges | state/UT aggregate",
        labels={
            "academic_year": "Academic year",
            "institutions": "Institutions",
            "institution_type": "Institution type",
        },
        color_discrete_map={
            "Universities": PALETTE["teal"],
            "Colleges": PALETTE["navy"],
        },
        hover_data={"institutions": ":,.0f"},
    )
    return _layout(fig)


def gender_bar(data: pd.DataFrame, year: str, top_n: int = 10) -> go.Figure:
    subset = data.loc[
        data["academic_year"].eq(year),
        ["state", "enrollment_male", "enrollment_female", "enrollment_total"],
    ].nlargest(top_n, "enrollment_total")
    long = subset.melt(
        id_vars="state",
        value_vars=["enrollment_male", "enrollment_female"],
        var_name="gender",
        value_name="students",
    )
    long["gender"] = long["gender"].map(
        {"enrollment_male": "Male", "enrollment_female": "Female"}
    )
    fig = px.bar(
        long,
        x="state",
        y="students",
        color="gender",
        barmode="group",
        title=f"Enrollment by gender | largest {top_n} state/UT totals, {year}",
        labels={"state": "State / UT", "students": "Enrolled students", "gender": "Gender"},
        color_discrete_map={"Male": PALETTE["blue"], "Female": PALETTE["coral"]},
        hover_data={"students": ":,.0f"},
    )
    return _layout(fig)


def state_choropleth(data: pd.DataFrame, year: str, metric: str) -> go.Figure:
    subset = data.loc[
        data["academic_year"].eq(year) & data[metric].notna(), ["state", metric]
    ].copy()
    geojson = _load_map_boundaries()
    if geojson.get("features"):
        subset["map_name"] = subset["state"].map(
            lambda name: MAP_NAME_ALIASES.get(name, name)
        )
        combined_ut = subset.loc[
            subset["state"].eq("Dadra and Nagar Haveli and Daman and Diu")
        ].copy()
        if not combined_ut.empty:
            combined_ut["map_name"] = "Daman and Diu"
            subset = pd.concat([subset, combined_ut], ignore_index=True)
        fig = px.choropleth(
            subset,
            geojson=geojson,
            locations="map_name",
            featureidkey="id",
            color=metric,
            hover_name="state",
            color_continuous_scale="Teal",
            title=f"{metric.replace('_', ' ').title()} by state/UT | {year}",
            labels={metric: metric.replace("_", " ").title()},
        )
        fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
        return _layout(fig, 500)

    mapped = subset.loc[subset["state"].isin(STATE_CENTROIDS)].copy()
    mapped["latitude"] = mapped["state"].map(lambda name: STATE_CENTROIDS[name][0])
    mapped["longitude"] = mapped["state"].map(lambda name: STATE_CENTROIDS[name][1])
    fig = px.scatter_geo(
        mapped,
        lat="latitude",
        lon="longitude",
        size=metric if (mapped[metric] > 0).any() else None,
        color=metric,
        hover_name="state",
        hover_data={metric: ":,.1f"},
        scope="asia",
        title=f"{metric.replace('_', ' ').title()} by state/UT | {year} (boundary map unavailable)",
        color_continuous_scale="Teal",
    )
    fig.update_geos(
        lataxis_range=[5, 38],
        lonaxis_range=[67, 98],
        showcountries=True,
        countrycolor="#CBD4D8",
        showland=True,
        landcolor="#F3F6F5",
        showocean=True,
        oceancolor="white",
    )
    return _layout(fig, 500)


def indicator_heatmap(data: pd.DataFrame, year: str) -> go.Figure:
    matrix = correlation_matrix(data.loc[data["academic_year"].eq(year)])
    if matrix.empty:
        return _layout(go.Figure().update_layout(title="Insufficient data for correlation analysis"))
    labels = [column.replace("_", " ").title() for column in matrix.columns]
    fig = px.imshow(
        matrix,
        x=labels,
        y=labels,
        zmin=-1,
        zmax=1,
        color_continuous_scale="RdBu",
        origin="lower",
        text_auto=".2f",
        title=f"State-level indicator correlations | {year}",
        labels={"color": "Pearson r"},
        aspect="auto",
    )
    return _layout(fig, 520)


def ger_trend(data: pd.DataFrame, states: list[str] | None = None) -> go.Figure:
    subset = data.loc[data["ger_percent"].notna()].copy()
    if states:
        subset = subset.loc[subset["state"].isin(states)]
    fig = px.line(
        subset,
        x="academic_year",
        y="ger_percent",
        color="state",
        markers=True,
        title="Gross Enrollment Ratio (18–23 years) | based on 2011 population",
        labels={"academic_year": "Academic year", "ger_percent": "GER (%)", "state": "State / UT"},
        hover_data={"ger_percent": ":.2f"},
    )
    return _layout(fig)


def top_bottom_bar(data: pd.DataFrame, year: str, metric: str, count: int = 10) -> go.Figure:
    valid = data.loc[
        data["academic_year"].eq(year) & data[metric].notna(), ["state", metric]
    ]
    extremes = pd.concat([valid.nlargest(count, metric), valid.nsmallest(count, metric)])
    extremes = extremes.drop_duplicates("state").sort_values(metric)
    extremes["group"] = extremes[metric].rank(method="first", ascending=False).le(count).map(
        {True: "Top", False: "Bottom"}
    )
    fig = px.bar(
        extremes,
        x=metric,
        y="state",
        color="group",
        orientation="h",
        title=f"Highest and lowest {metric.replace('_', ' ')} | {year}",
        labels={metric: metric.replace("_", " ").title(), "state": "State / UT", "group": "Group"},
        color_discrete_map={"Top": PALETTE["teal"], "Bottom": PALETTE["coral"]},
        hover_data={metric: ":,.2f"},
    )
    return _layout(fig, max(400, len(extremes) * 24 + 110))
