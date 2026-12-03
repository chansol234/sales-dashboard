# 영업팀 지역·제품별 매출 분석 대시보드

AI 개발환경의 이해 13주차 Streamlit 대시보드 실습 과제입니다.
지역·카테고리·기간 조건을 바꾸며 매출 지표, 그래프, 상세 데이터를 확인합니다.

- 공개 URL: https://chansol-sales-dashboard.streamlit.app/
- GitHub 저장소: https://github.com/chansol234/sales-dashboard

## 데이터 출처

- 파일: `sales_sample.csv` (교수님 제공 수업용 샘플 데이터)
- 기간: 2026-01-01 ~ 2026-10-30, 150건
- 열: `date`(날짜), `region`(지역), `category`(카테고리), `sales`(매출, 원), `quantity`(수량)
- 원본은 수정하지 않으며, 행 삭제나 이상치 제거를 하지 않습니다.

## 주요 기능

- 조건 필터: 지역(여러 개), 카테고리(하나 또는 전체), 조회 기간
- 지표 4개: 총 매출, 주문 건수, 평균 주문액, 총 판매 수량
- 그래프 3개: 월별 매출 추이, 지역별 매출 비교, 카테고리별 매출 비교
- 상세 데이터 표 (열 제목을 눌러 정렬)
- 선택 조건 기준의 경영 판단 문구
- 0건 조건, CSV 파일·필수 열 누락, 읽기 실패 시 한국어 안내

모든 지표·그래프·표·경영 판단은 같은 필터 결과를 사용합니다.

## 실행 방법 (Windows, Python 3.13)

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m streamlit run app.py
```

브라우저에서 http://localhost:8501 을 엽니다.

## 0건 조작 방법

왼쪽 사이드바의 지역 선택을 모두 해제합니다.

## 검산 결과 (전체 선택 기준)

| 항목 | 값 |
|---|---|
| 총 매출 | 56,835,400원 |
| 주문 건수 | 150건 |
| 평균 주문액 | 378,903원 (반올림) |
| 총 판매 수량 | 419개 |
| 매출 1위 지역 | 부산 16,483,100원 |
| 매출 1위 카테고리 | 전자제품 38,489,100원 |
| 최고 / 최저 매출 월 | 4월 9,344,000원 / 6월 2,124,100원 |

- 엑셀 직접 검산 7개 항목 일치 (작성자 확인)
- `pandas_practice.py` 자동 검산 7개 통과

## 테스트 실행 방법

```bash
# 전체 자동 테스트
.venv/Scripts/python.exe -X utf8 -m unittest -v test_app.py

# 0건 처리만 빠르게 점검
.venv/Scripts/python.exe -X utf8 check_empty.py

# 데이터 건강검진 및 검산
.venv/Scripts/python.exe -X utf8 pandas_practice.py
```

### 테스트 기록

| 날짜 | 항목 | 결과 |
|---|---|---|
| 2026-12-03 | `test_app.py` 21개 (필터, 0건, 파일 방어, 문법, CSV 해시) | 통과 |
| 2026-12-03 | `check_empty.py` 직접 실행 | 통과 |
| 2026-12-03 | 브라우저에서 0건 안내와 서울 재선택 복구 (작성자 확인) | 정상 |
| 2026-12-03 | 개발 PC의 Claude Code hook 자동 실행 (`app.py` 임시 주석 추가·제거, 2회) | 통과 |
| 2026-12-03 | `pandas_practice.py` 자동 검산 7개 | 통과 |
| 2026-12-03 | 엑셀 직접 검산 7개 (작성자 확인) | 일치 |
| 2026-12-03 | Streamlit Community Cloud 공개 환경에서 대시보드 실행 (작성자 확인) | 정상 |
| 2026-12-03 | 로그인하지 않은 다른 기기에서 공개 URL 접속 (작성자 확인) | 정상 |
| 2026-12-03 | 공개 환경: 지역 전체 해제 시 0건 안내, 재선택 시 복구 (작성자 확인) | 정상 |

## Claude Code hook 실습

개발 중에는 Claude Code의 PostToolUse hook으로, `app.py`나 `check_empty.py`를
Edit/Write 도구로 고칠 때 `check_empty.py`가 자동 실행되게 했습니다.
hook 설정 파일은 개발 PC에만 두며 이 저장소에는 포함하지 않습니다.

## 파일 구성

| 파일 | 설명 |
|---|---|
| `app.py` | 대시보드 화면 코드 |
| `sales_sample.csv` | 원본 데이터 |
| `requirements.txt` | 필요한 라이브러리와 버전 |
| `pandas_practice.py` | 데이터 건강검진·검산 연습 코드 |
| `test_app.py` | 자동 테스트 |
| `check_empty.py` | 0건 처리 점검 |
| `README.md` | 프로젝트 설명 |
| `.gitignore` | 저장소에서 제외할 파일 목록 |
| `.gitattributes` | CSV를 원본 바이트 그대로 저장하는 설정 |

## 한계

매출 데이터만 있으므로 수익성이나 시장 성장성은 판단할 수 없습니다.
