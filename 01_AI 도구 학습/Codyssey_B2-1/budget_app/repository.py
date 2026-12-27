"""JSONL 한 줄이 한 건이다. 거래는 날짜 내림차순으로 유지한다."""
import json
import os
import tempfile
from contextlib import contextmanager
from dataclasses import asdict
from heapq import merge
from operator import attrgetter
from pathlib import Path
from typing import Iterable, Iterator, TextIO

from .model import Transaction, category_name, month, positive


@contextmanager
def atomic(path: Path) -> Iterator[TextIO]:
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8",
                                     newline="", delete=False) as temp:
        try:
            yield temp
            temp.flush()
            os.fsync(temp.fileno())
            temp.close()
            os.replace(temp.name, path)
        finally:
            Path(temp.name).unlink(missing_ok=True)


def rows(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as source:
        for number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError
                yield record
            except ValueError:
                raise ValueError(f"{path.name} {number}행 손상. 백업을 확인하세요.")


def write(path: Path, records: Iterable[dict]) -> None:
    with atomic(path) as output:
        for record in records:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")


class Repository:
    def __init__(self, folder: Path):
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        self.transactions = folder / "transactions.jsonl"
        self.categories = folder / "categories.jsonl"
        self.budgets = folder / "budgets.jsonl"
        self.files = (self.transactions, self.categories, self.budgets)
        for path in self.files:
            if not path.exists():
                path.touch(exist_ok=False)
        self.names = {category_name(r["name"]) for r in rows(self.categories)}
        if not self.names:
            self.save_names({"food", "transport", "rent", "salary", "etc"})

    def save_names(self, names: set[str]) -> None:
        if not names:
            raise ValueError("마지막 카테고리입니다. 다른 카테고리를 먼저 추가하세요.")
        write(self.categories, ({"name": n} for n in sorted(names)))
        self.names = names

    def limits(self) -> dict[str, int]:
        return {month(r["month"]): positive(r["amount"]) for r in rows(self.budgets)}

    def set_limit(self, period: str, amount: int) -> None:
        limits = self.limits()
        limits[month(period)] = positive(amount)
        write(self.budgets, ({"month": m, "amount": a} for m, a in sorted(limits.items())))

    def stream(self) -> Iterator[Transaction]:
        for record in rows(self.transactions):
            if not isinstance(record.get("id"), str) or not record["id"]:
                raise ValueError("거래 ID가 손상됐습니다. 백업을 확인하세요.")
            yield Transaction.build(record, self.names)

    def commit(self, incoming: Iterable[Transaction], remove_id: str | None = None) -> None:
        # 두 입력 모두 최신순이다. 같은 날짜면 새 거래를 먼저 출력한다.
        kept = (t for t in self.stream() if t.id != remove_id)
        ordered = merge(incoming, kept, key=attrgetter("date"), reverse=True)
        write(self.transactions, (asdict(t) for t in ordered))
