# [CLI 계층] 이 파일은 "안내 데스크"예요.
# CLI = Command Line Interface. 글자로 명령을 치는 화면(터미널)에서 쓰는 프로그램이라는 뜻이에요.
# 하는 일: ① 사용자가 친 명령어와 옵션을 읽고 ② 질문해서 값을 받고 ③ 주방장(services.py)에게 부탁하고
#          ④ 결과를 화면에 보여 줘요. 계산이나 파일 저장은 직접 하지 않아요.

# 파이썬 3.10에서도 최신 타입 힌트를 쓰게 해 주는 줄이에요.
from __future__ import annotations

# argparse = "--limit 3" 같은 명령어 옵션을 읽어 주는 표준 도구예요. --help 도 자동으로 만들어 줘요.
import argparse
# Callable = 함수라는 타입 힌트예요.
from collections.abc import Callable
# Path = 파일 위치를 다루는 도구예요.
from pathlib import Path

# 프로그램 버전을 가져와요.
from budget_app import __version__
# 포장지(데코레이터) 2개를 가져와요.
from budget_app.decorators import handle_errors, log_execution
# 입력 오류를 가져와요.
from budget_app.errors import ValidationError
# 표 그리기와 금액 쉼표 함수를 가져와요.
from budget_app.formatter import format_transactions, money
# 입력 검사 함수들을 가져와요. (대화형 입력에서 바로바로 검사하려고)
from budget_app.models import (
    validate_amount,
    validate_category_name,
    validate_date,
    validate_day,
    validate_type,
)
# 주방장을 가져와요.
from budget_app.services import BudgetService, CsvRow

# 데이터 폴더의 기본 위치예요. 지금 있는 폴더 안의 data 폴더.
DEFAULT_DATA_DIR = "./data"


# ---------------- 대화형 입력 도우미 ----------------


# 질문을 보여 주고 답을 받아요. 답이 틀리면 오류와 힌트를 보여 주고 "다시" 물어봐요.
# check = 답을 검사하는 함수. 통과하면 다듬은 값을 돌려줘요.
def ask(question: str, check: Callable[[str], object] | None = None) -> str:
    # 올바른 답이 나올 때까지 계속 반복해요. (while True = 무한 반복, return 하면 끝나요)
    while True:
        # input() = 사용자가 키보드로 칠 때까지 기다렸다가, 친 글자를 받아요.
        answer = input(question)
        # 검사 함수가 없으면 받은 그대로 돌려줘요.
        if check is None:
            return answer
        # 검사해 볼게요.
        try:
            # 검사 함수에 답을 넣어 봐요. 문제가 있으면 ValidationError 가 나요.
            check(answer)
            # 통과하면 답을 돌려줘요.
            return answer
        # 검사에 실패하면,
        except ValidationError as e:
            # 원인을 보여 주고,
            print(f"[오류] {e.message}")
            # 힌트가 있으면 힌트도 보여 줘요. 그리고 반복문 처음으로 돌아가 다시 물어봐요.
            if e.hint:
                print(f"[힌트] {e.hint}")


# 카테고리를 물어봐요. 등록된 카테고리면 바로 통과!
# 없는 카테고리면 "없다"고 안내하고, 새로 등록할지(y/n) 물어봐요. (미션: 안내 후 재입력/등록 유도)
#   y → 새 카테고리로 등록하고 그 카테고리를 써요.
#   n → 등록된 목록에서 다시 고르라고 하고 다시 물어봐요.
# 오타인지 아닌지는 프로그램이 알 수 없어서, 등록할지 말지는 사용자가 직접 정해요.
def ask_category(service: BudgetService) -> str:
    # 올바른 카테고리가 정해질 때까지 계속 반복해요.
    while True:
        # 등록된 카테고리 목록을 보여 주면서 물어봐요.
        answer = input(f"카테고리({', '.join(service.list_categories())}): ")
        # 이름 모양부터 검사해요. (비어 있거나 쉼표가 있으면 다시 물어봐요)
        try:
            name = validate_category_name(answer)
        except ValidationError as e:
            print(f"[오류] {e.message}")
            if e.hint:
                print(f"[힌트] {e.hint}")
            continue
        # 등록된 카테고리면 그대로 써요.
        if name in service.list_categories():
            return name
        # 없는 카테고리면 안내하고 등록할지 물어봐요.
        print(f"[안내] '{name}' 카테고리는 아직 없습니다.")
        yes_no = input(f"'{name}'을(를) 새 카테고리로 등록할까요? (y/n): ").strip().lower()
        # y 면 등록하고, 그 카테고리를 써요.
        if yes_no == "y":
            added = service.add_category(name)
            print(f"[저장 완료] category={added}")
            return added
        # 아니면 목록에서 다시 고르라고 안내해요.
        print("[힌트] 위 목록에서 골라 다시 입력하세요.")


