# [저장소 계층] 이 파일은 "파일에 쓰고 읽는 일"만 맡아요. (창고지기 역할)
# 다른 파일들은 파일이 어디 있는지, 어떤 모양인지 몰라도 돼요. 창고지기에게 부탁만 하면 돼요.
#
# 저장 형식은 JSONL 이에요.
# JSONL = 한 줄에 데이터 하나씩 적는 파일. 공책 한 줄에 거래 하나씩 적는 것과 같아요.
# 예:  {"id": "TX-000001", "type": "expense", ...}   ← 이게 한 줄
#
# 저장 파일은 3개예요: transactions.jsonl(거래), categories.jsonl(카테고리), budgets.jsonl(예산)

# 파이썬 3.10에서도 최신 타입 힌트를 쓰게 해 주는 줄이에요.
from __future__ import annotations

# json = 사전(dict)을 글자로, 글자를 사전으로 바꿔 주는 도구예요.
import json
# os = 파일 이름 바꾸기, 디스크에 확실히 쓰기 같은 컴퓨터 일을 해 주는 도구예요.
import os
# tempfile = 잠깐 쓰고 버릴 "임시 파일"을 만들어 주는 도구예요.
import tempfile
# Iterator = "하나씩 꺼내 주는 것"이라는 타입 힌트. Callable = "함수"라는 타입 힌트.
from collections.abc import Callable, Iterable, Iterator
# Path = 파일 위치(주소)를 편하게 다루는 도구예요.
from pathlib import Path
# Any = 아무 종류나 된다는 타입 힌트예요.
from typing import Any

# 파일이 깨졌을 때 쓸 오류를 가져와요.
from budget_app.errors import StorageError
# 거래 틀(Transaction)을 가져와요.
from budget_app.models import RecurringRule, Transaction

# 카테고리 파일이 비어 있을 때 자동으로 넣어 줄 기본 카테고리예요. (미션의 "안 A")
DEFAULT_CATEGORIES: tuple[str, ...] = ("food", "transport", "rent", "salary", "etc")


# ---------------- 공통 도우미 함수 ----------------


# 파일 내용을 "안전하게" 통째로 바꾸는 함수예요. (원자적 교체)
# 원자적 = "다 되거나, 하나도 안 되거나". 중간에 컴퓨터가 꺼져도 반쯤 망가진 파일이 안 생겨요.
# 방법: ① 임시 파일에 새 내용을 다 쓰고 ② 다 쓰면 원래 파일과 "이름만 바꿔치기" 해요.
def atomic_write_lines(path: Path, lines: Iterable[str]) -> None:
    # 원래 파일과 같은 폴더에 임시 파일을 만들어요. (같은 폴더여야 이름 바꾸기가 한 번에 돼요)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    # 한번 해 볼게요.
    try:
        # 임시 파일을 글쓰기 모드로 열어요. utf-8 = 한글이 안 깨지게 하는 글자 규칙.
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as tmp:
            # 줄을 하나씩 받아서,
            for line in lines:
                # 임시 파일에 적고 줄바꿈을 붙여요.
                tmp.write(line + "\n")
            # 컴퓨터 기억 속에 남은 내용을 파일로 밀어내요.
            tmp.flush()
            # 디스크(저장 장치)에 진짜로 기록될 때까지 기다려요.
            os.fsync(tmp.fileno())
        # 다 썼으면 임시 파일 이름을 원래 이름으로 바꿔요. 이 순간 한 번에 교체돼요.
        os.replace(tmp_name, path)
    # 중간에 어떤 문제라도 생기면,
    except BaseException:
        # 남은 임시 파일이 있으면 지워서 청소해요.
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        # 문제는 그대로 위로 알려요.
        raise


