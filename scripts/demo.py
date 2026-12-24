# [자동 시연] 이 파일은 "대신 타자를 쳐 주는 로봇"이에요.
# 용돈기입장 명령을 차례대로 진짜로 실행해서 보여 주고, 결과가 맞는지 채점까지 해요.
#
#   한 번에 쭉 보기         : python scripts/demo.py
#   Enter 칠 때마다 한 단계씩 : python scripts/demo.py --step
#
# 내 가계부는 안전해요! 연습용 임시 폴더를 새로 만들어서 거기서만 실행하고, 끝나면 폴더째 지워요.

# 최신 타입 힌트를 쓰게 해 주는 줄이에요.
from __future__ import annotations

# argparse = "--step" 같은 옵션을 읽는 도구예요.
import argparse
# os = 컴퓨터의 환경 설정(환경 변수)을 읽는 도구예요.
import os
# shutil = 파일을 복사하는 도구예요.
import shutil
# subprocess = 파이썬이 "다른 프로그램"을 실행하게 해 주는 도구예요. 여기서는 용돈기입장을 실행해요.
import subprocess
# sys = 지금 쓰는 파이썬의 위치와 종료 코드를 다루는 도구예요.
import sys
# tempfile = 잠깐 쓰고 지울 임시 폴더를 만드는 도구예요.
import tempfile
# Callable = "함수"라는 타입 힌트예요.
from collections.abc import Callable
# dataclass = 값 여러 개를 담는 상자를 쉽게 만드는 도구예요.
from dataclasses import dataclass, field
# Path = 파일 위치를 다루는 도구예요.
from pathlib import Path

# 저장소 맨 위 폴더의 위치예요. (이 파일 → scripts 폴더 → 그 위 폴더)
ROOT = Path(__file__).resolve().parent.parent
# 화면을 나누는 줄이에요.
LINE = "=" * 64

# 일부러 틀린 줄을 섞은 연습용 CSV 예요. 맞는 줄 1개, 틀린 줄 3개.
BROKEN_CSV = """date,type,category,amount,memo,tags
2024-02-01,expense,food,9000,맞는 줄,
2024-13-40,expense,food,5000,날짜가 틀린 줄,
2024-02-03,expense,food,-100,금액이 틀린 줄,
2024-02-04,expense,unknown,3000,없는 카테고리 줄,
"""


# ---------------- 시연 한 단계를 담는 상자 ----------------


# Step = 시연 한 단계예요. "무엇을 실행하고, 무엇이 나와야 정답인지"를 적어 둬요.
@dataclass
class Step:
    """시연 한 단계의 내용과 정답이에요."""

    # 어느 묶음인지 적어요. (평가 문항 번호 또는 보너스 과제)
    part: str
    # 단계 제목이에요.
    title: str
    # 무엇을 보면 되는지 알려 주는 한 줄 설명이에요.
    look: str
    # 실행할 명령이에요. 예: ["list", "-limit", "3"]
    args: list[str]
    # 화면에 꼭 나와야 하는 글자들이에요. 하나라도 없으면 FAIL.
    expect: list[str]
    # 나와야 하는 종료 코드예요. 0 = 정상.
    code: int = 0
    # 대화형 명령에 대신 쳐 줄 (질문, 답) 목록이에요.
    answers: list[tuple[str, str]] = field(default_factory=list)
    # 실행 전에 할 준비예요. (연습 폴더를 받아서 준비하고, 무엇을 했는지 글자로 돌려줘요)
    before: Callable[[Path], str] | None = None
    # 실행 뒤에 할 추가 확인이에요. (맞았는지와, 보여 줄 글자를 돌려줘요)
    after: Callable[[Path], tuple[bool, str]] | None = None


# ---------------- 단계마다 필요한 준비와 확인 ----------------


