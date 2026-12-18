# 💰 나만의 용돈기입장 (콘솔 가계부)

Python **표준 라이브러리만**으로 만든 파일 기반 콘솔 가계부예요.
수입·지출을 기록하고, 검색·월별 요약·예산 경고·카테고리 관리·CSV 가져오기/내보내기를 할 수 있어요.

- Python 3.10 이상 (`pip install` 필요 없음)
- 저장 형식: **JSONL** (한 줄에 데이터 하나)
- 저장 파일: 필수 3개 (`transactions.jsonl`, `categories.jsonl`, `budgets.jsonl`) + 보너스 1개 (`recurring.jsonl`)

---

## 1. 실행 방법

이 README 가 있는 폴더(저장소 맨 위)에서 터미널을 열고 실행해요.

```bash
# Windows
python -m budget_app <command> [options]

# macOS / Linux
python3 -m budget_app <command> [options]
```

모든 명령은 `--help`(또는 `-h`)로 사용법을 볼 수 있어요.

```bash
python -m budget_app --help
python -m budget_app add --help
python -m budget_app budget set --help
```

> 옵션 표기는 리눅스 표준인 `--옵션이름`(예: `--limit`, `--month`)으로 통일했어요.

## 2. 저장 파일 위치와 형식

- 기본 저장 폴더: `./data` (처음 실행하면 자동으로 만들어져요)
- 다른 폴더를 쓰려면 모든 명령 뒤에 `--data-dir 폴더` 를 붙여요.
  - 예: `python -m budget_app list --data-dir mydata`

| 파일 | 내용 | 한 줄 예시 |
| --- | --- | --- |
| `transactions.jsonl` | 거래 내역 | `{"id": "TX-000001", "type": "expense", "date": "2024-01-15", "amount": 15000, "category": "food", "memo": "점심", "tags": ["meal"]}` |
| `categories.jsonl` | 카테고리 목록 | `{"name": "food"}` |
| `budgets.jsonl` | 월 예산 | `{"month": "2024-01", "amount": 500000}` |
| `recurring.jsonl` | 반복 규칙 (보너스) | `{"id": "RC-001", "day": 25, "type": "income", "amount": 3000000, "category": "salary", "memo": "월급", "tags": []}` |
| `app.log` | 실행 기록 (데코레이터가 씀) | `2026-12-18 14:00:00 \| list \| OK \| 0.4ms` |
| `backups/` | 백업 폴더 (`backup` 명령) | `backups/20261218-140501/` |

**처음 실행할 때 (파일이 없을 때)**: 파일 3개를 자동으로 만들고, 카테고리가 비어 있으면
기본 카테고리 `food, transport, rent, salary, etc` 를 자동으로 넣어요. (미션의 **안 A**)

## 3. 주요 명령 예시

### add — 거래 추가 (대화형)

```bash
$ python -m budget_app add
날짜(YYYY-MM-DD): 2024-01-15
타입(income/expense): expense
카테고리(food, transport, rent, salary, etc): food
금액(양수): 15000
메모(선택): 점심
태그(쉼표로 구분, 없으면 엔터): meal
[저장 완료] id=TX-000001
```

잘못 입력하면 오류와 힌트를 보여 주고 **다시 물어봐요**.

```bash
날짜(YYYY-MM-DD): 2024-13-40
[오류] 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).
[힌트] 예: 2024-01-15
날짜(YYYY-MM-DD):
```

### list — 최신순 목록

```bash
$ python -m budget_app list --limit 3
ID        | 날짜       | 타입    | 카테고리  |      금액 | 메모 | 태그
----------+------------+---------+-----------+-----------+------+-----------
TX-000004 | 2024-01-20 | expense | transport |    20,000 | 버스 | commute
TX-000001 | 2024-01-15 | expense | food      |    15,000 | 점심 | meal,lunch
TX-000002 | 2024-01-14 | income  | salary    | 3,000,000 | 월급 |
```