# JSONL 파일을 "한 줄씩" 읽어서 사전으로 하나씩 꺼내 주는 제너레이터예요.
# 제너레이터 = 회전초밥처럼, 필요할 때 하나씩만 꺼내 주는 함수. 파일 전체를 한꺼번에 안 읽어요.
# 그래서 파일이 아무리 커도 기억 공간(메모리)을 조금만 써요.
def iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    # 파일이 없으면 꺼낼 게 없으니 그냥 끝내요.
    if not path.exists():
        return
    # 파일을 읽기 모드로 열어요. with 를 쓰면 다 읽은 뒤 자동으로 닫혀요.
    with path.open("r", encoding="utf-8") as f:
        # 한 줄씩 꺼내면서 줄 번호(1부터)도 같이 세요.
        for line_no, line in enumerate(f, start=1):
            # 앞뒤 빈칸과 줄바꿈을 지워요.
            line = line.strip()
            # 빈 줄이면 건너뛰어요.
            if not line:
                continue
            # 글자를 사전으로 바꿔 볼게요.
            try:
                # yield = "하나 줄게, 다음 거 필요하면 또 불러 줘" (제너레이터의 핵심 단어)
                yield json.loads(line)
            # 글자가 망가져서 사전으로 못 바꾸면,
            except json.JSONDecodeError:
                # 몇 번째 줄이 망가졌는지 알려 주는 오류를 던져요.
                raise StorageError(
                    f"{path.name} 파일 {line_no}번째 줄이 깨져 있습니다.",
                    "메모장으로 그 줄을 고치거나 지운 뒤 다시 실행하세요. (backup 명령으로 미리 백업해 두면 안전해요)",
                ) from None


# 사전 하나를 JSONL 한 줄(글자)로 바꿔요. ensure_ascii=False 는 한글을 그대로 보이게 해요.
def to_jsonl_line(data: dict[str, Any]) -> str:
    # 사전을 글자로 바꿔 돌려줘요.
    return json.dumps(data, ensure_ascii=False)


# ---------------- 거래 저장소 ----------------


class TransactionRepository:
    """거래(transactions.jsonl) 파일을 맡는 창고지기예요."""

    # 창고지기를 만들 때 데이터 폴더 위치를 받아요.
    def __init__(self, data_dir: Path) -> None:
        # 거래 파일의 위치를 정해요. 예: data/transactions.jsonl
        self.path: Path = data_dir / "transactions.jsonl"
        # 파일이 없으면 빈 파일을 만들어 둬요. (처음 실행할 때)
        if not self.path.exists():
            self.path.touch()

    # 모든 거래를 파일 순서대로 하나씩 꺼내 주는 제너레이터예요.
    def iter_all(self) -> Iterator[Transaction]:
        # 한 줄(사전)씩 받아서,
        for data in iter_jsonl(self.path):
            # 혹시 칸이 빠져 있을 수 있으니 조심해서 바꿔 볼게요.
            try:
                # 사전을 거래로 바꿔서 하나 내줘요.
                yield Transaction.from_dict(data)
            # 필요한 칸이 없거나 숫자가 아니면,
            except (KeyError, ValueError, TypeError):
                # 파일이 깨졌다고 알려요.
                raise StorageError(
                    f"{self.path.name} 안에 형식이 맞지 않는 거래가 있습니다: {data}",
                    "id, type, date, amount, category 칸이 모두 있는지 확인하세요.",
                ) from None

    # 새 거래 하나를 파일 맨 끝에 덧붙여요. (공책 마지막 줄에 한 줄 더 쓰기)
    def append(self, tx: Transaction) -> None:
        # 여러 개 덧붙이는 함수에 하나만 담아서 부탁해요.
        self.append_many([tx])

    # 새 거래 여러 개를 파일 맨 끝에 덧붙여요. "a" = append(덧붙이기) 모드.
    def append_many(self, txs: Iterable[Transaction]) -> None:
        # 파일을 덧붙이기 모드로 열어요.
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            # 거래를 하나씩 꺼내서,
            for tx in txs:
                # 한 줄로 바꿔 적어요.
                f.write(to_jsonl_line(tx.to_dict()) + "\n")

    # 다음에 쓸 새 id 를 만들어요. 예: 지금 제일 큰 번호가 TX-000011 이면 TX-000012.
    def next_id(self) -> str:
        # 지금까지 본 가장 큰 번호예요. 처음엔 0이에요.
        biggest = 0
        # 거래를 하나씩 보면서 (스트리밍이라 메모리를 조금만 써요),
        for tx in self.iter_all():
            # "TX-000011" 에서 숫자 부분만 떼어 내 볼게요.
            try:
                # "-" 뒤의 글자를 숫자로 바꿔요.
                number = int(tx.id.split("-")[-1])
            # 숫자가 아니면 (규칙과 다른 id 면),
            except ValueError:
                # 그 거래는 건너뛰어요.
                continue
            # 지금까지 본 것보다 크면 기억해요.
            biggest = max(biggest, number)
        # 가장 큰 번호 + 1 을 6자리로 맞춰서 돌려줘요. 예: 12 → "TX-000012"
        return f"TX-{biggest + 1:06d}"

    # 파일 전체를 한 줄씩 읽으면서 고쳐 쓰는 함수예요. (수정, 삭제에 같이 써요)
    # change 함수가 거래를 받아서: 그대로 돌려주면 유지, 바뀐 걸 돌려주면 수정, None 이면 삭제.
    # 돌려주는 값 = 바뀌거나 지워진 거래 개수.
    def rewrite(self, change: Callable[[Transaction], Transaction | None]) -> int:
        # 바뀐 개수를 세는 상자예요. 리스트에 담는 이유: 안쪽 함수에서도 숫자를 바꿀 수 있게.
        changed = [0]

        # 새 파일에 들어갈 줄들을 하나씩 만들어 주는 안쪽 제너레이터예요.
        def new_lines() -> Iterator[str]:
            # 원래 거래를 하나씩 꺼내서,
            for tx in self.iter_all():
                # 바꾸기 함수에 물어봐요.
                result = change(tx)
                # None 이면 "지워 줘" 라는 뜻이에요.
                if result is None:
                    # 개수를 하나 올리고,
                    changed[0] += 1
                    # 이 줄은 새 파일에 안 써요. (= 삭제)
                    continue
                # 내용이 달라졌으면,
                if result != tx:
                    # 개수를 하나 올려요.
                    changed[0] += 1
                # 새 파일에 한 줄 써요.
                yield to_jsonl_line(result.to_dict())

        # 임시 파일에 다 쓴 뒤 한 번에 바꿔치기해요. (원자적 교체)
        atomic_write_lines(self.path, new_lines())
        # 바뀐 개수를 돌려줘요.
        return changed[0]


