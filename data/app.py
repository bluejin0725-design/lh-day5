import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(page_title="서울시 행정동별 출동건수", layout="wide")

DATA_PATH = Path(__file__).parent / "dong_emergency_count.geojson"
SEOUL_CITY_HALL = {"lat": 37.5665, "lon": 126.9780}


@st.cache_data(show_spinner="지도 데이터를 불러오는 중입니다...")
def load_geojson() -> dict:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"데이터 파일을 찾을 수 없습니다: {DATA_PATH.name}. "
            "app.py와 같은 폴더에 올려 주세요."
        )

    with DATA_PATH.open("r", encoding="utf-8") as file:
        data = json.load(file)

    required_fields = {"ADM_NM", "ADM_CD", "emergency_count"}
    features = data.get("features", [])
    if not features:
        raise ValueError("GeoJSON에 표시할 행정동 데이터가 없습니다.")

    for feature in features:
        properties = feature.get("properties", {})
        missing = required_fields - properties.keys()
        if missing:
            raise ValueError(
                "GeoJSON 필수 필드가 없습니다: " + ", ".join(sorted(missing))
            )

        # 지도 도형의 ID와 표 데이터의 ID 형식을 항상 문자열로 통일합니다.
        properties["ADM_CD"] = str(properties["ADM_CD"])
        properties["emergency_count"] = float(properties["emergency_count"])

    return data


try:
    geojson = load_geojson()
except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
    st.error(f"지도 데이터를 불러오지 못했습니다. {error}")
    st.stop()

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
records = pd.DataFrame([
    {
        "행정동 이름": feature["properties"]["ADM_NM"],
        "행정동 코드": feature["properties"]["ADM_CD"],
        "출동건수": feature["properties"]["emergency_count"],
    }
    for feature in features
])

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
fig.update_traces(
    customdata=records[["행정동 이름", "행정동 코드"]].to_numpy(),
    hovertemplate=(
        "<b>%{customdata[0]}</b><br>"
        "행정동 코드: %{customdata[1]}"
        "<extra></extra>"
    ),
)
fig.update_layout(
    height=760,
    margin={"r": 0, "t": 0, "l": 0, "b": 0},
    coloraxis_colorbar={"title": "출동건수"},
)

st.plotly_chart(fig, width="stretch", config={"scrollZoom": True})
