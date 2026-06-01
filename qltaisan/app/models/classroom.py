"""Classroom model."""

from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class Classroom:
    id: int
    building_id: int
    building_code: str
    building_name: str
    room_type_id: int
    room_type_code: str
    room_type_name: str
    code: str
    name: str
    floor: int
    capacity: int
    status: str
    note: str | None
    created_at: str
    updated_at: str | None

    @classmethod
    def from_row(cls, row: Row) -> "Classroom":
        return cls(
            id=row["id"],
            building_id=row["building_id"],
            building_code=row["building_code"],
            building_name=row["building_name"],
            room_type_id=row["room_type_id"],
            room_type_code=row["room_type_code"],
            room_type_name=row["room_type_name"],
            code=row["code"],
            name=row["name"],
            floor=row["floor"],
            capacity=row["capacity"],
            status=row["status"],
            note=row["note"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
