#!/bin/bash
# 설치된 파이썬 중 과제 버전을 충족하는 실행기를 선택한다.
cd "$(dirname "$0")" || exit 1
for interpreter in python3 python3.{14,13,12,11,10} "$HOME"/.local/share/uv/python/cpython-3.*/bin/python3; do
    if "$interpreter" -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then
        exec "$interpreter" -B -m budget_app "$@"
    fi
done
echo 'Python 3.10 이상을 설치한 후 다시 실행하세요.' >&2
exit 1
