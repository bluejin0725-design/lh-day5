import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from pyproj import Transformer


st.set_page_config(page_title="서울시 소방 출동·시설 지도", layout="wide")

BASE_DIR = Path(__file__).resolve().parent
GEOJSON_PATH = BASE_DIR / "dong_emergency_count.geojson"
FACILITY_PATH = BASE_DIR / "seoul_fire_facilities.xlsx"
SEOUL_CITY_HALL = {"lat": 37.5665, "lon": 126.9780}
MOKDONG_NAMES = {"목1동", "목2동", "목3동", "목4동", "목5동"}


@st.cache_data(show_spinner="행정동 데이터를 불러오는 중입니다...")
def load_geojson() -> dict:
    if not GEOJSON_PATH.exists():
        raise FileNotFoundError(
            f"{GEOJSON_PATH.name} 파일을 app.py와 같은 폴더에 올려 주세요."
        )

    with GEOJSON_PATH.open("r", encoding="utf-8") as file:
        data = json.load(file)

    features = data.get("features", [])
    if not features:
        raise ValueError("GeoJSON에 표시할 행정동 데이터가 없습니다.")

    required_fields = {"ADM_NM", "ADM_CD", "emergency_count"}
    for feature in features:
        properties = feature.get("properties", {})
        missing = required_fields - properties.keys()
        if missing:
            raise ValueError(
                "GeoJSON 필수 필드가 없습니다: " + ", ".join(sorted(missing))
            )

        properties["ADM_CD"] = str(properties["ADM_CD"])
        properties["emergency_count"] = float(properties["emergency_count"])

    return data


@st.cache_data(show_spinner="소방시설 위치를 변환하는 중입니다...")
def load_facilities() -> pd.DataFrame:
    if not FACILITY_PATH.exists():
        raise FileNotFoundError(
            f"{FACILITY_PATH.name} 파일을 app.py와 같은 폴더에 올려 주세요."
        )

    facilities = pd.read_excel(FACILITY_PATH, engine="openpyxl")
    required_columns = {"서ㆍ센터ID", "서ㆍ센터명", "유형구분명", "X좌표", "Y좌표"}
    missing = required_columns - set(facilities.columns)
    if missing:
        raise ValueError(
            "시설 엑셀 필수 열이 없습니다: " + ", ".join(sorted(missing))
        )

    facilities["X좌표"] = pd.to_numeric(facilities["X좌표"], errors="coerce")
    facilities["Y좌표"] = pd.to_numeric(facilities["Y좌표"], errors="coerce")
    facilities = facilities.dropna(subset=["X좌표", "Y좌표"]).copy()
    if facilities.empty:
        raise ValueError("변환할 수 있는 X좌표·Y좌표가 없습니다.")

    # 원본 EPSG:5186 좌표를 웹 지도용 경위도 EPSG:4326으로 변환합니다.
    transformer = Transformer.from_crs("EPSG:5186", "EPSG:4326", always_xy=True)
    longitude, latitude = transformer.transform(
        facilities["X좌표"].to_numpy(), facilities["Y좌표"].to_numpy()
    )
    facilities["경도"] = longitude
    facilities["위도"] = latitude

    def classify_facility(row: pd.Series) -> str:
        if str(row["유형구분명"]).strip() == "소방서":
            return "소방서"
        if "구조대" in str(row["서ㆍ센터명"]):
            return "구조대"
        return "안전센터"

    facilities["시설 유형"] = facilities.apply(classify_facility, axis=1)
    facilities["시설명"] = facilities["서ㆍ센터명"].astype(str)
    facilities["시설 ID"] = facilities["서ㆍ센터ID"].astype(str)

    # 좌표계나 원본 데이터가 잘못된 경우 서울 밖의 비정상 좌표를 표시하지 않습니다.
    facilities = facilities[
        facilities["경도"].between(126.7, 127.3)
        & facilities["위도"].between(37.3, 37.8)
    ].copy()
    if facilities.empty:
        raise ValueError("좌표 변환 후 서울 범위에 포함되는 시설이 없습니다.")

    return facilities


try:
    geojson = load_geojson()
    facilities = load_facilities()
except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
    st.error(f"지도 데이터를 불러오지 못했습니다. {error}")
    st.stop()


st.title("서울시 행정동별 출동건수")
only_mokdong = st.toggle("목동만 보기", value=False)

all_counts = [
    feature["properties"]["emergency_count"]
    for feature in geojson["features"]
]
features = geojson["features"]
if only_mokdong:
    features = [
        feature
        for feature in features
        if feature["properties"]["ADM_NM"] in MOKDONG_NAMES
    ]

filtered_geojson = {**geojson, "features": features}
records = pd.DataFrame(
    [
        {
            "행정동 이름": feature["properties"]["ADM_NM"],
            "행정동 코드": feature["properties"]["ADM_CD"],
            "출동건수": feature["properties"]["emergency_count"],
        }
        for feature in features
    ]
)

dispatch_fig = px.choropleth_map(
    records,
    geojson=filtered_geojson,
    locations="행정동 코드",
    featureidkey="properties.ADM_CD",
    color="출동건수",
    color_continuous_scale=[(0.0, "#ffffff"), (1.0, "#d7191c")],
    range_color=(min(all_counts), max(all_counts)),
    hover_name="행정동 이름",
    hover_data={"행정동 코드": True, "출동건수": False},
    center=SEOUL_CITY_HALL,
    zoom=10.3,
    map_style="carto-positron",
    opacity=0.82,
)
dispatch_fig.update_traces(
    marker_line_width=0.6,
    marker_line_color="#666666",
    customdata=records[["행정동 이름", "행정동 코드"]].to_numpy(),
    hovertemplate=(
        "<b>%{customdata[0]}</b><br>"
        "행정동 코드: %{customdata[1]}"
        "<extra></extra>"
    ),
)
dispatch_fig.update_layout(
    height=760,
    margin={"r": 0, "t": 0, "l": 0, "b": 0},
    coloraxis_colorbar={"title": "출동건수"},
)
st.plotly_chart(dispatch_fig, width="stretch", config={"scrollZoom": True})


st.divider()
st.header("서울시 소방서·안전센터·구조대 위치")
st.caption("원본 EPSG:5186 좌표를 EPSG:4326 경위도로 변환해 표시했습니다.")

facility_fig = px.scatter_map(
    facilities,
    lat="위도",
    lon="경도",
    color="시설 유형",
    color_discrete_map={
        "소방서": "#d7191c",
        "안전센터": "#111111",
        "구조대": "#1f77b4",
    },
    category_orders={"시설 유형": ["소방서", "안전센터", "구조대"]},
    hover_name="시설명",
    hover_data={
        "시설 유형": True,
        "시설 ID": True,
        "위도": ":.6f",
        "경도": ":.6f",
    },
    center=SEOUL_CITY_HALL,
    zoom=10.3,
    map_style="carto-positron",
)
facility_fig.update_traces(marker={"size": 11, "opacity": 0.88})
facility_fig.update_layout(
    height=760,
    margin={"r": 0, "t": 0, "l": 0, "b": 0},
    legend={
        "title": {"text": "시설 유형"},
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.01,
        "xanchor": "left",
        "x": 0,
    },
)
st.plotly_chart(facility_fig, width="stretch", config={"scrollZoom": True})

counts = facilities["시설 유형"].value_counts()
st.caption(
    "표시 시설: "
    f"소방서 {counts.get('소방서', 0):,}개 · "
    f"안전센터 {counts.get('안전센터', 0):,}개 · "
    f"구조대 {counts.get('구조대', 0):,}개"
)
