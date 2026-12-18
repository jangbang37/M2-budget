# 이 파일에는 "데코레이터"가 있어요.
# 데코레이터 = 함수에 씌우는 "포장지". 함수 내용은 그대로 두고, 앞뒤에 공통 일을 붙여 줘요.
# 비유: 선물(함수)마다 포장지(데코레이터)를 씌우면, 선물마다 리본을 따로 묶을 필요가 없어요.
#
# 여기서 만든 포장지 3개:
#   1) handle_errors  : 오류가 나면 무서운 영어 대신 "[오류] 원인 + [힌트]"로 보여 주고 종료 번호를 돌려줘요.
#   2) log_execution  : 어떤 명령을 언제 실행했고, 몇 초 걸렸고, 성공했는지 app.log 파일에 적어요.
#   3) with_data_lock : 파일을 바꾸는 동안 데이터 폴더를 잠가서, 동시에 두 곳에서 고치지 못하게 해요.
# 명령마다 try/except 나 시간 재기 코드를 반복해서 쓰지 않아도 돼요. → 코드가 짧고 깔끔해져요.

# 파이썬 3.10에서도 최신 타입 힌트를 쓰게 해 주는 줄이에요.
from __future__ import annotations

# argparse = 명령어 옵션을 읽는 도구. 여기선 "args 의 타입"을 적을 때만 써요.
import argparse
# functools.wraps = 포장해도 원래 함수의 이름표를 지켜 주는 도구예요.
import functools
# sys = 오류 글자를 "오류 출력 통로(stderr)"로 보낼 때 써요.
import sys
# time = 시간을 재는 도구예요.
import time
# datetime = 지금 날짜와 시각을 알려 주는 도구예요.
from datetime import datetime
# Callable = "함수"라는 타입 힌트예요.
from collections.abc import Callable
# Path = 파일 위치를 다루는 도구예요.
from pathlib import Path
# Any = 아무 종류나, TypeVar = "들어온 함수와 같은 모양"을 나타내는 타입 힌트예요.
from typing import Any, TypeVar

# 우리가 만든 오류 종류를 가져와요.
from budget_app.errors import AppError

# 명령 함수의 모양을 이름으로 정해 둬요: "args 를 받아서 숫자(종료 번호)를 돌려주는 함수"
Handler = Callable[[argparse.Namespace], int]


# 첫 번째 포장지: 오류 처리 데코레이터
def handle_errors(func: Handler) -> Handler:
    # @functools.wraps 로 원래 함수 이름이 사라지지 않게 해요.
    @functools.wraps(func)
    # 포장된 새 함수예요. 원래 함수 대신 이게 불려요.
    def wrapper(args: argparse.Namespace) -> int:
        # 원래 함수를 한번 실행해 볼게요.
        try:
            # 원래 함수를 실행하고 그 결과(종료 번호)를 그대로 돌려줘요.
            return func(args)
        # 우리가 미리 정한 오류(AppError)가 나면,
        except AppError as e:
            # 원인을 [오류] 로 보여 줘요. file=sys.stderr 는 "오류용 통로로 보내기".
            print(f"[오류] {e.message}", file=sys.stderr)
            # 힌트가 있으면,
            if e.hint:
                # [힌트] 로 보여 줘요.
                print(f"[힌트] {e.hint}", file=sys.stderr)
            # 오류 종류에 맞는 종료 번호(0이 아닌 수)를 돌려줘요.
            return e.exit_code
        # 사용자가 Ctrl+C 를 눌러서 멈추면,
        except KeyboardInterrupt:
            # 취소됐다고 알려요.
            print("\n[취소] 사용자가 실행을 멈췄습니다.", file=sys.stderr)
            # 130 은 "Ctrl+C 로 멈춤"을 뜻하는 관례적인 번호예요.
            return 130
        # 입력 도중 파일 끝(Ctrl+Z, Ctrl+D)을 만나면,
        except EOFError:
            # 입력이 끊겼다고 알려요.
            print("[오류] 입력이 중간에 끊겼습니다.", file=sys.stderr)
            # 힌트도 알려요.
            print("[힌트] 명령을 다시 실행하고 질문에 차례대로 답해 주세요.", file=sys.stderr)
            # 실패 번호를 돌려줘요.
            return 1
        # 파일을 열 권한이 없거나 디스크 문제 같은 컴퓨터 오류가 나면,
        except OSError as e:
            # 어떤 파일 문제인지 짧게 알려요. (스택트레이스는 안 보여 줘요)
            print(f"[오류] 파일을 읽거나 쓰지 못했습니다: {e.strerror} ({e.filename})", file=sys.stderr)
            # 힌트도 알려요.
            print("[힌트] 파일이 다른 프로그램(엑셀 등)에 열려 있지 않은지, 폴더 위치가 맞는지 확인하세요.", file=sys.stderr)
            # 실패 번호를 돌려줘요.
            return 4
        # 그 밖에 예상하지 못한 모든 오류가 나면,
        except Exception as e:
            # 오류 종류 이름만 짧게 보여 줘요.
            print(f"[오류] 예상하지 못한 문제가 발생했습니다: {type(e).__name__}: {e}", file=sys.stderr)
            # 힌트를 알려요.
            print("[힌트] data/app.log 를 확인하고, 같은 명령을 다시 실행해 보세요.", file=sys.stderr)
            # 실패 번호를 돌려줘요.
            return 1

    # 포장된 함수를 돌려줘요.
    return wrapper


