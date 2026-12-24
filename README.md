# 💰 나만의 용돈기입장 (콘솔 가계부)

Python **표준 라이브러리만**으로 만든 파일 기반 콘솔 가계부예요.
수입·지출을 기록하고, 검색·월별 요약·예산 경고·카테고리 관리·CSV 가져오기/내보내기를 할 수 있어요.

- Python 3.10 이상 (`pip install` 필요 없음)
- 저장 형식: **JSONL** (한 줄에 데이터 하나)
- 저장 파일: 필수 3개 (`transactions.jsonl`, `categories.jsonl`, `budgets.jsonl`) + 보너스 1개 (`recurring.jsonl`)

---

## 1. 실행 방법

Windows PowerShell 을 열고, 위에서부터 한 줄씩 쳐요.

**① 받기** — 처음 한 번만 하면 돼요.

```powershell
git clone https://github.com/jangbang37/M2-budget.git
```

**② 가계부 폴더로 들어가기** — PowerShell 을 새로 열 때마다 먼저 쳐요.

```powershell
cd ~/M2-budget
```

**③ 가계부 쓰기** — 거래 하나를 넣어 봐요. 질문이 나오면 답을 치면 돼요.

```powershell
python -m budget_app add
```

넣은 거래를 봐요.

```powershell
python -m budget_app list
```

