"""Device models for classroom equipment."""

from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class ClassroomDevice:
    id: int
    classroom_id: int
    classroom_code: str
    classroom_name: str
    device_type_id: int
    device_type_code: str
    device_type_name: str
    quantity: int
    condition_status: str
    note: str | None

    @classmethod
    def from_row(cls, row: Row) -> "ClassroomDevice":
        return cls(
            id=row["id"],
            classroom_id=row["classroom_id"],
            classroom_code=row["classroom_code"],
            classroom_name=row["classroom_name"],
            device_type_id=row["device_type_id"],
            device_type_code=row["device_type_code"],
            device_type_name=row["device_type_name"],
            quantity=row["quantity"],
            condition_status=row["condition_status"],
            note=row["note"],
        )

