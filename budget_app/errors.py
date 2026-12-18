# 이 파일은 "우리 프로그램만의 오류 종류"를 정해 두는 곳이에요.
# 오류를 미리 정해 두면, 오류가 나도 무서운 영어 글자(스택트레이스) 대신
# "왜 안 됐는지(원인)" + "어떻게 하면 되는지(힌트)"를 친절하게 보여 줄 수 있어요.


# AppError = 우리 프로그램에서 쓰는 기본 오류예요. 파이썬의 Exception(오류)을 물려받아요.
class AppError(Exception):
    # 오류가 났을 때 컴퓨터에 알려 줄 종료 번호예요. 0이 아니면 "실패"라는 뜻이에요.
    exit_code: int = 1

    # 오류를 만들 때 "원인 문장"과 "힌트 문장"을 받아요.
    def __init__(self, message: str, hint: str = "") -> None:
        # 부모(Exception)에게도 원인 문장을 알려 줘요.
        super().__init__(message)
        # 원인 문장을 기억해 둬요.
        self.message = message
        # 힌트 문장을 기억해 둬요. 없으면 빈 글자예요.
        self.hint = hint


# 사용자가 잘못 입력했을 때 쓰는 오류예요. (예: 날짜를 2024-13-40 처럼 입력)
class ValidationError(AppError):
    # 입력 오류는 종료 번호를 2로 해요. (번호로 오류 종류를 구분할 수 있어요)
    exit_code = 2


# 찾는 데이터가 없을 때 쓰는 오류예요. (예: 없는 id를 지우려고 할 때)
class NotFoundError(AppError):
    # 데이터 없음은 종료 번호 3이에요.
    exit_code = 3


# 저장 파일이 깨졌거나 읽고 쓸 수 없을 때 쓰는 오류예요.
class StorageError(AppError):
    # 파일 문제는 종료 번호 4예요.
    exit_code = 4


# 두 곳에서 동시에 같은 파일을 고치려다 부딪쳤을 때 쓰는 오류예요. (동시 수정 충돌)
# 비유: 친구와 같은 공책에 동시에 쓰려고 하면, 한 명은 기다리거나 다시 써야 해요.
class ConflictError(AppError):
    # 충돌은 종료 번호 5예요.
    exit_code = 5
