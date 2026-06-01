"""Repository for classroom schedules."""

from __future__ import annotations

from app.database.connection import database_connection, fetch_all, fetch_one
from app.models.classroom import Classroom
from app.models.schedule import Schedule
from app.repositories.classroom_repository import CLASSROOM_SELECT


SCHEDULE_SELECT = """
    SELECT
        schedules.id,
        schedules.academic_term_id,
        academic_terms.code AS academic_term_code,
        schedules.classroom_id,
        classrooms.code AS classroom_code,
        classrooms.name AS classroom_name,
        schedules.created_by,
        users.username AS created_by_username,
        users.full_name AS created_by_full_name,
        schedules.subject_name,
        schedules.teacher_name,
        schedules.class_name,
        schedules.study_date,
        schedules.start_time,
        schedules.end_time,
        schedules.purpose,
        schedules.status,
        schedules.created_at,
        schedules.updated_at
    FROM schedules
    JOIN academic_terms ON academic_terms.id = schedules.academic_term_id
    JOIN classrooms ON classrooms.id = schedules.classroom_id
    JOIN users ON users.id = schedules.created_by
"""


class ScheduleRepository:
    def find_by_id(self, schedule_id: int) -> Schedule | None:
        row = fetch_one(f"{SCHEDULE_SELECT} WHERE schedules.id = ?", (schedule_id,))
        return Schedule.from_row(row) if row else None

    def create(
        self,
        *,
        academic_term_id: int,
        classroom_id: int,
        created_by: int,
        subject_name: str,
        teacher_name: str,
        class_name: str,
        study_date: str,
        start_time: str,
        end_time: str,
        purpose: str | None,
    ) -> Schedule:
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
                    academic_term_id,
                    classroom_id,
                    created_by,
                    subject_name,
                    teacher_name,
                    class_name,
                    study_date,
                    start_time,
                    end_time,
                    purpose,
                ),
            )
            connection.commit()
            schedule_id = cursor.lastrowid

        schedule = self.find_by_id(schedule_id)
        if schedule is None:
            raise RuntimeError("Cannot load schedule after insert")
        return schedule

    def update(
        self,
        *,
        schedule_id: int,
        academic_term_id: int,
        classroom_id: int,
        subject_name: str,
        teacher_name: str,
        class_name: str,
        study_date: str,
        start_time: str,
        end_time: str,
        purpose: str | None,
    ) -> Schedule | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE schedules
                SET
                    academic_term_id = ?,
                    classroom_id = ?,
                    subject_name = ?,
                    teacher_name = ?,
                    class_name = ?,
                    study_date = ?,
                    start_time = ?,
                    end_time = ?,
                    purpose = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    academic_term_id,
                    classroom_id,
                    subject_name,
                    teacher_name,
                    class_name,
                    study_date,
                    start_time,
                    end_time,
                    purpose,
                    schedule_id,
                ),
            )
            connection.commit()
        return self.find_by_id(schedule_id)

    def cancel(self, schedule_id: int) -> Schedule | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE schedules
                SET status = 'cancelled', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (schedule_id,),
            )
            connection.commit()
        return self.find_by_id(schedule_id)

    def get_by_classroom(
        self,
        classroom_id: int,
        date_from: str,
        date_to: str,
    ) -> list[Schedule]:
        rows = fetch_all(
            f"""
            {SCHEDULE_SELECT}
            WHERE schedules.classroom_id = ?
              AND date(schedules.study_date) BETWEEN date(?) AND date(?)
            ORDER BY schedules.study_date, schedules.start_time
            """,
            (classroom_id, date_from, date_to),
        )
        return [Schedule.from_row(row) for row in rows]

    def get_by_date(self, study_date: str) -> list[Schedule]:
        rows = fetch_all(
            f"""
            {SCHEDULE_SELECT}
            WHERE schedules.study_date = ?
            ORDER BY schedules.start_time, classrooms.code
            """,
            (study_date,),
        )
        return [Schedule.from_row(row) for row in rows]

    def get_by_term(self, academic_term_id: int) -> list[Schedule]:
        rows = fetch_all(
            f"""
            {SCHEDULE_SELECT}
            WHERE schedules.academic_term_id = ?
            ORDER BY schedules.study_date, schedules.start_time, classrooms.code
            """,
            (academic_term_id,),
        )
        return [Schedule.from_row(row) for row in rows]

    def has_schedule_overlap(
        self,
        *,
        classroom_id: int,
        study_date: str,
        start_time: str,
        end_time: str,
        exclude_schedule_id: int | None = None,
    ) -> bool:
        params: list[object] = [classroom_id, study_date, start_time, end_time]
        sql = """
            SELECT 1
            FROM schedules
            WHERE classroom_id = ?
              AND study_date = ?
              AND status = 'active'
              AND time(?) < time(end_time)
              AND time(?) > time(start_time)
        """
        if exclude_schedule_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_schedule_id)
        sql += " LIMIT 1"
        return fetch_one(sql, params) is not None

    def has_approved_booking_overlap(
        self,
        *,
        classroom_id: int,
        study_date: str,
        start_time: str,
        end_time: str,
    ) -> bool:
        row = fetch_one(
            """
            SELECT 1
            FROM booking_requests
            WHERE classroom_id = ?
              AND booking_date = ?
              AND status = 'approved'
              AND time(?) < time(end_time)
              AND time(?) > time(start_time)
            LIMIT 1
            """,
            (classroom_id, study_date, start_time, end_time),
        )
        return row is not None

    def find_available_rooms(
        self,
        *,
        study_date: str,
        start_time: str,
        end_time: str,
        capacity: int | None = None,
        room_type_id: int | None = None,
    ) -> list[Classroom]:
        conditions = ["classrooms.status NOT IN ('maintenance', 'disabled')"]
        filter_params: list[object] = []

        if capacity is not None:
            conditions.append("classrooms.capacity >= ?")
            filter_params.append(capacity)
        if room_type_id is not None:
            conditions.append("classrooms.room_type_id = ?")
            filter_params.append(room_type_id)

        where_sql = " AND ".join(conditions)
        params = [
            *filter_params,
            study_date,
            start_time,
            end_time,
            study_date,
            start_time,
            end_time,
        ]
        rows = fetch_all(
            f"""
            {CLASSROOM_SELECT}
            WHERE {where_sql}
              AND NOT EXISTS (
                  SELECT 1
                  FROM schedules
                  WHERE schedules.classroom_id = classrooms.id
                    AND schedules.study_date = ?
                    AND schedules.status = 'active'
                    AND time(?) < time(schedules.end_time)
                    AND time(?) > time(schedules.start_time)
              )
              AND NOT EXISTS (
                  SELECT 1
                  FROM booking_requests
                  WHERE booking_requests.classroom_id = classrooms.id
                    AND booking_requests.booking_date = ?
                    AND booking_requests.status = 'approved'
                    AND time(?) < time(booking_requests.end_time)
                    AND time(?) > time(booking_requests.start_time)
              )
            ORDER BY classrooms.capacity, classrooms.code
            """,
            params,
        )
        return [Classroom.from_row(row) for row in rows]

    def get_by_teacher(self, teacher_name: str) -> list[Schedule]:
        rows = fetch_all(
            f"""
            {SCHEDULE_SELECT}
            WHERE lower(schedules.teacher_name) = lower(?)
            ORDER BY schedules.study_date, schedules.start_time
            """,
            (teacher_name.strip(),),
        )
        return [Schedule.from_row(row) for row in rows]

    def get_by_class_name(self, class_name: str) -> list[Schedule]:
        rows = fetch_all(
            f"""
            {SCHEDULE_SELECT}
            WHERE lower(schedules.class_name) = lower(?)
            ORDER BY schedules.study_date, schedules.start_time
            """,
            (class_name.strip(),),
        )
        return [Schedule.from_row(row) for row in rows]
