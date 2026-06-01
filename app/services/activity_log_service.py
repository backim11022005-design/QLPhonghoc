"""Business logic for activity logs."""

from __future__ import annotations

from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import can_view_activity_logs
from app.utils.result import ServiceResult
from app.utils.validators import is_positive_int, is_required, is_valid_date


class ActivityLogService:
    def __init__(
        self,
        log_repository: ActivityLogRepository | None = None,
        user_repository: UserRepository | None = None,
    ) -> None:
        self.log_repository = log_repository or ActivityLogRepository()
        self.user_repository = user_repository or UserRepository()

    def log(
        self,
        *,
        user_id: int | None,
        action: str,
        entity_type: str,
        entity_id: int | None = None,
        description: str | None = None,
    ) -> ServiceResult:
        errors = self._validate_log_payload(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
        )
        if errors:
            return ServiceResult.fail("Thông tin log chưa hợp lệ.", errors)

        log_id = self.log_repository.create(
            user_id=int(user_id) if user_id is not None else None,
            action=action.strip(),
            entity_type=entity_type.strip(),
            entity_id=int(entity_id) if entity_id is not None else None,
            description=description.strip() if description else None,
        )
        return ServiceResult.ok("Ghi log thành công.", {"id": log_id})

    def get_logs(
        self,
        current_user_id: int,
        *,
        user_id: int | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        entity_id: int | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        limit: int = 100,
    ) -> ServiceResult:
        permission = self._require_log_viewer(current_user_id)
        if permission:
            return permission

        errors = self._validate_get_logs_filters(
            user_id=user_id,
            entity_id=entity_id,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
        )
        if errors:
            return ServiceResult.fail("Điều kiện tra cứu log chưa hợp lệ.", errors)

        logs = self.log_repository.get_logs(
            user_id=int(user_id) if user_id is not None else None,
            action=action.strip() if action else None,
            entity_type=entity_type.strip() if entity_type else None,
            entity_id=int(entity_id) if entity_id is not None else None,
            date_from=date_from.strip() if date_from else None,
            date_to=date_to.strip() if date_to else None,
            limit=int(limit),
        )
        return ServiceResult.ok("Tra cứu log thành công.", logs)

    def _validate_log_payload(
        self,
        *,
        user_id: int | None,
        action: str,
        entity_type: str,
        entity_id: int | None,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        if user_id is not None:
            if not is_positive_int(user_id):
                errors["user_id"] = "Người dùng không hợp lệ."
            elif self.user_repository.find_by_id(int(user_id)) is None:
                errors["user_id"] = "Không tìm thấy người dùng."
        if not is_required(action):
            errors["action"] = "Hành động không được để trống."
        if not is_required(entity_type):
            errors["entity_type"] = "Loại đối tượng không được để trống."
        if entity_id is not None and not is_positive_int(entity_id):
            errors["entity_id"] = "Mã đối tượng không hợp lệ."
        return errors

    def _validate_get_logs_filters(
        self,
        *,
        user_id: int | None,
        entity_id: int | None,
        date_from: str | None,
        date_to: str | None,
        limit: int,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        if user_id is not None:
            if not is_positive_int(user_id):
                errors["user_id"] = "Người dùng không hợp lệ."
            elif self.user_repository.find_by_id(int(user_id)) is None:
                errors["user_id"] = "Không tìm thấy người dùng."
        if entity_id is not None and not is_positive_int(entity_id):
            errors["entity_id"] = "Mã đối tượng không hợp lệ."
        if date_from and not is_valid_date(date_from):
            errors["date_from"] = "Ngày bắt đầu phải có định dạng YYYY-MM-DD."
        if date_to and not is_valid_date(date_to):
            errors["date_to"] = "Ngày kết thúc phải có định dạng YYYY-MM-DD."
        if not is_positive_int(limit):
            errors["limit"] = "Số lượng log phải lớn hơn 0."
        elif int(limit) > 500:
            errors["limit"] = "Chỉ được tra cứu tối đa 500 log mỗi lần."
        return errors

    def _require_log_viewer(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not can_view_activity_logs(current_user):
            return ServiceResult.fail("Bạn không có quyền xem nhật ký hoạt động.")
        return None
