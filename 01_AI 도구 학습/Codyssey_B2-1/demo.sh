#!/bin/bash
set -e
cd "$(dirname "$0")"
folder=$(mktemp -d)
trap 'rm -rf "$folder"' EXIT
demo() { bash run.sh --data-dir "$folder" "$@"; }
echo "1. 가상 거래 불러오기 (개인 기록과 분리)"
demo import --from examples/sample.csv
echo "2. 최근 거래 세 건"
demo list --limit 3
echo "3. 데모 태그가 붙은 가상 항목"
demo search --category food --tag 데모
echo "4. 예산을 100원으로 설정하고 월별 지출 확인"
demo budget set --month 2000-12 --amount 100
demo summary --month 2000-12 --top 2
echo "실습 종료. 직접 입력하려면 bash run.sh add 를 실행하세요."
