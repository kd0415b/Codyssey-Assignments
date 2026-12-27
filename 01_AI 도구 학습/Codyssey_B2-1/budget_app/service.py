"""검색, 월별 집계, 수정 및 CSV 변환 규칙."""
import csv
import tempfile
from collections import Counter
from dataclasses import asdict
from heapq import merge
from operator import attrgetter
from pathlib import Path
from typing import Iterator

from .model import Transaction, category_name, day, month
from .repository import Repository, atomic, rows, write

COLUMNS = ["date", "type", "category", "amount", "memo", "tags"]


class BudgetService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def add(self, fields: dict) -> str:
        tx = Transaction.build(fields, self.repo.names)
        self.repo.commit([tx])
        return tx.id

    def change(self, tx_id: str, changes: dict | None) -> None:
        old = next((t for t in self.repo.stream() if t.id == tx_id), None)
        if not old:
            raise ValueError("없는 데이터입니다. list에서 ID 전체를 복사하세요.")
        if changes is None:
            self.repo.commit([], tx_id)
        else:
            if not changes:
                raise ValueError("수정할 필드를 지정하세요. 예) --amount 12000")
            updated = Transaction.build(asdict(old) | changes, self.repo.names)
            self.repo.commit([updated], tx_id)

    def category(self, action: str, name: str) -> None:
        name = category_name(name)
        names = self.repo.names
        if action == "add":
            if name in names:
                raise ValueError("이미 등록된 카테고리입니다. category list를 확인하세요.")
            self.repo.save_names(names | {name})
        else:
            if name not in names:
                raise ValueError("없는 카테고리입니다. category list를 확인하세요.")
            if any(t.category == name for t in self.repo.stream()):
                raise ValueError("사용 중인 카테고리입니다. 해당 거래를 먼저 수정하세요.")
            self.repo.save_names(names - {name})

    def search(self, start: str = "", end: str = "", period: str = "",
               category: str = "", kind: str = "", q: str = "", tag: str = "") -> Iterator[Transaction]:
        if start:
            day(start)
        if end:
            day(end)
        if start and end and start > end:
            raise ValueError("기간 오류. 시작일을 종료일 이전 또는 같은 날로 지정하세요.")
        if period:
            month(period)
        if category and category not in self.repo.names:
            raise ValueError("미등록 카테고리입니다. category list를 확인하세요.")
        for tx in self.repo.stream():
            if start and tx.date < start:
                break
            if end and tx.date > end:
                continue
            if period and not tx.date.startswith(period):
                continue
            if category and tx.category != category or kind and tx.type != kind:
                continue
            if q.casefold() in tx.memo.casefold() and (not tag or tag in tx.tags):
                yield tx

    def summary(self, period: str, top: int) -> list[str]:
        income = 0
        spending = Counter()
        for t in self.search(period=period):
            if t.type == "income":
                income += t.amount
            else:
                spending[t.category] += t.amount
        expense = sum(spending.values())
        lines = [] if income or expense else ["데이터 없음"]
        lines += [f"총 수입 {income:,}원", f"총 지출 {expense:,}원", f"잔액 {income-expense:,}원"]
        limit = self.repo.limits().get(period)
        if limit:
            lines.append(f"예산 {limit:,}원 (사용률 {expense/limit:.1%})")
            if expense > limit:
                lines.append(f"[경고] 예산 초과 {expense-limit:,}원")
        if spending:
            lines.append(f"지출 TOP {top}")
            for i, (name, total) in enumerate(spending.most_common(top), 1):
                lines.append(f"{i}) {name} {total:,}원")
        return lines

    def export_csv(self, path: Path, period: str, start: str, end: str) -> int:
        if not (period or (start and end)) or (period and (start or end)):
            raise ValueError("--month 또는 --from과 --to 한 쌍을 선택하세요.")
        if path.resolve() in {p.resolve() for p in self.repo.files} or path.exists():
            raise ValueError("기존 파일을 보호합니다. 새 출력 파일명을 지정하세요.")
        count = 0
        with atomic(path) as output:
            writer = csv.DictWriter(output, fieldnames=COLUMNS)
            writer.writeheader()
            for t in self.search(start, end, period):
                data = asdict(t)
                del data["id"]
                data["tags"] = ",".join(t.tags)
                writer.writerow(data)
                count += 1
        return count

    def import_csv(self, path: Path) -> int:
        # 입력 순서가 섞인 CSV도 1,000건씩 정렬해 임시 파일로 보낸다.
        with tempfile.TemporaryDirectory(dir=self.repo.folder) as directory:
            runs = []
            batch = []
            count = 0

            def flush() -> None:
                target = Path(directory) / str(len(runs))
                batch.sort(key=attrgetter("date"), reverse=True)
                write(target, (asdict(t) for t in batch))
                runs.append(target)
                batch.clear()

            with path.open(encoding="utf-8-sig", newline="") as source:
                reader = csv.DictReader(source, strict=True)
                header = reader.fieldnames or []
                if (not set(COLUMNS[:4]).issubset(header) or set(header) - set(COLUMNS)
                        or len(header) != len(set(header))):
                    raise ValueError("CSV 헤더 오류. date,type,category,amount,memo,tags를 확인하세요.")
                for row in reader:
                    try:
                        if None in row or None in row.values():
                            raise ValueError("열 개수와 따옴표를 확인하세요.")
                        batch.append(Transaction.build(row, self.repo.names))
                    except ValueError as exc:
                        raise ValueError(f"CSV {reader.line_num}행 오류. {exc}")
                    count += 1
                    if len(batch) == 1000:
                        flush()
            if batch:
                flush()
            if runs:
                def load(run: Path) -> Iterator[Transaction]:
                    for record in rows(run):
                        yield Transaction(**record)
                self.repo.commit(merge(*(load(p) for p in runs), key=attrgetter("date"), reverse=True))
            return count