# ---------------- 카테고리 저장소 ----------------


class CategoryStore:
    """카테고리(categories.jsonl) 파일을 맡는 창고지기예요."""

    # 창고지기를 만들 때 데이터 폴더 위치를 받아요.
    def __init__(self, data_dir: Path) -> None:
        # 카테고리 파일 위치예요.
        self.path: Path = data_dir / "categories.jsonl"
        # 파일이 없거나 비어 있으면 기본 카테고리를 넣어 줘요. (미션 "안 A")
        if not self.path.exists() or not self.list_all():
            # 기본 카테고리로 파일을 만들어요.
            self._save(list(DEFAULT_CATEGORIES))

    # 카테고리 이름 목록을 돌려줘요. 카테고리는 개수가 적어서 한 번에 읽어도 괜찮아요.
    def list_all(self) -> list[str]:
        # 한 줄씩 읽어서 "name" 칸만 모아 목록으로 돌려줘요.
        return [str(row["name"]) for row in iter_jsonl(self.path) if "name" in row]

    # 그 카테고리가 등록돼 있는지 확인해요. 있으면 True(참), 없으면 False(거짓).
    def exists(self, name: str) -> bool:
        # 목록 안에 있는지 봐요.
        return name in self.list_all()

    # 새 카테고리를 추가해요.
    def add(self, name: str) -> None:
        # 지금 목록을 가져와서,
        names = self.list_all()
        # 맨 뒤에 새 이름을 붙이고,
        names.append(name)
        # 파일에 저장해요.
        self._save(names)

    # 카테고리를 지워요.
    def remove(self, name: str) -> None:
        # 지울 이름만 빼고 나머지로 새 목록을 만들어 저장해요.
        self._save([n for n in self.list_all() if n != name])

    # 목록을 파일에 저장하는 내부용 함수예요. (이름 앞 _ = "안에서만 쓰는 함수" 라는 약속)
    def _save(self, names: list[str]) -> None:
        # 이름마다 {"name": 이름} 한 줄로 만들어 안전하게 통째로 저장해요.
        atomic_write_lines(self.path, (to_jsonl_line({"name": n}) for n in names))


