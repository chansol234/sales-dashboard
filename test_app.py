# 대시보드 자동 테스트 (표준 라이브러리 unittest + Streamlit AppTest)
#   실행: .venv/Scripts/python.exe -X utf8 -m unittest -v test_app.py
# 원본 CSV는 읽기만 하고, 파일을 훼손하는 시험은 임시 폴더의 복사본으로 함
import csv
import datetime as dt
import hashlib
import json
import shutil
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

# Streamlit 내부 함수: 그래프에 전달된 데이터를 표로 되돌림 (1.67.0에서 확인)
from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
from streamlit.testing.v1 import AppTest

PROJECT = Path(__file__).resolve().parent
APP_PATH = PROJECT / "app.py"
CSV_PATH = PROJECT / "sales_sample.csv"
CSV_SHA256 = "8ac713c7e0a3bda85687d841e7d12e01c47f928e01af50e01d0c035aaae6d24a"
INFO_TEXT = "선택한 조건에 해당하는 데이터가 없습니다. 조건을 넓혀 보세요."

# 기대값은 app.py(pandas)와 다른 방법인 csv 모듈로 직접 계산
with open(CSV_PATH, encoding="utf-8-sig", newline="") as file:
    ROWS = [
        (dt.date.fromisoformat(r["date"]), r["region"], r["category"], int(r["sales"]), int(r["quantity"]))
        for r in csv.DictReader(file)
    ]
REGIONS = sorted({r[1] for r in ROWS})
FIRST_DAY = min(r[0] for r in ROWS)
LAST_DAY = max(r[0] for r in ROWS)
ORIGINAL = CSV_PATH.read_bytes()


def group_sum(rows, key):
    result = defaultdict(int)
    for row in rows:
        result[key(row)] += row[3]
    return dict(result)


def charts(at):
    return at.get("arrow_vega_lite_chart") + at.get("vega_lite_chart")


def chart_data(chart):
    table = convert_arrow_bytes_to_pandas_df(chart.proto.datasets[0].data.data)
    return list(zip(table.iloc[:, 0], table.iloc[:, 1]))


def chart_spec(chart):
    spec = json.loads(chart.proto.spec)
    return spec["layer"][0] if "layer" in spec else spec  # 선 그래프는 layer 구조


class TempProject(unittest.TestCase):
    """테스트마다 app.py와 CSV를 임시 폴더에 복사해서 사용"""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)  # 테스트가 끝나면 임시 폴더 삭제
        self.folder = Path(folder.name)
        shutil.copy(APP_PATH, self.folder / "app.py")
        self.csv = self.folder / "sales_sample.csv"
        self.csv.write_bytes(ORIGINAL)

    def start(self):
        return AppTest.from_file(str(self.folder / "app.py"), default_timeout=60).run()

    def select(self, at, regions=None, category="전체", period=None):
        at.sidebar.multiselect[0].set_value(REGIONS if regions is None else regions)
        at.sidebar.selectbox[0].set_value(category)
        at.sidebar.slider[0].set_value(period or (FIRST_DAY, LAST_DAY))
        return at.run()


class FilterTest(TempProject):
    def verify(self, regions=None, category="전체", period=None, total=None, count=None):
        """지표·그래프·상세 표·경영 판단이 모두 같은 조건을 따르는지 확인"""
        at = self.select(self.start(), regions, category, period)
        regions = REGIONS if regions is None else regions
        start, end = period or (FIRST_DAY, LAST_DAY)
        rows = [r for r in ROWS if r[1] in regions and category in ("전체", r[2]) and start <= r[0] <= end]
        sales = sum(r[3] for r in rows)
        if total is not None:  # 과제에서 정한 검산값과도 비교
            self.assertEqual((sales, len(rows)), (total, count))

        self.assertFalse(at.exception)
        self.assertFalse(at.error)
        self.assertEqual([m.value for m in at.sidebar.markdown], [f"선택 조건: {len(rows):,}건 / 전체 {len(ROWS):,}건"])
        self.assertEqual(
            [m.value for m in at.metric],
            [f"{sales:,}원", f"{len(rows):,}건", f"{sales / len(rows):,.0f}원", f"{sum(r[4] for r in rows):,}개"],
        )

        # 그래프 3개: 데이터 값과 순서
        monthly = sorted(group_sum(rows, lambda r: r[0].strftime("%Y-%m")).items())
        by_region = sorted(group_sum(rows, lambda r: r[1]).items(), key=lambda item: -item[1])
        by_category = sorted(group_sum(rows, lambda r: r[2]).items(), key=lambda item: -item[1])
        self.assertEqual(len(charts(at)), 3)
        for chart, expected in zip(charts(at), [monthly, by_region, by_category]):
            self.assertEqual(chart_data(chart), expected)
        for chart in charts(at)[1:]:
            self.assertEqual(chart_spec(chart)["encoding"]["x"]["sort"], {"field": "매출", "order": "descending"})

        # 상세 표: 모든 행이 같은지
        table = at.dataframe[0].value
        got = [(a.date(), b, c, int(d), int(e)) for a, b, c, d, e in table.itertuples(index=False)]
        self.assertEqual(got, rows)

        # 경영 판단: 총매출과 1위 값, 항목이 하나뿐일 때의 문구
        text = next(m.value for m in at.markdown if "총매출" in m.value)
        self.assertIn(f"총매출 {sales:,}원", text)
        for ranking, word in [(by_region, "지역"), (by_category, "카테고리")]:
            name, value = ranking[0]
            if len(ranking) == 1:
                self.assertIn(f"조회된 {word}은 **{name}**뿐" if word == "지역" else f"조회된 {word}는 **{name}**뿐", text)
            else:
                self.assertIn(f"**{name}**({value:,}원, 선택 조건 총매출의 {value / sales:.1%})", text)
        return at

    def test_all(self):
        at = self.verify(total=56835400, count=150)
        self.assertEqual([m.value for m in at.metric], ["56,835,400원", "150건", "378,903원", "419개"])
        self.assertEqual(chart_spec(charts(at)[0])["mark"]["type"], "line")

    def test_region_seoul(self):
        self.verify(regions=["서울"], total=11395900, count=36)

    def test_category_electronics(self):
        self.verify(category="전자제품", total=38489100, count=27)

    def test_period_april_single_month(self):
        at = self.verify(period=(dt.date(2026, 4, 1), dt.date(2026, 4, 30)), total=9344000, count=16)
        self.assertEqual(chart_spec(charts(at)[0])["mark"]["type"], "bar")  # 한 달이면 막대
        self.assertTrue(any("2026-04 매출: 9,344,000원" in c.value for c in at.caption))

    def test_combined_region_category_period(self):
        self.verify(["부산", "서울"], "의류", (dt.date(2026, 3, 1), dt.date(2026, 5, 31)), 1118500, 6)

    def test_combined_single_region_and_category(self):
        self.verify(["대전"], "전자제품", total=9195200, count=6)