# 데이터 폴더 위치로 주방장을 만들어 줘요.
def make_service(args: argparse.Namespace) -> BudgetService:
    # 옵션으로 받은 폴더 위치를 Path 로 바꿔서 주방장에게 넘겨요.
    return BudgetService(Path(args.data_dir))


# ---------------- 명령마다 하는 일 ----------------
# 모든 명령 함수 위에 포장지 2개를 씌워요.
#   @log_execution : (바깥 포장) 실행 기록과 걸린 시간을 app.log 에 적어요.
#   @handle_errors : (안쪽 포장) 오류를 "[오류] 원인 + [힌트]"로 바꿔 보여 주고 종료 번호를 돌려줘요.
# 모든 명령 함수는 성공하면 0 을 돌려줘요.


# add 명령: 대화형으로 질문하면서 거래를 추가해요.
@log_execution
@handle_errors
def cmd_add(args: argparse.Namespace) -> int:
    # 주방장을 불러요.
    service = make_service(args)
    # 날짜를 물어봐요. 틀리면 다시 물어봐요.
    date = ask("날짜(YYYY-MM-DD): ", validate_date)
    # 타입을 물어봐요.
    type_ = ask("타입(income/expense): ", validate_type)
    # 카테고리를 물어봐요. 없으면 새로 등록할지 물어봐요.
    category = ask_category(service)
    # 금액을 물어봐요.
    amount = ask("금액(양수): ", validate_amount)
    # 메모를 물어봐요. 안 써도 돼요.
    memo = ask("메모(선택): ")
    # 태그를 물어봐요. 안 써도 돼요.
    tags = ask("태그(쉼표로 구분, 없으면 엔터): ")
    # 받은 값들로 거래를 추가해 달라고 주방장에게 부탁해요.
    tx = service.add_transaction(date, type_, category, amount, memo, tags)
    # 저장 완료와 새 id 를 보여 줘요.
    print(f"[저장 완료] id={tx.id}")
    # 성공(0)을 돌려줘요.
    return 0


# list 명령: 최신 거래를 보여 줘요.
@log_execution
@handle_errors
def cmd_list(args: argparse.Namespace) -> int:
    # 주방장에게 최신 거래 limit 개를 달라고 해요.
    txs = make_service(args).latest(args.limit)
    # 거래가 하나도 없으면,
    if not txs:
        # 안내를 보여 주고 끝내요.
        print("거래 내역이 없습니다. add 명령으로 첫 거래를 추가해 보세요.")
        return 0
    # 표로 그려서 보여 줘요.
    print(format_transactions(txs))
    # 성공을 돌려줘요.
    return 0


# search 명령: 조건으로 거래를 찾아요.
@log_execution
@handle_errors
def cmd_search(args: argparse.Namespace) -> int:
    # 주방장에게 조건을 넘겨서 검색해 달라고 해요.
    txs = make_service(args).search(
        limit=args.limit,
        date_from=args.date_from,
        date_to=args.date_to,
        category=args.category,
        type_=args.type,
        keyword=args.q,
        tag=args.tag,
    )
    # 결과가 없으면,
    if not txs:
        # 없다고 알려요.
        print("조건에 맞는 거래가 없습니다.")
        return 0
    # 표로 보여 줘요.
    print(format_transactions(txs))
    # 몇 건인지 알려 줘요.
    print(f"\n총 {len(txs)}건")
    # 성공을 돌려줘요.
    return 0


