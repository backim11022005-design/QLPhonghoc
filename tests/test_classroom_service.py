"""Tests for classroom backend."""

from app.services.classroom_service import ClassroomService

from tests.helpers import BackendTestCase


class ClassroomServiceTest(BackendTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = ClassroomService()

    def test_create_classroom_with_duplicate_code_fails(self) -> None:
        result = self.service.create_classroom(
            self.admin.id,
            building_id=1,
            room_type_id=1,
            code="A101",
            name="Phòng trùng mã",
            floor=1,
            capacity=50,
        )

        self.assertFalse(result.success)
        self.assertIn("code", result.errors)

