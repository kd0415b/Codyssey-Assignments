# B2-1 · 나만의 용돈 기입장

[전체 미션](../../README.md) · **진행 중**

| 항목 | 안내 |
| --- | --- |
| 소스 | [budget_app](budget_app/) · [run.sh](run.sh) |
| 실행 | Python 3.10 이상에서 `bash demo.sh`로 가상 거래 4건을 시연합니다. |
| 검증 | `python3 -m unittest -v` · [테스트 코드](test_app.py) |

Python 3.10 이상 · 표준 라이브러리만 사용 · 터미널에서 실행

`examples/sample.csv`의 네 행은 테스트를 위해 만든 가상 데이터입니다.

## 1. 맥에서 처음 실행하기

VS Code에서 **파일 → 폴더 열기 → Codyssey_B2-1**을 선택한다. **⌘⇧B**를 누르면 가상 거래 4건으로 조회, 검색, 예산 경고를 시연한다. 또는 상단 **터미널 → 새 터미널**을 열고 `bash demo.sh`를 입력한다. 예시는 임시 폴더에서만 실행되며 끝나면 사라진다.

직접 기록하려면 아래 명령을 한 줄씩 실행한다. bash가 run.sh에 적힌 순서대로 설치된 Python 중 3.10 이상을 찾아 실행한다. 각 명령이 끝나면 다시 터미널로 돌아온다.

```bash
bash run.sh add
bash run.sh list --limit 3
bash run.sh summary --month 2000-12
```

첫 명령에서 아래 여섯 줄을 한 줄씩 입력한다. 마지막 두 항목은 엔터만 눌러도 된다.

```text
2000-12-15
expense
food
50
가상항목A
데모,테스트
```

두 번째 명령에서 가상항목A 기록을 확인한다. 세 번째 명령은 해당 월의 수입에서 지출을 뺀다. 이번 한 건만 있다면 수입 0원, 지출 50원, 잔액 -50원이다. 계좌의 실제 잔고와는 다를 수 있다.

## 2. 명령어 안내

Python 3.10 이상이 기본인 환경에서는 `python3 -m budget_app --help`로 시작한다. -m은 폴더 안의 __main__.py를 실행한다. 아래의 `bash run.sh`를 `python3 -m budget_app`으로 바꿔도 된다. 모든 명령과 하위 명령 뒤에 --help를 붙일 수 있다. 전역 옵션 --data-dir은 명령 앞에 둔다.

| 해보고 싶은 일 | 터미널 입력 |
|---|---|
| 저장 위치를 따로 지정해 연습 | `bash run.sh --data-dir practice add` |
| 연습 기록 최신 10건 보기 | `bash run.sh --data-dir practice list` |
| 수입과 지출 추가 | `bash run.sh add` 실행 후 income 또는 expense 선택 |
| 최신 5건만 보기 | `bash run.sh list --limit 5` |
| 날짜·분류·종류·메모·태그로 검색 | `bash run.sh search --from 2000-12-01 --to 2000-12-31 --category food --type expense --q 가상항목A --tag 데모` |
| 지출 상위 3개 분류 확인 | `bash run.sh summary --month 2000-12 --top 3` |
| 월 예산 저장 | `bash run.sh budget set --month 2000-12 --amount 100` |
| 예산 조회 | `bash run.sh budget show --month 2000-12` |
| 카테고리 추가 | `bash run.sh category add` 실행 후 이름 입력 |
| 등록 목록 보기 | `bash run.sh category list` |
| 카테고리 삭제 | `bash run.sh category remove --name 간식` |
| 특정 거래 수정 | `bash run.sh update --id TX-실제ID --amount 60 --memo "수정항목" --tags 데모,친구` |
| 특정 거래 삭제 | `bash run.sh delete --id TX-실제ID` |
| 예시 CSV 가져오기 | `bash run.sh --data-dir practice import --from examples/sample.csv` |
| 한 달 내보내기 | `bash run.sh --data-dir practice export --out december.csv --month 2000-12` |
| 기간 내보내기 | `bash run.sh --data-dir practice export --out week.csv --from 2000-12-01 --to 2000-12-07` |
| 백업 만들기 | `bash run.sh backup` |

- TX-실제ID 전체를 list 첫 칸에 나온 값으로 바꾼다. update는 **옵션 방식**으로 고정했다. --date, --type, --category, --amount, --memo, --tags 중 지정한 값만 바뀐다. --memo "" 또는 --tags ""로 지울 수 있다.
- 검색 조건은 각각 생략할 수 있고, 함께 입력하면 모두 만족해야 한다. 시작일과 종료일도 포함한다. 메모는 대소문자 구분 없이 부분 일치, 태그는 한 개의 정확한 이름으로 찾는다.
- 금액은 쉼표 없는 양의 정수다. 월 예산은 지출 합계와 비교한다. 예산과 지출이 같으면 100%이며 초과 경고는 뜨지 않는다.
- 카테고리 추가와 삭제는 --name을 생략하면 이름을 묻는다. 사용 중인 분류와 마지막 한 개의 분류는 삭제할 수 없다.
- 입력 오류는 원인과 힌트를 출력하고 종료한다. 다시 명령을 실행해 수정한다. 종료 코드는 성공 0, 실행 오류 1, 명령 문법 오류 2, 입력 취소 130이다.

