"""Repository for classroom booking requests."""

from __future__ import annotations

from app.database.connection import database_connection, fetch_all, fetch_one
from app.models.booking_request import BookingRequest


BOOKING_SELECT = """
    SELECT
        booking_requests.id,
        booking_requests.academic_term_id,
        academic_terms.code AS academic_term_code,
        booking_requests.classroom_id,
        classrooms.code AS classroom_code,
        classrooms.name AS classroom_name,
        booking_requests.requested_by,
        requester.username AS requested_by_username,
        requester.full_name AS requested_by_full_name,
        booking_requests.approved_by,
        approver.username AS approved_by_username,
        approver.full_name AS approved_by_full_name,
        booking_requests.purpose,
        booking_requests.booking_date,
        booking_requests.start_time,
        booking_requests.end_time,
        booking_requests.status,
        booking_requests.reject_reason,
        booking_requests.created_at,
        booking_requests.approved_at
    FROM booking_requests
    JOIN academic_terms ON academic_terms.id = booking_requests.academic_term_id
    JOIN classrooms ON classrooms.id = booking_requests.classroom_id
    JOIN users AS requester ON requester.id = booking_requests.requested_by
    LEFT JOIN users AS approver ON approver.id = booking_requests.approved_by
"""


class BookingRepository:
    def find_by_id(self, request_id: int) -> BookingRequest | None:
        row = fetch_one(f"{BOOKING_SELECT} WHERE booking_requests.id = ?", (request_id,))
        return BookingRequest.from_row(row) if row else None

    def create_request(
        self,
        *,
        academic_term_id: int,
        classroom_id: int,
        requested_by: int,
        purpose: str,
        booking_date: str,
        start_time: str,
        end_time: str,
    ) -> BookingRequest:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO booking_requests (
                    academic_term_id, classroom_id, requested_by, purpose,
                    booking_date, start_time, end_time, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')
                """,
                (
                    academic_term_id,
                    classroom_id,
                    requested_by,
                    purpose,
                    booking_date,
                    start_time,
                    end_time,
                ),
            )
            connection.commit()
            request_id = cursor.lastrowid

        request = self.find_by_id(request_id)
        if request is None:
            raise RuntimeError("Cannot load booking request after insert")
        return request

    def get_all(self) -> list[BookingRequest]:
        rows = fetch_all(f"{BOOKING_SELECT} ORDER BY booking_requests.id DESC")
        return [BookingRequest.from_row(row) for row in rows]

    def get_by_status(self, status: str) -> list[BookingRequest]:
        rows = fetch_all(
            f"""
            {BOOKING_SELECT}
            WHERE booking_requests.status = ?
            ORDER BY booking_requests.id DESC
            """,
            (status,),
        )
        return [BookingRequest.from_row(row) for row in rows]

    def get_by_user(self, user_id: int) -> list[BookingRequest]:
        rows = fetch_all(
            f"""
            {BOOKING_SELECT}
            WHERE booking_requests.requested_by = ?
            ORDER BY booking_requests.id DESC
            """,
            (user_id,),
        )
        return [BookingRequest.from_row(row) for row in rows]

    def get_by_user_and_status(self, user_id: int, status: str) -> list[BookingRequest]:
        rows = fetch_all(
            f"""
            {BOOKING_SELECT}
            WHERE booking_requests.requested_by = ?
              AND booking_requests.status = ?
            ORDER BY booking_requests.id DESC
            """,
            (user_id, status),
        )
        return [BookingRequest.from_row(row) for row in rows]

    def has_active_request_overlap(
        self,
        *,
        classroom_id: int,
        booking_date: str,
        start_time: str,
        end_time: str,
        exclude_request_id: int | None = None,
    ) -> bool:
        params: list[object] = [classroom_id, booking_date, start_time, end_time]
        sql = """
            SELECT 1
            FROM booking_requests
            WHERE classroom_id = ?
              AND booking_date = ?
              AND status IN ('pending', 'approved')
              AND time(?) < time(end_time)
              AND time(?) > time(start_time)
        """
        if exclude_request_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_request_id)
        sql += " LIMIT 1"
        return fetch_one(sql, params) is not None

    def approve_request_and_create_schedule(
        self,
        *,
        request_id: int,
        approved_by: int,
        subject_name: str,
        teacher_name: str,
        class_name: str,
    ) -> int:
        request = self.find_by_id(request_id)
        if request is None:
            raise RuntimeError("Cannot load booking request before approval")

        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO schedules (
                    academic_term_id, classroom_id, created_by, subject_name,
                    teacher_name, class_name, study_date, start_time, end_time,
                    purpose, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
                """,
                (
                    request.academic_term_id,
                    request.classroom_id,
                    approved_by,
                    subject_name,
                    teacher_name,
                    class_name,
                    request.booking_date,
                    request.start_time,
                    request.end_time,
                    request.purpose,
                ),
            )
            schedule_id = cursor.lastrowid
            connection.execute(
                """
                UPDATE booking_requests
                SET status = 'approved',
                    approved_by = ?,
                    approved_at = CURRENT_TIMESTAMP,
                    reject_reason = NULL
                WHERE id = ?
                """,
                (approved_by, request_id),
            )
            connection.commit()
            return schedule_id

    def reject_request(self, request_id: int, approved_by: int, reason: str) -> BookingRequest | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE booking_requests
                SET status = 'rejected',
                    approved_by = ?,
                    approved_at = CURRENT_TIMESTAMP,
                    reject_reason = ?
                WHERE id = ?
                """,
                (approved_by, reason, request_id),
            )
            connection.commit()
        return self.find_by_id(request_id)

    def cancel_request(self, request_id: int) -> BookingRequest | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE booking_requests
                SET status = 'cancelled'
                WHERE id = ?
                """,
                (request_id,),
            )
            connection.commit()
        return self.find_by_id(request_id)
