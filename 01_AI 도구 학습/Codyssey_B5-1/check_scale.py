"""동료평가 4번 실험. 시간은 환경에 따라 달라지므로 정답 판정에는 쓰지 않는다."""
from time import perf_counter

from main import execute
from store import Store


def measure(count):
    db = Store(clock=lambda: 0)
    start = perf_counter()
    for i in range(count):
        db.put(str(i), 'v')
    inserted = perf_counter()
    for i in range(count):
        if db.get(str(i)) != 'v':
            raise AssertionError(f'GET 실패: {i}')
    read = perf_counter()
    keys = execute(db, 'KEYS *')
    listed = perf_counter()
    if len(keys) != count or db.index.count != count:
        raise AssertionError('저장된 키 수가 다릅니다.')
    buckets = db.index.buckets
    print(f'{count:,}건 | 버킷 {len(buckets):,}개 | 가장 긴 체인 {max(map(len, buckets))}개')
    print(f'SET 전체 {(inserted-start)*1000:.2f} ms | '
          f'GET 1건 평균 {(read-inserted)*1e6/count:.2f} µs | '
          f'KEYS * 1회 {(listed-read)*1000:.2f} ms')


if __name__ == '__main__':
    for size in (10000, 100000):
        measure(size)
