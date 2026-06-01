"""Repository for maintenance tickets."""

from __future__ import annotations

from app.database.connection import database_connection, fetch_all, fetch_one
from app.models.maintenance_ticket import MaintenanceTicket


MAINTENANCE_SELECT = """
    SELECT
        maintenance_tickets.id,
        maintenance_tickets.classroom_id,
        classrooms.code AS classroom_code,
        classrooms.name AS classroom_name,
        maintenance_tickets.reported_by,
        reporter.username AS reported_by_username,
        reporter.full_name AS reported_by_full_name,
        maintenance_tickets.assigned_to,
        assignee.username AS assigned_to_username,
        assignee.full_name AS assigned_to_full_name,
        maintenance_tickets.title,
        maintenance_tickets.description,
        maintenance_tickets.priority,
        maintenance_tickets.status,
        maintenance_tickets.reported_at,
        maintenance_tickets.resolved_at,
        maintenance_tickets.resolution_note
    FROM maintenance_tickets
    JOIN classrooms ON classrooms.id = maintenance_tickets.classroom_id
    JOIN users AS reporter ON reporter.id = maintenance_tickets.reported_by
    LEFT JOIN users AS assignee ON assignee.id = maintenance_tickets.assigned_to
"""


class MaintenanceRepository:
    def find_by_id(self, ticket_id: int) -> MaintenanceTicket | None:
        row = fetch_one(f"{MAINTENANCE_SELECT} WHERE maintenance_tickets.id = ?", (ticket_id,))
        return MaintenanceTicket.from_row(row) if row else None

    def create_ticket(
        self,
        *,
        classroom_id: int,
        reported_by: int,
        title: str,
        description: str,
        priority: str,
    ) -> MaintenanceTicket:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO maintenance_tickets (
                    classroom_id, reported_by, title, description, priority, status
                )
                VALUES (?, ?, ?, ?, ?, 'pending')
                """,
                (classroom_id, reported_by, title, description, priority),
            )
            connection.commit()
            ticket_id = cursor.lastrowid

        ticket = self.find_by_id(ticket_id)
        if ticket is None:
            raise RuntimeError("Cannot load maintenance ticket after insert")
        return ticket

    def get_all(self, reported_by: int | None = None) -> list[MaintenanceTicket]:
        where_sql = ""
        params: tuple[object, ...] = ()
        if reported_by is not None:
            where_sql = " WHERE maintenance_tickets.reported_by = ?"
            params = (reported_by,)
        rows = fetch_all(
            f"{MAINTENANCE_SELECT}{where_sql} ORDER BY maintenance_tickets.id DESC",
            params,
        )
        return [MaintenanceTicket.from_row(row) for row in rows]

    def get_by_classroom(
        self,
        classroom_id: int,
        reported_by: int | None = None,
    ) -> list[MaintenanceTicket]:
        conditions = ["maintenance_tickets.classroom_id = ?"]
        params: list[object] = [classroom_id]
        if reported_by is not None:
            conditions.append("maintenance_tickets.reported_by = ?")
            params.append(reported_by)
        rows = fetch_all(
            f"""
            {MAINTENANCE_SELECT}
            WHERE {' AND '.join(conditions)}
            ORDER BY maintenance_tickets.id DESC
            """,
            params,
        )
        return [MaintenanceTicket.from_row(row) for row in rows]

    def get_by_status(
        self,
        status: str,
        reported_by: int | None = None,
    ) -> list[MaintenanceTicket]:
        conditions = ["maintenance_tickets.status = ?"]
        params: list[object] = [status]
        if reported_by is not None:
            conditions.append("maintenance_tickets.reported_by = ?")
            params.append(reported_by)
        rows = fetch_all(
            f"""
            {MAINTENANCE_SELECT}
            WHERE {' AND '.join(conditions)}
            ORDER BY maintenance_tickets.id DESC
            """,
            params,
        )
        return [MaintenanceTicket.from_row(row) for row in rows]

    def get_by_priority(
        self,
        priority: str,
        reported_by: int | None = None,
    ) -> list[MaintenanceTicket]:
        conditions = ["maintenance_tickets.priority = ?"]
        params: list[object] = [priority]
        if reported_by is not None:
            conditions.append("maintenance_tickets.reported_by = ?")
            params.append(reported_by)
        rows = fetch_all(
            f"""
            {MAINTENANCE_SELECT}
            WHERE {' AND '.join(conditions)}
            ORDER BY maintenance_tickets.id DESC
            """,
            params,
        )
        return [MaintenanceTicket.from_row(row) for row in rows]

    def get_by_reporter(self, user_id: int) -> list[MaintenanceTicket]:
        return self.get_all(reported_by=user_id)

    def assign_ticket(self, ticket_id: int, assigned_to: int) -> MaintenanceTicket | None:
        with database_connection() as connection:
            connection.execute(
                """
                UPDATE maintenance_tickets
                SET assigned_to = ?, status = 'processing'
                WHERE id = ?
                """,
                (assigned_to, ticket_id),
            )
            connection.commit()
        return self.find_by_id(ticket_id)

    def update_status(
        self,
        *,
        ticket_id: int,
        status: str,
        resolution_note: str | None,
    ) -> MaintenanceTicket | None:
        with database_connection() as connection:
            if status == "resolved":
                connection.execute(
                    """
                    UPDATE maintenance_tickets
                    SET status = ?,
                        resolved_at = CURRENT_TIMESTAMP,
                        resolution_note = ?
                    WHERE id = ?
                    """,
                    (status, resolution_note, ticket_id),
                )
            else:
                connection.execute(
                    """
                    UPDATE maintenance_tickets
                    SET status = ?,
                        resolved_at = NULL,
                        resolution_note = ?
                    WHERE id = ?
                    """,
                    (status, resolution_note, ticket_id),
                )
            connection.commit()
        return self.find_by_id(ticket_id)

    def has_open_high_priority_ticket(
        self,
        classroom_id: int,
        exclude_ticket_id: int | None = None,
    ) -> bool:
        params: list[object] = [classroom_id]
        sql = """
            SELECT 1
            FROM maintenance_tickets
            WHERE classroom_id = ?
              AND priority = 'high'
              AND status IN ('pending', 'processing')
        """
        if exclude_ticket_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_ticket_id)
        sql += " LIMIT 1"
        return fetch_one(sql, params) is not None