# summary 명령: 월별 요약을 보여 줘요.
@log_execution
@handle_errors
def cmd_summary(args: argparse.Namespace) -> int:
    # 주방장에게 요약을 계산해 달라고 해요.
    s = make_service(args).summary(args.month, args.top)
    # 그 달 거래가 하나도 없으면,
    if s.count == 0:
        # "데이터 없음"을 확실히 보여 줘요.
        print(f"[{s.month}] 데이터 없음")
        # 예산이 있으면 예산만 알려 줘요.
        if s.budget is not None:
            print(f"예산: {money(s.budget)}원 (사용률 0.0%)")
        # 성공을 돌려줘요.
        return 0
    # 제목을 보여 줘요.
    print(f"[{s.month}] 월별 요약 (거래 {s.count}건)")
    # 총 수입을 보여 줘요.
    print(f"총 수입: {money(s.income)}원")
    # 총 지출을 보여 줘요.
    print(f"총 지출: {money(s.expense)}원")
    # 잔액을 보여 줘요.
    print(f"잔액: {money(s.balance)}원")
    # 예산이 설정돼 있으면,
    if s.budget is not None:
        # 예산과 사용률을 보여 줘요. :.1f = 소수점 한 자리까지.
        print(f"예산: {money(s.budget)}원 (사용률 {s.usage_percent:.1f}%)")
        # 예산을 넘었으면,
        if s.over_budget:
            # 경고를 보여 줘요.
            print(f"[경고] 예산을 {money(s.expense - s.budget)}원 초과했습니다!")
    # 빈 줄 하나 띄워요.
    print()
    # TOP N 제목을 보여 줘요.
    print(f"지출 TOP {args.top}")
    # 지출이 하나도 없으면,
    if not s.top:
        # 없다고 알려요.
        print("(지출 없음)")
    # 1부터 번호를 붙여서 카테고리와 금액을 보여 줘요.
    for rank, (category, amount) in enumerate(s.top, start=1):
        print(f"{rank}) {category} {money(amount)}원")
    # 성공을 돌려줘요.
    return 0


# budget set 명령: 월 예산을 저장해요.
@log_execution
@handle_errors
def cmd_budget_set(args: argparse.Namespace) -> int:
    # 주방장에게 예산 저장을 부탁해요.
    month, amount = make_service(args).set_budget(args.month, args.amount)
    # 저장 완료를 보여 줘요.
    print(f"[저장 완료] {month} 예산 {money(amount)}원")
    # 성공을 돌려줘요.
    return 0


# budget show 명령: 월 예산을 보여 줘요.
@log_execution
@handle_errors
def cmd_budget_show(args: argparse.Namespace) -> int:
    # 주방장에게 그 달 예산을 물어봐요.
    amount = make_service(args).get_budget(args.month)
    # 없으면,
    if amount is None:
        # 설정 방법을 알려 줘요.
        print(f"{args.month} 예산이 없습니다. 설정: budget set --month {args.month} --amount 500000")
    # 있으면,
    else:
        # 금액을 보여 줘요.
        print(f"{args.month} 예산: {money(amount)}원")
    # 성공을 돌려줘요.
    return 0


# category add 명령: 카테고리를 추가해요. --name 이 없으면 대화형으로 물어봐요.
@log_execution
@handle_errors
def cmd_category_add(args: argparse.Namespace) -> int:
    # 옵션으로 이름을 줬으면 그걸 쓰고, 아니면 물어봐요.
    name = args.name if args.name else ask("카테고리명: ")
    # 주방장에게 추가를 부탁해요.
    added = make_service(args).add_category(name)
    # 저장 완료를 보여 줘요.
    print(f"[저장 완료] category={added}")
    # 성공을 돌려줘요.
    return 0


