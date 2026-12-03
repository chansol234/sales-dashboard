# 데이터 건강검진 및 검산 연습용 코드 (app.py와 별개, 원본 CSV는 읽기만 함)
import pandas as pd

pd.set_option("display.width", 120)  # 표가 줄바꿈되지 않게 폭 넓히기


def 제목(글):
    print(f"\n===== {글} =====")


# ---------- 1. 데이터 읽기 ----------
df = pd.read_csv("sales_sample.csv", encoding="utf-8-sig")  # BOM 제거하며 읽기
df["date"] = pd.to_datetime(df["date"])  # 문자열 -> 날짜형
df["month"] = df["date"].dt.month  # 월 번호(1~12) 열: 월별 집계용 (원본 파일은 안 바뀜)

# ---------- 2. 데이터 건강검진 ----------
제목("건강검진")
print("행 개수:", df.shape[0], "/ 열 개수:", df.shape[1] - 1, "(month 열 제외)")
print("\n[열 이름과 자료형]")
print(df.drop(columns="month").dtypes)
print("\n[상위 5행]")
print(df.drop(columns="month").head())
print("\n[열별 결측값 개수]")
print(df.drop(columns="month").isna().sum())
중복수 = df.drop(columns="month").duplicated().sum()  # 삭제하지 않고 건수만 센다
print("\n완전히 동일한 행(중복) 개수:", 중복수)
print("시작일:", df["date"].min().date(), "/ 종료일:", df["date"].max().date())
print("지역 종류:", sorted(df["region"].unique()))
print("카테고리 종류:", sorted(df["category"].unique()))
print("\n[sales·quantity 최솟값/최댓값/평균]")
print(df[["sales", "quantity"]].agg(["min", "max", "mean"]))
print("음수 매출 행:", (df["sales"] < 0).sum(), "건 / 음수 수량 행:", (df["quantity"] < 0).sum(), "건")

# ---------- 3. 매출 집계 ----------
제목("매출 집계")
총매출 = df["sales"].sum()
주문건수 = len(df)
평균주문액 = df["sales"].mean()
총수량 = df["quantity"].sum()
print(f"총 매출: {총매출:,}원")
print(f"전체 주문 건수: {주문건수}건")
print(f"평균 주문액: {평균주문액:,.2f}원")
print(f"총 판매 수량: {총수량}개")


def 집계(기준열):
    """기준 열별 매출 합계와 주문 건수를 표로 만든다."""
    return df.groupby(기준열).agg(매출합계=("sales", "sum"), 주문건수=("sales", "size"))


지역별 = 집계("region")
카테고리별 = 집계("category")
월별 = 집계("month")
print("\n[지역별]\n", 지역별)
print("\n[카테고리별]\n", 카테고리별)
print("\n[월별]\n", 월별)

# ---------- 4. 강의자료 pandas 실습 ----------
제목("강의자료 실습")
print("서울 & 매출 10만원 이상 주문 건수:", len(df[(df["region"] == "서울") & (df["sales"] >= 100000)]))
print("\n지역별 매출 합계(큰 순서):\n", df.groupby("region")["sales"].sum().sort_values(ascending=False))
print("\n부산 총 매출:", f"{df[df['region'] == '부산']['sales'].sum():,}원")
print("\n카테고리별 평균 주문액(큰 순서):\n", df.groupby("category")["sales"].mean().sort_values(ascending=False))
print("\n3월 & 매출 20만원 이상 주문 건수:", len(df[(df["month"] == 3) & (df["sales"] >= 200000)]))

# ---------- 5. 자동 검산 ----------
제목("자동 검산")
# 기준값: pandas를 쓰지 않고 파이썬 반복문으로 직접 더한 값 (다른 방법으로 계산해 비교)
직접합계 = 0
for 값 in df["sales"].tolist():
    직접합계 += 값
검산 = [
    ("총매출 (sum vs 반복문 합)", 총매출, 직접합계),
    ("지역별 매출 합 = 총매출", 지역별["매출합계"].sum(), 총매출),
    ("카테고리별 매출 합 = 총매출", 카테고리별["매출합계"].sum(), 총매출),
    ("월별 매출 합 = 총매출", 월별["매출합계"].sum(), 총매출),
    ("지역별 주문건수 합 = 전체 건수", 지역별["주문건수"].sum(), 주문건수),
    ("카테고리별 주문건수 합 = 전체 건수", 카테고리별["주문건수"].sum(), 주문건수),
    ("월별 주문건수 합 = 전체 건수", 월별["주문건수"].sum(), 주문건수),
]
실패 = 0
for 이름, 왼쪽, 오른쪽 in 검산:
    결과 = "통과" if 왼쪽 == 오른쪽 else "실패"
    실패 += 결과 == "실패"
    print(f"[{결과}] {이름}: {왼쪽:,} vs {오른쪽:,}")
print("\n검산 결과:", "모두 통과" if 실패 == 0 else f"{실패}건 실패")