# 저장 파일 3개가 진짜로 생겼는지 확인해요.
def check_files(work: Path) -> tuple[bool, str]:
    # 꼭 있어야 하는 파일 이름이에요.
    names = ["transactions.jsonl", "categories.jsonl", "budgets.jsonl"]
    # 보여 줄 글자를 모을 목록이에요.
    lines = []
    # 전부 맞았는지 기억해요. 처음엔 True 로 시작해요.
    ok = True
    # 파일을 하나씩 확인해요.
    for name in names:
        # 파일 위치예요.
        path = work / "data" / name
        # 파일이 있으면 줄들을 읽고, 없으면 빈 목록으로 해요.
        rows = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        # 비어 있으면 실패예요.
        ok = ok and bool(rows)
        # 파일 이름, 줄 수, 첫 줄을 보여 줄 목록에 넣어요.
        lines.append(f"data/{name} ({len(rows)}줄)  첫 줄: {rows[0] if rows else '(없음)'}")
    # 결과를 돌려줘요.
    return ok, "\n".join(lines)


# 내보낸 CSV 의 첫 줄(헤더)이 약속한 모양인지 확인해요.
def check_export(work: Path) -> tuple[bool, str]:
    # 파일 위치예요.
    path = work / "export.csv"
    # 파일이 없으면 실패예요.
    if not path.exists():
        return False, "export.csv 가 없습니다."
    # 파일을 읽어요. utf-8-sig = 엑셀용 표시(BOM)가 있어도 읽는 방법이에요.
    rows = path.read_text(encoding="utf-8-sig").splitlines()
    # 헤더가 맞는지와, 앞 3줄을 돌려줘요.
    return rows[:1] == ["date,type,category,amount,memo,tags"], "export.csv 앞부분:\n" + "\n".join(rows[:3])


# 틀린 줄이 섞인 CSV 를 만들어요.
def make_broken_csv(work: Path) -> str:
    # 연습 폴더에 파일을 써요.
    (work / "broken.csv").write_text(BROKEN_CSV, encoding="utf-8")
    # 무엇을 했는지 알려 줘요.
    return "맞는 줄 1개, 틀린 줄 3개가 섞인 broken.csv 를 만들었어요.\n" + BROKEN_CSV.rstrip()


# 저장 파일이 깨진 가계부 폴더를 만들어요.
def make_broken_data(work: Path) -> str:
    # 진짜 연습 장부와 따로, broken 폴더를 만들어요.
    folder = work / "broken"
    folder.mkdir()
    # 거래 파일에 말이 안 되는 글자를 한 줄 써요.
    (folder / "transactions.jsonl").write_text("이 줄은 깨졌어요\n", encoding="utf-8")
    # 무엇을 했는지 알려 줘요.
    return "거래 파일이 깨진 broken 폴더를 따로 만들었어요."


# 다른 터미널이 저장하는 중인 것처럼 잠금 파일을 만들어요.
def make_lock(work: Path) -> str:
    # 화장실 문에 "사용 중" 팻말을 거는 것과 같아요.
    (work / "data" / ".lock").write_text("pid=demo", encoding="utf-8")
    # 무엇을 했는지 알려 줘요.
    return "다른 터미널이 저장 중인 것처럼 data/.lock 을 만들었어요. (최대 5초쯤 기다려요)"


# 잠금 때문에 거래가 안 지워졌는지 확인하고, 잠금 파일을 치워요.
def check_lock(work: Path) -> tuple[bool, str]:
    # 우리가 만든 잠금 파일을 지워요. 없어도 괜찮아요.
    (work / "data" / ".lock").unlink(missing_ok=True)
    # 거래 파일을 읽어요.
    text = (work / "data" / "transactions.jsonl").read_text(encoding="utf-8")
    # TX-000001 이 아직 있어야 정답이에요.
    return "TX-000001" in text, "TX-000001 거래가 지워지지 않고 그대로 있는지 확인했어요."


# 백업 폴더 안에 파일이 복사됐는지 확인해요.
def check_backup(work: Path) -> tuple[bool, str]:
    # backups 폴더 안의 거래 파일을 모두 찾아요.
    found = list((work / "data" / "backups").glob("*/transactions.jsonl"))
    # 원본과 내용이 똑같은 백업이 1개 있어야 정답이에요.
    ok = len(found) == 1 and found[0].read_bytes() == (work / "data" / "transactions.jsonl").read_bytes()
    # 결과를 돌려줘요.
    return ok, "백업한 거래 파일이 원본과 똑같은지 비교했어요."


# ---------------- 시연 순서 ----------------

# 묶음 이름이에요. 평가 문항 순서와 맞췄어요.
BASIC = "항목 1. 기본 기능"
ERRORS = "항목 1. 오류 처리와 종료 코드"
SAFE = "항목 2·4. 안전하게 저장하기"
BONUS = "보너스 과제"