# category list 명령: 카테고리 목록을 보여 줘요.
@log_execution
@handle_errors
def cmd_category_list(args: argparse.Namespace) -> int:
    # 목록에서 하나씩 꺼내서,
    for name in make_service(args).list_categories():
        # "- 이름" 모양으로 보여 줘요.
        print(f"- {name}")
    # 성공을 돌려줘요.
    return 0


# category remove 명령: 카테고리를 지워요. 사용 중이면 --replace 가 필요해요.
@log_execution
@handle_errors
def cmd_category_remove(args: argparse.Namespace) -> int:
    # 옵션으로 이름을 줬으면 그걸 쓰고, 아니면 물어봐요.
    name = args.name if args.name else ask("삭제할 카테고리명: ")
    # 주방장에게 삭제를 부탁해요. 옮긴 거래 개수를 받아요.
    moved = make_service(args).remove_category(name, args.replace)
    # 삭제 완료를 보여 줘요.
    print(f"[삭제 완료] category={name.strip().lower()}")
    # 옮긴 거래가 있으면,
    if moved:
        # 몇 건을 어디로 옮겼는지 알려 줘요.
        print(f"거래 {moved}건의 카테고리를 '{args.replace}'(으)로 바꿨습니다.")
    # 성공을 돌려줘요.
    return 0


# update 명령: 거래를 수정해요. (옵션 방식으로 고정)
@log_execution
@handle_errors
def cmd_update(args: argparse.Namespace) -> int:
    # 주방장에게 수정을 부탁해요. 옵션을 안 준 칸은 None 이라서 안 바뀌어요.
    tx = make_service(args).update_transaction(
        args.id, args.date, args.type, args.category, args.amount, args.memo, args.tags
    )
    # 수정 완료를 보여 줘요.
    print(f"[수정 완료] id={tx.id}")
    # 바뀐 거래를 표로 보여 줘요.
    print(format_transactions([tx]))
    # 성공을 돌려줘요.
    return 0


# delete 명령: 거래를 지워요.
@log_execution
@handle_errors
def cmd_delete(args: argparse.Namespace) -> int:
    # 주방장에게 삭제를 부탁해요.
    tx = make_service(args).delete_transaction(args.id)
    # 삭제 완료를 보여 줘요.
    print(f"[삭제 완료] id={tx.id} ({tx.date} {tx.category} {money(tx.amount)}원)")
    # 성공을 돌려줘요.
    return 0


# 답이 y 또는 n 인지 검사해요. 다른 글자면 ask 가 다시 물어봐요.
def check_yes_no(text: str) -> None:
    # 빈칸을 지우고 소문자로 바꿔서 확인해요.
    if text.strip().lower() not in ("y", "n"):
        # 오류를 던져요.
        raise ValidationError("y 또는 n 으로 답해 주세요.", "또 넣으려면 y, 빼려면 n")


# 이미 있는 거래와 똑같은 줄들을 보여 주고, 그래도 넣을지 "한 번만" 물어봐요. 넣으면 True.
# 줄마다 물어보면 100줄일 때 100번 답해야 해서, 한꺼번에 답하게 했어요.
def ask_duplicates(duplicates: list[CsvRow]) -> bool:
    # 몇 건인지 알려 줘요.
    print(f"[안내] 이미 있는 거래와 똑같은 줄이 {len(duplicates)}건 있습니다.")
    # 최대 10개까지 어떤 거래인지 보여 줘요.
    for line_no, tx in duplicates[:10]:
        print(f"  - {line_no}번째 줄: {tx.date} | {tx.category} | {money(tx.amount)}원 | {tx.memo}")
    # 10개보다 많으면 나머지 개수만 알려 줘요.
    if len(duplicates) > 10:
        print(f"  ... 외 {len(duplicates) - 10}건")
    # y 나 n 이 나올 때까지 물어봐요.
    answer = ask(f"이 {len(duplicates)}건을 또 넣을까요? (y=또 넣기 / n=빼고 나머지만 넣기): ", check_yes_no)
    # y 면 True, n 이면 False 를 돌려줘요.
    return answer.strip().lower() == "y"


