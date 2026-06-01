"""Repository for activity logs."""

from __future__ import annotations

from app.database.connection import database_connection, fetch_all
from app.models.activity_log import ActivityLog


ACTIVITY_LOG_SELECT = """
    SELECT
        activity_logs.id,
        activity_logs.user_id,
        users.username,
        users.full_name,
        activity_logs.action,
        activity_logs.entity_type,
        activity_logs.entity_id,
        activity_logs.description,
        activity_logs.created_at
    FROM activity_logs
    LEFT JOIN users ON users.id = activity_logs.user_id
"""


class ActivityLogRepository:
    def create(
        self,
        *,
        user_id: int | None,
        action: str,
        entity_type: str,
        entity_id: int | None = None,
        description: str | None = None,
    ) -> int:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO activity_logs (
                    user_id, action, entity_type, entity_id, description
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, action, entity_type, entity_id, description),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def get_logs(
        self,
        *,
        user_id: int | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        entity_id: int | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        limit: int = 100,
    ) -> list[ActivityLog]:
        conditions: list[str] = []
        params: list[object] = []

        if user_id is not None:
            conditions.append("activity_logs.user_id = ?")
            params.append(user_id)
        if action:
            conditions.append("activity_logs.action = ?")
            params.append(action)
        if entity_type:
            conditions.append("activity_logs.entity_type = ?")
            params.append(entity_type)
        if entity_id is not None:
            conditions.append("activity_logs.entity_id = ?")
            params.append(entity_id)
        if date_from:
            conditions.append("date(activity_logs.created_at) >= date(?)")
            params.append(date_from)
        if date_to:
            conditions.append("date(activity_logs.created_at) <= date(?)")
            params.append(date_to)

        where_sql = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)
        rows = fetch_all(
            f"""
            {ACTIVITY_LOG_SELECT}
            {where_sql}
            ORDER BY activity_logs.id DESC
            LIMIT ?
            """,
            params,
        )
        return [ActivityLog.from_row(row) for row in rows]