다른 명령도 모양이 똑같아요. **`budget_app` 뒤만 바꾸면 돼요.** 자세한 예시는 [3. 주요 명령 예시](#3-주요-명령-예시)에 있어요.

| 하고 싶은 일 | 명령 |
| --- | --- |
| 쓸 수 있는 명령 모두 보기 | `python -m budget_app -help` |
| 명령 하나의 사용법 보기 | `python -m budget_app add -help` |
| 한 달 요약 보기 | `python -m budget_app summary -month 2024-01` |

### 자동 시연 — 명령을 대신 쳐서 보여 주기

②번 폴더 안에서 치면, 주요 명령 26단계를 차례로 실행하고 맞는지 채점해요. 마지막에 `PASS 26/26` 이 나오면 성공이에요.
연습용 임시 폴더에서 하니까 내 가계부는 바뀌지 않아요. (시연 프로그램: [`scripts/demo.py`](scripts/demo.py))

```powershell
python scripts/demo.py
```

Enter 를 누를 때마다 한 단계씩 보려면 이렇게 쳐요.

```powershell
python scripts/demo.py --step
```

> 명령을 **직접 하나씩 쳐 보고 싶으면** 맨 아래 [손으로 따라 하기](#손으로-따라-하기)를 펼쳐 봐요.

<details>
<summary><b>안 될 때 / macOS·Linux 에서 쓸 때 (눌러서 펼치기)</b></summary>

| 이런 글자가 나오면 | 이유 | 이렇게 해요 |
| --- | --- | --- |
| `can't open file` 또는 `No module named budget_app` | 가계부 폴더 밖에 있어요 | ②번 `cd ~/M2-budget` 을 치고 다시 해요 |
| `already exists` | 전에 이미 받았어요 | ①번은 건너뛰고 ②번부터 해요. 최신으로 바꾸려면 ②번 다음에 `git pull` 을 쳐요 |
| ②번에서 폴더를 못 찾음 | 다른 곳에서 ①번을 쳤어요 | `cd ~` 를 치고 ①번부터 다시 해요 |

- macOS / Linux 는 `python` 대신 `python3` 으로 치면 돼요.
- 옵션은 `-month` 처럼 `-` 하나로 써도, `--month` 처럼 두 개로 써도 똑같아요.
- 자동 시연에서 하나라도 틀리면 `FAIL` 과 이유가 나오고, 종료 코드가 1 이에요.

</details>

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
| `.lock` | 잠금 파일 (명령이 파일을 바꾸는 동안만 잠깐 생겼다 사라짐) | `pid=12345` |
| `backups/` | 백업 폴더 (`backup` 명령) | `backups/20261218-140501/` |

**처음 실행할 때 (파일이 없을 때)**: 어떤 명령이든 실행하는 순간 아래 규칙으로 준비해요. (미션의 **안 A**)

| 상황 | 처리 |
| --- | --- |
| `data` 폴더가 없음 | 폴더를 자동으로 만들어요 |
| `transactions.jsonl` / `budgets.jsonl` / `recurring.jsonl` 이 없음 | 빈 파일을 자동으로 만들어요 |
| `categories.jsonl` 이 없거나 비어 있음 | 기본 카테고리 `food, transport, rent, salary, etc` 를 넣어요 |
| 파일 안에 깨진 줄이 있음 | 멈추고 "몇 번째 줄이 깨졌는지 + 고치는 법"을 알려 줘요 (종료 코드 4) |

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

**없는 카테고리를 입력하면** "없다"고 안내하고, 새로 등록할지 물어봐요. (미션: 안내 후 재입력/등록 유도)
`y` 면 새 카테고리로 등록해서 바로 쓰고, `n` 이면 목록에서 다시 고르게 해요.
오타인지 진짜 새 카테고리인지는 프로그램이 알 수 없어서, 사용자가 직접 정하게 했어요.

```bash
카테고리(food, transport, rent, salary, etc): hobby
[안내] 'hobby' 카테고리는 아직 없습니다.
'hobby'을(를) 새 카테고리로 등록할까요? (y/n): y
[저장 완료] category=hobby

카테고리(food, transport, rent, salary, etc): fodo
[안내] 'fodo' 카테고리는 아직 없습니다.
'fodo'을(를) 새 카테고리로 등록할까요? (y/n): n
[힌트] 위 목록에서 골라 다시 입력하세요.
카테고리(food, transport, rent, salary, etc): food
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

**이미 있는 거래와 똑같은 줄이 있으면** 넣기 전에 한 번 물어봐요. `y` 면 또 넣고, `n` 이면 그 줄만 빼고 나머지를 넣어요.

```bash
$ python -m budget_app import --from samples/import_sample.csv     # 같은 파일을 한 번 더
[안내] 이미 있는 거래와 똑같은 줄이 5건 있습니다.
  - 2번째 줄: 2024-01-02 | salary | 3,000,000원 | 1월 월급
  - 3번째 줄: 2024-01-03 | rent | 150,000원 | 1월 월세
  - 4번째 줄: 2024-01-05 | food | 8,000원 | 김밥
  - 5번째 줄: 2024-01-07 | transport | 1,500원 | 버스
  - 6번째 줄: 2024-01-10 | food | 22,000원 | 친구랑 저녁
이 5건을 또 넣을까요? (y=또 넣기 / n=빼고 나머지만 넣기): n
[완료] imported=0, skipped=5
  - 건너뜀: 2번째 줄: 이미 있는 거래와 똑같습니다.
  (3~6번째 줄도 같은 안내가 나와요)
```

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
| 5 | 동시 수정 충돌 (다른 곳에서 파일을 고치는 중이거나, 읽은 뒤 파일이 바뀜) |
| 130 | Ctrl+C 로 멈춤 |

종료 코드 확인: Windows PowerShell 은 `echo $LASTEXITCODE`, macOS/Linux 는 `echo $?`

```powershell
PS> python -m budget_app delete --id TX-999999
[오류] 없는 데이터입니다: id=TX-999999
[힌트] list 명령으로 id 를 확인하세요. 예: TX-000001
PS> echo $LASTEXITCODE
3
```

## 6. 구조 (모듈 분리)

```
budget_app/
├── __main__.py    # 현관문: python -m budget_app 으로 들어오면 cli.main() 실행
├── cli.py         # [CLI 계층] 명령어/옵션 읽기, 대화형 질문, 결과 출력
├── services.py    # [서비스 계층] 가계부 규칙과 계산 (검색, 요약, 예산, import/export)
├── storage.py     # [저장소 계층] JSONL 파일 읽기/쓰기 (스트리밍, 원자적 교체)
├── models.py      # [모델 계층] Transaction, RecurringRule dataclass + 입력 검사
├── decorators.py  # 공통 관심사: 오류 처리, 실행 기록/시간 측정, 데이터 잠금
├── formatter.py   # 표 출력 (한글 폭 맞춤)
└── errors.py      # 우리 프로그램의 오류 종류 (원인 + 힌트 + 종료 코드)
```

**호출 흐름** (예: `delete --id TX-000003`)

```
터미널 입력
  → __main__.py         현관문: cli.main() 호출
  → cli.py              옵션 읽기 → cmd_delete()  (@log_execution, @handle_errors 포장)
  → services.py         BudgetService.delete_transaction()  (@with_data_lock 포장: 잠그기)
  → storage.py          TransactionRepository.find() / rewrite()  (한 줄씩 읽기 → 임시 파일 → 바꿔치기)
  → data/transactions.jsonl
  ← 결과(지운 거래)가 거꾸로 올라와서 cli.py 가 "[삭제 완료]" 출력, 종료 코드 0
```

| 계층 | 비유 | 하는 일 | 하지 않는 일 |
| --- | --- | --- | --- |
| 모델 | 붕어빵 틀 | 거래 한 건의 모양, 값 검사 | 파일, 화면 |
| 저장소 | 창고지기 | 파일 읽기/쓰기 | 규칙 판단, 화면 |
| 서비스 | 주방장 | 규칙과 계산 | 파일 직접 만지기, 화면 |
| CLI | 안내 데스크 | 명령 읽기, 질문, 출력 | 계산, 파일 |

사용한 클래스: `Transaction`, `RecurringRule`, `TransactionRepository`, `CategoryStore`, `BudgetStore`, `RecurringStore`, `BudgetService`, `MonthlySummary`, `ImportCheck`, `ImportResult`, 오류 클래스들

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
파일을 바꾸는 서비스 함수 11개에는 `@with_data_lock` 을 씌워서, 잠금 코드도 한 곳에만 있어요.
오류 메시지 모양을 바꾸고 싶으면 `decorators.py` 한 곳만 고치면 돼요.

### 왜 타입 힌트를 붙였나요?
`def latest(self, limit: int) -> list[Transaction]` 처럼 적으면 "숫자를 주면 거래 목록을 돌려준다"는
**약속(계약)** 이 코드에 보여요. 읽는 사람이 함수 안을 다 안 봐도 되고, VS Code 가 잘못 쓴 곳을 미리 알려 줘요.
예: `summary()` 는 `MonthlySummary` 를 돌려준다고 적혀 있어서, `cli.py` 에서 `s.balance` 를 쓸 때 자동 완성이 돼요.

### 왜 수정/삭제 때 파일을 "임시 파일 → 이름 바꾸기"로 쓰나요? (보너스: 저장 원자성)
원래 파일을 바로 덮어쓰다가 중간에 컴퓨터가 꺼지면 파일이 반쯤 날아가요.
`atomic_write_lines()` 는 임시 파일에 다 쓴 다음 `os.replace()` 로 **한 번에** 바꿔치기해서,
"옛날 파일 그대로" 아니면 "새 파일 완성" 둘 중 하나만 남아요.

### 동시에 두 곳에서 고치면 어떻게 되나요? (동시 수정 충돌 감지와 해결)
터미널 두 개를 열고 한쪽에서 `update`, 다른 쪽에서 `delete` 를 동시에 하면,
둘 다 "옛날 파일"을 읽고 각자 새 파일로 바꿔치기하면서 **먼저 끝난 쪽의 수정이 사라질 수 있어요.** (덮어쓰기 사고)
그래서 안전장치를 두 겹으로 걸었어요.

| 안전장치 | 방법 | 막는 상황 | 코드 위치 |
| --- | --- | --- | --- |
| ① 잠금 (비관적) | 파일을 바꾸는 동안 `data/.lock` 을 만들어 "사용 중" 표시. `os.O_EXCL` 로 만들기 때문에 두 프로그램이 동시에 만들어도 **하나만 성공**해요. 다른 쪽은 0.1초마다 다시 시도하며 최대 5초 기다리고, 그래도 안 풀리면 충돌 오류(종료 코드 5)로 멈춰요. | 우리 프로그램 두 개가 동시에 저장 | `storage.DataLock`, `decorators.with_data_lock` |
| ② 버전 비교 (낙관적) | 읽기 전에 파일의 **버전 도장**(수정 시각, 크기)을 찍어 두고, 바꿔치기 **직전**에 다시 비교해요. 다르면 누가 그 사이 고친 것이니 **저장하지 않고** 멈춰요. | 메모장·엑셀 등 잠금을 모르는 다른 프로그램이 파일을 고침 | `storage.file_version`, `TransactionRepository.rewrite(expected_version=...)` |

- 충돌이 나도 **원래 파일은 그대로**예요. (임시 파일만 지우고 끝나요) 그래서 "최신 내용 확인 → 다시 실행"만 하면 돼요.
- 프로그램이 갑자기 꺼져서 `.lock` 이 남으면, 60초가 지난 잠금은 "버려진 잠금"으로 보고 자동으로 치워요.

```
$ python -m budget_app delete --id TX-000001        # 다른 터미널이 저장하는 중일 때
[오류] 다른 곳에서 가계부를 고치고 있어서 저장하지 못했습니다. (동시 수정 충돌)
[힌트] 다른 터미널의 명령이 끝난 뒤 다시 실행하세요. 아무것도 실행 중이 아니면 data/.lock 파일을 지우세요.

$ python -m budget_app update --id TX-000002 --amount 999   # 읽은 뒤 메모장으로 파일이 바뀌었을 때
[오류] 내가 읽은 뒤에 다른 곳에서 거래 파일이 바뀌어서 저장을 멈췄습니다. (동시 수정 충돌)
[힌트] 아무것도 바뀌지 않았어요. list 로 최신 내용을 확인한 뒤 같은 명령을 다시 실행하세요.
```

### 왜 import 는 "잘못된 줄만 건너뛰기"인가요?
CSV 를 가져올 때 방법은 두 가지가 있어요.

| 방식 | 장점 | 단점 |
| --- | --- | --- |
| 부분 성공 (이 프로그램) | 100줄 중 1줄만 틀려도 99줄은 들어가요. 틀린 줄 번호와 이유를 알려 줘서, 고친 파일을 다시 넣고 중복은 `n` 으로 빼면 돼요. | 일부만 들어간 상태가 될 수 있어요 |
| 전부 아니면 전무 (롤백) | 한 줄이라도 틀리면 하나도 안 들어가서 깔끔해요 | 1줄 때문에 전체를 다시 해야 해요 |

개인 가계부는 은행 앱에서 받은 CSV 처럼 **대부분 맞고 몇 줄만 이상한** 경우가 많아서 부분 성공을 골랐어요.
걱정되면 import 전에 `backup` 을 먼저 실행하면 언제든 되돌릴 수 있어요.

### 왜 import 에서 똑같은 거래를 무조건 막지 않고 물어보나요?
틀린 줄을 고친 파일을 통째로 다시 넣으면, 아까 들어간 줄이 또 들어가서 합계가 틀려져요.
그렇다고 무조건 막으면, 같은 날 같은 김밥을 **진짜로 두 번** 샀을 때 넣을 수가 없어요.
둘 중 어느 쪽인지는 프로그램이 알 수 없어서, 사용자가 직접 정하게 했어요.

- **똑같다의 기준**: 날짜, 타입, 카테고리, 금액, 메모, 태그가 모두 같을 때예요. (번호 `id` 는 새로 붙으니까 빼고 봐요)
- **개수도 봐요**: 가계부에 김밥이 1건인데 CSV 에 똑같은 김밥이 2줄이면, 1줄만 중복으로 봐요. CSV 안에서만 겹치는 줄은 묻지 않고 넣어요.
- **한 번만 물어봐요**: 100줄이 겹쳐도 100번 답하지 않게, 한꺼번에 y/n 으로 답해요.
- **답을 기다리는 동안은 잠그지 않아요**: 다른 터미널이 기다리지 않아도 돼요. 대신 그 사이 가계부가 바뀌었으면 아무것도 넣지 않고 멈춰요. (종료 코드 5)

### 왜 JSONL 인가요?

| | JSONL (저장용) | CSV (import/export 용) |
| --- | --- | --- |
| 한 줄 = 데이터 하나 | ✅ 한 줄씩 읽기(스트리밍), 끝에 덧붙이기 쉬움 | ✅ |
| 목록(태그) 저장 | ✅ `["meal", "lunch"]` 그대로 | ❌ `"meal,lunch"` 글자로 바꿔야 함 |
| 숫자/글자 구분 | ✅ `15000` 은 숫자 | ❌ 전부 글자라 다시 바꿔야 함 |
| 칸 추가 | ✅ 새 칸을 넣어도 옛날 줄이 안 깨짐 | ❌ 헤더와 모든 줄을 고쳐야 함 |
| 엑셀로 열기 | ❌ | ✅ |

그래서 **프로그램 안의 저장은 JSONL**, **사람이 엑셀로 보고 옮기는 건 CSV** 로 나눴어요.

## 8. 보너스 과제

| 과제 | 상태 | 위치 |
| --- | --- | --- |
| 백업 기능 | ✅ | `backup` 명령, `services.BudgetService.backup()` |
| 반복 내역 기능 | ✅ | `recurring add/list/remove/apply`, `services.BudgetService.apply_recurring()` |
| 출력 포맷 테이블 정렬 | ✅ | `formatter.py` (한글 2칸 폭 계산) |
| 저장 원자성 강화 | ✅ | `storage.atomic_write_lines()` |

---

## 손으로 따라 하기

<details>
<summary><b>1번부터 23번까지 따라 치기 (눌러서 펼치기)</b></summary>

빈 가계부에서 시작해서 1번부터 순서대로 치면, 주요 기능을 모두 볼 수 있어요. (요리법처럼 위에서 아래로!)

- **Windows PowerShell** 기준이에요. macOS / Linux 는 `python` 대신 `python3` 으로 치면 돼요.
- 회색 상자가 두 개씩 나와요. **첫 번째는 칠 명령**, **두 번째는 나와야 하는 결과**예요.
- 질문에 답하는 명령은 **칠 답을 표로** 적었어요. 결과 상자에는 중요한 줄만 적었어요.
- 앞에서 넣은 거래를 뒤에서 쓰기 때문에 **번호를 건너뛰면 결과가 달라져요.**
- 내 진짜 가계부(`M2-budget`)가 바뀌지 않게, **연습용 폴더**(`m2-practice`)를 따로 만들어서 해요. 끝나면 지워요.
- 대화형 질문에서 잘못 쳤으면 `Ctrl + C` 로 멈추고 그 번호를 처음부터 다시 치면 돼요. (마지막 질문까지 답해야 거래가 저장돼요)

### 준비 — 연습용 폴더 만들기

내 홈 폴더로 가요.

```powershell
cd ~
```

프로그램을 `m2-practice` 라는 새 폴더에 받아요. 새로 받은 폴더에는 거래가 하나도 없어요.

```powershell
git clone https://github.com/jangbang37/m2-budget.git m2-practice
```

그 폴더로 들어가요.

```powershell
cd m2-practice
```

> `already exists` 오류가 나오면 전에 만든 연습용 폴더가 남아 있는 거예요. 맨 아래 "정리"를 먼저 하고 다시 받아요.

### 기본 기능

**1. 도움말 보기** — 쓸 수 있는 명령이 모두 나와요. (아래는 앞부분이에요)

```powershell
python -m budget_app -help
```

```text
usage: python -m budget_app [-h] [-help] [-version] <command> ...

파일 기반 콘솔 가계부 (나만의 용돈기입장)
```

**2. 처음 실행하기** — 저장 파일이 아직 없어도 오류 없이 알아서 만들어요.

```powershell
python -m budget_app list
```

```text
거래 내역이 없습니다. add 명령으로 첫 거래를 추가해 보세요.
```

**3. 거래 추가** — 날짜를 일부러 한 번 틀려 봐요.

```powershell
python -m budget_app add
```

| 질문 | 칠 답 |
| --- | --- |
| 날짜 | `2024-13-40` (13월은 없어요. 오류와 힌트가 나오고 다시 물어봐요) |
| 날짜 | `2024-01-15` |
| 타입 | `expense` |
| 카테고리 | `food` |
| 금액 | `15000` |
| 메모 | `점심` |
| 태그 | `meal` |

```text
[저장 완료] id=TX-000001
```

**4. 없는 카테고리로 거래 추가** — 새로 등록할지 물어봐요.

```powershell
python -m budget_app add
```

| 질문 | 칠 답 |
| --- | --- |
| 날짜 | `2024-01-16` |
| 타입 | `expense` |
| 카테고리 | `hobby` (아직 없는 카테고리예요) |
| 등록할까요? | `y` |
| 금액 | `12000` |
| 메모 | `영화` |
| 태그 | 그냥 Enter |

```text
[저장 완료] category=hobby
[저장 완료] id=TX-000002
```

**5. 거래 수정** — 적은 칸(금액, 메모)만 바뀌고 나머지는 그대로예요.

```powershell
python -m budget_app update -id TX-000001 -amount 20000 -memo 저녁
```

```text
[수정 완료] id=TX-000001
ID        | 날짜       | 타입    | 카테고리 |   금액 | 메모 | 태그
----------+------------+---------+----------+--------+------+-----
TX-000001 | 2024-01-15 | expense | food     | 20,000 | 저녁 | meal
```

**6. CSV 가져오기** — 거래 5건이 한꺼번에 들어가요.

```powershell
python -m budget_app import -from samples/import_sample.csv
```

```text
[완료] imported=5, skipped=0
```

**7. 최신순 목록** — 가장 최근 날짜가 맨 위에 나와요.

```powershell
python -m budget_app list -limit 3
```

```text
ID        | 날짜       | 타입    | 카테고리 |   금액 | 메모        | 태그
----------+------------+---------+----------+--------+-------------+------------
TX-000002 | 2024-01-16 | expense | hobby    | 12,000 | 영화        |
TX-000001 | 2024-01-15 | expense | food     | 20,000 | 저녁        | meal
TX-000007 | 2024-01-10 | expense | food     | 22,000 | 친구랑 저녁 | meal,friend
```

**8. 조건으로 검색** — `food` 이면서 `meal` 태그가 붙은 거래만 나와요.

```powershell
python -m budget_app search -category food -tag meal
```

```text
ID        | 날짜       | 타입    | 카테고리 |   금액 | 메모        | 태그
----------+------------+---------+----------+--------+-------------+------------
TX-000001 | 2024-01-15 | expense | food     | 20,000 | 저녁        | meal
TX-000007 | 2024-01-10 | expense | food     | 22,000 | 친구랑 저녁 | meal,friend
TX-000005 | 2024-01-05 | expense | food     |  8,000 | 김밥        | meal,lunch

총 3건
```

**9. 예산 정하기** — 1월 예산을 15만 원으로 저장해요.

```powershell
python -m budget_app budget set -month 2024-01 -amount 150000
```

```text
[저장 완료] 2024-01 예산 150,000원
```

**10. 월별 요약** — 예산을 넘어서 경고가 나와요.

```powershell
python -m budget_app summary -month 2024-01 -top 3
```

```text
[2024-01] 월별 요약 (거래 7건)
총 수입: 3,000,000원
총 지출: 213,500원
잔액: 2,786,500원
예산: 150,000원 (사용률 142.3%)
[경고] 예산을 63,500원 초과했습니다!

지출 TOP 3
1) rent 150,000원
2) food 50,000원
3) hobby 12,000원
```

**11. 거래가 없는 달 요약** — 빈 화면이 아니라 "데이터 없음"이라고 알려 줘요.

```powershell
python -m budget_app summary -month 2023-05
```

```text
[2023-05] 데이터 없음
```

**12. 껐다 켜도 남아 있는지 확인** — PowerShell 창을 닫았다가 새로 열어요. 그다음 연습용 폴더로 다시 들어가요.

```powershell
cd ~/m2-practice
```

```powershell
python -m budget_app budget show -month 2024-01
```

```text
2024-01 예산: 150,000원
```

**13. 쓰고 있는 카테고리 삭제** — 거래가 있는 카테고리는 그냥 못 지워요. 오류가 나오면 정답이에요.

```powershell
python -m budget_app category remove -name hobby
```

```text
[오류] 'hobby' 카테고리를 쓰는 거래가 1건 있어서 삭제할 수 없습니다.
[힌트] 대체 카테고리를 정해 주세요. 예: category remove --name hobby --replace etc
```

**14. 대체 카테고리를 정하고 삭제** — 그 거래를 `etc` 로 옮긴 다음에 지워요.

```powershell
python -m budget_app category remove -name hobby -replace etc
```

```text
[삭제 완료] category=hobby
거래 1건의 카테고리를 'etc'(으)로 바꿨습니다.
```

**15. 거래 삭제** — 번호(id)로 골라서 지워요.

```powershell
python -m budget_app delete -id TX-000002
```

```text
[삭제 완료] id=TX-000002 (2024-01-16 etc 12,000원)
```

**16. CSV 로 내보내기** — 1월 거래 6건이 `export.csv` 파일로 만들어져요.

```powershell
python -m budget_app export -out export.csv -month 2024-01
```

```text
[완료] export.csv (6 records)
```

### 일부러 틀려 보기

여기서는 `[오류]` 와 `[힌트]` 가 나오거나, 저장하기 전에 한 번 물어보면 정답이에요.

**17. 없는 거래 삭제** — 15번에서 지운 거래를 또 지워 봐요.

```powershell
python -m budget_app delete -id TX-000002
```

```text
[오류] 없는 데이터입니다: id=TX-000002
[힌트] list 명령으로 id 를 확인하세요. 예: TX-000001
```

바로 이어서 종료 코드(프로그램이 끝나면서 남기는 번호)를 확인해요. `3` 은 "없는 데이터"라는 뜻이에요.

```powershell
echo $LASTEXITCODE
```

```text
3
```

**18. 조건 없이 내보내기** — 달이나 기간을 안 적으면 막아요.

```powershell
python -m budget_app export -out all.csv
```

```text
[오류] export 에는 --month 또는 --from/--to 조건이 꼭 필요합니다.
[힌트] 예: export --out export.csv --month 2024-01
```

**19. 같은 CSV 를 한 번 더 가져오기** — 이미 있는 거래와 똑같다고 알려 주고, 또 넣을지 물어봐요.

```powershell
python -m budget_app import -from samples/import_sample.csv
```

| 질문 | 칠 답 |
| --- | --- |
| 이 5건을 또 넣을까요? | `n` |

```text
[완료] imported=0, skipped=5
```

### 보너스 과제 따라 하기

여기부터는 기본 과제가 아니라 **보너스 과제**예요.

**20. 백업** — 저장 파일을 복사해 둬요. 뒤의 숫자는 지금 날짜와 시간이라서 할 때마다 달라요.

```powershell
python -m budget_app backup
```

```text
[백업 완료] data\backups\20261224-140501
```

**21. 반복 내역 등록** — 매달 31일에 나가는 월세를 규칙으로 등록해요.

```powershell
python -m budget_app recurring add
```

| 질문 | 칠 답 |
| --- | --- |
| 매달 며칠 | `31` |
| 타입 | `expense` |
| 카테고리 | `rent` |
| 금액 | `500000` |
| 메모 | `월세` |
| 태그 | 그냥 Enter |

```text
[저장 완료] id=RC-001 (매달 31일 rent 500,000원)
```

**22. 2월 반복 거래 만들기** — 2월에는 31일이 없으니 마지막 날(28일)로 맞춰요.

```powershell
python -m budget_app recurring apply -month 2026-02
```

```text
[완료] 2026-02 created=1, skipped=0 (이미 있음)
ID        | 날짜       | 타입    | 카테고리 |    금액 | 메모 | 태그
----------+------------+---------+----------+---------+------+----------
TX-000008 | 2026-02-28 | expense | rent     | 500,000 | 월세 | rc:RC-001
```

**23. 같은 달에 또 만들기** — 이미 만든 달이면 또 만들지 않아요.

```powershell
python -m budget_app recurring apply -month 2026-02
```

```text
[완료] 2026-02 created=0, skipped=1 (이미 있음)
```

### 정리 — 연습용 폴더 지우기

홈 폴더로 나와요. (폴더 안에 있으면 그 폴더를 지울 수 없어요)

```powershell
cd ~
```

연습용 폴더를 통째로 지워요. **폴더 이름이 `m2-practice` 인지 꼭 확인하고** Enter 를 눌러요.

```powershell
Remove-Item -Recurse -Force m2-practice
```

처음부터 다시 하고 싶으면 "준비"부터 다시 하면 돼요.

</details>
