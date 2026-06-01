"""Activity log model."""

from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class ActivityLog:
    id: int
    user_id: int | None
    username: str | None
    full_name: str | None
    action: str
    entity_type: str
    entity_id: int | None
    description: str | None
    created_at: str

    @classmethod
    def from_row(cls, row: Row) -> "ActivityLog":
        return cls(
            id=row["id"],
            user_id=row["user_id"],
            username=row["username"],
            full_name=row["full_name"],
            action=row["action"],
            entity_type=row["entity_type"],
            entity_id=row["entity_id"],
            description=row["description"],
            created_at=row["created_at"],
        )