# import 명령: CSV 에서 거래를 가져와요. 이미 있는 거래와 똑같은 줄이 있으면 먼저 물어봐요.
@log_execution
@handle_errors
def cmd_import(args: argparse.Namespace) -> int:
    # 주방장을 불러요.
    service = make_service(args)
    # 가져올 CSV 파일 위치예요.
    source = Path(args.source)
    # 넣기 전에, 이미 있는 거래와 똑같은 줄이 있는지 살펴봐 달라고 해요.
    check = service.check_import(source)
    # 똑같은 줄이 있으면,
    if check.duplicates:
        # 또 넣을지 물어보고, 답대로 가져와요. (답하는 동안 가계부가 바뀌었으면 멈춰요)
        result = service.import_csv(source, ask_duplicates(check.duplicates), check.version)
    # 없으면,
    else:
        # 묻지 않고 바로 가져와요.
        result = service.import_csv(source)
    # 결과 개수를 보여 줘요.
    print(f"[완료] imported={result.imported}, skipped={result.skipped}")
    # 건너뛴 이유를 최대 10개까지 보여 줘요. (너무 많으면 화면이 넘치니까)
    for reason in result.reasons[:10]:
        print(f"  - 건너뜀: {reason}")
    # 10개보다 많으면 나머지 개수만 알려 줘요.
    if len(result.reasons) > 10:
        print(f"  ... 외 {len(result.reasons) - 10}건")
    # 성공을 돌려줘요.
    return 0


# export 명령: 거래를 CSV 로 내보내요.
@log_execution
@handle_errors
def cmd_export(args: argparse.Namespace) -> int:
    # 결과 파일 위치예요.
    out = Path(args.out)
    # 주방장에게 내보내기를 부탁해요.
    count = make_service(args).export_csv(out, args.month, args.date_from, args.date_to)
    # 완료와 개수를 보여 줘요.
    print(f"[완료] {out} ({count} records)")
    # 성공을 돌려줘요.
    return 0


# backup 명령: 저장 파일을 백업해요. (보너스)
@log_execution
@handle_errors
def cmd_backup(args: argparse.Namespace) -> int:
    # 주방장에게 백업을 부탁해요.
    target = make_service(args).backup()
    # 백업 위치를 보여 줘요.
    print(f"[백업 완료] {target}")
    # 성공을 돌려줘요.
    return 0


# recurring add 명령: 반복 규칙을 대화형으로 등록해요. (보너스)
@log_execution
@handle_errors
def cmd_recurring_add(args: argparse.Namespace) -> int:
    # 주방장을 불러요.
    service = make_service(args)
    # 매달 며칠인지 물어봐요.
    day = ask("매달 며칠(1~31): ", validate_day)
    # 타입을 물어봐요.
    type_ = ask("타입(income/expense): ", validate_type)
    # 카테고리를 물어봐요.
    category = ask_category(service)
    # 금액을 물어봐요.
    amount = ask("금액(양수): ", validate_amount)
    # 메모를 물어봐요.
    memo = ask("메모(선택): ")
    # 태그를 물어봐요.
    tags = ask("태그(쉼표로 구분, 없으면 엔터): ")
    # 주방장에게 규칙 등록을 부탁해요.
    rule = service.add_recurring(day, type_, category, amount, memo, tags)
    # 저장 완료를 보여 줘요.
    print(f"[저장 완료] id={rule.id} (매달 {rule.day}일 {rule.category} {money(rule.amount)}원)")
    # 성공을 돌려줘요.
    return 0


