"""Booking request model."""

from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class BookingRequest:
    id: int
    academic_term_id: int
    academic_term_code: str
    classroom_id: int
    classroom_code: str
    classroom_name: str
    requested_by: int
    requested_by_username: str
    requested_by_full_name: str
    approved_by: int | None
    approved_by_username: str | None
    approved_by_full_name: str | None
    purpose: str
    booking_date: str
    start_time: str
    end_time: str
    status: str
    reject_reason: str | None
    created_at: str
    approved_at: str | None

    @classmethod
    def from_row(cls, row: Row) -> "BookingRequest":
        return cls(
            id=row["id"],
            academic_term_id=row["academic_term_id"],
            academic_term_code=row["academic_term_code"],
            classroom_id=row["classroom_id"],
            classroom_code=row["classroom_code"],
            classroom_name=row["classroom_name"],
            requested_by=row["requested_by"],
            requested_by_username=row["requested_by_username"],
            requested_by_full_name=row["requested_by_full_name"],
            approved_by=row["approved_by"],
            approved_by_username=row["approved_by_username"],
            approved_by_full_name=row["approved_by_full_name"],
            purpose=row["purpose"],
            booking_date=row["booking_date"],
            start_time=row["start_time"],
            end_time=row["end_time"],
            status=row["status"],
            reject_reason=row["reject_reason"],
            created_at=row["created_at"],
            approved_at=row["approved_at"],
        )

