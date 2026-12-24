# [서비스 계층] 이 파일은 가계부의 "규칙과 계산"을 맡아요. (가게의 주방장 역할)
# 예: "카테고리가 등록돼 있어야 거래를 추가할 수 있다", "이번 달 총지출을 더한다", "예산을 넘으면 경고한다"
# 파일을 직접 만지지 않고, 창고지기(storage.py)에게 부탁해요.
# 화면에 글자를 찍지도 않아요. 화면은 안내 데스크(cli.py)가 맡아요.

# 파이썬 3.10에서도 최신 타입 힌트를 쓰게 해 주는 줄이에요.
from __future__ import annotations

# csv = 쉼표로 칸을 나눈 파일(CSV)을 읽고 쓰는 도구예요. 엑셀로도 열 수 있어요.
import csv
# heapq = "가장 큰 N개"를 적은 메모리로 골라 주는 도구예요.
import heapq
# shutil = 파일을 복사하는 도구예요. (백업할 때)
import shutil
# defaultdict = 처음 보는 이름표도 0부터 더할 수 있게 해 주는 사전이에요.
# Counter = 같은 것이 몇 개 있는지 세어 주는 사전이에요. (똑같은 거래를 셀 때)
from collections import Counter, defaultdict
# Iterator = 하나씩 꺼내 주는 것(제너레이터)이라는 타입 힌트예요.
from collections.abc import Iterator
# dataclass = 데이터 상자 틀을 짧게 만드는 도구. replace = 일부 칸만 바꾼 복사본을 만드는 도구.
from dataclasses import dataclass, replace
# calendar = 그 달이 며칠까지 있는지 알려 주는 도구예요. (반복 내역에서 2월 31일 같은 날을 막으려고)
import calendar
# datetime = 지금 시각(백업 폴더 이름)에 써요.
from datetime import datetime
# Path = 파일 위치를 다루는 도구예요.
from pathlib import Path

# 파일을 바꾸는 함수에 씌울 잠금 포장지를 가져와요.
from budget_app.decorators import with_data_lock
# 우리가 만든 오류들을 가져와요.
from budget_app.errors import ConflictError, NotFoundError, ValidationError
# 거래 틀과 검사 함수들을 가져와요.
from budget_app.models import (
    RecurringRule,
    Transaction,
    parse_tags,
    validate_amount,
    validate_category_name,
    validate_date,
    validate_day,
    validate_month,
    validate_type,
)
# 창고지기 3명을 가져와요.
from budget_app.storage import (
    BudgetStore,
    CategoryStore,
    DataLock,
    FileVersion,
    RecurringStore,
    TransactionRepository,
)

# import/export CSV 의 칸 이름(순서 고정)이에요. 미션에서 정한 최소 스키마예요.
CSV_COLUMNS: list[str] = ["date", "type", "category", "amount", "memo", "tags"]
# 이 중에서 꼭 있어야 하는 칸이에요.
CSV_REQUIRED: list[str] = ["date", "type", "category", "amount"]


# 거래를 "최신순"으로 줄 세울 때 쓰는 기준이에요. 날짜가 같으면 id 가 큰(나중에 만든) 게 더 최신.
def newest_key(tx: Transaction) -> tuple[str, str]:
    # (날짜, id) 묶음을 돌려줘요. 글자 비교로도 날짜 순서가 맞아요. (YYYY-MM-DD 모양이라서)
    return (tx.date, tx.id)


# 두 거래가 "똑같은지" 비교할 때 쓰는 값이에요. 번호(id)만 빼고 모든 칸을 봐요.
# (id 는 프로그램이 새로 붙이는 번호라서, 같은 거래라도 항상 달라요)
def same_key(tx: Transaction) -> tuple[object, ...]:
    # 태그는 순서만 다르면 같은 것으로 보려고 정렬해요. 예: "meal,lunch" 와 "lunch,meal"
    return (tx.date, tx.type, tx.category, tx.amount, tx.memo, tuple(sorted(tx.tags)))