# 위에서부터 차례로 실행해요. 앞 단계에서 넣은 거래를 뒤 단계에서 써요.
STEPS: list[Step] = [
    Step(
        BASIC, "도움말 보기", "쓸 수 있는 명령이 모두 나와요.",
        ["-help"], ["add", "search", "summary", "export"],
    ),
    Step(
        BASIC, "처음 실행하기 (저장 파일이 없을 때)", "data 폴더가 없어도 오류 없이 알아서 만들어요.",
        ["list"], ["거래 내역이 없습니다"],
    ),
    Step(
        BASIC, "거래 추가 (날짜를 일부러 틀려 보기)", "틀린 날짜는 힌트를 보여 주고 다시 물어봐요.",
        ["add"], ["[오류] 날짜 형식", "[힌트]", "[저장 완료] id=TX-000001"],
        answers=[
            ("날짜(YYYY-MM-DD): ", "2024-13-40"),
            ("날짜(YYYY-MM-DD): ", "2024-01-15"),
            ("타입(income/expense): ", "expense"),
            ("카테고리(food, transport, rent, salary, etc): ", "food"),
            ("금액(양수): ", "15000"),
            ("메모(선택): ", "점심"),
            ("태그(쉼표로 구분, 없으면 엔터): ", "meal"),
        ],
    ),
    Step(
        BASIC, "거래 추가 (없는 카테고리 등록하기)", "없는 카테고리면 새로 등록할지 물어봐요.",
        ["add"], ["[저장 완료] category=hobby", "[저장 완료] id=TX-000002"],
        answers=[
            ("날짜(YYYY-MM-DD): ", "2024-01-16"),
            ("타입(income/expense): ", "expense"),
            ("카테고리(food, transport, rent, salary, etc): ", "hobby"),
            ("(y/n): ", "y"),
            ("금액(양수): ", "12000"),
            ("메모(선택): ", "영화"),
            ("태그(쉼표로 구분, 없으면 엔터): ", ""),
        ],
    ),
    Step(
        BASIC, "거래 수정", "적은 칸(금액, 메모)만 바뀌고 나머지는 그대로예요.",
        ["update", "-id", "TX-000001", "-amount", "20000", "-memo", "저녁"],
        ["[수정 완료] id=TX-000001", "20,000", "저녁", "2024-01-15"],
    ),
    Step(
        BASIC, "CSV 가져오기", "거래 5건이 한꺼번에 들어가요.",
        ["import", "-from", "samples/import_sample.csv"], ["imported=5, skipped=0"],
    ),
    Step(
        BASIC, "최신순 목록 3개", "가장 최근 날짜가 맨 위에 나와요.",
        ["list", "-limit", "3"], ["2024-01-16", "2024-01-15", "2024-01-10"],
    ),
    Step(
        BASIC, "조건으로 검색", "food 이면서 meal 태그가 붙은 거래만 나와요.",
        ["search", "-category", "food", "-tag", "meal", "-from", "2024-01-01", "-to", "2024-01-31"],
        ["총 3건"],
    ),
    Step(
        BASIC, "예산 정하기", "1월 예산을 15만 원으로 저장해요.",
        ["budget", "set", "-month", "2024-01", "-amount", "150000"], ["[저장 완료] 2024-01 예산 150,000원"],
    ),
    Step(
        BASIC, "월별 요약과 예산 초과 경고", "수입, 지출, 잔액, 사용률, 경고, 지출 TOP 3 이 나와요.",
        ["summary", "-month", "2024-01", "-top", "3"],
        ["총 수입: 3,000,000원", "총 지출: 213,500원", "잔액: 2,786,500원", "142.3%", "[경고]", "1) rent 150,000원"],
    ),
    Step(
        BASIC, "거래가 없는 달 요약", "빈 화면이 아니라 '데이터 없음'이라고 알려 줘요.",
        ["summary", "-month", "2023-05"], ["데이터 없음"],
    ),
    Step(
        BASIC, "껐다 켜도 남아 있는지 확인", "명령마다 프로그램이 새로 켜지는데도 예산이 남아 있어요. 파일도 3개예요.",
        ["budget", "show", "-month", "2024-01"], ["2024-01 예산: 150,000원"], after=check_files,
    ),
    Step(
        BASIC, "쓰고 있는 카테고리 삭제 (막힘)", "거래가 있는 카테고리는 그냥 못 지워요.",
        ["category", "remove", "-name", "hobby"], ["거래가 1건 있어서 삭제할 수 없습니다", "[힌트]"], code=2,
    ),
    Step(
        BASIC, "대체 카테고리를 정하고 삭제", "그 거래를 etc 로 옮긴 다음에 지워요.",
        ["category", "remove", "-name", "hobby", "-replace", "etc"], ["[삭제 완료] category=hobby", "거래 1건"],
    ),
    Step(
        BASIC, "거래 삭제", "번호(id)로 골라서 지워요.",
        ["delete", "-id", "TX-000002"], ["[삭제 완료] id=TX-000002"],
    ),
    Step(
        BASIC, "CSV 로 내보내기", "1월 거래 6건을 엑셀에서 열 수 있는 파일로 만들어요.",
        ["export", "-out", "export.csv", "-month", "2024-01"], ["[완료] export.csv (6 records)"], after=check_export,
    ),
    Step(
        ERRORS, "없는 거래 삭제", "방금 지운 번호를 또 지우면 '없는 데이터', 종료 코드 3 이에요.",
        ["delete", "-id", "TX-000002"], ["[오류] 없는 데이터입니다", "[힌트]"], code=3,
    ),
    Step(
        ERRORS, "조건 없이 내보내기", "달이나 기간을 안 적으면 막아요. 종료 코드 2 예요.",
        ["export", "-out", "all.csv"], ["[오류]", "[힌트]"], code=2,
    ),
    Step(
        ERRORS, "깨진 저장 파일 읽기", "몇 번째 줄이 깨졌는지 알려 줘요. 종료 코드 4 예요. (-data-dir 은 명령 뒤에 써요)",
        ["list", "-data-dir", "broken"], ["[오류]", "1번째 줄", "[힌트]"], code=4, before=make_broken_data,
    ),
    Step(
        SAFE, "틀린 줄이 섞인 CSV 가져오기", "맞는 줄만 넣고, 건너뛴 줄은 번호와 이유를 알려 줘요.",
        ["import", "-from", "broken.csv"],
        ["imported=1, skipped=3", "3번째 줄", "4번째 줄", "5번째 줄"], before=make_broken_csv,
    ),
    Step(
        SAFE, "같은 CSV 를 한 번 더 가져오기", "이미 있는 거래와 똑같으면 또 넣을지 물어봐요. n 이라고 답하면 빼고 넣어요.",
        ["import", "-from", "samples/import_sample.csv"],
        ["똑같은 줄이 5건", "imported=0, skipped=5", "이미 있는 거래와 똑같습니다"],
        answers=[("(y=또 넣기 / n=빼고 나머지만 넣기): ", "n")],
    ),
    Step(
        SAFE, "다른 곳에서 저장하는 중에 삭제", "덮어쓰지 않고 멈춰요. 종료 코드 5 예요.",
        ["delete", "-id", "TX-000001"], ["동시 수정 충돌", "[힌트]"], code=5, before=make_lock, after=check_lock,
    ),
    Step(
        BONUS, "백업", "날짜와 시간이 적힌 폴더에 저장 파일을 복사해요.",
        ["backup"], ["[백업 완료]"], after=check_backup,
    ),
    Step(
        BONUS, "반복 내역 등록", "매달 31일에 나가는 월세를 규칙으로 등록해요.",
        ["recurring", "add"], ["[저장 완료] id=RC-001"],
        answers=[
            ("매달 며칠(1~31): ", "31"),
            ("타입(income/expense): ", "expense"),
            ("카테고리(food, transport, rent, salary, etc): ", "rent"),
            ("금액(양수): ", "500000"),
            ("메모(선택): ", "월세"),
            ("태그(쉼표로 구분, 없으면 엔터): ", ""),
        ],
    ),
    Step(
        BONUS, "2월 반복 거래 만들기", "2월에는 31일이 없으니 마지막 날(28일)로 맞춰요.",
        ["recurring", "apply", "-month", "2026-02"], ["created=1, skipped=0", "2026-02-28"],
    ),
    Step(
        BONUS, "2월 반복 거래 또 만들기", "이미 만든 달이면 또 만들지 않아요.",
        ["recurring", "apply", "-month", "2026-02"], ["created=0, skipped=1"],
    ),
]