`--limit` 기본값은 10 이에요.

### search — 조건 검색 (최신순)

```bash
python -m budget_app search --from 2024-01-01 --to 2024-01-31
python -m budget_app search --category food --type expense
python -m budget_app search --q 점심 --tag meal --limit 5
```

| 옵션 | 뜻 |
| --- | --- |
| `--from` / `--to` | 기간 (그 날짜 포함) |
| `--category` | 카테고리 |
| `--type` | `income` / `expense` |
| `--q` | 메모에 들어간 글자 |
| `--tag` | 태그 |
| `--limit` | 최대 개수 (기본: 전부) |

### budget + summary — 예산과 월별 요약

```bash
$ python -m budget_app budget set --month 2024-01 --amount 150000
[저장 완료] 2024-01 예산 150,000원

$ python -m budget_app summary --month 2024-01 --top 3
[2024-01] 월별 요약 (거래 4건)
총 수입: 3,000,000원
총 지출: 185,000원
잔액: 2,815,000원
예산: 150,000원 (사용률 123.3%)
[경고] 예산을 35,000원 초과했습니다!

지출 TOP 3
1) rent 150,000원
2) transport 20,000원
3) food 15,000원

$ python -m budget_app summary --month 2024-02
[2024-02] 데이터 없음
```

예산 조회만 하려면: `python -m budget_app budget show --month 2024-01`

### category — 카테고리 관리

```bash
python -m budget_app category list
python -m budget_app category add --name hobby      # --name 없이 치면 "카테고리명:" 으로 물어봐요
python -m budget_app category remove --name hobby
```

**사용 중인 카테고리 삭제 정책**: 그 카테고리를 쓰는 거래가 있으면 **삭제를 막아요.**
`--replace 대체카테고리` 를 주면 그 거래들을 대체 카테고리로 옮긴 뒤 삭제해요.

```bash
$ python -m budget_app category remove --name food
[오류] 'food' 카테고리를 쓰는 거래가 1건 있어서 삭제할 수 없습니다.
[힌트] 대체 카테고리를 정해 주세요. 예: category remove --name food --replace etc

$ python -m budget_app category remove --name food --replace etc
[삭제 완료] category=food
거래 1건의 카테고리를 'etc'(으)로 바꿨습니다.
```

### update — 거래 수정 (**옵션 방식으로 고정**, 미션의 안 A)

바꾸고 싶은 칸의 옵션만 적어요. 안 적은 칸은 그대로예요.

```bash
python -m budget_app update --id TX-000001 --amount 20000 --memo 저녁
python -m budget_app update --id TX-000001 --date 2024-01-16 --category food --tags "meal,dinner"
```

사용 가능한 옵션: `--date`, `--type`, `--category`, `--amount`, `--memo`, `--tags`

### delete — 거래 삭제

```bash
$ python -m budget_app delete --id TX-000004
[삭제 완료] id=TX-000004 (2024-01-20 transport 20,000원)

$ python -m budget_app delete --id TX-000004
[오류] 없는 데이터입니다: id=TX-000004
[힌트] list 명령으로 id 를 확인하세요. 예: TX-000001
```

### import / export — CSV 가져오기/내보내기

```bash
$ python -m budget_app import --from samples/import_sample.csv
[완료] imported=5, skipped=0

$ python -m budget_app export --out export.csv --month 2024-01
[완료] export.csv (5 records)

$ python -m budget_app export --out export.csv --from 2024-01-01 --to 2024-01-15
```

`export` 는 `--month` 또는 `--from`/`--to` 중 하나 이상이 **꼭** 필요해요.
`import` 에서 잘못된 줄은 건너뛰고, 몇 번째 줄이 왜 건너뛰어졌는지 알려 줘요.

### recurring — 반복 내역 (보너스)

월급, 월세처럼 매달 생기는 거래를 "규칙"으로 등록해 두고, 원하는 달에 한 번에 만들어요.

