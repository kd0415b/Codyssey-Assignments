"""터미널 입력과 출력. 저장과 집계는 각각 다른 모듈에 맡긴다."""
import argparse
import csv
import sys
import zipfile
from datetime import datetime
from functools import wraps
from itertools import islice
from pathlib import Path
from typing import Callable, Iterable

from .model import Transaction, day, month, positive
from .repository import Repository
from .service import BudgetService, COLUMNS


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.exit(2, f"[오류] {message}\n[힌트] {self.prog} --help 로 사용법을 확인하세요.\n")


def parser() -> Parser:
    root = Parser(description="나만의 용돈 기입장")
    root.add_argument("--data-dir", type=Path, default=Path("data"), help="저장 폴더 (기본 ./data)")
    commands = root.add_subparsers(dest="cmd", required=True)

    def command(name: str, description: str) -> Parser:
        return commands.add_parser(name, help=description, description=description)

    def dates(p: Parser) -> None:
        p.add_argument("--from", dest="start", default="", metavar="YYYY-MM-DD", help="시작일 포함")
        p.add_argument("--to", dest="end", default="", metavar="YYYY-MM-DD", help="종료일 포함")

    command("add", "날짜부터 태그까지 차례대로 입력해 거래 저장")
    command("list", "최신 거래 조회").add_argument("--limit", default="10", help="출력 건수 (기본 10)")
    p = command("search", "입력한 조건을 모두 만족하는 거래 검색")
    dates(p)
    p.add_argument("--category", default="")
    p.add_argument("--type", choices=["income", "expense"], default=None)
    p.add_argument("--q", default="", help="메모에 포함된 단어")
    p.add_argument("--tag", default="", help="태그 한 개")
    p = command("summary", "월별 수입, 지출, 잔액과 예산 사용률")
    p.add_argument("--month", required=True, metavar="YYYY-MM")
    p.add_argument("--top", default="3", help="지출 순위 개수")
    p = command("budget", "월별 예산 설정 및 조회").add_subparsers(dest="action", required=True)
    for action, label in [("set", "예산 저장"), ("show", "예산 확인")]:
        sub = p.add_parser(action, help=label, description=label)
        sub.add_argument("--month", required=True, metavar="YYYY-MM")
        if action == "set":
            sub.add_argument("--amount", required=True, help="양수 정수 원")
    p = command("category", "카테고리 관리").add_subparsers(dest="action", required=True)
    for action, label in [("add", "등록"), ("list", "목록"), ("remove", "삭제")]:
        sub = p.add_parser(action, help=label, description="카테고리 " + label)
        if action != "list":
            sub.add_argument("--name", help="생략 시 대화형 입력")
    p = command("update", "ID와 변경할 필드만 옵션으로 입력")
    p.add_argument("--id", required=True)
    for column in COLUMNS:
        p.add_argument("--" + column)
    command("delete", "ID로 거래 삭제").add_argument("--id", required=True)
    command("import", "UTF-8 CSV 일괄 등록").add_argument("--from", dest="source", type=Path, required=True)
    p = command("export", "월 또는 시작일과 종료일을 지정해 새 CSV 생성")
    dates(p)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--month", default="", metavar="YYYY-MM")
    command("backup", "현재 저장 파일 3개를 ZIP으로 백업")
    return root


def show(transactions: Iterable[Transaction]) -> None:
    found = False
    for t in transactions:
        found = True
        print(f"{t.id} | {t.date} | {t.type:7} | {t.category} | {t.amount:>10,}원 | "
              f"{t.memo!r} | {','.join(t.tags)}")
    if not found:
        print("데이터 없음")


def handle_errors(func: Callable[[], None]) -> Callable[[], int]:
    @wraps(func)
    def wrapped() -> int:
        try:
            func()
            return 0
        except (EOFError, KeyboardInterrupt):
            print("\n[취소] 입력이 중단됐습니다. 다시 실행하세요.", file=sys.stderr)
            return 130
        except (ValueError, OSError, csv.Error, KeyError, TypeError, AttributeError, OverflowError) as exc:
            print(f"[오류] {exc}\n[힌트] 입력값, 파일 경로와 UTF-8 형식을 확인하세요. "
                  "명령 뒤에 --help를 붙이면 사용법이 나옵니다.", file=sys.stderr)
            return 1
    return wrapped


@handle_errors
def main() -> None:
    a = parser().parse_args()
    repo = Repository(a.data_dir)
    service = BudgetService(repo)
    if a.cmd == "add":
        date = day(input("날짜(YYYY-MM-DD) > ").strip())
        kind = input("타입(income/expense) > ").strip()
        if kind not in ("income", "expense"):
            raise ValueError("타입은 income 또는 expense를 입력하세요.")
        print("등록된 카테고리", ", ".join(sorted(repo.names)))
        category = input("카테고리 > ").strip()
        if category not in repo.names:
            raise ValueError("미등록 카테고리입니다. category add로 먼저 등록하세요.")
        amount = positive(input("금액(원) > ").strip())
        memo = input("메모(선택) > ")
        tags = input("태그(쉼표 구분, 선택) > ")
        tx_id = service.add(dict(date=date, type=kind, category=category,
                                 amount=amount, memo=memo, tags=tags))
        print("[저장 완료] id=" + tx_id)
    elif a.cmd == "list":
        show(islice(repo.stream(), positive(a.limit)))
    elif a.cmd == "search":
        show(service.search(a.start, a.end, category=a.category, kind=a.type, q=a.q, tag=a.tag))
    elif a.cmd == "summary":
        print(*service.summary(a.month, positive(a.top)), sep="\n")
    elif a.cmd == "budget":
        period = month(a.month)
        if a.action == "set":
            repo.set_limit(period, positive(a.amount))
            print("[저장 완료]", period, "예산", a.amount + "원")
        else:
            limit = repo.limits().get(period)
            print(period, f"예산 {limit:,}원" if limit else "예산 미설정")
    elif a.cmd == "category":
        if a.action == "list":
            print(*sorted(repo.names), sep="\n")
        else:
            name = a.name if a.name is not None else input("카테고리명 > ")
            service.category(a.action, name)
            print("[등록 완료]" if a.action == "add" else "[삭제 완료]", name)
    elif a.cmd == "update":
        changes = {k: vars(a)[k] for k in COLUMNS if vars(a)[k] is not None}
        service.change(a.id, changes)
        print("[수정 완료]", a.id)
    elif a.cmd == "delete":
        service.change(a.id, None)
        print("[삭제 완료]", a.id)
    elif a.cmd == "import":
        print(f"[완료] imported={service.import_csv(a.source)}")
    elif a.cmd == "export":
        count = service.export_csv(a.out, a.month, a.start, a.end)
        print(f"[완료] {a.out} ({count} records)")
    elif a.cmd == "backup":
        target = repo.folder / datetime.now().strftime("backup-%Y%m%d-%H%M%S-%f.zip")
        with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as archive:
            for path in repo.files:
                archive.write(path, path.name)
        print("[백업 완료]", target)
