import io  # 메모리에 있는 내용을 파일처럼 다루는 표준 라이브러리
from pathlib import Path  # 파일 경로를 다루는 표준 라이브러리

import pandas as pd  # 표 데이터를 다루는 라이브러리
import streamlit as st  # 화면을 만드는 라이브러리

# app.py가 있는 폴더를 기준으로 CSV 위치를 정함 (어디서 실행해도 같은 파일을 읽음)
CSV_PATH = Path(__file__).parent / "sales_sample.csv"
REQUIRED_COLUMNS = ["date", "region", "category", "sales", "quantity"]  # 꼭 있어야 하는 열


class DataError(Exception):
    """CSV 내용이 대시보드에 쓸 수 없는 상태일 때 알리는 오류"""


@st.cache_data  # 파일 내용(content)이 같을 때만 저장해 둔 결과를 다시 사용
def load_data(content):
    df = pd.read_csv(io.BytesIO(content), encoding="utf-8-sig")  # utf-8-sig: 파일 앞의 BOM 제거

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]  # 빠진 열 찾기
    if missing:
        raise DataError(f"CSV에 필수 열이 없습니다: {', '.join(missing)}")
    if df.empty:  # 열 이름만 있고 데이터 행이 없는 경우
        raise DataError("CSV에 데이터 행이 없습니다.")
    if df[REQUIRED_COLUMNS].isna().any().any():  # 빈칸은 임의로 지우지 않고 알려 줌
        raise DataError("CSV의 필수 열에 빈칸이 있습니다. 원본 데이터를 확인해 주세요.")

    try:
        df["date"] = pd.to_datetime(df["date"])  # 글자 -> 날짜형
        df["sales"] = pd.to_numeric(df["sales"])  # 숫자가 아니면 여기서 오류
        df["quantity"] = pd.to_numeric(df["quantity"])
    except ValueError:
        raise DataError("날짜 또는 숫자로 읽을 수 없는 값이 있습니다. date, sales, quantity 열을 확인해 주세요.")
    return df


def stop_with_error(message):
    st.error(message)  # 빨간 안내 상자
    st.stop()  # 여기서 실행 중단


# 페이지 설정: 가장 먼저 한 번만 호출해야 함 (wide = 화면 전체 폭 사용)
st.set_page_config(page_title="영업팀 매출 대시보드", layout="wide")

# 제목 (데이터를 못 읽어도 어떤 화면인지 알 수 있게 먼저 표시)
st.title("영업팀 지역·제품별 매출 분석 대시보드")

# ---------- 데이터 불러오기와 파일 방어 ----------
try:
    # 파일은 매번 새로 읽음 -> 파일이 사라지거나 바뀌면 캐시에 가려지지 않음
    df = load_data(CSV_PATH.read_bytes())
except FileNotFoundError:
    stop_with_error(f"데이터 파일 {CSV_PATH.name}을 찾을 수 없습니다. app.py와 같은 폴더에 넣어 주세요.")
except OSError:
    stop_with_error(f"데이터 파일 {CSV_PATH.name}을 열 수 없습니다. 파일 권한과 상태를 확인해 주세요.")
except pd.errors.EmptyDataError:
    stop_with_error("CSV 파일이 비어 있습니다. 원본 파일을 다시 넣어 주세요.")
except UnicodeDecodeError:
    stop_with_error("CSV 글자를 읽을 수 없습니다. UTF-8 형식으로 저장된 파일인지 확인해 주세요.")
except pd.errors.ParserError:
    stop_with_error("CSV 형식이 깨져 읽을 수 없습니다. 쉼표와 따옴표를 확인해 주세요.")
except DataError as error:
    stop_with_error(str(error))

# 데이터 출처 및 기준 기간 캡션 (데이터에서 시작일·종료일을 직접 계산)
st.caption(
    f"데이터 출처: {CSV_PATH.name} | "
    f"기준 기간: {df['date'].min():%Y-%m-%d} ~ {df['date'].max():%Y-%m-%d}"
)

# ---------- 조건 필터 (왼쪽 사이드바) ----------
st.sidebar.title("조건 선택")

# 지역: 여러 개 선택, 기본값은 전체 지역
regions = sorted(df["region"].unique())
selected_regions = st.sidebar.multiselect("지역", regions, default=regions)

# 카테고리: 하나 선택, "전체"는 모든 카테고리를 뜻함
categories = sorted(df["category"].unique())
selected_category = st.sidebar.selectbox("카테고리", ["전체"] + categories)

# 조회 기간: 기본값은 원본 데이터의 첫날 ~ 마지막 날
first_day = df["date"].min().date()
last_day = df["date"].max().date()
if first_day < last_day:
    start_day, end_day = st.sidebar.slider(
        "조회 기간", min_value=first_day, max_value=last_day,
        value=(first_day, last_day), format="YYYY-MM-DD",
    )
else:
    # 데이터가 하루치뿐이면 슬라이더는 오류가 나므로 날짜만 알려 줌
    start_day, end_day = first_day, last_day
    st.sidebar.caption(f"조회 기간: {first_day:%Y-%m-%d} (하루치 데이터)")

# "전체"면 모든 카테고리, 아니면 고른 것 하나만 목록에 담음
category_list = categories if selected_category == "전체" else [selected_category]

# 세 조건을 모두 만족(&)하는 행만 남김. between은 시작일과 종료일을 포함
filtered = df[
    df["region"].isin(selected_regions)
    & df["category"].isin(category_list)
    & df["date"].between(pd.Timestamp(start_day), pd.Timestamp(end_day))
]

