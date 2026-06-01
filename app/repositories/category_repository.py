"""Repository for lookup/category tables."""

from __future__ import annotations

from sqlite3 import Row

from app.database.connection import database_connection, fetch_all, fetch_one


class CategoryRepository:
    def get_roles(self) -> list[Row]:
        return fetch_all(
            """
            SELECT id, code, name, description
            FROM roles
            ORDER BY id
            """
        )

    def get_buildings(self) -> list[Row]:
        return fetch_all(
            """
            SELECT id, code, name, address, note
            FROM buildings
            ORDER BY code
            """
        )

    def get_room_types(self) -> list[Row]:
        return fetch_all(
            """
            SELECT id, code, name, description
            FROM room_types
            ORDER BY name
            """
        )

    def get_device_types(self) -> list[Row]:
        return fetch_all(
            """
            SELECT id, code, name, description
            FROM device_types
            ORDER BY name
            """
        )

    def get_academic_terms(self) -> list[Row]:
        return fetch_all(
            """
            SELECT id, code, name, school_year, start_date, end_date, status
            FROM academic_terms
            ORDER BY start_date DESC
            """
        )

    def find_building_by_id(self, building_id: int) -> Row | None:
        return self._find_by_id("buildings", building_id)

    def find_room_type_by_id(self, room_type_id: int) -> Row | None:
        return self._find_by_id("room_types", room_type_id)

    def find_device_type_by_id(self, device_type_id: int) -> Row | None:
        return self._find_by_id("device_types", device_type_id)

    def create_building(
        self,
        *,
        code: str,
        name: str,
        address: str | None,
        note: str | None,
    ) -> Row:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO buildings (code, name, address, note)
                VALUES (?, ?, ?, ?)
                """,
                (code, name, address, note),
            )
            connection.commit()
            return self.find_building_by_id(cursor.lastrowid)

    def update_building(
        self,
        *,
        building_id: int,
        code: str,
        name: str,
        address: str | None,
        note: str | None,
    ) -> Row | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE buildings
                SET code = ?, name = ?, address = ?, note = ?
                WHERE id = ?
                """,
                (code, name, address, note, building_id),
            )
            connection.commit()
        return self.find_building_by_id(building_id)

    def delete_building(self, building_id: int) -> bool:
        return self._delete_by_id("buildings", building_id)

    def create_room_type(
        self,
        *,
        code: str,
        name: str,
        description: str | None,
    ) -> Row:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO room_types (code, name, description)
                VALUES (?, ?, ?)
                """,
                (code, name, description),
            )
            connection.commit()
            return self.find_room_type_by_id(cursor.lastrowid)

    def update_room_type(
        self,
        *,
        room_type_id: int,
        code: str,
        name: str,
        description: str | None,
    ) -> Row | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE room_types
                SET code = ?, name = ?, description = ?
                WHERE id = ?
                """,
                (code, name, description, room_type_id),
            )
            connection.commit()
        return self.find_room_type_by_id(room_type_id)

    def delete_room_type(self, room_type_id: int) -> bool:
        return self._delete_by_id("room_types", room_type_id)

    def create_device_type(
        self,
        *,
        code: str,
        name: str,
        description: str | None,
    ) -> Row:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO device_types (code, name, description)
                VALUES (?, ?, ?)
                """,
                (code, name, description),
            )
            connection.commit()
            return self.find_device_type_by_id(cursor.lastrowid)

    def update_device_type(
        self,
        *,
        device_type_id: int,
        code: str,
        name: str,
        description: str | None,
    ) -> Row | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE device_types
                SET code = ?, name = ?, description = ?
                WHERE id = ?
                """,
                (code, name, description, device_type_id),
            )
            connection.commit()
        return self.find_device_type_by_id(device_type_id)

    def delete_device_type(self, device_type_id: int) -> bool:
        return self._delete_by_id("device_types", device_type_id)

    def code_exists(self, table: str, code: str, exclude_id: int | None = None) -> bool:
        return self._value_exists(table, "code", code, exclude_id)

    def name_exists(self, table: str, name: str, exclude_id: int | None = None) -> bool:
        return self._value_exists(table, "name", name, exclude_id)

    def is_building_used(self, building_id: int) -> bool:
        row = fetch_one("SELECT 1 FROM classrooms WHERE building_id = ? LIMIT 1", (building_id,))
        return row is not None

    def is_room_type_used(self, room_type_id: int) -> bool:
        row = fetch_one("SELECT 1 FROM classrooms WHERE room_type_id = ? LIMIT 1", (room_type_id,))
        return row is not None

    def is_device_type_used(self, device_type_id: int) -> bool:
        row = fetch_one(
            "SELECT 1 FROM classroom_devices WHERE device_type_id = ? LIMIT 1",
            (device_type_id,),
        )
        return row is not None

    def _find_by_id(self, table: str, item_id: int) -> Row | None:
        self._ensure_known_table(table)
        return fetch_one(f"SELECT * FROM {table} WHERE id = ?", (item_id,))

    def _delete_by_id(self, table: str, item_id: int) -> bool:
        self._ensure_known_table(table)
        with database_connection() as connection:
            cursor = connection.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
            connection.commit()
            return cursor.rowcount > 0

    def _value_exists(
        self,
        table: str,
        column: str,
        value: str,
        exclude_id: int | None,
    ) -> bool:
        self._ensure_known_table(table)
        self._ensure_known_column(column)
        params: list[object] = [value]
        sql = f"SELECT 1 FROM {table} WHERE lower({column}) = lower(?)"
        if exclude_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_id)
        sql += " LIMIT 1"
        row = fetch_one(sql, params)
        return row is not None

    @staticmethod
    def _ensure_known_table(table: str) -> None:
        if table not in {"buildings", "room_types", "device_types"}:
            raise ValueError(f"Unsupported category table: {table}")

    @staticmethod
    def _ensure_known_column(column: str) -> None:
        if column not in {"code", "name"}:
            raise ValueError(f"Unsupported category column: {column}")