```bash
$ python -m budget_app recurring add
매달 며칠(1~31): 25
타입(income/expense): income
카테고리(food, transport, rent, salary, etc): salary
금액(양수): 3000000
메모(선택): 월급
태그(쉼표로 구분, 없으면 엔터):
[저장 완료] id=RC-001 (매달 25일 salary 3,000,000원)

$ python -m budget_app recurring list
RC-001 | 매달 25일 | income  | salary | 3,000,000원 | 월급
RC-002 | 매달 31일 | expense | rent | 500,000원 | 월세

$ python -m budget_app recurring apply --month 2024-02
[완료] 2024-02 created=2, skipped=0 (이미 있음)
ID        | 날짜       | 타입    | 카테고리 |      금액 | 메모 | 태그
----------+------------+---------+----------+-----------+------+---------------
TX-000001 | 2024-02-25 | income  | salary   | 3,000,000 | 월급 | rc:RC-001
TX-000002 | 2024-02-29 | expense | rent     |   500,000 | 월세 | rc:RC-002

$ python -m budget_app recurring apply --month 2024-02
[완료] 2024-02 created=0, skipped=2 (이미 있음)

$ python -m budget_app recurring remove --id RC-002
```

- **31일 규칙**: 그 달에 31일이 없으면 마지막 날로 맞춰요. (2024년 2월 → 29일)
- **중복 방지**: 자동으로 만든 거래에는 `rc:RC-001` 같은 태그가 붙어요. 같은 달에 `apply` 를 또 해도, 그 태그가 이미 있으면 건너뛰어요.
- 규칙을 지워도 이미 만들어진 거래는 남아요.

### backup — 백업 (보너스)

```bash
$ python -m budget_app backup
[백업 완료] data/backups/20261218-140501
```

## 4. import / export CSV 스키마

공통: **UTF-8**, 첫 줄은 **헤더**. (엑셀에서 한글이 안 깨지도록 내보낼 때 UTF-8 BOM 을 붙여요. 가져올 때는 BOM 이 있어도, 없어도 돼요.)

| column | required | 설명 |
| --- | --- | --- |
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표(,) 구분 문자열 (쉼표가 있으면 `"meal,lunch"` 처럼 큰따옴표로 감싸요) |

예시 파일: [`samples/import_sample.csv`](samples/import_sample.csv)

## 5. 오류 처리와 종료 코드

오류가 나면 스택트레이스(무서운 영어 오류 글자) 대신 **원인 + 힌트**를 보여 줘요.

| 종료 코드 | 뜻 |
| --- | --- |
| 0 | 정상 종료 |
| 1 | 예상하지 못한 오류 / 입력 끊김 |
| 2 | 입력값 오류 (날짜·금액·타입·카테고리 등), 잘못된 옵션 |
| 3 | 없는 데이터 (없는 id, 없는 파일) |
| 4 | 저장 파일 문제 (깨진 줄, 파일 열기 실패) |
| 130 | Ctrl+C 로 멈춤 |

종료 코드 확인: Windows PowerShell 은 `echo $LASTEXITCODE`, macOS/Linux 는 `echo $?`

## 6. 구조 (모듈 분리)

```
budget_app/
├── __main__.py    # 현관문: python -m budget_app 으로 들어오면 cli.main() 실행
├── cli.py         # [CLI 계층] 명령어/옵션 읽기, 대화형 질문, 결과 출력
├── services.py    # [서비스 계층] 가계부 규칙과 계산 (검색, 요약, 예산, import/export)
├── storage.py     # [저장소 계층] JSONL 파일 읽기/쓰기 (스트리밍, 원자적 교체)
├── models.py      # [모델 계층] Transaction, RecurringRule dataclass + 입력 검사
├── decorators.py  # 공통 관심사: 오류 처리, 실행 기록/시간 측정
├── formatter.py   # 표 출력 (한글 폭 맞춤)
└── errors.py      # 우리 프로그램의 오류 종류 (원인 + 힌트 + 종료 코드)
```