# recurring list 명령: 반복 규칙 목록을 보여 줘요.
@log_execution
@handle_errors
def cmd_recurring_list(args: argparse.Namespace) -> int:
    # 규칙 목록을 받아요.
    rules = make_service(args).list_recurring()
    # 하나도 없으면,
    if not rules:
        # 등록 방법을 알려 줘요.
        print("반복 규칙이 없습니다. recurring add 로 등록해 보세요.")
        return 0
    # 규칙을 하나씩 보여 줘요.
    for r in rules:
        # 예: RC-001 | 매달 25일 | income | salary | 3,000,000원 | 월급
        print(f"{r.id} | 매달 {r.day:>2}일 | {r.type:<7} | {r.category} | {money(r.amount)}원 | {r.memo}")
    # 성공을 돌려줘요.
    return 0


# recurring remove 명령: 반복 규칙을 지워요.
@log_execution
@handle_errors
def cmd_recurring_remove(args: argparse.Namespace) -> int:
    # 주방장에게 삭제를 부탁해요.
    make_service(args).remove_recurring(args.id)
    # 삭제 완료를 보여 줘요. (이미 만들어진 거래는 그대로 남아요)
    print(f"[삭제 완료] id={args.id} (이미 만들어진 거래는 그대로 남아요)")
    # 성공을 돌려줘요.
    return 0


# recurring apply 명령: 그 달에 반복 거래를 자동으로 만들어요.
@log_execution
@handle_errors
def cmd_recurring_apply(args: argparse.Namespace) -> int:
    # 주방장에게 만들어 달라고 해요.
    created, skipped = make_service(args).apply_recurring(args.month)
    # 결과 개수를 보여 줘요.
    print(f"[완료] {args.month} created={len(created)}, skipped={skipped} (이미 있음)")
    # 새로 만든 게 있으면 표로 보여 줘요.
    if created:
        print(format_transactions(created))
    # 성공을 돌려줘요.
    return 0


# ---------------- 명령어 설명서(파서) 만들기 ----------------


