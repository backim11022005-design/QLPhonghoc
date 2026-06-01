"""User management service."""

from __future__ import annotations

import sqlite3

from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import can_manage_users
from app.utils.result import ServiceResult
from app.utils.security import hash_password
from app.utils.validators import is_email, is_phone, is_required


VALID_USER_STATUSES = {"pending", "active", "locked"}
DEFAULT_RESET_PASSWORD = "Aa123456"


class UserService:
    def __init__(
        self,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def get_all_users(self, current_user_id: int) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        return ServiceResult.ok("Lấy danh sách tài khoản thành công.", self.user_repository.get_all())

    def search_users(
        self,
        current_user_id: int,
        *,
        keyword: str | None = None,
        role_code: str | None = None,
        status: str | None = None,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission

        if status and status not in VALID_USER_STATUSES:
            return ServiceResult.fail("Trạng thái tài khoản không hợp lệ.", {"status": "Trạng thái không hợp lệ."})

        users = self.user_repository.search(
            keyword=keyword,
            role_code=role_code,
            status=status,
        )
        return ServiceResult.ok("Tìm kiếm tài khoản thành công.", users)

    def create_user_by_admin(
        self,
        current_user_id: int,
        *,
        role_id: int,
        username: str,
        password: str,
        full_name: str,
        email: str | None = None,
        phone: str | None = None,
        status: str = "active",
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission

        errors = self._validate_user_payload(
            role_id=role_id,
            username=username,
            password=password,
            full_name=full_name,
            email=email,
            phone=phone,
            status=status,
            check_username=True,
            check_email=True,
        )
        if errors:
            return ServiceResult.fail("Thông tin tài khoản chưa hợp lệ.", errors)

        try:
            user = self.user_repository.create_user(
                role_id=role_id,
                username=username.strip(),
                password_hash=hash_password(password),
                full_name=full_name.strip(),
                email=email.strip() if email else None,
                phone=phone.strip() if phone else None,
                status=status,
            )
        except sqlite3.IntegrityError:
            return ServiceResult.fail(
                "Tên đăng nhập hoặc email đã tồn tại.",
                {"account": "Tên đăng nhập hoặc email đã tồn tại."},
            )

        self.log_repository.create(
            user_id=current_user_id,
            action="create_user",
            entity_type="users",
            entity_id=user.id,
            description=f"Tạo tài khoản {user.username}",
        )
        return ServiceResult.ok("Tạo tài khoản thành công.", user)

    def update_user(
        self,
        current_user_id: int,
        user_id: int,
        *,
        full_name: str,
        email: str | None = None,
        phone: str | None = None,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission

        user = self.user_repository.find_by_id(user_id)
        if user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản.")

        errors = self._validate_profile_payload(
            user_id=user_id,
            full_name=full_name,
            email=email,
            phone=phone,
        )
        if errors:
            return ServiceResult.fail("Thông tin tài khoản chưa hợp lệ.", errors)

        try:
            updated_user = self.user_repository.update_user(
                user_id=user_id,
                full_name=full_name.strip(),
                email=email.strip() if email else None,
                phone=phone.strip() if phone else None,
            )
        except sqlite3.IntegrityError:
            return ServiceResult.fail("Email đã tồn tại.", {"email": "Email đã tồn tại."})

        self.log_repository.create(
            user_id=current_user_id,
            action="update_user",
            entity_type="users",
            entity_id=user_id,
            description=f"Cập nhật tài khoản {user.username}",
        )
        return ServiceResult.ok("Cập nhật tài khoản thành công.", updated_user)

    def change_user_role(
        self,
        current_user_id: int,
        user_id: int,
        role_id: int,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission

        user = self.user_repository.find_by_id(user_id)
        if user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản.")
        if not self.user_repository.role_exists(role_id):
            return ServiceResult.fail("Vai trò không tồn tại.", {"role_id": "Vai trò không tồn tại."})

        self.user_repository.change_role(user_id, role_id)
        self.log_repository.create(
            user_id=current_user_id,
            action="change_user_role",
            entity_type="users",
            entity_id=user_id,
            description=f"Đổi vai trò tài khoản {user.username}",
        )
        return ServiceResult.ok("Đổi vai trò tài khoản thành công.", self.user_repository.find_by_id(user_id))

    def lock_user(self, current_user_id: int, user_id: int) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if current_user_id == user_id:
            return ServiceResult.fail("Quản trị viên không thể tự khóa tài khoản của mình.")
        return self._change_status(current_user_id, user_id, "locked", "lock_user", "Khóa tài khoản thành công.")

    def unlock_user(self, current_user_id: int, user_id: int) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        return self._change_status(current_user_id, user_id, "active", "unlock_user", "Mở khóa tài khoản thành công.")

    def approve_user(self, current_user_id: int, user_id: int) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        return self._change_status(current_user_id, user_id, "active", "approve_user", "Duyệt tài khoản thành công.")

    def reset_password_to_default(self, current_user_id: int, user_id: int) -> ServiceResult:
        """Reset mật khẩu tài khoản về mật khẩu mặc định, luôn lưu dưới dạng hash."""
        permission = self._require_admin(current_user_id)
        if permission:
            return permission

        user = self.user_repository.find_by_id(user_id)
        if user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản.")

        self.user_repository.update_password(user_id, hash_password(DEFAULT_RESET_PASSWORD))
        self.log_repository.create(
            user_id=current_user_id,
            action="reset_user_password",
            entity_type="users",
            entity_id=user_id,
            description=f"Reset mật khẩu tài khoản {user.username} về mặc định",
        )
        return ServiceResult.ok(
            f"Reset mật khẩu thành công. Mật khẩu mặc định: {DEFAULT_RESET_PASSWORD}",
            self.user_repository.find_by_id(user_id),
        )

    def _change_status(
        self,
        current_user_id: int,
        user_id: int,
        status: str,
        action: str,
        message: str,
    ) -> ServiceResult:
        user = self.user_repository.find_by_id(user_id)
        if user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản.")

        self.user_repository.update_status(user_id, status)
        self.log_repository.create(
            user_id=current_user_id,
            action=action,
            entity_type="users",
            entity_id=user_id,
            description=f"{message} {user.username}",
        )
        return ServiceResult.ok(message, self.user_repository.find_by_id(user_id))

    def _require_admin(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not can_manage_users(current_user):
            return ServiceResult.fail("Bạn không có quyền quản lý tài khoản.")
        return None

    def _validate_user_payload(
        self,
        *,
        role_id: int,
        username: str,
        password: str,
        full_name: str,
        email: str | None,
        phone: str | None,
        status: str,
        check_username: bool,
        check_email: bool,
    ) -> dict[str, str]:
        errors = self._validate_profile_payload(
            user_id=None,
            full_name=full_name,
            email=email,
            phone=phone,
            check_email=check_email,
        )

        if not self.user_repository.role_exists(role_id):
            errors["role_id"] = "Vai trò không tồn tại."

        if not is_required(username):
            errors["username"] = "Tên đăng nhập không được để trống."
        elif check_username and self.user_repository.find_by_username(username.strip()):
            errors["username"] = "Tên đăng nhập đã tồn tại."

        if not is_required(password):
            errors["password"] = "Mật khẩu không được để trống."
        elif len(password) < 6:
            errors["password"] = "Mật khẩu phải có ít nhất 6 ký tự."

        if status not in VALID_USER_STATUSES:
            errors["status"] = "Trạng thái tài khoản không hợp lệ."

        return errors

    def _validate_profile_payload(
        self,
        *,
        user_id: int | None,
        full_name: str,
        email: str | None,
        phone: str | None,
        check_email: bool = True,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}

        if not is_required(full_name):
            errors["full_name"] = "Họ tên không được để trống."

        if email:
            if not is_email(email):
                errors["email"] = "Email không đúng định dạng."
            elif check_email:
                existing_user = self.user_repository.find_by_email(email.strip())
                if existing_user and existing_user.id != user_id:
                    errors["email"] = "Email đã tồn tại."

        if phone and not is_phone(phone):
            errors["phone"] = "Số điện thoại không đúng định dạng."

        return errors