# ---------------- 실행하고 채점하기 ----------------


# 명령을 화면에 보여 줄 글자로 바꿔요. 빈칸이나 쉼표가 있는 값은 따옴표로 감싸요.
def show_command(args: list[str]) -> str:
    # 하나씩 확인해서 따옴표를 붙이고, 빈칸으로 이어요.
    return " ".join(f'"{a}"' if " " in a or "," in a else a for a in ["python", "-m", "budget_app", *args])


# 용돈기입장을 진짜로 실행하고, 종료 코드와 화면 글자를 돌려줘요.
def run_app(work: Path, step: Step) -> tuple[int, str]:
    # 지금 환경 설정을 복사해요. (원래 설정은 안 건드려요)
    env = dict(os.environ)
    # 연습 폴더에서 실행해도 budget_app 을 찾을 수 있게 위치를 알려 줘요.
    env["PYTHONPATH"] = str(ROOT)
    # Windows 에서도 한글이 안 깨지게 UTF-8 로 주고받아요.
    env["PYTHONUTF8"] = "1"
    # 글자 방식을 정하는 다른 설정이 있으면 빼요. (위 설정과 싸우지 않게)
    env.pop("PYTHONIOENCODING", None)
    # 대신 칠 답들을 한 줄씩 이어요. "\n" 이 Enter 키예요.
    typed = "".join(answer + "\n" for _, answer in step.answers)
    # 실행해요.
    done = subprocess.run(
        # sys.executable = 지금 쓰고 있는 바로 그 파이썬이에요.
        [sys.executable, "-m", "budget_app", *step.args],
        # 연습 폴더 안에서 실행해요. 그래서 ./data 도 연습 폴더 안에 생겨요.
        cwd=work,
        env=env,
        # 답을 키보드 대신 넣어 줘요.
        input=typed,
        # 화면 글자를 받아 와요. 오류 글자도 같이 받아요.
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        # 30초가 넘으면 멈춰요. (영원히 기다리지 않게)
        timeout=30,
    )
    # 종료 코드와 화면 글자를 돌려줘요.
    return done.returncode, done.stdout