# 명령어와 옵션을 모두 등록한 "파서"를 만들어요.
# 파서 = 사용자가 친 글자를 읽고 "무슨 명령에 어떤 옵션인지" 알아내는 도구.
def build_parser() -> argparse.ArgumentParser:
    # 모든 명령에 공통으로 붙일 옵션(--data-dir)을 담은 "공통 부품"이에요. add_help=False: 도움말은 따로.
    common = argparse.ArgumentParser(add_help=False)
    # -help: 미션 규칙(옵션은 - 하나)에 맞춘 도움말 옵션이에요. (-h, --help 도 그대로 돼요)
    common.add_argument("-help", action="help", help="도움말 보기")
    # --data-dir 옵션: 데이터 폴더 위치를 바꿀 수 있어요.
    common.add_argument("-data-dir", "--data-dir", default=DEFAULT_DATA_DIR, help="저장 폴더 위치 (기본: ./data)")

    # 가장 바깥 파서예요. prog = 도움말에 보일 프로그램 이름.
    parser = argparse.ArgumentParser(
        prog="python -m budget_app",
        description="파일 기반 콘솔 가계부 (나만의 용돈기입장)",
    )
    # -help 로도 도움말을 볼 수 있게 해요.
    parser.add_argument("-help", action="help", help="도움말 보기")
    # --version 을 치면 버전을 보여 줘요.
    parser.add_argument("-version", "--version", action="version", version=f"%(prog)s {__version__}")
    # 명령(add, list ...)을 담을 칸을 만들어요. required=True: 명령을 꼭 써야 해요.
    sub = parser.add_subparsers(dest="command", required=True, metavar="<command>")

    # --- add ---
    p = sub.add_parser("add", parents=[common], help="거래 추가 (대화형)")
    # 이 명령이면 cmd_add 함수를 실행하라고 적어 둬요.
    p.set_defaults(handler=cmd_add)

    # --- list ---
    p = sub.add_parser("list", parents=[common], help="최신순 거래 목록")
    # --limit: 몇 개 보여 줄지. type=int: 숫자로 받아요. 기본 10개.
    p.add_argument("-limit", "--limit", type=int, default=10, help="보여 줄 개수 (기본: 10)")
    p.set_defaults(handler=cmd_list)

    # --- search ---
    p = sub.add_parser("search", parents=[common], help="조건으로 거래 검색 (최신순)")
    # --from: 시작 날짜. dest = 코드 안에서 부를 이름 (from 은 파이썬 예약어라 다른 이름을 써요).
    p.add_argument("-from", "--from", dest="date_from", metavar="YYYY-MM-DD", help="시작 날짜 (포함)")
    # --to: 끝 날짜.
    p.add_argument("-to", "--to", dest="date_to", metavar="YYYY-MM-DD", help="끝 날짜 (포함)")
    # --category: 카테고리.
    p.add_argument("-category", "--category", help="카테고리")
    # --type: income 또는 expense.
    p.add_argument("-type", "--type", help="income 또는 expense")
    # --q: 메모에서 찾을 글자.
    p.add_argument("-q", "--q", help="메모 키워드")
    # --tag: 태그.
    p.add_argument("-tag", "--tag", help="태그")
    # --limit: 최대 개수. 안 주면 전부.
    p.add_argument("-limit", "--limit", type=int, default=None, help="최대 개수 (기본: 전부)")
    p.set_defaults(handler=cmd_search)

    # --- summary ---
    p = sub.add_parser("summary", parents=[common], help="월별 요약 + 예산 사용률")
    # --month: 꼭 필요해요 (required=True).
    p.add_argument("-month", "--month", required=True, metavar="YYYY-MM", help="요약할 달")
    # --top: 지출 TOP 몇 개. 기본 3개.
    p.add_argument("-top", "--top", type=int, default=3, help="카테고리별 지출 TOP N (기본: 3)")
    p.set_defaults(handler=cmd_summary)

    # --- budget (set / show) ---
    p = sub.add_parser("budget", help="월 예산 설정/조회")
    # budget 아래에 또 작은 명령(set, show)을 만들어요.
    bsub = p.add_subparsers(dest="action", required=True, metavar="<action>")
    # budget set
    bp = bsub.add_parser("set", parents=[common], help="월 예산 저장")
    bp.add_argument("-month", "--month", required=True, metavar="YYYY-MM", help="예산을 정할 달")
    bp.add_argument("-amount", "--amount", required=True, help="예산 금액 (양수)")
    bp.set_defaults(handler=cmd_budget_set)
    # budget show
    bp = bsub.add_parser("show", parents=[common], help="월 예산 조회")
    bp.add_argument("-month", "--month", required=True, metavar="YYYY-MM", help="조회할 달")
    bp.set_defaults(handler=cmd_budget_show)

    # --- category (add / list / remove) ---
    p = sub.add_parser("category", help="카테고리 관리")
    csub = p.add_subparsers(dest="action", required=True, metavar="<action>")
    # category add
    cp = csub.add_parser("add", parents=[common], help="카테고리 추가 (--name 없으면 대화형)")
    cp.add_argument("-name", "--name", help="카테고리 이름")
    cp.set_defaults(handler=cmd_category_add)
    # category list
    cp = csub.add_parser("list", parents=[common], help="카테고리 목록")
    cp.set_defaults(handler=cmd_category_list)
    # category remove
    cp = csub.add_parser("remove", parents=[common], help="카테고리 삭제 (사용 중이면 --replace 필요)")
    cp.add_argument("-name", "--name", help="삭제할 카테고리 이름")
    cp.add_argument("-replace", "--replace", help="사용 중인 거래를 옮길 대체 카테고리")
    cp.set_defaults(handler=cmd_category_remove)

    # --- update (옵션 방식으로 고정) ---
    p = sub.add_parser("update", parents=[common], help="거래 수정 (옵션 방식: 바꿀 칸만 지정)")
    p.add_argument("-id", "--id", required=True, help="수정할 거래 id (예: TX-000001)")
    p.add_argument("-date", "--date", metavar="YYYY-MM-DD", help="새 날짜")
    p.add_argument("-type", "--type", help="새 타입 (income/expense)")
    p.add_argument("-category", "--category", help="새 카테고리")
    p.add_argument("-amount", "--amount", help="새 금액")
    p.add_argument("-memo", "--memo", help="새 메모 (지우려면 --memo \"\")")
    p.add_argument("-tags", "--tags", help="새 태그 (쉼표 구분, 지우려면 --tags \"\")")
    p.set_defaults(handler=cmd_update)

    # --- delete ---
    p = sub.add_parser("delete", parents=[common], help="거래 삭제")
    p.add_argument("-id", "--id", required=True, help="삭제할 거래 id")
    p.set_defaults(handler=cmd_delete)

    # --- import ---
    p = sub.add_parser("import", parents=[common], help="CSV 에서 거래 가져오기 (이미 있는 거래면 물어봐요)")
    p.add_argument("-from", "--from", dest="source", required=True, metavar="CSV", help="가져올 CSV 파일")
    p.set_defaults(handler=cmd_import)

    # --- export ---
    p = sub.add_parser("export", parents=[common], help="거래를 CSV 로 내보내기 (--month 또는 --from/--to 필수)")
    p.add_argument("-out", "--out", required=True, metavar="CSV", help="만들 CSV 파일")
    p.add_argument("-month", "--month", metavar="YYYY-MM", help="내보낼 달")
    p.add_argument("-from", "--from", dest="date_from", metavar="YYYY-MM-DD", help="시작 날짜")
    p.add_argument("-to", "--to", dest="date_to", metavar="YYYY-MM-DD", help="끝 날짜")
    p.set_defaults(handler=cmd_export)

    # --- recurring (보너스: 반복 내역) ---
    p = sub.add_parser("recurring", help="반복 내역 관리 (보너스: 월급, 월세 등)")
    rsub = p.add_subparsers(dest="action", required=True, metavar="<action>")
    # recurring add
    rp = rsub.add_parser("add", parents=[common], help="반복 규칙 등록 (대화형)")
    rp.set_defaults(handler=cmd_recurring_add)
    # recurring list
    rp = rsub.add_parser("list", parents=[common], help="반복 규칙 목록")
    rp.set_defaults(handler=cmd_recurring_list)
    # recurring remove
    rp = rsub.add_parser("remove", parents=[common], help="반복 규칙 삭제")
    rp.add_argument("-id", "--id", required=True, help="삭제할 규칙 id (예: RC-001)")
    rp.set_defaults(handler=cmd_recurring_remove)
    # recurring apply
    rp = rsub.add_parser("apply", parents=[common], help="그 달의 반복 거래 자동 생성 (중복 생성 안 됨)")
    rp.add_argument("-month", "--month", required=True, metavar="YYYY-MM", help="거래를 만들 달")
    rp.set_defaults(handler=cmd_recurring_apply)

    # --- backup (보너스) ---
    p = sub.add_parser("backup", parents=[common], help="저장 파일 백업 (보너스)")
    p.set_defaults(handler=cmd_backup)

    # 다 만든 파서를 돌려줘요.
    return parser


# 프로그램의 시작 버튼이에요. 종료 번호(0 = 성공)를 돌려줘요.
# argv = 명령어 글자 목록. 안 주면 사용자가 실제로 친 글자를 써요. (테스트할 때 직접 넣을 수 있어요)
def main(argv: list[str] | None = None) -> int:
    # 파서를 만들어요.
    parser = build_parser()
    # 사용자가 친 글자를 읽어요. 틀린 옵션이면 argparse 가 사용법을 보여 주고 종료 번호 2로 끝내요.
    args = parser.parse_args(argv)
    # 기록용 명령 이름을 만들어요. 예: "budget set". (작은 명령이 있으면 붙여요)
    if getattr(args, "action", None):
        args.command = f"{args.command} {args.action}"
    # 등록해 둔 명령 함수를 실행하고 종료 번호를 돌려줘요.
    return args.handler(args)
