"""Repository for classroom data."""

from __future__ import annotations

from app.database.connection import database_connection, fetch_all, fetch_one
from app.models.classroom import Classroom


CLASSROOM_SELECT = """
    SELECT
        classrooms.id,
        classrooms.building_id,
        buildings.code AS building_code,
        buildings.name AS building_name,
        classrooms.room_type_id,
        room_types.code AS room_type_code,
        room_types.name AS room_type_name,
        classrooms.code,
        classrooms.name,
        classrooms.floor,
        classrooms.capacity,
        classrooms.status,
        classrooms.note,
        classrooms.created_at,
        classrooms.updated_at
    FROM classrooms
    JOIN buildings ON buildings.id = classrooms.building_id
    JOIN room_types ON room_types.id = classrooms.room_type_id
"""


class ClassroomRepository:
    def find_by_id(self, classroom_id: int) -> Classroom | None:
        row = fetch_one(f"{CLASSROOM_SELECT} WHERE classrooms.id = ?", (classroom_id,))
        return Classroom.from_row(row) if row else None

    def find_by_code(self, code: str) -> Classroom | None:
        row = fetch_one(
            f"{CLASSROOM_SELECT} WHERE lower(classrooms.code) = lower(?)",
            (code,),
        )
        return Classroom.from_row(row) if row else None

    def get_all(self) -> list[Classroom]:
        rows = fetch_all(f"{CLASSROOM_SELECT} ORDER BY classrooms.id DESC")
        return [Classroom.from_row(row) for row in rows]

    def search(
        self,
        *,
        keyword: str | None = None,
        building_id: int | None = None,
        room_type_id: int | None = None,
        status: str | None = None,
        min_capacity: int | None = None,
    ) -> list[Classroom]:
        conditions: list[str] = []
        params: list[object] = []

        if keyword:
            keyword_pattern = f"%{keyword.strip()}%"
            conditions.append(
                """
                (
                    classrooms.code LIKE ?
                    OR classrooms.name LIKE ?
                    OR buildings.name LIKE ?
                    OR buildings.code LIKE ?
                    OR room_types.name LIKE ?
                )
                """
            )
            params.extend([keyword_pattern] * 5)

        if building_id is not None:
            conditions.append("classrooms.building_id = ?")
            params.append(building_id)

        if room_type_id is not None:
            conditions.append("classrooms.room_type_id = ?")
            params.append(room_type_id)

        if status:
            conditions.append("classrooms.status = ?")
            params.append(status)

        if min_capacity is not None:
            conditions.append("classrooms.capacity >= ?")
            params.append(min_capacity)

        where_sql = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = fetch_all(
            f"{CLASSROOM_SELECT}{where_sql} ORDER BY classrooms.id DESC",
            params,
        )
        return [Classroom.from_row(row) for row in rows]

    def create(
        self,
        *,
        building_id: int,
        room_type_id: int,
        code: str,
        name: str,
        floor: int,
        capacity: int,
        status: str,
        note: str | None,
    ) -> Classroom:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO classrooms (
                    building_id, room_type_id, code, name,
                    floor, capacity, status, note
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    building_id,
                    room_type_id,
                    code,
                    name,
                    floor,
                    capacity,
                    status,
                    note,
                ),
            )
            connection.commit()
            classroom_id = cursor.lastrowid

        classroom = self.find_by_id(classroom_id)
        if classroom is None:
            raise RuntimeError("Cannot load classroom after insert")
        return classroom

    def update(
        self,
        *,
        classroom_id: int,
        building_id: int,
        room_type_id: int,
        code: str,
        name: str,
        floor: int,
        capacity: int,
        status: str,
        note: str | None,
    ) -> Classroom | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE classrooms
                SET
                    building_id = ?,
                    room_type_id = ?,
                    code = ?,
                    name = ?,
                    floor = ?,
                    capacity = ?,
                    status = ?,
                    note = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    building_id,
                    room_type_id,
                    code,
                    name,
                    floor,
                    capacity,
                    status,
                    note,
                    classroom_id,
                ),
            )
            connection.commit()
        return self.find_by_id(classroom_id)

    def update_status(self, classroom_id: int, status: str) -> Classroom | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE classrooms
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (status, classroom_id),
            )
            connection.commit()
        return self.find_by_id(classroom_id)

    def delete(self, classroom_id: int) -> bool:
        with database_connection() as connection:
            cursor = connection.execute(
                "DELETE FROM classrooms WHERE id = ?",
                (classroom_id,),
            )
            connection.commit()
            return cursor.rowcount > 0

    def soft_delete(self, classroom_id: int) -> Classroom | None:
        return self.update_status(classroom_id, "disabled")

    def building_exists(self, building_id: int) -> bool:
        row = fetch_one("SELECT 1 FROM buildings WHERE id = ?", (building_id,))
        return row is not None

    def room_type_exists(self, room_type_id: int) -> bool:
        row = fetch_one("SELECT 1 FROM room_types WHERE id = ?", (room_type_id,))
        return row is not None

    def has_schedule_or_booking(self, classroom_id: int) -> bool:
        row = fetch_one(
            """
            SELECT 1
            FROM schedules
            WHERE classroom_id = ?
            LIMIT 1
            """,
            (classroom_id,),
        )
        if row is not None:
            return True

        row = fetch_one(
            """
            SELECT 1
            FROM booking_requests
            WHERE classroom_id = ?
            LIMIT 1
            """,
            (classroom_id,),
        )
        return row is not None
