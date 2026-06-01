"""Test helpers for backend service tests."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from app.database import connection, initializer
from app.database.initializer import initialize_database
from app.repositories.academic_term_repository import AcademicTermRepository
from app.repositories.classroom_repository import ClassroomRepository
from app.repositories.user_repository import UserRepository


class BackendTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        db_dir = Path(self._temp_dir.name)
        db_path = db_dir / "test_classroom_manager.sqlite"

        connection.DATABASE_DIR = db_dir
        connection.DATABASE_PATH = db_path
        initializer.DATABASE_PATH = db_path

        initialize_database()

        self.users = UserRepository()
        self.terms = AcademicTermRepository()
        self.classrooms = ClassroomRepository()
        self.admin = self.users.find_by_username("admin")
        self.staff = self.users.find_by_username("lan.pham")
        self.teacher = self.users.find_by_username("son.le")
        self.other_teacher = self.users.find_by_username("mai.do")
        self.active_term = self.terms.find_by_code("HK2-2025-2026")

    def tearDown(self) -> None:
        self._temp_dir.cleanup()

    def classroom(self, code: str):
        classroom = self.classrooms.find_by_code(code)
        self.assertIsNotNone(classroom, f"Missing classroom {code}")
        return classroom

