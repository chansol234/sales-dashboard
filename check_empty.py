# 0건 처리 자동 점검 스크립트
#   직접 실행:  .venv/Scripts/python.exe -X utf8 check_empty.py
#   hook 실행:  Claude Code가 파일을 고친 뒤 --hook 옵션으로 자동 실행
# 화면을 띄우지 않고 AppTest로 확인하며, 어떤 파일도 수정하지 않음
# hook 대상: app.py 또는 check_empty.py를 Edit/Write 도구로 고친 경우
import datetime as dt
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent  # 이 파일이 있는 폴더
APP_PATH = PROJECT / "app.py"
INFO_TEXT = "선택한 조건에 해당하는 데이터가 없습니다. 조건을 넓혀 보세요."
WATCHED = {APP_PATH, PROJECT / "check_empty.py"}  # 이 파일이 고쳐졌을 때만 점검


def check(app_path):
    """문제 목록을 돌려준다. 빈 목록이면 통과."""
    from streamlit.testing.v1 import AppTest  # 점검할 때만 불러와 hook을 가볍게 함

    problems = []

    def run_app():
        return AppTest.from_file(str(app_path), default_timeout=60).run()

    def check_empty_screen(at, name):
        if at.exception:
            problems.append(f"{name}: 예외 발생 - {at.exception[0].message}")
        if [i.value for i in at.info] != [INFO_TEXT]:
            problems.append(f"{name}: 0건 안내 문구가 없음")
        if at.metric or at.dataframe or at.get("arrow_vega_lite_chart") or at.get("vega_lite_chart"):
            problems.append(f"{name}: 0건인데 지표·표·그래프가 남아 있음")

    at = run_app()
    if at.exception or len(at.metric) != 4:
        return ["처음 화면이 정상적으로 표시되지 않음"]
    all_values = [m.value for m in at.metric]
    all_regions = at.sidebar.multiselect[0].value

    # 점검 1: 지역을 모두 해제
    at.sidebar.multiselect[0].set_value([])
    at.run()
    check_empty_screen(at, "지역 전체 해제")

    # 점검 2: 지역을 다시 선택하면 복구
    at.sidebar.multiselect[0].set_value(all_regions)
    at.run()
    if at.exception or [m.value for m in at.metric] != all_values:
        problems.append("지역을 다시 선택해도 정상 화면으로 복구되지 않음")

    # 점검 3: 데이터가 없는 조합 (서울, 2026-01-02 하루)
    at = run_app()
    at.sidebar.multiselect[0].set_value(["서울"])
    at.sidebar.slider[0].set_value((dt.date(2026, 1, 2), dt.date(2026, 1, 2)))
    at.run()
    check_empty_screen(at, "서울 2026-01-02")
    return problems


def main():
    hook_mode = "--hook" in sys.argv

    if hook_mode:
        # hook은 어떤 파일을 고쳤는지 표준 입력(JSON)으로 알려 줌
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        edited = data.get("tool_input", {}).get("file_path", "")
        if not edited or Path(edited).resolve() not in WATCHED:
            return 0  # 관계없는 파일이면 아무것도 하지 않음

    try:
        problems = check(APP_PATH)
    except Exception as error:  # 점검 자체가 실패해도 통과로 처리하지 않고 알림
        problems = [f"점검 중 오류: {type(error).__name__}: {error}"]

    if problems:
        print("0건 점검 실패\n- " + "\n- ".join(problems), file=sys.stderr)
        return 2 if hook_mode else 1  # hook에서 2는 Claude에게 실패를 전달한다는 뜻

    message = "0건 점검 통과 (지역 전체 해제, 복구, 데이터 없는 조합)"
    if hook_mode:
        # 통과 사실을 화면과 Claude에게 알려 hook이 실제로 작동했는지 보이게 함
        print(json.dumps({
            "systemMessage": message,
            "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": message},
        }, ensure_ascii=False))
    else:
        print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
