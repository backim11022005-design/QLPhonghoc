"""Maintenance ticket model."""

from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class MaintenanceTicket:
    id: int
    classroom_id: int
    classroom_code: str
    classroom_name: str
    reported_by: int
    reported_by_username: str
    reported_by_full_name: str
    assigned_to: int | None
    assigned_to_username: str | None
    assigned_to_full_name: str | None
    title: str
    description: str
    priority: str
    status: str
    reported_at: str
    resolved_at: str | None
    resolution_note: str | None

    @classmethod
    def from_row(cls, row: Row) -> "MaintenanceTicket":
        return cls(
            id=row["id"],
            classroom_id=row["classroom_id"],
            classroom_code=row["classroom_code"],
            classroom_name=row["classroom_name"],
            reported_by=row["reported_by"],
            reported_by_username=row["reported_by_username"],
            reported_by_full_name=row["reported_by_full_name"],
            assigned_to=row["assigned_to"],
            assigned_to_username=row["assigned_to_username"],
            assigned_to_full_name=row["assigned_to_full_name"],
            title=row["title"],
            description=row["description"],
            priority=row["priority"],
            status=row["status"],
            reported_at=row["reported_at"],
            resolved_at=row["resolved_at"],
            resolution_note=row["resolution_note"],
        )