# ---------------- 예산 저장소 ----------------


class BudgetStore:
    """월 예산(budgets.jsonl) 파일을 맡는 창고지기예요."""

    # 창고지기를 만들 때 데이터 폴더 위치를 받아요.
    def __init__(self, data_dir: Path) -> None:
        # 예산 파일 위치예요.
        self.path: Path = data_dir / "budgets.jsonl"
        # 파일이 없으면 빈 파일을 만들어요.
        if not self.path.exists():
            self.path.touch()

    # 모든 예산을 {월: 금액} 사전으로 돌려줘요. 예: {"2024-01": 500000}
    def all(self) -> dict[str, int]:
        # 한 줄씩 읽어서 사전으로 모아요. 같은 달이 또 있으면 뒤에 것이 이겨요.
        return {str(row["month"]): int(row["amount"]) for row in iter_jsonl(self.path)}

    # 그 달의 예산을 돌려줘요. 없으면 None(없음).
    def get(self, month: str) -> int | None:
        # 사전에서 그 달을 찾아요.
        return self.all().get(month)

    # 그 달의 예산을 저장해요. 이미 있으면 새 금액으로 바꿔요.
    def set(self, month: str, amount: int) -> None:
        # 지금 예산들을 가져와서,
        budgets = self.all()
        # 그 달 금액을 넣거나 바꾸고,
        budgets[month] = amount
        # 월 순서대로 정렬해서 안전하게 저장해요.
        atomic_write_lines(
            self.path,
            (to_jsonl_line({"month": m, "amount": a}) for m, a in sorted(budgets.items())),
        )


# ---------------- 반복 규칙 저장소 (보너스) ----------------


class RecurringStore:
    """반복 규칙(recurring.jsonl) 파일을 맡는 창고지기예요."""

    # 창고지기를 만들 때 데이터 폴더 위치를 받아요.
    def __init__(self, data_dir: Path) -> None:
        # 반복 규칙 파일 위치예요.
        self.path: Path = data_dir / "recurring.jsonl"
        # 파일이 없으면 빈 파일을 만들어요.
        if not self.path.exists():
            self.path.touch()

    # 모든 규칙을 목록으로 돌려줘요. 규칙은 개수가 적어서 한 번에 읽어도 괜찮아요.
    def list_all(self) -> list[RecurringRule]:
        # 한 줄씩 읽어서 규칙으로 바꿔 모아요.
        return [RecurringRule.from_dict(row) for row in iter_jsonl(self.path)]

    # 다음에 쓸 규칙 번호를 만들어요. 예: RC-002 가 제일 크면 RC-003.
    def next_id(self) -> str:
        # 규칙 번호들의 숫자 부분 중 가장 큰 값을 찾아요. 없으면 0.
        biggest = max((int(r.id.split("-")[-1]) for r in self.list_all()), default=0)
        # 하나 더한 번호를 3자리로 맞춰 돌려줘요.
        return f"RC-{biggest + 1:03d}"

    # 규칙 하나를 파일 끝에 덧붙여요.
    def add(self, rule: RecurringRule) -> None:
        # 덧붙이기 모드로 열어서,
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            # 한 줄로 적어요.
            f.write(to_jsonl_line(rule.to_dict()) + "\n")

    # 규칙을 지워요. 지웠으면 True, 그런 번호가 없으면 False.
    def remove(self, rule_id: str) -> bool:
        # 지금 규칙 목록을 가져와요.
        rules = self.list_all()
        # 지울 번호만 뺀 새 목록을 만들어요.
        kept = [r for r in rules if r.id != rule_id]
        # 개수가 같으면 지울 게 없었던 거예요.
        if len(kept) == len(rules):
            return False
        # 남은 규칙으로 안전하게 통째로 저장해요.
        atomic_write_lines(self.path, (to_jsonl_line(r.to_dict()) for r in kept))
        # 지웠다고 알려요.
        return True
