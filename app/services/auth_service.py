"""Authentication service."""

from __future__ import annotations

import sqlite3

from app.models.user import User
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.user_repository import UserRepository
from app.utils.result import ServiceResult
from app.utils.security import hash_password, verify_password
from app.utils.validators import is_email, is_phone, is_required


class AuthService:
    def __init__(
        self,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def login(self, username: str, password: str) -> ServiceResult:
        errors = {}
        if not is_required(username):
            errors["username"] = "Tên đăng nhập không được để trống."
        if not is_required(password):
            errors["password"] = "Mật khẩu không được để trống."
        if errors:
            return ServiceResult.fail("Vui lòng nhập đầy đủ thông tin đăng nhập.", errors)

        auth_row = self.user_repository.find_auth_by_username(username.strip())
        if auth_row is None:
            return ServiceResult.fail("Tên đăng nhập hoặc mật khẩu không đúng.")

        if auth_row["status"] == "pending":
            return ServiceResult.fail("Tài khoản đang chờ quản trị viên duyệt.")
        if auth_row["status"] == "locked":
            return ServiceResult.fail("Tài khoản đã bị khóa.")
        if auth_row["status"] != "active":
            return ServiceResult.fail("Trạng thái tài khoản không hợp lệ.")

        if not verify_password(password, auth_row["password_hash"]):
            return ServiceResult.fail("Tên đăng nhập hoặc mật khẩu không đúng.")

        user = User.from_row(auth_row)
        self.log_repository.create(
            user_id=user.id,
            action="login",
            entity_type="users",
            entity_id=user.id,
            description="Đăng nhập hệ thống",
        )
        return ServiceResult.ok("Đăng nhập thành công.", user)

    def register_teacher(
        self,
        *,
        username: str,
        password: str,
        confirm_password: str,
        full_name: str,
        email: str,
        phone: str | None = None,
    ) -> ServiceResult:
        errors = self._validate_registration(
            username=username,
            password=password,
            confirm_password=confirm_password,
            full_name=full_name,
            email=email,
            phone=phone,
        )
        if errors:
            return ServiceResult.fail("Thông tin đăng ký chưa hợp lệ.", errors)

        role_id = self.user_repository.get_role_id_by_code("teacher")
        if role_id is None:
            return ServiceResult.fail("Không tìm thấy vai trò giảng viên trong hệ thống.")

        try:
            user = self.user_repository.create_user(
                role_id=role_id,
                username=username.strip(),
                password_hash=hash_password(password),
                full_name=full_name.strip(),
                email=email.strip(),
                phone=phone.strip() if phone else None,
                status="pending",
            )
        except sqlite3.IntegrityError:
            return ServiceResult.fail(
                "Tên đăng nhập hoặc email đã tồn tại.",
                {"account": "Tên đăng nhập hoặc email đã tồn tại."},
            )

        self.log_repository.create(
            user_id=user.id,
            action="register_teacher",
            entity_type="users",
            entity_id=user.id,
            description="Đăng ký tài khoản giảng viên",
        )
        return ServiceResult.ok("Đăng ký thành công. Tài khoản đang chờ duyệt.", user)

    def change_password(
        self,
        user_id: int,
        old_password: str,
        new_password: str,
    ) -> ServiceResult:
        user = self.user_repository.find_by_id(user_id)
        if user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản.")

        auth_row = self.user_repository.find_auth_by_username(user.username)
        if auth_row is None:
            return ServiceResult.fail("Không tìm thấy thông tin xác thực.")

        errors = {}
        if not is_required(old_password):
            errors["old_password"] = "Mật khẩu cũ không được để trống."
        if not is_required(new_password):
            errors["new_password"] = "Mật khẩu mới không được để trống."
        elif len(new_password) < 6:
            errors["new_password"] = "Mật khẩu mới phải có ít nhất 6 ký tự."
        if errors:
            return ServiceResult.fail("Thông tin đổi mật khẩu chưa hợp lệ.", errors)

        if not verify_password(old_password, auth_row["password_hash"]):
            return ServiceResult.fail(
                "Mật khẩu cũ không đúng.",
                {"old_password": "Mật khẩu cũ không đúng."},
            )

        self.user_repository.update_password(user_id, hash_password(new_password))
        self.log_repository.create(
            user_id=user_id,
            action="change_password",
            entity_type="users",
            entity_id=user_id,
            description="Đổi mật khẩu tài khoản",
        )
        return ServiceResult.ok("Đổi mật khẩu thành công.")

    def _validate_registration(
        self,
        *,
        username: str,
        password: str,
        confirm_password: str,
        full_name: str,
        email: str,
        phone: str | None,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}

        if not is_required(username):
            errors["username"] = "Tên đăng nhập không được để trống."
        elif self.user_repository.find_by_username(username.strip()):
            errors["username"] = "Tên đăng nhập đã tồn tại."

        if not is_required(full_name):
            errors["full_name"] = "Họ tên không được để trống."

        if not is_required(email):
            errors["email"] = "Email không được để trống."
        elif not is_email(email):
            errors["email"] = "Email không đúng định dạng."
        elif self.user_repository.find_by_email(email.strip()):
            errors["email"] = "Email đã tồn tại."

        if phone and not is_phone(phone):
            errors["phone"] = "Số điện thoại không đúng định dạng."

        if not is_required(password):
            errors["password"] = "Mật khẩu không được để trống."
        elif len(password) < 6:
            errors["password"] = "Mật khẩu phải có ít nhất 6 ký tự."

        if not is_required(confirm_password):
            errors["confirm_password"] = "Vui lòng nhập lại mật khẩu."
        elif password != confirm_password:
            errors["confirm_password"] = "Mật khẩu nhập lại không khớp."

        return errors

