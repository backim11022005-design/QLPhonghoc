"""Tests for authentication backend."""

from app.services.auth_service import AuthService

from tests.helpers import BackendTestCase


class AuthServiceTest(BackendTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.service = AuthService()

    def test_login_admin_with_correct_password(self) -> None:
        result = self.service.login("admin", "admin123")

        self.assertTrue(result.success)
        self.assertEqual(result.data.username, "admin")
        self.assertEqual(result.data.role_code, "admin")

    def test_login_with_wrong_password_fails(self) -> None:
        result = self.service.login("admin", "wrong-password")

        self.assertFalse(result.success)
        self.assertIsNone(result.data)

    def test_register_duplicate_username_fails(self) -> None:
        result = self.service.register_teacher(
            username="admin",
            password="teacher123",
            confirm_password="teacher123",
            full_name="Nguyễn Hoàng Nam",
            email="nam.nguyen@truonghoc.edu.vn",
            phone="0901234567",
        )

        self.assertFalse(result.success)
        self.assertIn("username", result.errors)