# 월별 요약 결과를 담는 상자예요.
@dataclass
class MonthlySummary:
    """summary 명령의 결과를 담는 상자예요."""

    # 어느 달인지. 예: "2024-01"
    month: str
    # 그 달 거래 개수
    count: int
    # 총 수입
    income: int
    # 총 지출
    expense: int
    # 카테고리별 지출 TOP N. 예: [("rent", 150000), ("food", 45000)]
    top: list[tuple[str, int]]
    # 그 달 예산. 설정 안 했으면 None
    budget: int | None

    # 잔액 = 총수입 - 총지출. @property 를 붙이면 괄호 없이 summary.balance 로 읽을 수 있어요.
    @property
    def balance(self) -> int:
        # 빼기 해서 돌려줘요.
        return self.income - self.expense

    # 예산 사용률(%). 예산이 없으면 None.
    @property
    def usage_percent(self) -> float | None:
        # 예산이 없거나 0이면 계산할 수 없어요.
        if not self.budget:
            return None
        # 지출 ÷ 예산 × 100
        return self.expense / self.budget * 100

    # 예산을 넘었는지. 넘었으면 True.
    @property
    def over_budget(self) -> bool:
        # 예산이 있고, 지출이 예산보다 크면 True.
        return self.budget is not None and self.expense > self.budget


# import 결과를 담는 상자예요.
@dataclass
class ImportResult:
    """import 명령의 결과(성공 개수, 건너뛴 개수, 이유)를 담아요."""

    # 성공적으로 가져온 개수
    imported: int
    # 건너뛴 개수
    skipped: int
    # 건너뛴 이유들. 예: ["3번째 줄: 금액은 0보다 큰 양수여야 합니다."]
    reasons: list[str]


# CSV 의 올바른 줄 하나예요. (줄 번호, 거래) 묶음이에요.
CsvRow = tuple[int, Transaction]


# "넣기 전에 미리 살펴본 결과"를 담는 상자예요.
@dataclass
class ImportCheck:
    """import 하기 전에, 이미 있는 거래와 똑같은 줄을 찾은 결과예요."""

    # 이미 있는 거래와 똑같은 줄들
    duplicates: list[CsvRow]
    # 살펴볼 때의 거래 파일 버전 도장 (그 뒤에 누가 고쳤는지 비교하려고)
    version: FileVersion


