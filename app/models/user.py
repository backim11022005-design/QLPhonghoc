"""User domain model."""

from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class User:
    id: int
    role_id: int
    role_code: str
    username: str
    full_name: str
    email: str | None
    phone: str | None
    status: str
    created_at: str
    updated_at: str | None

    @classmethod
    def from_row(cls, row: Row) -> "User":
        return cls(
            id=row["id"],
            role_id=row["role_id"],
            role_code=row["role_code"],
            username=row["username"],
            full_name=row["full_name"],
            email=row["email"],
            phone=row["phone"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

