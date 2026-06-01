"""Academic term model."""

from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class AcademicTerm:
    id: int
    code: str
    name: str
    school_year: str
    start_date: str
    end_date: str
    status: str

    @classmethod
    def from_row(cls, row: Row) -> "AcademicTerm":
        return cls(
            id=row["id"],
            code=row["code"],
            name=row["name"],
            school_year=row["school_year"],
            start_date=row["start_date"],
            end_date=row["end_date"],
            status=row["status"],
        )

