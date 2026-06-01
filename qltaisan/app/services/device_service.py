"""Business logic for classroom devices."""

from __future__ import annotations

import sqlite3

from app.models.device import ClassroomDevice
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.device_repository import DeviceRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import can_manage_devices
from app.utils.result import ServiceResult
from app.utils.validators import is_positive_int


VALID_DEVICE_CONDITIONS = {"good", "broken", "repairing", "lost"}
class DeviceService:
    def __init__(
        self,
        device_repository: DeviceRepository | None = None,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.device_repository = device_repository or DeviceRepository()
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def get_all_classroom_devices(self) -> ServiceResult:
        """Lấy toàn bộ thiết bị trong các phòng để hiển thị ở màn hình quản trị."""
        devices = self.device_repository.get_all_classroom_devices()
        return ServiceResult.ok("Lấy danh sách thiết bị trong phòng thành công.", devices)

    def get_devices_by_classroom(self, classroom_id: int) -> ServiceResult:
        if not is_positive_int(classroom_id):
            return ServiceResult.fail("Phòng học không hợp lệ.", {"classroom_id": "Phòng học không hợp lệ."})
        if not self.device_repository.classroom_exists(int(classroom_id)):
            return ServiceResult.fail("Không tìm thấy phòng học.")

        devices = self.device_repository.get_devices_by_classroom(int(classroom_id))
        return ServiceResult.ok("Lấy danh sách thiết bị trong phòng thành công.", devices)

    def add_device_to_classroom(
        self,
        current_user_id: int,
        *,
        classroom_id: int,
        device_type_id: int,
        quantity: int,
        condition_status: str = "good",
        note: str | None = None,
    ) -> ServiceResult:
        permission = self._require_device_manager(current_user_id)
        if permission:
            return permission

        errors = self._validate_device_payload(
            classroom_id=classroom_id,
            device_type_id=device_type_id,
            quantity=quantity,
            condition_status=condition_status,
            check_classroom=True,
            check_device_type=True,
        )
        if not errors:
            existing = self.device_repository.find_by_classroom_and_device_type(
                int(classroom_id),
                int(device_type_id),
            )
            if existing:
                errors["device_type_id"] = (
                    "Phòng đã có loại thiết bị này. Vui lòng cập nhật số lượng thay vì thêm mới."
                )
        if errors:
            return ServiceResult.fail("Thông tin thiết bị trong phòng chưa hợp lệ.", errors)

        try:
            classroom_device = self.device_repository.add_device_to_classroom(
                classroom_id=int(classroom_id),
                device_type_id=int(device_type_id),
                quantity=int(quantity),
                condition_status=condition_status,
                note=self._clean_optional(note),
            )
        except sqlite3.IntegrityError:
            return ServiceResult.fail(
                "Phòng đã có loại thiết bị này.",
                {"device_type_id": "Phòng đã có loại thiết bị này."},
            )

        self._log(
            current_user_id,
            "add_classroom_device",
            classroom_device,
            f"Thêm {classroom_device.device_type_name} vào phòng {classroom_device.classroom_code}",
        )
        return ServiceResult.ok("Thêm thiết bị vào phòng thành công.", classroom_device)

    def update_classroom_device(
        self,
        current_user_id: int,
        classroom_device_id: int,
        *,
        quantity: int,
        condition_status: str,
        note: str | None = None,
    ) -> ServiceResult:
        permission = self._require_device_manager(current_user_id)
        if permission:
            return permission

        if not is_positive_int(classroom_device_id):
            return ServiceResult.fail(
                "Thiết bị trong phòng không hợp lệ.",
                {"classroom_device_id": "Thiết bị trong phòng không hợp lệ."},
            )

        classroom_device = self.device_repository.find_by_id(int(classroom_device_id))
        if classroom_device is None:
            return ServiceResult.fail("Không tìm thấy thiết bị trong phòng.")

        errors = self._validate_update_payload(
            quantity=quantity,
            condition_status=condition_status,
        )
        if errors:
            return ServiceResult.fail("Thông tin thiết bị trong phòng chưa hợp lệ.", errors)

        updated = self.device_repository.update_classroom_device(
            classroom_device_id=int(classroom_device_id),
            quantity=int(quantity),
            condition_status=condition_status,
            note=self._clean_optional(note),
        )
        self._log(
            current_user_id,
            "update_classroom_device",
            classroom_device,
            f"Cập nhật {classroom_device.device_type_name} trong phòng {classroom_device.classroom_code}",
        )
        return ServiceResult.ok("Cập nhật thiết bị trong phòng thành công.", updated)

    def remove_device_from_classroom(
        self,
        current_user_id: int,
        classroom_device_id: int,
    ) -> ServiceResult:
        permission = self._require_device_manager(current_user_id)
        if permission:
            return permission

        if not is_positive_int(classroom_device_id):
            return ServiceResult.fail(
                "Thiết bị trong phòng không hợp lệ.",
                {"classroom_device_id": "Thiết bị trong phòng không hợp lệ."},
            )

        classroom_device = self.device_repository.find_by_id(int(classroom_device_id))
        if classroom_device is None:
            return ServiceResult.fail("Không tìm thấy thiết bị trong phòng.")

        self.device_repository.remove_classroom_device(int(classroom_device_id))
        self._log(
            current_user_id,
            "remove_classroom_device",
            classroom_device,
            f"Xóa {classroom_device.device_type_name} khỏi phòng {classroom_device.classroom_code}",
        )
        return ServiceResult.ok("Xóa thiết bị khỏi phòng thành công.")

    def find_classrooms_by_device(self, device_type_id: int) -> ServiceResult:
        if not is_positive_int(device_type_id):
            return ServiceResult.fail(
                "Loại thiết bị không hợp lệ.",
                {"device_type_id": "Loại thiết bị không hợp lệ."},
            )
        if not self.device_repository.device_type_exists(int(device_type_id)):
            return ServiceResult.fail("Không tìm thấy loại thiết bị.")

        classrooms = self.device_repository.find_classrooms_by_device(int(device_type_id))
        return ServiceResult.ok("Tìm phòng theo thiết bị thành công.", classrooms)

    def _validate_device_payload(
        self,
        *,
        classroom_id: int,
        device_type_id: int,
        quantity: int,
        condition_status: str,
        check_classroom: bool,
        check_device_type: bool,
    ) -> dict[str, str]:
        errors = self._validate_update_payload(
            quantity=quantity,
            condition_status=condition_status,
        )

        if not is_positive_int(classroom_id):
            errors["classroom_id"] = "Phòng học không hợp lệ."
        elif check_classroom and not self.device_repository.classroom_exists(int(classroom_id)):
            errors["classroom_id"] = "Không tìm thấy phòng học."

        if not is_positive_int(device_type_id):
            errors["device_type_id"] = "Loại thiết bị không hợp lệ."
        elif check_device_type and not self.device_repository.device_type_exists(int(device_type_id)):
            errors["device_type_id"] = "Không tìm thấy loại thiết bị."

        return errors

    def _validate_update_payload(
        self,
        *,
        quantity: int,
        condition_status: str,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}

        if not is_positive_int(quantity):
            errors["quantity"] = "Số lượng thiết bị phải là số nguyên lớn hơn 0."
        if condition_status not in VALID_DEVICE_CONDITIONS:
            errors["condition_status"] = "Tình trạng thiết bị không hợp lệ."

        return errors

    def _require_device_manager(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not can_manage_devices(current_user):
            return ServiceResult.fail("Bạn không có quyền quản lý thiết bị phòng học.")
        return None

    def _log(
        self,
        current_user_id: int,
        action: str,
        classroom_device: ClassroomDevice,
        description: str,
    ) -> None:
        self.log_repository.create(
            user_id=current_user_id,
            action=action,
            entity_type="classroom_devices",
            entity_id=classroom_device.id,
            description=description,
        )

    @staticmethod
    def _clean_optional(value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None
