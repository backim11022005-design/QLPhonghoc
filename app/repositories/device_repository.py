"""Repository for classroom devices."""

from __future__ import annotations

from app.database.connection import database_connection, fetch_all, fetch_one
from app.models.classroom import Classroom
from app.models.device import ClassroomDevice
from app.repositories.classroom_repository import CLASSROOM_SELECT


CLASSROOM_DEVICE_SELECT = """
    SELECT
        classroom_devices.id,
        classroom_devices.classroom_id,
        classrooms.code AS classroom_code,
        classrooms.name AS classroom_name,
        classroom_devices.device_type_id,
        device_types.code AS device_type_code,
        device_types.name AS device_type_name,
        classroom_devices.quantity,
        classroom_devices.condition_status,
        classroom_devices.note
    FROM classroom_devices
    JOIN classrooms ON classrooms.id = classroom_devices.classroom_id
    JOIN device_types ON device_types.id = classroom_devices.device_type_id
"""


class DeviceRepository:
    def get_all_classroom_devices(self) -> list[ClassroomDevice]:
        """Lấy toàn bộ thiết bị đã gán vào phòng, bản ghi mới nhất đứng đầu."""
        rows = fetch_all(f"{CLASSROOM_DEVICE_SELECT} ORDER BY classroom_devices.id DESC")
        return [ClassroomDevice.from_row(row) for row in rows]

    def find_by_id(self, classroom_device_id: int) -> ClassroomDevice | None:
        row = fetch_one(
            f"{CLASSROOM_DEVICE_SELECT} WHERE classroom_devices.id = ?",
            (classroom_device_id,),
        )
        return ClassroomDevice.from_row(row) if row else None

    def find_by_classroom_and_device_type(
        self,
        classroom_id: int,
        device_type_id: int,
    ) -> ClassroomDevice | None:
        row = fetch_one(
            f"""
            {CLASSROOM_DEVICE_SELECT}
            WHERE classroom_devices.classroom_id = ?
              AND classroom_devices.device_type_id = ?
            """,
            (classroom_id, device_type_id),
        )
        return ClassroomDevice.from_row(row) if row else None

    def get_devices_by_classroom(self, classroom_id: int) -> list[ClassroomDevice]:
        rows = fetch_all(
            f"""
            {CLASSROOM_DEVICE_SELECT}
            WHERE classroom_devices.classroom_id = ?
            ORDER BY device_types.name
            """,
            (classroom_id,),
        )
        return [ClassroomDevice.from_row(row) for row in rows]

    def add_device_to_classroom(
        self,
        *,
        classroom_id: int,
        device_type_id: int,
        quantity: int,
        condition_status: str,
        note: str | None,
    ) -> ClassroomDevice:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO classroom_devices (
                    classroom_id, device_type_id, quantity, condition_status, note
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (classroom_id, device_type_id, quantity, condition_status, note),
            )
            connection.commit()
            classroom_device_id = cursor.lastrowid

        classroom_device = self.find_by_id(classroom_device_id)
        if classroom_device is None:
            raise RuntimeError("Cannot load classroom device after insert")
        return classroom_device

    def update_classroom_device(
        self,
        *,
        classroom_device_id: int,
        quantity: int,
        condition_status: str,
        note: str | None,
    ) -> ClassroomDevice | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE classroom_devices
                SET quantity = ?, condition_status = ?, note = ?
                WHERE id = ?
                """,
                (quantity, condition_status, note, classroom_device_id),
            )
            connection.commit()
        return self.find_by_id(classroom_device_id)

    def remove_classroom_device(self, classroom_device_id: int) -> bool:
        with database_connection() as connection:
            cursor = connection.execute(
                "DELETE FROM classroom_devices WHERE id = ?",
                (classroom_device_id,),
            )
            connection.commit()
            return cursor.rowcount > 0

    def find_classrooms_by_device(self, device_type_id: int) -> list[Classroom]:
        rows = fetch_all(
            f"""
            {CLASSROOM_SELECT}
            WHERE classrooms.id IN (
                SELECT classroom_id
                FROM classroom_devices
                WHERE device_type_id = ?
            )
            ORDER BY classrooms.code
            """,
            (device_type_id,),
        )
        return [Classroom.from_row(row) for row in rows]

    def classroom_exists(self, classroom_id: int) -> bool:
        row = fetch_one("SELECT 1 FROM classrooms WHERE id = ?", (classroom_id,))
        return row is not None

    def device_type_exists(self, device_type_id: int) -> bool:
        row = fetch_one("SELECT 1 FROM device_types WHERE id = ?", (device_type_id,))
        return row is not None
