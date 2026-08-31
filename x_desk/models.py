from __future__ import annotations

from dataclasses import dataclass, field, fields
from datetime import datetime

STATUSES = ("draft", "review", "approved", "scheduled", "posted", "rejected")

CSV_FIELDS = (
    "id",
    "status",
    "product_name",
    "category",
    "copy_text",
    "affiliate_link",
    "hashtags",
    "owner",
    "scheduled_at",
    "posted_at",
    "tweet_id",
    "notes",
)


@dataclass
class Post:
    id: str
    status: str = "draft"
    product_name: str = ""
    category: str = ""
    copy_text: str = ""
    affiliate_link: str = ""
    hashtags: str = ""
    owner: str = ""
    scheduled_at: str = ""
    posted_at: str = ""
    tweet_id: str = ""
    notes: str = ""

    def full_text(self) -> str:
        parts = [self.copy_text.strip()]
        if self.hashtags.strip():
            parts.append(self.hashtags.strip())
        if self.affiliate_link.strip():
            parts.append(self.affiliate_link.strip())
        return "\n".join(p for p in parts if p)

    def scheduled_datetime(self) -> datetime | None:
        if not self.scheduled_at:
            return None
        return datetime.fromisoformat(self.scheduled_at)

    def to_row(self) -> dict:
        return {f: getattr(self, f) for f in CSV_FIELDS}

    @classmethod
    def from_row(cls, row: dict) -> "Post":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in row.items() if k in known and v is not None})