st.sidebar.write(f"선택 조건: {len(filtered):,}건 / 전체 {len(df):,}건")

# ---------- 0건 방어: 계산할 데이터가 없으면 안내만 하고 중단 ----------
if filtered.empty:
    st.info("선택한 조건에 해당하는 데이터가 없습니다. 조건을 넓혀 보세요.")
    st.stop()  # 아래의 지표·그래프·표 코드는 실행하지 않음

# ---------- 집계 (지표·그래프·표·경영 판단이 모두 같은 filtered를 사용) ----------
total_sales = filtered["sales"].sum()  # 총 매출
order_count = len(filtered)  # 주문 건수 = 행 수
avg_order = filtered["sales"].mean()  # 평균 주문액
total_quantity = filtered["quantity"].sum()  # 총 판매 수량

# 월별 매출: "2026-01" 형태의 글자로 묶고 시간순 정렬
monthly = (
    filtered.groupby(filtered["date"].dt.strftime("%Y-%m"))["sales"].sum().sort_index()
    .rename_axis("월").reset_index(name="매출")
)
# 지역별·카테고리별 매출: 매출이 큰 순서로 정렬
by_region = (
    filtered.groupby("region")["sales"].sum().sort_values(ascending=False)
    .rename_axis("지역").reset_index(name="매출")
)
by_category = (
    filtered.groupby("category")["sales"].sum().sort_values(ascending=False)
    .rename_axis("카테고리").reset_index(name="매출")
)

# 본문 탭 2개
tab_summary, tab_detail = st.tabs(["요약 분석", "상세 데이터"])

with tab_summary:
    # 지표 카드 4개를 가로로 배치 (:, 는 천 단위 쉼표)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("총 매출", f"{total_sales:,}원")
    col2.metric("주문 건수", f"{order_count:,}건")
    col3.metric("평균 주문액", f"{avg_order:,.0f}원")  # .0f: 원 단위 반올림
    col4.metric("총 판매 수량", f"{total_quantity:,}개")

    # 월별 추이: 선 그래프
    st.subheader("월별 매출 추이 (단위: 원)")
    if len(monthly) == 1:
        # 점 1개로는 선이 그려지지 않으므로 막대로 표시하고 금액도 글로 적음
        st.bar_chart(monthly, x="월", y="매출", x_label="월", y_label="매출(원)")
        st.caption(f"{monthly.iloc[0]['월']} 매출: {monthly.iloc[0]['매출']:,}원 (한 달만 조회되어 막대로 표시)")
    else:
        st.line_chart(monthly, x="월", y="매출", x_label="월", y_label="매출(원)")

    # 지역별·카테고리별: 막대 그래프를 좌우로 배치
    left, right = st.columns(2)
    with left:
        st.subheader("지역별 매출 비교 (단위: 원)")
        # sort="-매출": 매출이 큰 막대부터 표시
        st.bar_chart(by_region, x="지역", y="매출", y_label="매출(원)", sort="-매출")
    with right:
        st.subheader("카테고리별 매출 비교 (단위: 원)")
        st.bar_chart(by_category, x="카테고리", y="매출", y_label="매출(원)", sort="-매출")

    # 경영 판단: 정렬된 표의 첫 줄이 1위
    top_region = by_region.iloc[0]
    top_category = by_category.iloc[0]
    st.subheader("이 화면으로 내릴 수 있는 경영 판단")

    # 항목이 하나뿐이면 "1위"나 "100%"가 의미 없으므로 문장을 다르게 만듦
    if len(by_region) == 1:
        region_text = f"조회된 지역은 **{top_region['지역']}**뿐이고"
    else:
        region_text = (
            f"매출 1위 지역은 **{top_region['지역']}**({top_region['매출']:,}원, "
            f"선택 조건 총매출의 {top_region['매출'] / total_sales:.1%})이고"
        )
    if len(by_category) == 1:
        category_text = f"조회된 카테고리는 **{top_category['카테고리']}**뿐입니다."
    else:
        category_text = (
            f"1위 카테고리는 **{top_category['카테고리']}**({top_category['매출']:,}원, "
            f"선택 조건 총매출의 {top_category['매출'] / total_sales:.1%})입니다."
        )
    # 비교할 대상이 있을 때만 우선 점검을 제안
    if len(by_region) == 1 and len(by_category) == 1:
        action_text = "비교하려면 지역이나 카테고리 조건을 넓혀 보고, "
    else:
        action_text = "1위 항목을 우선 점검하되, "

    st.write(
        f"현재 선택 조건의 총매출 {total_sales:,}원 기준으로, {region_text}, {category_text} "
        f"{action_text}매출만으로는 수익성이나 시장 성장성을 알 수 없으므로 원가·비교 기간 자료를 따로 확인해야 합니다."
    )

with tab_detail:
    # 화면에 보여 줄 때만 열 이름을 한글로 바꿈 (원본 df와 CSV는 그대로)
    detail = filtered.rename(
        columns={"date": "날짜", "region": "지역", "category": "카테고리", "sales": "매출", "quantity": "수량"}
    )
    st.dataframe(
        detail,
        width="stretch",  # 화면 폭에 맞춤
        hide_index=True,  # 행 번호 숨기기
        column_config={
            "날짜": st.column_config.DateColumn(format="YYYY-MM-DD"),
            # 값은 숫자 그대로 두고 표시만 쉼표를 넣음 -> 열 제목 클릭 정렬이 숫자 기준
            "매출": st.column_config.NumberColumn("매출(원)", format="localized"),
            "수량": st.column_config.NumberColumn("수량(개)", format="localized"),
        },
    )
