"""Repository for academic terms."""

from __future__ import annotations

from app.database.connection import database_connection, fetch_all, fetch_one
from app.models.academic_term import AcademicTerm


TERM_SELECT = """
    SELECT id, code, name, school_year, start_date, end_date, status
    FROM academic_terms
"""


class AcademicTermRepository:
    def find_by_id(self, term_id: int) -> AcademicTerm | None:
        row = fetch_one(f"{TERM_SELECT} WHERE id = ?", (term_id,))
        return AcademicTerm.from_row(row) if row else None

    def find_by_code(self, code: str) -> AcademicTerm | None:
        row = fetch_one(
            f"{TERM_SELECT} WHERE lower(code) = lower(?)",
            (code,),
        )
        return AcademicTerm.from_row(row) if row else None

    def get_active_term(self) -> AcademicTerm | None:
        row = fetch_one(f"{TERM_SELECT} WHERE status = 'active' LIMIT 1")
        return AcademicTerm.from_row(row) if row else None

    def get_all_terms(self) -> list[AcademicTerm]:
        rows = fetch_all(f"{TERM_SELECT} ORDER BY start_date DESC")
        return [AcademicTerm.from_row(row) for row in rows]

    def create(
        self,
        *,
        code: str,
        name: str,
        school_year: str,
        start_date: str,
        end_date: str,
        status: str,
    ) -> AcademicTerm:
        with database_connection() as connection:
            if status == "active":
                self._deactivate_open_terms(connection)
            cursor = connection.execute(
                """
                INSERT INTO academic_terms (
                    code, name, school_year, start_date, end_date, status
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (code, name, school_year, start_date, end_date, status),
            )
            connection.commit()
            term_id = cursor.lastrowid

        term = self.find_by_id(term_id)
        if term is None:
            raise RuntimeError("Cannot load academic term after insert")
        return term

    def update(
        self,
        *,
        term_id: int,
        code: str,
        name: str,
        school_year: str,
        start_date: str,
        end_date: str,
        status: str,
    ) -> AcademicTerm | None:
        with database_connection() as connection:
            if status == "active":
                self._deactivate_open_terms(connection, exclude_id=term_id)
            connection.execute(
                """
                UPDATE academic_terms
                SET
                    code = ?,
                    name = ?,
                    school_year = ?,
                    start_date = ?,
                    end_date = ?,
                    status = ?
                WHERE id = ?
                """,
                (code, name, school_year, start_date, end_date, status, term_id),
            )
            connection.commit()
        return self.find_by_id(term_id)

    def close_term(self, term_id: int) -> AcademicTerm | None:
        with database_connection() as connection:
            connection.execute(
                "UPDATE academic_terms SET status = 'closed' WHERE id = ?",
                (term_id,),
            )
            connection.commit()
        return self.find_by_id(term_id)

    def set_active_term(self, term_id: int) -> AcademicTerm | None:
        with database_connection() as connection:
            self._deactivate_open_terms(connection, exclude_id=term_id)
            connection.execute(
                """
                UPDATE academic_terms
                SET status = 'active'
                WHERE id = ? AND status <> 'closed'
                """,
                (term_id,),
            )
            connection.commit()
        return self.find_by_id(term_id)

    def delete_term(self, term_id: int) -> bool:
        with database_connection() as connection:
            cursor = connection.execute(
                "DELETE FROM academic_terms WHERE id = ?",
                (term_id,),
            )
            connection.commit()
            return cursor.rowcount > 0

    def code_exists(self, code: str, exclude_id: int | None = None) -> bool:
        params: list[object] = [code]
        sql = "SELECT 1 FROM academic_terms WHERE lower(code) = lower(?)"
        if exclude_id is not None:
            sql += " AND id <> ?"
            params.append(exclude_id)
        sql += " LIMIT 1"
        return fetch_one(sql, params) is not None

    def has_schedule_or_booking(self, term_id: int) -> bool:
        schedule = fetch_one(
            "SELECT 1 FROM schedules WHERE academic_term_id = ? LIMIT 1",
            (term_id,),
        )
        if schedule is not None:
            return True

        booking = fetch_one(
            "SELECT 1 FROM booking_requests WHERE academic_term_id = ? LIMIT 1",
            (term_id,),
        )
        return booking is not None

    @staticmethod
    def _deactivate_open_terms(connection, exclude_id: int | None = None) -> None:
        if exclude_id is None:
            connection.execute(
                """
                UPDATE academic_terms
                SET status = 'inactive'
                WHERE status = 'active'
                """
            )
            return

        connection.execute(
            """
            UPDATE academic_terms
            SET status = 'inactive'
            WHERE status = 'active' AND id <> ?
            """,
            (exclude_id,),
        )

