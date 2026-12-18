# "python -m budget_app" 이라고 치면 파이썬이 제일 먼저 이 파일을 실행해요.
# 집의 "현관문" 같은 파일이에요. 들어오면 바로 cli(안내 데스크)로 보내요.

# sys = 파이썬이 컴퓨터와 이야기할 때 쓰는 도구 상자예요. 여기선 "종료 코드"를 넘길 때 써요.
import sys

# cli.py 파일에서 main 이라는 함수를 가져와요. main = 프로그램의 시작 버튼.
from budget_app.cli import main

# 이 파일이 "직접 실행"됐을 때만 아래 줄을 실행해요.
if __name__ == "__main__":
    # main() 이 돌려준 숫자(0 = 정상, 0이 아니면 오류)를 종료 코드로 컴퓨터에 알려 줘요.
    sys.exit(main())