# 로봇이 친 답은 화면에 안 남아서, 질문 바로 뒤에 답을 끼워 넣어 사람이 친 것처럼 보여 줘요.
def add_answers(output: str, answers: list[tuple[str, str]]) -> tuple[bool, str]:
    # 완성한 글자를 모을 곳이에요.
    shown = ""
    # 아직 안 본 글자예요.
    rest = output
    # 질문과 답을 순서대로 하나씩 꺼내요.
    for question, answer in answers:
        # 질문을 기준으로 앞과 뒤로 잘라요.
        head, found, rest = rest.partition(question)
        # 질문이 안 나왔으면 순서가 달라진 거예요. 있는 만큼만 보여 주고 실패로 해요.
        if not found:
            return False, shown + head
        # 앞 글자 + 질문 + 답 + 줄바꿈을 붙여요.
        shown += head + question + answer + "\n"
    # 남은 글자를 붙여서 돌려줘요.
    return True, shown + rest


# 한 단계를 실행하고 보여 준 다음, 맞았으면 True 를 돌려줘요.
def play(work: Path, number: int, step: Step) -> bool:
    # 단계 번호와 제목을 보여 줘요.
    print(f"\n[{number}/{len(STEPS)}] {step.title}")
    # 무엇을 보면 되는지 알려 줘요.
    print(f"  볼 것: {step.look}")
    # 준비할 게 있으면 하고, 무엇을 했는지 보여 줘요.
    if step.before:
        print(f"  준비: {step.before(work)}")
    # 실행할 명령을 보여 줘요. flush=True: 기다리지 말고 바로 화면에 보여 줘요.
    print(f"\n> {show_command(step.args)}", flush=True)
    # 진짜로 실행해요.
    code, output = run_app(work, step)
    # 질문 뒤에 답을 끼워 넣어요.
    asked, shown = add_answers(output, step.answers)
    # 결과 화면을 보여 줘요.
    print(shown.rstrip())
    # 틀린 이유를 모을 목록이에요. 비어 있으면 정답이에요.
    problems = []
    # 질문 순서를 확인해요.
    if not asked:
        problems.append("예상한 질문이 나오지 않았어요")
    # 종료 코드를 확인해요.
    if code != step.code:
        problems.append(f"종료 코드가 {step.code} 이어야 하는데 {code} 이에요")
    # 꼭 나와야 하는 글자를 확인해요.
    problems += [f"화면에 '{text}' 이(가) 없어요" for text in step.expect if text not in output]
    # 스택트레이스(무서운 영어 오류 글자)가 나오면 실패예요.
    if "Traceback" in output:
        problems.append("스택트레이스가 나왔어요")
    # 추가 확인이 있으면 해요.
    if step.after:
        ok, note = step.after(work)
        print(f"\n  확인: {note}")
        if not ok:
            problems.append("추가 확인에서 틀렸어요")
    # 채점 결과를 보여 줘요.
    print(f"\n[{'FAIL' if problems else 'PASS'}] 종료 코드 {code}")
    # 틀렸으면 이유도 보여 줘요.
    for problem in problems:
        print(f"  - {problem}")
    # 틀린 이유가 없으면 정답이에요.
    return not problems


