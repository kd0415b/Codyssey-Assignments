import argparse
import fnmatch
import re
import shlex
from store import Store

ARGS = {'SET': 2, 'GET': 1, 'DEL': 1, 'EXISTS': 1, 'DBSIZE': 0,
        'KEYS': 1, 'EXPIRE': 2, 'TTL': 1, 'INFO': 1, 'ORDER': 0}


def execute(db, line):
    try:
        parts = shlex.split(line)
    except ValueError:
        return '(error) ERR invalid quoting'
    if not parts:
        return ''
    cmd, args = parts[0].upper(), parts[1:]
    if cmd not in ARGS:
        return f"(error) ERR unknown command '{parts[0]}'"
    if len(args) != ARGS[cmd]:
        return f"(error) ERR wrong number of arguments for '{cmd.lower()}' command"
    if cmd == 'SET':
        return db.put(*args)
    if cmd == 'GET':
        value = db.get(args[0])
        return '(nil)' if value is None else repr(value)
    # TTL 판정과 남은 시간 계산은 같은 시각을 기준으로 한다.
    now = db.purge()
    if cmd == 'DBSIZE':
        return db.index.count
    if cmd == 'KEYS':
        return sorted(k for k in db.order() if fnmatch.fnmatchcase(k, args[0]))
    if cmd == 'ORDER':
        return ' → '.join(key or '""' for key in db.order()) or '(empty)'
    if cmd == 'INFO':
        if args[0].lower() != 'memory':
            return '(error) ERR syntax error'
        return f'used_memory:{db.used}\nmaxmemory:{db.limit}\nevicted_keys:{db.evicted}'
    node = db.index.find(args[0])
    if cmd == 'EXISTS':
        return int(node is not None)
    if cmd == 'DEL':
        if node:
            db.remove(node)
        return int(node is not None)
    if cmd == 'EXPIRE':
        try:
            # int()만 쓰면 1_0 같은 문자열도 유효한 초로 처리된다.
            if not re.fullmatch(r'0|-?[1-9][0-9]{0,18}', args[1]):
                raise ValueError
            seconds = int(args[1])
            if not -(2**63) <= seconds < 2**63:
                raise ValueError
        except ValueError:
            return '(error) ERR value is not an integer or out of range'
        return db.expire(node, seconds)
    if cmd == 'TTL':
        return db.ttl(node, now)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--maxmemory', type=int, default=0)
    parser.add_argument('--demo', action='store_true')
    options = parser.parse_args()
    if options.maxmemory < 0:
        parser.error('maxmemory는 0 이상이어야 합니다.')
    db = Store(4 if options.demo else options.maxmemory)
    if options.demo:
        print('4바이트 제한 | 왼쪽이 다음 삭제 후보, 오른쪽이 최근 사용')
        for line in ['SET A 1', 'SET B 2', 'GET A', 'SET C 3', 'GET B']:
            result = execute(db, line)
            print(f'{line:10} {str(result):8} 순서  {execute(db, "ORDER")}')
        print(execute(db, 'INFO memory'))
    else:
        print('SET A 1 로 시작하세요. ORDER로 순서 확인, EXIT로 종료')
        while True:
            try:
                line = input('mini> ')
            except (KeyboardInterrupt, EOFError):
                break
            if line.strip().upper() == 'EXIT':
                break
            print(execute(db, line))
