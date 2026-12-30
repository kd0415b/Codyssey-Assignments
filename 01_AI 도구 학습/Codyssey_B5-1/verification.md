# 미니 Redis 실행 기록

[README](README.md) · [테스트 코드](test_store.py) · [측정 코드](check_scale.py)

2026-12-30 · macOS ARM64 · [검증한 코드](https://github.com/kd0415b/Codyssey-Assignments/tree/d72fcd0485b0a3b90d53d04b702cf9f57730146e/01_AI%20%EB%8F%84%EA%B5%AC%20%ED%95%99%EC%8A%B5/Codyssey_B5-1)

Python 3.9.6과 3.12.16에서 **각각 16개 테스트를 통과**했습니다. 아래 대화형 실행과 자료구조 확인, 성능 측정에는 Python 3.12.16을 사용했습니다. 각 실행은 이 폴더에서 빈 저장소로 시작했습니다. `mini>` 뒤가 입력이고 다음 줄부터가 출력입니다.

[기본 명령](#기본-명령) · [해시맵](#해시맵-확장) · [LRU](#lru-삭제-순서) · [양방향 연결](#양방향-연결) · [메모리](#메모리-사용량) · [만료](#시간-만료) · [오류](#오류-처리) · [테스트](#자동-테스트) · [성능](#조회-성능)

## 기본 명령

공백을 포함한 값과 빈 문자열을 각각 저장했습니다. 빈 문자열은 `''`, 삭제된 키는 `(nil)`로 구분됩니다. 삭제 후 키 수는 2개에서 1개로 줄었습니다.

실행  `python3 -B main.py`

```text
SET A 1 로 시작하세요. ORDER로 순서 확인, EXIT로 종료
mini> SET food:1 "rice bowl"
OK
mini> SET food:2 ""
OK
mini> GET food:1
'rice bowl'
mini> GET food:2
''
mini> EXISTS food:1
1
mini> DBSIZE
2
mini> KEYS food:*
['food:1', 'food:2']
mini> DEL food:1
1
mini> EXISTS food:1
0
mini> GET food:1
(nil)
mini> DBSIZE
1
mini> EXIT
```

## 해시맵 확장

키 6개를 버킷 8개에 저장하면 적재율은 0.75입니다. 일곱 번째 키 F를 추가했을 때 버킷 수가 16개로 늘었습니다. 1번 버킷에 함께 있던 A와 I는 각각 1번과 9번으로 분리됐고 기존 키의 사용 순서와 값은 유지됐습니다.

아래 출력은 [해시맵](store.py#L19-L48)의 버킷을 직접 읽은 결과입니다. 각 번호 옆에 해당 버킷의 키를 표시했습니다.

```text
키 6개 / 버킷 8개
1 ['A', 'I']
사용 순서 ['A', 'I', 'B', 'C', 'D', 'E']
키 7개 / 버킷 16개
1 ['A']
9 ['I']
사용 순서 ['A', 'I', 'B', 'C', 'D', 'E', 'F']
조회 결과 a i
```

<details>
<summary>재현 명령 보기</summary>

```sh
python3 -B - <<'PY'
from store import Store

db = Store()
for key in 'AIBCDEF':
    db.put(key, key.lower())
    if db.index.count in (6, 7):
        buckets = db.index.buckets
        print(f'키 {db.index.count}개 / 버킷 {len(buckets)}개')
        for i, chain in enumerate(buckets):
            if any(n.key in ('A', 'I') for n in chain):
                print(i, [n.key for n in chain])
        print('사용 순서', list(db.order()))
print('조회 결과', db.get('A'), db.get('I'))
PY
```

</details>

## LRU 삭제 순서

두 실행 모두 한도는 4바이트입니다. C를 저장하기 전에 **A를 한 번 조회했는지**에 따라 삭제 대상이 달라졌습니다.

| C 저장 직전 | 제거된 키 | 남은 순서 | 제거 건수 |
| --- | --- | --- | ---: |
| A 조회 | B | A → C | 1 |
| 조회 생략 | A | B → C | 1 |

### A를 조회한 경우

실행  `python3 -B main.py --maxmemory 4`

```text
SET A 1 로 시작하세요. ORDER로 순서 확인, EXIT로 종료
mini> SET A 1
OK
mini> SET B 2
OK
mini> ORDER
A → B
mini> GET A
'1'
mini> ORDER
B → A
mini> SET C 3
OK
mini> ORDER
A → C
mini> GET B
(nil)
mini> INFO memory
used_memory:4
maxmemory:4
evicted_keys:1
mini> EXIT
```

### 조회를 생략한 경우

실행  `python3 -B main.py --maxmemory 4`

```text
SET A 1 로 시작하세요. ORDER로 순서 확인, EXIT로 종료
mini> SET A 1
OK
mini> SET B 2
OK
mini> SET C 3
OK
mini> ORDER
B → C
mini> GET A
(nil)
mini> INFO memory
used_memory:4
maxmemory:4
evicted_keys:1
mini> EXIT
```

## 양방향 연결

B를 조회하면 B가 맨 뒤로 이동합니다. A를 삭제한 뒤에도 역방향으로 읽으면 정방향의 역순이 나옵니다. 각 명령 뒤에 이웃 노드의 `prev`와 `next`가 서로를 가리키는지도 확인했습니다.

```text
SET A 1  | 정방향 ['A']  | 역방향 ['A']
SET B 2  | 정방향 ['A', 'B']  | 역방향 ['B', 'A']
SET C 3  | 정방향 ['A', 'B', 'C']  | 역방향 ['C', 'B', 'A']
GET B  | 정방향 ['A', 'C', 'B']  | 역방향 ['B', 'C', 'A']
DEL A  | 정방향 ['C', 'B']  | 역방향 ['B', 'C']
```

<details>
<summary>재현 명령 보기</summary>

```sh
python3 -B - <<'PY'
from store import Store
from main import execute

db = Store()
for cmd in ('SET A 1', 'SET B 2', 'SET C 3', 'GET B', 'DEL A'):
    execute(db, cmd)
    node = db.root.prev
    reverse = []
    for _ in range(db.index.count):
        assert node.next.prev is node and node.prev.next is node
        reverse.append(node.key)
        node = node.prev
    assert node is db.root
    forward = list(db.order())
    assert forward == reverse[::-1]
    print(cmd, ' | 정방향', forward, ' | 역방향', reverse)
PY
```

</details>

## 메모리 사용량

기존 세 쌍은 각각 2바이트입니다. `d`와 `한`을 저장하려면 4바이트가 필요해 a와 b가 제거됐습니다. 이후 `DEL d`로 4바이트를 반환해도 용량 초과로 제거된 키 수는 2개로 유지됐습니다.

실행  `python3 -B main.py --maxmemory 6`

```text
SET A 1 로 시작하세요. ORDER로 순서 확인, EXIT로 종료
mini> SET a 1
OK
mini> SET b 2
OK
mini> SET c 3
OK
mini> INFO memory
used_memory:6
maxmemory:6
evicted_keys:0
mini> SET d 한
OK
mini> ORDER
c → d
mini> INFO memory
used_memory:6
maxmemory:6
evicted_keys:2
mini> DEL d
1
mini> INFO memory
used_memory:2
maxmemory:6
evicted_keys:2
mini> EXIT
```

## 시간 만료

`EXPIRE code 2` 직후 `TTL code`로 남은 2초를 확인하고 **2.2초 기다린 뒤** `GET code`를 실행했습니다. 설정 전 TTL은 -1, 만료 후에는 -2입니다. 만료로 키가 사라져도 `evicted_keys`는 0입니다.

실행  `python3 -B main.py`

```text
SET A 1 로 시작하세요. ORDER로 순서 확인, EXIT로 종료
mini> SET code 42
OK
mini> TTL code
-1
mini> EXPIRE code 2
1
mini> TTL code
2
mini> GET code
(nil)
mini> TTL code
-2
mini> INFO memory
used_memory:0
maxmemory:0
evicted_keys:0
mini> EXIT
```

## 오류 처리

알 수 없는 명령, 인자 누락, 잘못된 정수, 단일 항목의 용량 초과를 순서대로 확인했습니다. 마지막 저장이 실패한 뒤에도 기존 값 `한`과 사용량 4바이트가 유지됐습니다.

실행  `python3 -B main.py --maxmemory 4`

```text
SET A 1 로 시작하세요. ORDER로 순서 확인, EXIT로 종료
mini> BAD
(error) ERR unknown command 'BAD'
mini> GET
(error) ERR wrong number of arguments for 'get' command
mini> SET a 한
OK
mini> EXPIRE a 1_0
(error) ERR value is not an integer or out of range
mini> SET a 한글
(error) OOM command not allowed when used memory > 'maxmemory'.
mini> GET a
'한'
mini> INFO memory
used_memory:4
maxmemory:4
evicted_keys:0
mini> EXIT
```

## 자동 테스트

각 버전의 Python을 선택한 뒤 아래 명령을 실행했습니다. 상세 로그에는 개별 테스트 이름과 결과가 표시됩니다.

### Python 3.12.16

`python3 -B -m unittest -v`

```text
test_commands (test_store.Checks.test_commands) ... ok
test_lru (test_store.Checks.test_lru) ... ok
test_overwrite (test_store.Checks.test_overwrite) ... ok
test_resize_and_collision (test_store.Checks.test_resize_and_collision) ... ok
test_ttl (test_store.Checks.test_ttl) ... ok
test_collision_and_exact_resize_threshold (test_store.Evaluation.test_collision_and_exact_resize_threshold) ... ok
test_error_text_and_invalid_seconds (test_store.Evaluation.test_error_text_and_invalid_seconds) ... ok
test_expire_boundaries (test_store.Evaluation.test_expire_boundaries) ... ok
test_expired_before_eviction (test_store.Evaluation.test_expired_before_eviction) ... ok
test_links_after_move_delete_and_reinsert (test_store.Evaluation.test_links_after_move_delete_and_reinsert) ... ok
test_lru_only_successful_reads_and_writes_move_keys (test_store.Evaluation.test_lru_only_successful_reads_and_writes_move_keys) ... ok
test_max_seconds_and_empty_key (test_store.Evaluation.test_max_seconds_and_empty_key) ... ok
test_multiple_evictions_and_oom_atomicity (test_store.Evaluation.test_multiple_evictions_and_oom_atomicity) ... ok
test_stale_timers_after_delete_and_overwrite (test_store.Evaluation.test_stale_timers_after_delete_and_overwrite) ... ok
test_strings_patterns_and_case (test_store.Evaluation.test_strings_patterns_and_case) ... ok
test_timer_compaction_preserves_other_deadlines (test_store.Evaluation.test_timer_compaction_preserves_other_deadlines) ... ok

----------------------------------------------------------------------
Ran 16 tests in 0.009s

OK
```

### Python 3.9.6

`python3 -B -m unittest -q`

```text
----------------------------------------------------------------------
Ran 16 tests in 0.020s

OK
```

## 조회 성능

`python3 -B check_scale.py`

```text
10,000건 | 버킷 16,384개 | 가장 긴 체인 5개
SET 전체 22.87 ms | GET 1건 평균 0.81 µs | KEYS * 1회 3.33 ms
100,000건 | 버킷 262,144개 | 가장 긴 체인 3개
SET 전체 370.90 ms | GET 1건 평균 0.88 µs | KEYS * 1회 32.47 ms
```

[측정 코드](check_scale.py#L8-L31)는 숫자 문자열 키에 값 `v`를 저장하고 모든 키의 조회 결과와 개수를 검사합니다. SET과 GET은 저장소 메서드를 직접 호출합니다. GET 평균에는 반복문과 값 비교가, `KEYS *`에는 명령 해석과 전체 키 정렬이 포함됩니다. 화면 출력은 제외했습니다. 한 번 측정한 값이므로 실행 환경에 따라 달라질 수 있습니다.
