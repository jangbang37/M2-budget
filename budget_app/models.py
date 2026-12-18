# [모델 계층] 이 파일은 "거래 한 건이 어떻게 생겼는지" 모양(설계도)을 정해요.
# 붕어빵 틀처럼, 거래 데이터는 모두 이 틀에 맞춰 만들어져요.
# 그리고 입력값이 올바른지 검사하는 함수들도 여기 있어요.

# 파이썬 3.10에서도 "list[str]" 같은 타입 힌트를 편하게 쓰게 해 주는 줄이에요.
from __future__ import annotations

# dataclass = 데이터를 담는 클래스를 짧게 만들어 주는 도구. field = 칸마다 기본값 정하는 도구.
from dataclasses import dataclass, field
# datetime = 날짜를 다루는 도구예요. 날짜가 진짜 있는 날인지 검사할 때 써요.
from datetime import datetime
# Any = "아무 종류나 올 수 있어요"라는 타입 힌트예요.
from typing import Any

# 우리가 만든 "입력 오류"를 가져와요.
from budget_app.errors import ValidationError

# 거래 종류는 이 두 개만 허용해요. income = 수입(들어온 돈), expense = 지출(나간 돈).
ALLOWED_TYPES: tuple[str, ...] = ("income", "expense")


# @dataclass 를 붙이면 __init__ 같은 귀찮은 코드를 파이썬이 대신 만들어 줘요.
@dataclass
class Transaction:
    """거래 한 건(돈이 들어오거나 나간 기록 하나)을 나타내는 틀이에요."""

    # 거래 번호예요. 예: TX-000012. 다른 거래와 절대 겹치지 않아요.
    id: str
    # 거래 종류예요. "income"(수입) 또는 "expense"(지출).
    type: str
    # 날짜예요. "2024-01-15" 처럼 연-월-일 모양의 글자예요.
    date: str
    # 금액이에요. 1원 이상인 정수(소수점 없는 숫자)만 돼요.
    amount: int
    # 카테고리(분류)예요. 예: food(음식), transport(교통).
    category: str
    # 메모예요. 안 써도 돼요. 안 쓰면 빈 글자("")예요.
    memo: str = ""
    # 태그(꼬리표) 목록이에요. 안 써도 돼요. 기본은 빈 목록이에요.
    tags: list[str] = field(default_factory=list)

    # 거래를 파일에 저장하기 좋게 "사전(dict)" 모양으로 바꿔 주는 함수예요.
    # 사전 = {"이름표": 값} 처럼 이름표가 붙은 상자 모음이에요.
    def to_dict(self) -> dict[str, Any]:
        # 각 칸을 이름표와 함께 사전에 담아서 돌려줘요.
        return {
            "id": self.id,
            "type": self.type,
            "date": self.date,
            "amount": self.amount,
            "category": self.category,
            "memo": self.memo,
            "tags": list(self.tags),
        }

    # 반대로, 파일에서 읽은 사전을 다시 Transaction 으로 바꿔 주는 함수예요.
    # @classmethod = 거래가 아직 없어도 "틀"에게 바로 부탁할 수 있는 함수예요.
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Transaction":
        # 사전에서 값을 하나씩 꺼내 새 거래를 만들어 돌려줘요.
        return cls(
            id=str(data["id"]),
            type=str(data["type"]),
            date=str(data["date"]),
            amount=int(data["amount"]),
            category=str(data["category"]),
            memo=str(data.get("memo", "")),
            tags=list(data.get("tags", [])),
        )


# ---------------- 아래부터는 "입력 검사" 함수들이에요 ----------------
# 검사 함수는 값이 괜찮으면 깨끗하게 다듬어서 돌려주고,
# 이상하면 ValidationError(입력 오류)를 던져요. 던진다 = "멈춰! 문제 있어!" 하고 알리는 것.


# 날짜 글자가 올바른지 검사해요. 예: "2024-01-15" 는 OK, "2024-13-40" 은 오류.
def validate_date(text: str) -> str:
    # 앞뒤 빈칸을 지워요.
    text = text.strip()
    # try = "한번 해 볼게, 실패하면 except 로 갈게" 라는 뜻이에요.
    try:
        # 글자를 진짜 날짜로 바꿔 봐요. 13월이나 40일이면 여기서 실패해요.
        datetime.strptime(text, "%Y-%m-%d")
    # 바꾸기에 실패하면 이쪽으로 와요.
    except ValueError:
        # 원인과 힌트를 담아서 입력 오류를 던져요.
        raise ValidationError("날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).", "예: 2024-01-15") from None
    # strptime 은 "2024-1-5" 도 받아 주기 때문에, 길이가 10글자인지 한 번 더 봐요.
    if len(text) != 10:
        # 10글자가 아니면 모양이 틀린 거예요.
        raise ValidationError("날짜는 0을 붙여 10글자로 써 주세요 (YYYY-MM-DD).", "예: 2024-01-05")
    # 검사를 통과한 날짜를 돌려줘요.
    return text


# 월(YYYY-MM) 글자가 올바른지 검사해요. 예: "2024-01".
def validate_month(text: str) -> str:
    # 앞뒤 빈칸을 지워요.
    text = text.strip()
    # 한번 바꿔 볼게요.
    try:
        # "연-월" 모양으로 바꿔 봐요.
        datetime.strptime(text, "%Y-%m")
    # 실패하면,
    except ValueError:
        # 월 형식 오류를 던져요.
        raise ValidationError("월 형식이 올바르지 않습니다 (YYYY-MM).", "예: 2024-01") from None
    # "2024-1" 처럼 짧으면 안 돼요. 7글자여야 해요.
    if len(text) != 7:
        # 모양이 틀렸다고 알려요.
        raise ValidationError("월은 0을 붙여 7글자로 써 주세요 (YYYY-MM).", "예: 2024-01")
    # 통과한 월을 돌려줘요.
    return text