# 두 번째 포장지: 실행 기록 + 시간 측정 데코레이터
def log_execution(func: Handler) -> Handler:
    # 원래 함수 이름을 지켜요.
    @functools.wraps(func)
    # 포장된 새 함수예요.
    def wrapper(args: argparse.Namespace) -> int:
        # 시작 시각을 재요. perf_counter = 아주 정밀한 초시계.
        start = time.perf_counter()
        # 결과 번호를 담을 상자예요. 처음엔 1(실패)로 해 두고, 성공하면 바뀌어요.
        code = 1
        # 원래 함수를 실행해요.
        try:
            # 실행하고 종료 번호를 받아요.
            code = func(args)
            # 받은 번호를 돌려줘요.
            return code
        # 성공하든 실패하든 finally 는 "항상" 마지막에 실행돼요.
        finally:
            # 걸린 시간을 밀리초(1000분의 1초)로 계산해요.
            elapsed_ms = (time.perf_counter() - start) * 1000
            # 성공이면 OK, 아니면 FAIL 이라고 적어요.
            status = "OK" if code == 0 else f"FAIL({code})"
            # 기록할 한 줄을 만들어요. 예: 2026-12-18 14:00:00 | list | OK | 3.2ms
            line = f"{datetime.now():%Y-%m-%d %H:%M:%S} | {args.command} | {status} | {elapsed_ms:.1f}ms\n"
            # 기록 쓰기를 해 볼게요.
            try:
                # 데이터 폴더 안의 app.log 파일 위치예요.
                log_path = Path(args.data_dir) / "app.log"
                # 덧붙이기 모드로 열어서 한 줄 적어요.
                with log_path.open("a", encoding="utf-8") as f:
                    # 기록 한 줄을 적어요.
                    f.write(line)
            # 기록 쓰기가 실패해도 (폴더가 없는 등)
            except OSError:
                # 프로그램은 멈추지 않게 그냥 넘어가요. 기록은 "있으면 좋은 것"이니까요.
                pass

    # 포장된 함수를 돌려줘요.
    return wrapper


# 세 번째 포장지: 데이터 잠금 데코레이터 (동시 수정 충돌 막기)
# 파일을 "바꾸는" 서비스 함수에 씌워요. 함수가 도는 동안 data/.lock 으로 문을 잠가요.
# 그래서 터미널 두 개에서 동시에 delete 와 update 를 해도, 한쪽이 끝날 때까지 다른 쪽은 기다려요.
# self.lock 이 있는 객체(BudgetService)의 함수에만 쓸 수 있어요.
F = TypeVar("F", bound=Callable[..., Any])


def with_data_lock(func: F) -> F:
    # 원래 함수 이름을 지켜요.
    @functools.wraps(func)
    # 포장된 새 함수예요. self = 그 서비스 객체.
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        # 서비스가 가진 잠금 장치로 문을 잠그고, 원래 함수를 실행해요. 끝나면 자동으로 풀려요.
        with self.lock:
            return func(self, *args, **kwargs)

    # 포장된 함수를 돌려줘요. (타입 힌트상 원래 함수와 같은 모양이라고 알려 줘요)
    return wrapper  # type: ignore[return-value]