## 3. 기록이 남는 곳

기본 폴더는 ./data다. run.sh 기준 프로젝트 내부이고, Python으로 직접 실행하면 현재 작업 폴더 기준이다. 최초 실행 시 UTF-8 JSONL 파일 세 개를 자동 생성한다. JSONL은 한 줄마다 독립된 JSON 객체 한 개를 기록한다.

| 파일 | 한 줄의 내용 |
|---|---|
| data/transactions.jsonl | id, date, type, category, amount, memo, tags 배열 |
| data/categories.jsonl | name. 비어 있으면 food, transport, rent, salary, etc 자동 등록 |
| data/budgets.jsonl | month와 amount. 같은 월을 다시 설정하면 교체 |

거래 날짜 내림차순으로 저장한다. 같은 날은 새로 추가하거나 수정한 거래가 먼저 나온다. CSV 한 묶음 안에서는 같은 날짜의 입력 순서를 유지한다. 수정·삭제는 기존 파일을 읽으면서 임시 파일을 완성하고 디스크에 쓴 뒤 os.replace로 교체한다. 동시에 여러 터미널에서 같은 폴더에 쓰면 변경이 겹칠 수 있으므로 한 번에 한 명령씩 사용한다.

backup은 저장 폴더에 backup-날짜-시간-마이크로초.zip을 생성한다. 복구할 때는 새 폴더에 압축을 풀고 `bash run.sh --data-dir 복구폴더 list`로 먼저 확인한다. 공용 맥 초기화 전에 백업을 별도 보관한다. 개인 거래와 백업은 Git에 포함하지 않는다.

## 4. CSV 형식

UTF-8, 첫 줄 헤더 필수. 가져올 때 앞 네 열은 필수이며 memo와 tags 열은 생략 가능하다. 내보내기는 항상 여섯 열이다.

| 열 | 규칙 |
|---|---|
| date | 실제 날짜 YYYY-MM-DD |
| type | income 또는 expense |
| category | 등록된 이름 |
| amount | 양수 정수, 원 단위 |
| memo | 선택 문자열 |
| tags | 선택 문자열. 여러 태그는 쉼표로 나눠 큰따옴표 안에 작성 |

```csv
date,type,category,amount,memo,tags
2000-12-15,expense,food,50,가상항목A,"데모,테스트"
```

가져오기는 행마다 새 ID를 만든다. 같은 CSV를 두 번 넣으면 거래도 두 번 등록된다. 잘못된 행이 있으면 전체 등록을 취소한다. 내보내기는 월 한 개 또는 시작일·종료일 한 쌍을 요구하며 기존 파일은 덮어쓰지 않는다.

## 5. 발표할 때 코드 따라가기

1. **cli.py → main**에서 add를 찾는다. input이 받은 여섯 값을 service.add로 넘긴다. @handle_errors가 명령 실행을 감싸므로 각 명령에 오류 출력을 반복할 필요가 없다.
2. **service.py → BudgetService.add**는 입력을 거래로 만들고 저장을 요청한다. 같은 파일의 summary는 지출만 분류별로 더한다.
3. **model.py → Transaction**은 거래 한 건의 모양을 정한 dataclass다. amount: int는 정수 금액이라는 약속이다. 타입 힌트가 음수를 막아 주지는 않으므로 positive 함수가 직접 검사한다.
4. **repository.py → stream**에서 yield는 한 건을 넘긴 뒤 잠시 멈춘다. 다음 건을 요청할 때만 이어서 읽는다. list는 islice로 필요한 만큼만 요청한다. search도 결과를 하나씩 넘긴다. 저장 시 기존 파일과 새 거래를 순서대로 합치므로 목록 조회 때 전체를 정렬할 필요가 없다. 대신 한 건을 추가해도 파일을 다시 쓰는 비용이 든다.

## 6. 실행 검증

Python 3.10 이상에서 프로젝트 폴더를 열고 `python3 -m unittest -v`를 실행한다. 맥의 기본 Python이 낮다면 3.10 이상 실행기 경로로 python3를 바꾼다. test_app.py는 임시 폴더에서 실제 명령을 실행한다. 테스트에는 잘못된 CSV 전체 취소, 쓰기 실패 시 원본 보존, 목록 읽기 조기 종료가 포함된다.
