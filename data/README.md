# 서울시 행정동별 출동건수 지도

Plotly의 choropleth map을 이용해 행정동별 출동건수를 흰색에서 빨간색으로 표현하는 Streamlit 앱입니다.

## GitHub에 올릴 파일

아래 파일 4개를 같은 폴더에 둡니다.

- `app.py`
- `dong_emergency_count.geojson`
- `requirements.txt`
- `README.md`

## 로컬 실행

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Community Cloud 배포

1. 이 폴더의 파일을 GitHub 저장소에 업로드합니다.
2. [Streamlit Community Cloud](https://share.streamlit.io/)에서 **Create app**을 선택합니다.
3. 저장소와 브랜치를 선택하고 **Main file path**를 `app.py`로 지정합니다.
4. 배포를 실행합니다.

별도의 Mapbox 토큰은 필요하지 않습니다.

