"""Schedule model."""

from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class Schedule:
    id: int
    academic_term_id: int
    academic_term_code: str
    classroom_id: int
    classroom_code: str
    classroom_name: str
    created_by: int
    created_by_username: str
    created_by_full_name: str
    subject_name: str
    teacher_name: str
    class_name: str
    study_date: str
    start_time: str
    end_time: str
    purpose: str | None
    status: str
    created_at: str
    updated_at: str | None

    @classmethod
    def from_row(cls, row: Row) -> "Schedule":
        return cls(
            id=row["id"],
            academic_term_id=row["academic_term_id"],
            academic_term_code=row["academic_term_code"],
            classroom_id=row["classroom_id"],
            classroom_code=row["classroom_code"],
            classroom_name=row["classroom_name"],
            created_by=row["created_by"],
            created_by_username=row["created_by_username"],
            created_by_full_name=row["created_by_full_name"],
            subject_name=row["subject_name"],
            teacher_name=row["teacher_name"],
            class_name=row["class_name"],
            study_date=row["study_date"],
            start_time=row["start_time"],
            end_time=row["end_time"],
            purpose=row["purpose"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