# 거래 종류(income/expense)가 올바른지 검사해요.
def validate_type(text: str) -> str:
    # 빈칸을 지우고 모두 소문자로 바꿔요. (INCOME 이라고 써도 받아 주려고)
    text = text.strip().lower()
    # 허용 목록에 없으면,
    if text not in ALLOWED_TYPES:
        # 오류를 던져요.
        raise ValidationError("타입은 income 또는 expense 만 가능합니다.", "수입이면 income, 지출이면 expense 를 입력하세요.")
    # 통과한 종류를 돌려줘요.
    return text


# 금액이 1 이상의 정수인지 검사해요.
def validate_amount(text: str | int) -> int:
    # 글자로 바꾸고 빈칸과 쉼표(1,000 처럼)를 없애요.
    cleaned = str(text).strip().replace(",", "")
    # 숫자로 바꿔 볼게요.
    try:
        # 정수로 바꿔요. "abc" 나 "1.5" 면 실패해요.
        value = int(cleaned)
    # 숫자가 아니면,
    except ValueError:
        # 오류를 던져요.
        raise ValidationError("금액은 숫자(정수)로 입력해야 합니다.", "예: 15000") from None
    # 0 이하(0, 음수)면 안 돼요.
    if value <= 0:
        # 오류를 던져요.
        raise ValidationError("금액은 0보다 큰 양수여야 합니다.", "예: 15000")
    # 통과한 금액을 돌려줘요.
    return value


# 카테고리 이름이 비어 있지 않은지 검사하고, 소문자로 맞춰요.
def validate_category_name(text: str) -> str:
    # 빈칸을 지우고 소문자로 바꿔요. (Food 와 food 를 같은 걸로 보려고)
    name = text.strip().lower()
    # 비어 있으면,
    if not name:
        # 오류를 던져요.
        raise ValidationError("카테고리 이름이 비어 있습니다.", "예: food")
    # 쉼표가 있으면 CSV(쉼표로 칸을 나누는 파일)에서 헷갈리니까 막아요.
    if "," in name:
        # 오류를 던져요.
        raise ValidationError("카테고리 이름에 쉼표(,)는 쓸 수 없습니다.", "예: eating_out")
    # 통과한 이름을 돌려줘요.
    return name


# "meal, lunch" 같은 태그 글자를 ["meal", "lunch"] 목록으로 바꿔요.
def parse_tags(text: str) -> list[str]:
    # 쉼표로 자르고, 각 조각의 빈칸을 지우고, 빈 조각은 버려요.
    return [tag.strip() for tag in text.split(",") if tag.strip()]


# ---------------- 반복 내역 규칙 (보너스) ----------------


# 반복 규칙 = "매달 며칠에, 어떤 거래가 생긴다"는 약속이에요. 예: 매달 25일 월급 3,000,000원
# 거래(Transaction)와 비슷하지만, 날짜 대신 "며칠(day)"만 가지고 있어요.
@dataclass
class RecurringRule:
    """매달 자동으로 만들 거래의 규칙이에요. (자동이체 장부 한 줄)"""

    # 규칙 번호예요. 예: RC-001
    id: str
    # 매달 며칠인지. 1~31. (31일이 없는 달은 그 달 마지막 날로 맞춰요)
    day: int
    # 거래 종류 (income/expense)
    type: str
    # 금액
    amount: int
    # 카테고리
    category: str
    # 메모 (선택)
    memo: str = ""
    # 태그 목록 (선택)
    tags: list[str] = field(default_factory=list)

    # 파일에 저장하기 좋게 사전으로 바꿔요.
    def to_dict(self) -> dict[str, Any]:
        # 칸마다 이름표를 붙여서 돌려줘요.
        return {
            "id": self.id,
            "day": self.day,
            "type": self.type,
            "amount": self.amount,
            "category": self.category,
            "memo": self.memo,
            "tags": list(self.tags),
        }

    # 파일에서 읽은 사전을 다시 규칙으로 바꿔요.
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RecurringRule":
        # 사전에서 값을 꺼내 새 규칙을 만들어 돌려줘요.
        return cls(
            id=str(data["id"]),
            day=int(data["day"]),
            type=str(data["type"]),
            amount=int(data["amount"]),
            category=str(data["category"]),
            memo=str(data.get("memo", "")),
            tags=list(data.get("tags", [])),
        )


# "며칠"이 1~31 사이 숫자인지 검사해요.
def validate_day(text: str | int) -> int:
    # 숫자로 바꿔 볼게요.
    try:
        # 빈칸을 지우고 정수로 바꿔요.
        value = int(str(text).strip())
    # 숫자가 아니면,
    except ValueError:
        # 오류를 던져요.
        raise ValidationError("날(day)은 숫자로 입력해야 합니다.", "예: 25 (매달 25일)") from None
    # 1보다 작거나 31보다 크면,
    if not 1 <= value <= 31:
        # 오류를 던져요.
        raise ValidationError("날(day)은 1~31 사이여야 합니다.", "31일이 없는 달은 그 달 마지막 날로 자동으로 맞춰요.")
    # 통과한 숫자를 돌려줘요.
    return value
