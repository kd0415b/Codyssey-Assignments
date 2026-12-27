"""입력 경로에 관계없이 같은 검증 규칙을 사용한다."""
import re
from dataclasses import dataclass
from datetime import date
from uuid import uuid4


def day(value: str) -> str:
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value).isoformat()
    except ValueError:
        pass
    raise ValueError("날짜 오류. 실제 날짜를 YYYY-MM-DD로 입력하세요. 예) 2026-12-15")


def month(value: str) -> str:
    try:
        day(value + "-01")
    except ValueError:
        raise ValueError("월 오류. YYYY-MM으로 입력하세요. 예) 2026-12")
    return value


def positive(value: str | int) -> int:
    if not re.fullmatch(r"[0-9]+", str(value)) or int(value) <= 0:
        raise ValueError("금액과 개수는 0보다 큰 정수로 입력하세요. 예) 15000")
    return int(value)


def category_name(value: str) -> str:
    value = value.strip()
    if not value or not value.isprintable():
        raise ValueError("카테고리 이름을 한 줄로 입력하세요.")
    return value


@dataclass(frozen=True)
class Transaction:
    id: str
    date: str
    type: str
    category: str
    amount: int
    memo: str
    tags: list[str]

    @classmethod
    def build(cls, fields: dict, categories: set[str]) -> "Transaction":
        kind = fields["type"]
        if kind not in ("income", "expense"):
            raise ValueError("타입은 income 또는 expense를 입력하세요.")
        category = category_name(fields["category"])
        if category not in categories:
            raise ValueError(f"미등록 카테고리 {category!r}. category add로 먼저 등록하세요.")
        tags = fields.get("tags", "")
        if isinstance(tags, str):
            tags = tags.split(",")
        if not isinstance(tags, list) or not isinstance(fields.get("memo", ""), str):
            raise ValueError("메모와 태그 형식을 확인하세요.")
        return cls(fields.get("id") or "TX-" + uuid4().hex, day(fields["date"]),
                   kind, category, positive(fields["amount"]), fields.get("memo", ""),
                   [t.strip() for t in tags if t.strip()])
