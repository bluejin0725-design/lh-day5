import json
from pathlib import Path

import plotly.express as px
import streamlit as st


st.set_page_config(page_title="서울시 행정동별 출동건수", layout="wide")

DATA_PATH = Path(__file__).parent / "dong_emergency_count.geojson"
SEOUL_CITY_HALL = {"lat": 37.5665, "lon": 126.9780}


@st.cache_data
def load_geojson() -> dict:
    with DATA_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


geojson = load_geojson()
all_counts = [
    feature["properties"]["emergency_count"] for feature in geojson["features"]
]

st.title("서울시 행정동별 출동건수")
only_mokdong = st.toggle("목동만 보기", value=False)

features = geojson["features"]
if only_mokdong:
    features = [
        feature
        for feature in features
        if feature["properties"]["ADM_NM"]
        in {"목1동", "목2동", "목3동", "목4동", "목5동"}
    ]

filtered_geojson = {**geojson, "features": features}
records = [
    {
        "행정동 이름": feature["properties"]["ADM_NM"],
        "행정동 코드": feature["properties"]["ADM_CD"],
        "출동건수": feature["properties"]["emergency_count"],
    }
    for feature in features
]

fig = px.choropleth_map(
    records,
    geojson=filtered_geojson,
    locations="행정동 코드",
    featureidkey="properties.ADM_CD",
    color="출동건수",
    color_continuous_scale=[(0.0, "#ffffff"), (1.0, "#d7191c")],
    range_color=(min(all_counts), max(all_counts)),
    hover_name="행정동 이름",
    hover_data={
        "행정동 코드": True,
        "출동건수": False,
    },
    center=SEOUL_CITY_HALL,
    zoom=10.3,
    map_style="carto-positron",
    opacity=0.82,
)

fig.update_traces(marker_line_width=0.6, marker_line_color="#666666")
fig.update_layout(
    height=760,
    margin={"r": 0, "t": 0, "l": 0, "b": 0},
    coloraxis_colorbar={"title": "출동건수"},
)

st.plotly_chart(fig, use_container_width=True, config={"scrollZoom": True})