# 시연을 처음부터 끝까지 해요. 종료 번호(0 = 모두 성공, 1 = 틀린 게 있음)를 돌려줘요.
def main() -> int:
    # 화면이 못 보여 주는 글자가 있어도 멈추지 않고 ? 로 바꿔 보여 줘요.
    sys.stdout.reconfigure(errors="replace")
    # 옵션을 읽을 준비를 해요.
    parser = argparse.ArgumentParser(description="용돈기입장 자동 시연 (내 data 폴더는 건드리지 않아요)")
    # -step 과 --step 둘 다 쓸 수 있어요.
    parser.add_argument("-step", "--step", action="store_true", help="Enter 를 누를 때마다 한 단계씩 진행")
    # 사용자가 친 옵션을 읽어요.
    args = parser.parse_args()

    # 시작 안내를 보여 줘요.
    print(f"용돈기입장 자동 시연: 모두 {len(STEPS)}단계")
    print("연습용 임시 폴더에서 실행해요. 내 data 폴더는 건드리지 않아요.")
    # 맞은 개수예요.
    passed = 0
    # 지금 보여 주는 묶음 이름이에요.
    part = ""
    # 임시 폴더를 만들어요. with 가 끝나면(중간에 멈춰도) 폴더째 자동으로 지워져요.
    with tempfile.TemporaryDirectory(prefix="budget-demo-", ignore_cleanup_errors=True) as folder:
        # 폴더 위치를 Path 로 바꿔요.
        work = Path(folder)
        # 가져오기 시연에 쓸 예시 CSV 를 연습 폴더로 복사해요.
        shutil.copytree(ROOT / "samples", work / "samples")
        # 1번부터 번호를 붙여서 한 단계씩 진행해요.
        for number, step in enumerate(STEPS, start=1):
            # 묶음이 바뀌면 큰 제목을 보여 줘요.
            if step.part != part:
                part = step.part
                print(f"\n{LINE}\n {part}\n{LINE}")
            # 실행하고, 맞았으면 1을 더해요.
            passed += play(work, number, step)
            # --step 이고 마지막 단계가 아니면 Enter 를 기다려요.
            if args.step and number < len(STEPS):
                input("\nEnter 를 누르면 다음 단계로 가요 (그만하려면 Ctrl+C) ")

    # 마지막 점수를 보여 줘요.
    print(f"\n{LINE}")
    print(f"{'PASS' if passed == len(STEPS) else 'FAIL'} {passed}/{len(STEPS)}")
    print("연습용 폴더는 지웠어요.")
    # 모두 맞았으면 0, 아니면 1 을 돌려줘요.
    return 0 if passed == len(STEPS) else 1


# 이 파일을 직접 실행했을 때만 시작해요.
if __name__ == "__main__":
    # 시연을 시작해요.
    try:
        sys.exit(main())
    # Ctrl+C 를 누르거나 입력이 끊기면 조용히 멈춰요.
    except (KeyboardInterrupt, EOFError):
        print("\n시연을 멈췄어요. 연습용 폴더는 지웠어요.")
        sys.exit(130)