class EmptyResultTest(TempProject):
    def assert_empty_then_recover(self, **condition):
        at = self.select(self.start(), **condition)
        self.assertFalse(at.exception)
        self.assertEqual([i.value for i in at.info], [INFO_TEXT])
        self.assertEqual((len(at.metric), len(charts(at)), len(at.dataframe)), (0, 0, 0))
        self.select(at)  # 조건 복구
        self.assertFalse(at.exception)
        self.assertEqual([m.value for m in at.metric][:2], ["56,835,400원", "150건"])
        self.assertEqual((len(charts(at)), len(at.dataframe)), (3, 1))

    def test_no_region(self):
        self.assert_empty_then_recover(regions=[])

    def test_no_matching_rows(self):
        self.assert_empty_then_recover(regions=["서울"], period=(dt.date(2026, 1, 2), dt.date(2026, 1, 2)))


class BadFileTest(TempProject):
    def assert_guarded(self, content, message):
        """정상 실행(캐시 생성) -> 파일 훼손 -> 안내 확인 -> 복구"""
        at = self.start()
        self.assertEqual(len(at.metric), 4)
        self.csv.unlink()
        if content is not None:
            self.csv.write_bytes(content)
        at.run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.error), 1)
        self.assertIn(message, at.error[0].value)
        self.assertEqual((len(at.metric), len(charts(at)), len(at.dataframe)), (0, 0, 0))
        self.csv.write_bytes(ORIGINAL)
        at.run()
        self.assertEqual((len(at.error), len(at.metric)), (0, 4))

    def lines(self):
        return ORIGINAL.decode("utf-8-sig").splitlines()

    def make(self, data_line):
        return (self.lines()[0] + "\n" + data_line + "\n").encode("utf-8-sig")

    def test_missing_file(self):
        self.assert_guarded(None, "찾을 수 없습니다")

    def test_missing_each_required_column(self):
        header = self.lines()[0].split(",")
        for index, name in enumerate(header):
            with self.subTest(column=name):
                kept = [",".join(v for i, v in enumerate(line.split(",")) if i != index) for line in self.lines()]
                self.assert_guarded("\n".join(kept).encode("utf-8-sig"), f"필수 열이 없습니다: {name}")

    def test_zero_byte_file(self):
        self.assert_guarded(b"", "비어 있습니다")

    def test_header_only(self):
        self.assert_guarded((self.lines()[0] + "\n").encode("utf-8-sig"), "데이터 행이 없습니다")

    def test_wrong_encoding(self):
        self.assert_guarded("\n".join(self.lines()).encode("cp949"), "UTF-8")

    def test_broken_quote(self):
        self.assert_guarded(self.make('2026-01-01,"a,b,1,1'), "형식이 깨져")

    def test_text_in_sales(self):
        self.assert_guarded(self.make("2026-01-01,a,b,abc,1"), "읽을 수 없는 값")

    def test_invalid_date(self):
        self.assert_guarded(self.make("not-a-date,a,b,1,1"), "읽을 수 없는 값")

    def test_blank_value(self):
        self.assert_guarded(self.make("2026-01-01,a,b,,1"), "빈칸")

    def test_unreadable_path(self):
        self.csv.unlink()
        self.csv.mkdir()  # 파일 자리에 폴더가 있으면 읽기 실패
        at = self.start()
        self.assertFalse(at.exception)
        self.assertIn("열 수 없습니다", at.error[0].value)

    def test_single_day_data(self):
        self.csv.write_bytes(self.make("2026-01-01,서울,식품,1000,1"))
        at = self.start()
        self.assertFalse(at.exception)
        self.assertEqual(at.metric[0].value, "1,000원")


class ProjectTest(unittest.TestCase):
    def test_syntax(self):
        for name in ["app.py", "check_empty.py", "pandas_practice.py"]:
            with self.subTest(file=name):
                compile((PROJECT / name).read_text(encoding="utf-8"), name, "exec")

    def test_original_csv_unchanged(self):
        self.assertEqual(hashlib.sha256(CSV_PATH.read_bytes()).hexdigest(), CSV_SHA256)


if __name__ == "__main__":
    unittest.main()
