"""Repository for dashboard statistics."""

from __future__ import annotations

from app.database.connection import fetch_all, fetch_one


class StatisticRepository:
    def get_dashboard_summary(self) -> dict[str, int]:
        classroom_status = self._count_by_status("classrooms")
        pending_booking = fetch_one(
            "SELECT COUNT(*) AS total FROM booking_requests WHERE status = 'pending'"
        )["total"]
        pending_maintenance = fetch_one(
            "SELECT COUNT(*) AS total FROM maintenance_tickets WHERE status = 'pending'"
        )["total"]
        active_users = fetch_one(
            "SELECT COUNT(*) AS total FROM users WHERE status = 'active'"
        )["total"]

        return {
            "total_classrooms": sum(classroom_status.values()),
            "available_classrooms": classroom_status.get("available", 0),
            "in_use_classrooms": classroom_status.get("in_use", 0),
            "maintenance_classrooms": classroom_status.get("maintenance", 0),
            "disabled_classrooms": classroom_status.get("disabled", 0),
            "pending_booking_requests": pending_booking,
            "pending_maintenance_tickets": pending_maintenance,
            "active_users": active_users,
        }

    def count_classrooms_by_status(self) -> list[dict[str, int | str]]:
        return self._count_grouped(
            """
            SELECT status AS label, COUNT(*) AS total
            FROM classrooms
            GROUP BY status
            ORDER BY status
            """
        )

    def count_classrooms_by_building(self) -> list[dict[str, int | str]]:
        return self._count_grouped(
            """
            SELECT buildings.name AS label, COUNT(classrooms.id) AS total
            FROM buildings
            LEFT JOIN classrooms ON classrooms.building_id = buildings.id
            GROUP BY buildings.id, buildings.name
            ORDER BY buildings.code
            """
        )

    def count_booking_requests_by_status(self) -> list[dict[str, int | str]]:
        return self._count_grouped(
            """
            SELECT status AS label, COUNT(*) AS total
            FROM booking_requests
            GROUP BY status
            ORDER BY status
            """
        )

    def count_maintenance_by_status(self) -> list[dict[str, int | str]]:
        return self._count_grouped(
            """
            SELECT status AS label, COUNT(*) AS total
            FROM maintenance_tickets
            GROUP BY status
            ORDER BY status
            """
        )

    def count_schedules_by_month(self, year: int) -> list[dict[str, int]]:
        rows = fetch_all(
            """
            SELECT
                CAST(strftime('%m', study_date) AS INTEGER) AS month,
                COUNT(*) AS total
            FROM schedules
            WHERE strftime('%Y', study_date) = ?
              AND status = 'active'
            GROUP BY month
            ORDER BY month
            """,
            (str(year),),
        )
        counts = {row["month"]: row["total"] for row in rows}
        return [
            {"month": month, "total": counts.get(month, 0)}
            for month in range(1, 13)
        ]

    def _count_by_status(self, table: str) -> dict[str, int]:
        self._ensure_known_status_table(table)
        rows = fetch_all(
            f"""
            SELECT status, COUNT(*) AS total
            FROM {table}
            GROUP BY status
            """
        )
        return {row["status"]: row["total"] for row in rows}

    @staticmethod
    def _count_grouped(query: str) -> list[dict[str, int | str]]:
        rows = fetch_all(query)
        return [
            {"label": row["label"], "total": row["total"]}
            for row in rows
        ]

    @staticmethod
    def _ensure_known_status_table(table: str) -> None:
        if table not in {"classrooms", "booking_requests", "maintenance_tickets"}:
            raise ValueError(f"Unsupported statistic table: {table}")