class BudgetService:
    """가계부의 모든 규칙을 모아 둔 주방장이에요."""

    # 주방장을 만들 때 데이터 폴더 위치를 받아요.
    def __init__(self, data_dir: Path) -> None:
        # 데이터 폴더 위치를 기억해요.
        self.data_dir = data_dir
        # 폴더가 없으면 만들어요. parents=True: 중간 폴더도 같이. exist_ok=True: 이미 있어도 괜찮아요.
        data_dir.mkdir(parents=True, exist_ok=True)
        # 데이터 폴더 잠금 장치예요. 파일을 바꾸는 함수(@with_data_lock)들이 같이 써요.
        self.lock = DataLock(data_dir)
        # 거래 창고지기를 불러요.
        self.transactions = TransactionRepository(data_dir)
        # 카테고리 창고지기를 불러요.
        self.categories = CategoryStore(data_dir)
        # 예산 창고지기를 불러요.
        self.budgets = BudgetStore(data_dir)
        # 반복 규칙 창고지기를 불러요. (보너스)
        self.recurring = RecurringStore(data_dir)

    # ---------------- 카테고리 ----------------

    # 카테고리가 등록돼 있는지 검사해요. 없으면 오류를 던져요.
    def require_category(self, name: str) -> str:
        # 이름 모양부터 검사해요.
        name = validate_category_name(name)
        # 등록 목록에 없으면,
        if not self.categories.exists(name):
            # 등록된 목록을 같이 알려 주는 오류를 던져요.
            raise ValidationError(
                f"등록되지 않은 카테고리입니다: {name}",
                f"등록된 카테고리: {', '.join(self.categories.list_all())} / 새로 만들려면: category add",
            )
        # 통과한 이름을 돌려줘요.
        return name

    # 카테고리 목록을 돌려줘요.
    def list_categories(self) -> list[str]:
        # 창고지기에게 목록을 받아 그대로 돌려줘요.
        return self.categories.list_all()

    # 카테고리를 추가해요.
    @with_data_lock
    def add_category(self, name: str) -> str:
        # 이름을 검사해요.
        name = validate_category_name(name)
        # 이미 있으면,
        if self.categories.exists(name):
            # 중복이라고 알려요.
            raise ValidationError(f"이미 있는 카테고리입니다: {name}", "category list 로 목록을 확인하세요.")
        # 창고지기에게 추가를 부탁해요.
        self.categories.add(name)
        # 추가한 이름을 돌려줘요.
        return name

    # 카테고리를 지워요. 사용 중이면 replace(대체 카테고리)가 있어야 지울 수 있어요.
    # 돌려주는 값 = 대체 카테고리로 옮긴 거래 개수.
    @with_data_lock
    def remove_category(self, name: str, replace_with: str | None = None) -> int:
        # 이름을 검사해요.
        name = validate_category_name(name)
        # 목록에 없으면,
        if not self.categories.exists(name):
            # 없는 카테고리라고 알려요.
            raise NotFoundError(f"없는 카테고리입니다: {name}", "category list 로 목록을 확인하세요.")
        # 이 카테고리를 쓰는 거래가 몇 개인지 세요. (한 줄씩 보면서)
        in_use = sum(1 for tx in self.transactions.iter_all() if tx.category == name)
        # 쓰는 거래가 있는데 대체 카테고리를 안 정했으면,
        if in_use and replace_with is None:
            # 삭제를 막고 방법을 알려요.
            raise ValidationError(
                f"'{name}' 카테고리를 쓰는 거래가 {in_use}건 있어서 삭제할 수 없습니다.",
                f"대체 카테고리를 정해 주세요. 예: category remove --name {name} --replace etc",
            )
        # 옮긴 거래 개수예요. 처음엔 0.
        moved = 0
        # 대체 카테고리를 정했으면,
        if replace_with is not None:
            # 대체 카테고리가 등록돼 있는지 검사해요.
            replace_with = self.require_category(replace_with)
            # 지울 것과 대체할 것이 같으면 안 돼요.
            if replace_with == name:
                # 오류를 던져요.
                raise ValidationError("삭제할 카테고리와 대체 카테고리가 같습니다.", "다른 카테고리를 골라 주세요.")
            # 이 카테고리를 쓰는 거래만 대체 카테고리로 바꿔서 파일을 다시 써요.
            # replace(tx, category=...) = 카테고리 칸만 바꾼 복사본을 만들어요.
            moved = self.transactions.rewrite(
                lambda tx: replace(tx, category=replace_with) if tx.category == name else tx
            )
        # 이제 카테고리를 목록에서 지워요.
        self.categories.remove(name)
        # 옮긴 개수를 돌려줘요.
        return moved

    # ---------------- 거래 추가 / 조회 ----------------

    # 새 거래를 추가하고, 만들어진 거래를 돌려줘요.
    @with_data_lock
    def add_transaction(
        self, date: str, type_: str, category: str, amount: str | int, memo: str = "", tags: str = ""
    ) -> Transaction:
        # 거래 틀에 검사를 통과한 값들을 넣어 새 거래를 만들어요.
        tx = Transaction(
            id=self.transactions.next_id(),
            type=validate_type(type_),
            date=validate_date(date),
            amount=validate_amount(amount),
            category=self.require_category(category),
            memo=memo.strip(),
            tags=parse_tags(tags),
        )
        # 창고지기에게 파일 끝에 덧붙여 달라고 해요.
        self.transactions.append(tx)
        # 만든 거래를 돌려줘요.
        return tx

    # 최신 거래 limit 개를 최신순으로 돌려줘요.
    def latest(self, limit: int) -> list[Transaction]:
        # limit 이 1보다 작으면 안 돼요.
        if limit < 1:
            # 오류를 던져요.
            raise ValidationError("--limit 은 1 이상이어야 합니다.", "예: list --limit 10")
        # heapq.nlargest = 제너레이터에서 하나씩 받으면서 "가장 최신 limit 개"만 손에 쥐고 있어요.
        # 그래서 거래가 100만 개여도 메모리에는 limit 개만 남아요. (파일 전체를 한 번에 안 읽음)
        return heapq.nlargest(limit, self.transactions.iter_all(), key=newest_key)

    # 조건에 맞는 거래만 하나씩 꺼내 주는 제너레이터예요. (검색의 핵심)
    def iter_matching(
        self,
        date_from: str | None = None,
        date_to: str | None = None,
        category: str | None = None,
        type_: str | None = None,
        keyword: str | None = None,
        tag: str | None = None,
    ) -> Iterator[Transaction]:
        # 시작 날짜가 있으면 모양을 검사해요.
        date_from = validate_date(date_from) if date_from else None
        # 끝 날짜가 있으면 모양을 검사해요.
        date_to = validate_date(date_to) if date_to else None
        # 시작이 끝보다 늦으면 이상하니까 알려요.
        if date_from and date_to and date_from > date_to:
            # 오류를 던져요.
            raise ValidationError("--from 날짜가 --to 날짜보다 늦습니다.", "예: --from 2024-01-01 --to 2024-01-31")
        # 카테고리가 있으면 소문자로 맞춰요.
        category = validate_category_name(category) if category else None
        # 타입이 있으면 검사해요.
        type_ = validate_type(type_) if type_ else None
        # 키워드는 대소문자 구분 없이 찾으려고 소문자로 바꿔요.
        keyword = keyword.lower() if keyword else None
        # 거래를 하나씩 꺼내면서 (스트리밍),
        for tx in self.transactions.iter_all():
            # 시작 날짜보다 이르면 건너뛰어요.
            if date_from and tx.date < date_from:
                continue
            # 끝 날짜보다 늦으면 건너뛰어요.
            if date_to and tx.date > date_to:
                continue
            # 카테고리가 다르면 건너뛰어요.
            if category and tx.category != category:
                continue
            # 타입이 다르면 건너뛰어요.
            if type_ and tx.type != type_:
                continue
            # 메모에 키워드가 없으면 건너뛰어요.
            if keyword and keyword not in tx.memo.lower():
                continue
            # 태그 목록에 그 태그가 없으면 건너뛰어요.
            if tag and tag not in tx.tags:
                continue
            # 모든 조건을 통과했으면 하나 내줘요.
            yield tx

    # 검색 결과를 최신순 목록으로 돌려줘요. limit 이 있으면 그만큼만.
    def search(self, limit: int | None = None, **conditions: str | None) -> list[Transaction]:
        # 조건에 맞는 거래를 하나씩 꺼내 주는 제너레이터를 준비해요.
        matches = self.iter_matching(**conditions)
        # limit 이 있으면,
        if limit is not None:
            # limit 은 1 이상이어야 해요.
            if limit < 1:
                raise ValidationError("--limit 은 1 이상이어야 합니다.", "예: search --q 점심 --limit 5")
            # 최신 limit 개만 손에 쥐어요.
            return heapq.nlargest(limit, matches, key=newest_key)
        # limit 이 없으면 "조건에 맞는 것만" 모아서 최신순으로 정렬해요. (전체 파일이 아니라 결과만 모음)
        return sorted(matches, key=newest_key, reverse=True)

    # ---------------- 수정 / 삭제 ----------------

    # id 로 거래 하나를 찾아요. 없으면 NotFoundError.
    def find(self, tx_id: str) -> Transaction:
        # 한 줄씩 보면서,
        for tx in self.transactions.iter_all():
            # id 가 같으면,
            if tx.id == tx_id:
                # 찾았어요! 바로 돌려줘요. (나머지 줄은 안 읽어요)
                return tx
        # 끝까지 못 찾으면 "없는 데이터" 오류를 던져요.
        raise NotFoundError(f"없는 데이터입니다: id={tx_id}", "list 명령으로 id 를 확인하세요. 예: TX-000001")

    # 거래를 수정해요. 바꿀 칸만 값을 주고, 안 바꿀 칸은 None 으로 둬요. (미션의 "안 A: 옵션 기반")
    @with_data_lock
    def update_transaction(
        self,
        tx_id: str,
        date: str | None = None,
        type_: str | None = None,
        category: str | None = None,
        amount: str | None = None,
        memo: str | None = None,
        tags: str | None = None,
    ) -> Transaction:
        # 바꿀 게 하나도 없으면,
        if all(v is None for v in (date, type_, category, amount, memo, tags)):
            # 무엇을 바꿀지 알려 달라고 해요.
            raise ValidationError("바꿀 항목이 없습니다.", "예: update --id TX-000001 --amount 20000 --memo 저녁")
        # 읽기 전에 파일의 버전 도장을 찍어 둬요. (나중에 그 사이 누가 고쳤는지 비교하려고)
        version = self.transactions.version()
        # 원래 거래를 찾아요. 없으면 여기서 NotFoundError 가 나요.
        old = self.find(tx_id)
        # 값이 들어온 칸만 검사해서 바꾼 새 거래를 만들어요. 안 들어온 칸은 원래 값 그대로예요.
        new = replace(
            old,
            date=validate_date(date) if date is not None else old.date,
            type=validate_type(type_) if type_ is not None else old.type,
            category=self.require_category(category) if category is not None else old.category,
            amount=validate_amount(amount) if amount is not None else old.amount,
            memo=memo.strip() if memo is not None else old.memo,
            tags=parse_tags(tags) if tags is not None else old.tags,
        )
        # 파일을 다시 쓰면서 id 가 같은 줄만 새 거래로 바꿔요. (임시 파일 → 원자적 교체)
        # 도장이 달라졌으면(누가 그 사이 고쳤으면) 저장하지 않고 ConflictError 가 나요.
        self.transactions.rewrite(lambda tx: new if tx.id == tx_id else tx, expected_version=version)
        # 바뀐 거래를 돌려줘요.
        return new

    # 거래를 지워요. 지운 거래를 돌려줘요.
    @with_data_lock
    def delete_transaction(self, tx_id: str) -> Transaction:
        # 읽기 전에 파일의 버전 도장을 찍어 둬요.
        version = self.transactions.version()
        # 먼저 있는지 찾아요. 없으면 여기서 NotFoundError 가 나요.
        target = self.find(tx_id)
        # 파일을 다시 쓰면서 id 가 같은 줄만 빼요. (None = 삭제)
        # 도장이 달라졌으면(누가 그 사이 고쳤으면) 지우지 않고 ConflictError 가 나요.
        self.transactions.rewrite(lambda tx: None if tx.id == tx_id else tx, expected_version=version)
        # 지운 거래를 돌려줘요.
        return target

    # ---------------- 요약 / 예산 ----------------

    # 월 예산을 저장해요.
    @with_data_lock
    def set_budget(self, month: str, amount: str | int) -> tuple[str, int]:
        # 월 모양을 검사해요.
        month = validate_month(month)
        # 금액을 검사해요.
        value = validate_amount(amount)
        # 창고지기에게 저장을 부탁해요.
        self.budgets.set(month, value)
        # 저장한 월과 금액을 돌려줘요.
        return month, value

    # 그 달의 예산을 돌려줘요. 없으면 None.
    def get_budget(self, month: str) -> int | None:
        # 월 모양을 검사하고 창고지기에게 물어봐요.
        return self.budgets.get(validate_month(month))

    # 월별 요약을 계산해요.
    def summary(self, month: str, top: int = 3) -> MonthlySummary:
        # 월 모양을 검사해요.
        month = validate_month(month)
        # TOP 개수는 1 이상이어야 해요.
        if top < 1:
            raise ValidationError("--top 은 1 이상이어야 합니다.", "예: summary --month 2024-01 --top 3")
        # 거래 개수, 총수입, 총지출을 0 에서 시작해요.
        count = income = expense = 0
        # 카테고리별 지출 합계 상자예요. 처음 보는 카테고리는 0부터 더해요.
        by_category: defaultdict[str, int] = defaultdict(int)
        # 거래를 한 줄씩 보면서 (스트리밍: 합계만 들고 다녀요),
        for tx in self.transactions.iter_all():
            # 날짜가 그 달로 시작하지 않으면 건너뛰어요. 예: "2024-01-15" 는 "2024-01" 로 시작.
            if not tx.date.startswith(month + "-"):
                continue
            # 개수를 하나 올려요.
            count += 1
            # 수입이면,
            if tx.type == "income":
                # 총수입에 더해요.
                income += tx.amount
            # 지출이면,
            else:
                # 총지출에 더하고,
                expense += tx.amount
                # 그 카테고리 합계에도 더해요.
                by_category[tx.category] += tx.amount
        # 카테고리별 합계 중 큰 순서대로 top 개만 골라요.
        top_list = heapq.nlargest(top, by_category.items(), key=lambda item: item[1])
        # 결과 상자에 담아서 돌려줘요.
        return MonthlySummary(month, count, income, expense, top_list, self.budgets.get(month))

    # ---------------- 가져오기 / 내보내기 ----------------

    # CSV 를 읽어서 (올바른 줄들, 틀린 줄의 이유들)로 나눠요. 저장은 하지 않아요.
    def _read_csv(self, csv_path: Path) -> tuple[list[CsvRow], list[str]]:
        # 파일이 없으면,
        if not csv_path.exists():
            # 없다고 알려요.
            raise NotFoundError(f"CSV 파일을 찾을 수 없습니다: {csv_path}", "파일 이름과 위치(폴더)를 확인하세요.")
        # 올바른 줄을 모을 목록이에요.
        rows: list[CsvRow] = []
        # 틀린 이유를 모을 목록이에요.
        reasons: list[str] = []
        # 등록된 카테고리 목록을 미리 한 번 읽어 둬요. (줄마다 파일을 다시 읽지 않으려고)
        known_categories = set(self.categories.list_all())
        # utf-8-sig = 엑셀이 붙이는 보이지 않는 표시(BOM)가 있어도 잘 읽어요.
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            # DictReader = 첫 줄(헤더)을 이름표로 써서 줄마다 사전으로 바꿔 줘요.
            reader = csv.DictReader(f)
            # 헤더에 꼭 필요한 칸이 빠졌는지 확인해요.
            missing = [c for c in CSV_REQUIRED if c not in (reader.fieldnames or [])]
            # 빠진 칸이 있으면,
            if missing:
                # 어떤 칸이 빠졌는지 알려요.
                raise ValidationError(
                    f"CSV 헤더에 필수 칸이 없습니다: {', '.join(missing)}",
                    f"첫 줄을 이렇게 써 주세요: {','.join(CSV_COLUMNS)}",
                )
            # 줄 번호(헤더가 1번이라 2부터)와 줄 내용을 꺼내요.
            for line_no, row in enumerate(reader, start=2):
                # 이 줄을 검사해 볼게요.
                try:
                    # 카테고리를 검사해요.
                    category = validate_category_name(row.get("category") or "")
                    # 등록 안 된 카테고리면,
                    if category not in known_categories:
                        # 입력 오류로 처리해요.
                        raise ValidationError(f"등록되지 않은 카테고리: {category}")
                    # 검사를 통과한 값으로 거래를 만들어요.
                    tx = Transaction(
                        # 번호는 진짜로 저장할 때 붙여요. 지금은 비워 둬요.
                        id="",
                        type=validate_type(row.get("type") or ""),
                        date=validate_date(row.get("date") or ""),
                        amount=validate_amount(row.get("amount") or ""),
                        category=category,
                        memo=(row.get("memo") or "").strip(),
                        tags=parse_tags(row.get("tags") or ""),
                    )
                # 검사에 실패하면,
                except ValidationError as e:
                    # 이유를 적어 두고,
                    reasons.append(f"{line_no}번째 줄: {e.message}")
                    # 이 줄은 건너뛰어요.
                    continue
                # 올바른 줄을 목록에 넣어요.
                rows.append((line_no, tx))
        # 올바른 줄들과 틀린 이유들을 돌려줘요.
        return rows, reasons

    # 올바른 줄들 중에서 "이미 있는 거래와 똑같은 줄"만 골라 돌려줘요.
    # 개수도 맞춰 봐요. 가계부에 김밥이 1건 있고 CSV 에 똑같은 김밥이 2줄이면, 1줄만 중복이에요.
    def _find_duplicates(self, rows: list[CsvRow]) -> list[CsvRow]:
        # CSV 에 나온 거래들의 비교 값이에요. 이것과 상관없는 거래는 셀 필요가 없어요.
        wanted = {same_key(tx) for _, tx in rows}
        # 가계부를 한 줄씩 보면서 (스트리밍), CSV 와 똑같은 거래가 몇 건씩 있는지 세요.
        have = Counter(key for tx in self.transactions.iter_all() if (key := same_key(tx)) in wanted)
        # 중복인 줄을 모을 목록이에요.
        duplicates: list[CsvRow] = []
        # CSV 줄을 하나씩 보면서,
        for line_no, tx in rows:
            # 비교 값을 만들어요.
            key = same_key(tx)
            # 가계부에 짝이 될 똑같은 거래가 남아 있으면 중복이에요.
            if have[key] > 0:
                # 짝을 하나 썼으니 개수를 줄여요.
                have[key] -= 1
                # 중복 목록에 넣어요.
                duplicates.append((line_no, tx))
        # 중복인 줄들을 돌려줘요.
        return duplicates

    # 넣기 전에 미리 살펴봐요. 읽기만 하고 저장은 안 해서 잠그지 않아요.
    # (사람이 답을 고민하는 동안 잠가 두면, 다른 터미널이 계속 기다려야 하니까요)
    def check_import(self, csv_path: Path) -> ImportCheck:
        # 읽기 전에 거래 파일의 버전 도장을 찍어 둬요.
        version = self.transactions.version()
        # CSV 를 읽어요. 틀린 줄의 이유는 진짜로 넣을 때 알려 주니까 여기서는 안 써요. (_ = 안 쓰는 값)
        rows, _ = self._read_csv(csv_path)
        # 중복인 줄들과 도장을 상자에 담아 돌려줘요.
        return ImportCheck(self._find_duplicates(rows), version)

    # CSV 파일에서 거래를 한꺼번에 가져와요.
    # add_duplicates = 이미 있는 거래와 똑같은 줄도 넣을지. 안 정하면 빼고 넣어요. (안전한 쪽)
    # expected_version = 미리 살펴볼 때의 버전 도장. 주면, 그 뒤에 누가 고쳤는지 검사해요.
    @with_data_lock
    def import_csv(
        self, csv_path: Path, add_duplicates: bool = False, expected_version: FileVersion | None = None
    ) -> ImportResult:
        # 도장이 달라졌으면 = 답을 기다리는 사이에 누가 가계부를 고친 거예요.
        if expected_version is not None and self.transactions.version() != expected_version:
            # 중복인지 다시 봐야 하니까, 멈추고 충돌을 알려요.
            raise ConflictError(
                "답을 기다리는 동안 다른 곳에서 거래 파일이 바뀌어서 가져오기를 멈췄습니다. (동시 수정 충돌)",
                "아무것도 넣지 않았어요. 같은 명령을 다시 실행하세요.",
            )
        # CSV 를 읽어서 올바른 줄과 틀린 이유로 나눠요.
        rows, reasons = self._read_csv(csv_path)
        # 똑같은 줄은 빼기로 했으면,
        if not add_duplicates:
            # 중복인 줄 번호를 모아요.
            skip = {line_no for line_no, _ in self._find_duplicates(rows)}
            # 건너뛴 이유에 적어요. (틀린 줄의 이유가 먼저 보이게 뒤에 붙여요)
            reasons += [f"{line_no}번째 줄: 이미 있는 거래와 똑같습니다." for line_no in sorted(skip)]
            # 중복이 아닌 줄만 남겨요.
            rows = [row for row in rows if row[0] not in skip]
        # 다음에 쓸 id 숫자예요. 예: "TX-000012" → 12
        next_number = int(self.transactions.next_id().split("-")[-1])
        # 줄마다 새 번호를 차례로 붙여서, 파일 끝에 덧붙여요.
        self.transactions.append_many(
            replace(tx, id=f"TX-{number:06d}") for number, (_, tx) in enumerate(rows, start=next_number)
        )
        # 결과를 상자에 담아 돌려줘요.
        return ImportResult(len(rows), len(reasons), reasons)

    # 조건에 맞는 거래를 CSV 파일로 내보내요. 돌려주는 값 = 내보낸 개수.
    def export_csv(
        self, out_path: Path, month: str | None = None, date_from: str | None = None, date_to: str | None = None
    ) -> int:
        # 조건이 하나도 없으면 안 돼요. (미션 규칙: 하나 이상 필수)
        if not (month or date_from or date_to):
            # 조건을 달라고 알려요.
            raise ValidationError(
                "export 에는 --month 또는 --from/--to 조건이 꼭 필요합니다.",
                "예: export --out export.csv --month 2024-01",
            )
        # 월 조건이 있으면,
        if month:
            # 월 모양을 검사해요.
            month = validate_month(month)
        # 조건에 맞는 거래를 하나씩 꺼내는 제너레이터를 준비해요.
        matches = self.iter_matching(date_from=date_from, date_to=date_to)
        # 내보낸 개수예요.
        count = 0
        # 결과 파일이 들어갈 폴더가 없으면 만들어요.
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # utf-8-sig 로 쓰면 윈도우 엑셀에서 열어도 한글이 안 깨져요.
        with out_path.open("w", encoding="utf-8-sig", newline="") as f:
            # DictWriter = 사전을 CSV 한 줄로 바꿔 적어 주는 도구예요.
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            # 첫 줄(헤더)을 적어요.
            writer.writeheader()
            # 거래를 하나씩 꺼내서,
            for tx in matches:
                # 월 조건이 있는데 그 달이 아니면 건너뛰어요.
                if month and not tx.date.startswith(month + "-"):
                    continue
                # 한 줄 적어요. 태그 목록은 "a,b" 글자로 합쳐요.
                writer.writerow(
                    {
                        "date": tx.date,
                        "type": tx.type,
                        "category": tx.category,
                        "amount": tx.amount,
                        "memo": tx.memo,
                        "tags": ",".join(tx.tags),
                    }
                )
                # 개수를 하나 올려요.
                count += 1
        # 내보낸 개수를 돌려줘요.
        return count

    # ---------------- 백업 (보너스) ----------------

    # 저장 파일들(거래, 카테고리, 예산, 반복 규칙)을 "시각이 붙은 폴더"에 복사해요. 만든 폴더 위치를 돌려줘요.
    @with_data_lock
    def backup(self) -> Path:
        # 지금 시각으로 폴더 이름을 만들어요. 예: data/backups/20261218-140501
        target = self.data_dir / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S")
        # 폴더를 만들어요.
        target.mkdir(parents=True, exist_ok=True)
        # 저장 파일을 하나씩,
        for path in (self.transactions.path, self.categories.path, self.budgets.path, self.recurring.path):
            # 백업 폴더로 복사해요. copy2 = 내용과 수정 시각까지 같이 복사.
            shutil.copy2(path, target / path.name)
        # 만든 폴더 위치를 돌려줘요.
        return target

    # ---------------- 반복 내역 (보너스) ----------------

    # 반복 규칙을 새로 등록해요. 예: 매달 25일 월급 3,000,000원
    @with_data_lock
    def add_recurring(
        self, day: str | int, type_: str, category: str, amount: str | int, memo: str = "", tags: str = ""
    ) -> RecurringRule:
        # 검사를 통과한 값들로 새 규칙을 만들어요.
        rule = RecurringRule(
            id=self.recurring.next_id(),
            day=validate_day(day),
            type=validate_type(type_),
            amount=validate_amount(amount),
            category=self.require_category(category),
            memo=memo.strip(),
            tags=parse_tags(tags),
        )
        # 창고지기에게 저장을 부탁해요.
        self.recurring.add(rule)
        # 만든 규칙을 돌려줘요.
        return rule

    # 반복 규칙 목록을 돌려줘요.
    def list_recurring(self) -> list[RecurringRule]:
        # 창고지기에게 받아서 그대로 돌려줘요.
        return self.recurring.list_all()

    # 반복 규칙을 지워요. 없는 번호면 NotFoundError.
    @with_data_lock
    def remove_recurring(self, rule_id: str) -> None:
        # 창고지기에게 지워 달라고 하고, 못 지웠으면 (없는 번호면),
        if not self.recurring.remove(rule_id):
            # 없는 데이터라고 알려요.
            raise NotFoundError(f"없는 반복 규칙입니다: id={rule_id}", "recurring list 로 번호를 확인하세요. 예: RC-001")

    # 그 달에 반복 거래를 자동으로 만들어요.
    # 돌려주는 값 = (새로 만든 거래 목록, 이미 있어서 건너뛴 규칙 개수)
    @with_data_lock
    def apply_recurring(self, month: str) -> tuple[list[Transaction], int]:
        # 월 모양을 검사해요.
        month = validate_month(month)
        # "2024-02" 를 연도 2024, 월 2 숫자로 나눠요.
        year, mon = (int(part) for part in month.split("-"))
        # 그 달이 며칠까지 있는지 알아내요. 예: 2024년 2월 → 29
        last_day = calendar.monthrange(year, mon)[1]
        # 이 달에 이미 만들어진 반복 거래의 꼬리표들을 모아요. (두 번 실행해도 중복으로 안 생기게)
        # 반복 거래에는 "rc:RC-001" 같은 꼬리표를 붙여 둬서, 어느 규칙으로 만든 건지 알 수 있어요.
        done = {
            tag
            for tx in self.transactions.iter_all()
            if tx.date.startswith(month + "-")
            for tag in tx.tags
            if tag.startswith("rc:")
        }
        # 새로 만든 거래를 담을 목록이에요.
        created: list[Transaction] = []
        # 건너뛴 개수예요.
        skipped = 0
        # 다음 거래 번호 숫자예요.
        next_number = int(self.transactions.next_id().split("-")[-1])
        # 규칙을 하나씩 보면서,
        for rule in self.recurring.list_all():
            # 이 규칙의 꼬리표예요. 예: "rc:RC-001"
            marker = f"rc:{rule.id}"
            # 이번 달에 이미 만들었으면,
            if marker in done:
                # 건너뛰고 개수를 세요.
                skipped += 1
                continue
            # 날짜를 정해요. 31일인데 그 달이 30일까지면 30일로 맞춰요.
            day = min(rule.day, last_day)
            # 규칙대로 새 거래를 만들어요.
            created.append(
                Transaction(
                    id=f"TX-{next_number:06d}",
                    type=rule.type,
                    date=f"{month}-{day:02d}",
                    amount=rule.amount,
                    category=rule.category,
                    memo=rule.memo,
                    tags=[*rule.tags, marker],
                )
            )
            # 다음 번호로 넘어가요.
            next_number += 1
        # 만든 거래들을 파일 끝에 한꺼번에 덧붙여요.
        self.transactions.append_many(created)
        # 결과를 돌려줘요.
        return created, skipped