| 계층 | 비유 | 하는 일 | 하지 않는 일 |
| --- | --- | --- | --- |
| 모델 | 붕어빵 틀 | 거래 한 건의 모양, 값 검사 | 파일, 화면 |
| 저장소 | 창고지기 | 파일 읽기/쓰기 | 규칙 판단, 화면 |
| 서비스 | 주방장 | 규칙과 계산 | 파일 직접 만지기, 화면 |
| CLI | 안내 데스크 | 명령 읽기, 질문, 출력 | 계산, 파일 |

사용한 클래스: `Transaction`, `RecurringRule`, `TransactionRepository`, `CategoryStore`, `BudgetStore`, `RecurringStore`, `BudgetService`, `MonthlySummary`, `ImportResult`, 오류 클래스들

## 7. 설계 이유

### 왜 제너레이터(`yield`)로 읽나요?
`storage.iter_jsonl()` 은 파일을 **한 줄씩** 꺼내 줘요. 회전초밥처럼 필요할 때 하나씩만 오기 때문에,
거래가 100만 건이어도 메모리에는 한 줄만 올라와요.
- `list --limit N` 은 `heapq.nlargest(N, 제너레이터)` 로 **최신 N개만** 손에 쥐어요.
- `search` 는 조건에 맞는 것만 통과시키는 제너레이터(`iter_matching`)를 써요. 정렬할 때도 파일 전체가 아니라 **검색 결과만** 모아요.
- `summary` 는 합계 숫자만 들고 다니면서 한 줄씩 더해요.

### 왜 데코레이터를 썼나요?
명령이 17개인데, 명령마다 `try/except`(오류 처리)와 시간 재기 코드를 넣으면 같은 코드가 17번 반복돼요.
`@handle_errors`, `@log_execution` 포장지를 씌우면 **명령 함수는 자기 일만** 하고, 공통 일은 한 곳에서 관리해요.
오류 메시지 모양을 바꾸고 싶으면 `decorators.py` 한 곳만 고치면 돼요.

### 왜 타입 힌트를 붙였나요?
`def latest(self, limit: int) -> list[Transaction]` 처럼 적으면 "숫자를 주면 거래 목록을 돌려준다"는
**약속(계약)** 이 코드에 보여요. 읽는 사람이 함수 안을 다 안 봐도 되고, VS Code 가 잘못 쓴 곳을 미리 알려 줘요.
예: `summary()` 는 `MonthlySummary` 를 돌려준다고 적혀 있어서, `cli.py` 에서 `s.balance` 를 쓸 때 자동 완성이 돼요.

### 왜 수정/삭제 때 파일을 "임시 파일 → 이름 바꾸기"로 쓰나요? (보너스: 저장 원자성)
원래 파일을 바로 덮어쓰다가 중간에 컴퓨터가 꺼지면 파일이 반쯤 날아가요.
`atomic_write_lines()` 는 임시 파일에 다 쓴 다음 `os.replace()` 로 **한 번에** 바꿔치기해서,
"옛날 파일 그대로" 아니면 "새 파일 완성" 둘 중 하나만 남아요.

### 왜 JSONL 인가요?
한 줄 = 거래 하나라서 **한 줄씩 읽기(스트리밍)** 와 **끝에 덧붙이기(append)** 가 쉬워요.
태그 같은 목록도 그대로 저장할 수 있어요. (CSV 는 import/export 용으로만 써요)

## 8. 보너스 과제

| 과제 | 상태 | 위치 |
| --- | --- | --- |
| 백업 기능 | ✅ | `backup` 명령, `services.BudgetService.backup()` |
| 반복 내역 기능 | ✅ | `recurring add/list/remove/apply`, `services.BudgetService.apply_recurring()` |
| 출력 포맷 테이블 정렬 | ✅ | `formatter.py` (한글 2칸 폭 계산) |
| 저장 원자성 강화 | ✅ | `storage.atomic_write_lines()` |
