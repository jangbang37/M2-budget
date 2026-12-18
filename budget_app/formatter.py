# [출력 담당] 이 파일은 화면에 "표"를 예쁘게 줄 맞춰 그리는 일만 해요. (보너스: 출력 포맷 테이블 정렬)
# 외부 라이브러리 없이 글자 칸 수를 세서 줄을 맞춰요.
#
# 어려운 점: 한글은 화면에서 영어보다 2배 넓어요. ("가" = 2칸, "a" = 1칸)
# 그래서 글자 수가 아니라 "화면 칸 수"를 세야 줄이 딱 맞아요.

# 파이썬 3.10에서도 최신 타입 힌트를 쓰게 해 주는 줄이에요.
from __future__ import annotations

# unicodedata = 글자마다 "넓은 글자인지" 알려 주는 도구예요.
import unicodedata
# Sequence = "순서가 있는 목록"이라는 타입 힌트예요.
from collections.abc import Sequence

# 거래 틀을 가져와요.
from budget_app.models import Transaction


# 글자가 화면에서 몇 칸 차지하는지 세요. 한글·한자 = 2칸, 영어·숫자 = 1칸.
def display_width(text: str) -> int:
    # 글자 하나씩 보면서, 넓은 글자(W, F)면 2, 아니면 1 을 더해요.
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


# 글자 뒤에 빈칸을 붙여서 원하는 칸 수로 맞춰요. (왼쪽 정렬)
def pad_right(text: str, width: int) -> str:
    # 모자란 칸 수만큼 빈칸을 붙여요.
    return text + " " * max(0, width - display_width(text))


# 글자 앞에 빈칸을 붙여서 원하는 칸 수로 맞춰요. (오른쪽 정렬, 숫자용)
def pad_left(text: str, width: int) -> str:
    # 모자란 칸 수만큼 앞에 빈칸을 붙여요.
    return " " * max(0, width - display_width(text)) + text


# 금액을 세 자리마다 쉼표 찍은 글자로 바꿔요. 예: 15000 → "15,000"
def money(amount: int) -> str:
    # 파이썬의 쉼표 서식을 써요.
    return f"{amount:,}"


# 거래 목록을 표 모양 글자로 만들어 돌려줘요.
def format_transactions(txs: Sequence[Transaction]) -> str:
    # 표 맨 윗줄(제목줄)이에요.
    headers = ["ID", "날짜", "타입", "카테고리", "금액", "메모", "태그"]
    # 거래마다 칸 글자들을 만들어 줄 목록에 담아요.
    rows = [
        [tx.id, tx.date, tx.type, tx.category, money(tx.amount), tx.memo, ",".join(tx.tags)]
        for tx in txs
    ]
    # 칸마다 가장 넓은 글자의 칸 수를 구해요. (제목줄 포함)
    widths = [max(display_width(r[i]) for r in [headers, *rows]) for i in range(len(headers))]

    # 한 줄을 만드는 안쪽 함수예요.
    def make_line(cells: list[str]) -> str:
        # 칸을 하나씩 맞춰서 담을 목록이에요.
        parts = []
        # 칸 번호(i)와 글자(cell)를 같이 꺼내요.
        for i, cell in enumerate(cells):
            # 4번 칸(금액)은 숫자라서 오른쪽 정렬, 나머지는 왼쪽 정렬해요.
            parts.append(pad_left(cell, widths[i]) if i == 4 else pad_right(cell, widths[i]))
        # 칸 사이에 " | " 를 넣어 이어 붙이고, 끝의 빈칸은 지워요.
        return " | ".join(parts).rstrip()

    # 제목줄 아래에 그을 선이에요. 예: ----------+------
    divider = "-+-".join("-" * w for w in widths)
    # 제목줄, 선, 거래 줄들을 줄바꿈으로 이어서 돌려줘요.
    return "\n".join([make_line(headers), divider, *(make_line(r) for r in rows)])
