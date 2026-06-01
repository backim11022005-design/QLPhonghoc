"""Repository for user accounts."""

from __future__ import annotations

from sqlite3 import Row

from app.database.connection import database_connection, fetch_all, fetch_one
from app.models.user import User


USER_SELECT = """
    SELECT
        users.id,
        users.role_id,
        roles.code AS role_code,
        users.username,
        users.full_name,
        users.email,
        users.phone,
        users.status,
        users.created_at,
        users.updated_at
    FROM users
    JOIN roles ON roles.id = users.role_id
"""


class UserRepository:
    def find_by_id(self, user_id: int) -> User | None:
        row = fetch_one(f"{USER_SELECT} WHERE users.id = ?", (user_id,))
        return User.from_row(row) if row else None

    def find_by_username(self, username: str) -> User | None:
        row = fetch_one(
            f"{USER_SELECT} WHERE lower(users.username) = lower(?)",
            (username,),
        )
        return User.from_row(row) if row else None

    def find_by_email(self, email: str) -> User | None:
        row = fetch_one(
            f"{USER_SELECT} WHERE lower(users.email) = lower(?)",
            (email,),
        )
        return User.from_row(row) if row else None

    def find_auth_by_username(self, username: str) -> Row | None:
        return fetch_one(
            """
            SELECT
                users.id,
                users.role_id,
                roles.code AS role_code,
                users.username,
                users.password_hash,
                users.full_name,
                users.email,
                users.phone,
                users.status,
                users.created_at,
                users.updated_at
            FROM users
            JOIN roles ON roles.id = users.role_id
            WHERE lower(users.username) = lower(?)
            """,
            (username,),
        )

    def get_all(self) -> list[User]:
        rows = fetch_all(f"{USER_SELECT} ORDER BY users.id DESC")
        return [User.from_row(row) for row in rows]

    def search(
        self,
        *,
        keyword: str | None = None,
        role_code: str | None = None,
        status: str | None = None,
    ) -> list[User]:
        conditions: list[str] = []
        params: list[str] = []

        if keyword:
            keyword_pattern = f"%{keyword.strip()}%"
            conditions.append(
                """
                (
                    users.username LIKE ?
                    OR users.full_name LIKE ?
                    OR users.email LIKE ?
                    OR users.phone LIKE ?
                )
                """
            )
            params.extend([keyword_pattern] * 4)

        if role_code:
            conditions.append("roles.code = ?")
            params.append(role_code)

        if status:
            conditions.append("users.status = ?")
            params.append(status)

        where_sql = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = fetch_all(
            f"{USER_SELECT}{where_sql} ORDER BY users.id DESC",
            params,
        )
        return [User.from_row(row) for row in rows]

    def create_user(
        self,
        *,
        role_id: int,
        username: str,
        password_hash: str,
        full_name: str,
        email: str | None,
        phone: str | None,
        status: str,
    ) -> User:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO users (
                    role_id, username, password_hash, full_name,
                    email, phone, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    role_id,
                    username,
                    password_hash,
                    full_name,
                    email,
                    phone,
                    status,
                ),
            )
            connection.commit()
            user_id = cursor.lastrowid

        user = self.find_by_id(user_id)
        if user is None:
            raise RuntimeError("Cannot load user after insert")
        return user

    def update_user(
        self,
        *,
        user_id: int,
        full_name: str,
        email: str | None,
        phone: str | None,
    ) -> User | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE users
                SET full_name = ?, email = ?, phone = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (full_name, email, phone, user_id),
            )
            connection.commit()
        return self.find_by_id(user_id)

    def update_password(self, user_id: int, password_hash: str) -> bool:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE users
                SET password_hash = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (password_hash, user_id),
            )
            connection.commit()
            return cursor.rowcount > 0

    def update_status(self, user_id: int, status: str) -> bool:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE users
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (status, user_id),
            )
            connection.commit()
            return cursor.rowcount > 0

    def change_role(self, user_id: int, role_id: int) -> bool:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE users
                SET role_id = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (role_id, user_id),
            )
            connection.commit()
            return cursor.rowcount > 0

    def get_role_id_by_code(self, code: str) -> int | None:
        row = fetch_one("SELECT id FROM roles WHERE code = ?", (code,))
        return int(row["id"]) if row else None

    def role_exists(self, role_id: int) -> bool:
        row = fetch_one("SELECT 1 FROM roles WHERE id = ?", (role_id,))
        return row is not None
