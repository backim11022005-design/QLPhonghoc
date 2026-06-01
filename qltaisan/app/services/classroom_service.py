"""Business logic for classroom management."""

from __future__ import annotations

import sqlite3

from app.models.classroom import Classroom
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.classroom_repository import ClassroomRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import can_manage_classrooms
from app.utils.result import ServiceResult
from app.utils.validators import is_positive_int, is_required


VALID_CLASSROOM_STATUSES = {"available", "in_use", "maintenance", "disabled"}
class ClassroomService:
    def __init__(
        self,
        repository: ClassroomRepository | None = None,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.repository = repository or ClassroomRepository()
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def create_classroom(
        self,
        current_user_id: int,
        *,
        building_id: int,
        room_type_id: int,
        code: str,
        name: str,
        floor: int,
        capacity: int,
        status: str = "available",
        note: str | None = None,
    ) -> ServiceResult:
        permission = self._require_room_manager(current_user_id)
        if permission:
            return permission

        errors = self._validate_payload(
            building_id=building_id,
            room_type_id=room_type_id,
            code=code,
            name=name,
            floor=floor,
            capacity=capacity,
            status=status,
        )
        if is_required(code) and self.repository.find_by_code(code.strip()):
            errors["code"] = "Mã phòng đã tồn tại."
        if errors:
            return ServiceResult.fail("Thông tin phòng học chưa hợp lệ.", errors)

        try:
            classroom = self.repository.create(
                building_id=int(building_id),
                room_type_id=int(room_type_id),
                code=code.strip().upper(),
                name=name.strip(),
                floor=int(floor),
                capacity=int(capacity),
                status=status,
                note=note.strip() if note else None,
            )
        except sqlite3.IntegrityError:
            return ServiceResult.fail("Mã phòng đã tồn tại.", {"code": "Mã phòng đã tồn tại."})

        self._log(current_user_id, "create_classroom", classroom, f"Tạo phòng học {classroom.code}")
        return ServiceResult.ok("Tạo phòng học thành công.", classroom)

    def update_classroom(
        self,
        current_user_id: int,
        classroom_id: int,
        *,
        building_id: int,
        room_type_id: int,
        code: str,
        name: str,
        floor: int,
        capacity: int,
        status: str,
        note: str | None = None,
    ) -> ServiceResult:
        permission = self._require_room_manager(current_user_id)
        if permission:
            return permission

        classroom = self.repository.find_by_id(classroom_id)
        if classroom is None:
            return ServiceResult.fail("Không tìm thấy phòng học.")

        errors = self._validate_payload(
            building_id=building_id,
            room_type_id=room_type_id,
            code=code,
            name=name,
            floor=floor,
            capacity=capacity,
            status=status,
        )
        existing = self.repository.find_by_code(code.strip()) if is_required(code) else None
        if existing and existing.id != classroom_id:
            errors["code"] = "Mã phòng đã tồn tại."
        if errors:
            return ServiceResult.fail("Thông tin phòng học chưa hợp lệ.", errors)

        try:
            updated = self.repository.update(
                classroom_id=classroom_id,
                building_id=int(building_id),
                room_type_id=int(room_type_id),
                code=code.strip().upper(),
                name=name.strip(),
                floor=int(floor),
                capacity=int(capacity),
                status=status,
                note=note.strip() if note else None,
            )
        except sqlite3.IntegrityError:
            return ServiceResult.fail("Mã phòng đã tồn tại.", {"code": "Mã phòng đã tồn tại."})

        self._log(current_user_id, "update_classroom", classroom, f"Cập nhật phòng học {code.strip().upper()}")
        return ServiceResult.ok("Cập nhật phòng học thành công.", updated)

    def delete_classroom(self, current_user_id: int, classroom_id: int) -> ServiceResult:
        permission = self._require_room_manager(current_user_id)
        if permission:
            return permission

        classroom = self.repository.find_by_id(classroom_id)
        if classroom is None:
            return ServiceResult.fail("Không tìm thấy phòng học.")

        if self.repository.has_schedule_or_booking(classroom_id):
            disabled = self.repository.soft_delete(classroom_id)
            self._log(
                current_user_id,
                "disable_classroom",
                classroom,
                f"Vô hiệu hóa phòng học {classroom.code} vì đã có dữ liệu sử dụng",
            )
            return ServiceResult.ok(
                "Phòng đã có lịch hoặc yêu cầu mượn nên được chuyển sang trạng thái disabled.",
                disabled,
            )

        self.repository.delete(classroom_id)
        self._log(current_user_id, "delete_classroom", classroom, f"Xóa phòng học {classroom.code}")
        return ServiceResult.ok("Xóa phòng học thành công.")

    def get_by_id(self, classroom_id: int) -> ServiceResult:
        classroom = self.repository.find_by_id(classroom_id)
        if classroom is None:
            return ServiceResult.fail("Không tìm thấy phòng học.")
        return ServiceResult.ok("Lấy thông tin phòng học thành công.", classroom)

    def get_all(self) -> ServiceResult:
        return ServiceResult.ok("Lấy danh sách phòng học thành công.", self.repository.get_all())

    def search_classrooms(
        self,
        *,
        keyword: str | None = None,
        building_id: int | None = None,
        room_type_id: int | None = None,
        status: str | None = None,
        min_capacity: int | None = None,
    ) -> ServiceResult:
        errors = self._validate_search_filters(
            building_id=building_id,
            room_type_id=room_type_id,
            status=status,
            min_capacity=min_capacity,
        )
        if errors:
            return ServiceResult.fail("Điều kiện tìm kiếm chưa hợp lệ.", errors)

        classrooms = self.repository.search(
            keyword=keyword,
            building_id=int(building_id) if building_id is not None else None,
            room_type_id=int(room_type_id) if room_type_id is not None else None,
            status=status,
            min_capacity=int(min_capacity) if min_capacity is not None else None,
        )
        return ServiceResult.ok("Tìm kiếm phòng học thành công.", classrooms)

    def update_status(
        self,
        current_user_id: int,
        classroom_id: int,
        status: str,
    ) -> ServiceResult:
        permission = self._require_room_manager(current_user_id)
        if permission:
            return permission

        classroom = self.repository.find_by_id(classroom_id)
        if classroom is None:
            return ServiceResult.fail("Không tìm thấy phòng học.")
        if status not in VALID_CLASSROOM_STATUSES:
            return ServiceResult.fail("Trạng thái phòng không hợp lệ.", {"status": "Trạng thái phòng không hợp lệ."})

        updated = self.repository.update_status(classroom_id, status)
        self._log(
            current_user_id,
            "update_classroom_status",
            classroom,
            f"Cập nhật trạng thái phòng {classroom.code} thành {status}",
        )
        return ServiceResult.ok("Cập nhật trạng thái phòng thành công.", updated)

    def can_create_schedule(self, classroom_id: int) -> ServiceResult:
        classroom = self.repository.find_by_id(classroom_id)
        if classroom is None:
            return ServiceResult.fail("Không tìm thấy phòng học.")
        if classroom.status == "disabled":
            return ServiceResult.fail("Phòng học đã bị vô hiệu hóa, không thể đặt lịch.")
        if classroom.status == "maintenance":
            return ServiceResult.fail("Phòng học đang bảo trì, không thể đặt lịch.")
        return ServiceResult.ok("Phòng học có thể đặt lịch.", classroom)

    def _validate_payload(
        self,
        *,
        building_id: int,
        room_type_id: int,
        code: str,
        name: str,
        floor: int,
        capacity: int,
        status: str,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}

        if not is_positive_int(building_id):
            errors["building_id"] = "Khu nhà không hợp lệ."
        elif not self.repository.building_exists(int(building_id)):
            errors["building_id"] = "Khu nhà không tồn tại."

        if not is_positive_int(room_type_id):
            errors["room_type_id"] = "Loại phòng không hợp lệ."
        elif not self.repository.room_type_exists(int(room_type_id)):
            errors["room_type_id"] = "Loại phòng không tồn tại."

        if not is_required(code):
            errors["code"] = "Mã phòng không được để trống."
        if not is_required(name):
            errors["name"] = "Tên phòng không được để trống."

        if not self._is_non_negative_int(floor):
            errors["floor"] = "Tầng phải là số nguyên lớn hơn hoặc bằng 0."
        if not is_positive_int(capacity):
            errors["capacity"] = "Sức chứa phải là số nguyên lớn hơn 0."
        if status not in VALID_CLASSROOM_STATUSES:
            errors["status"] = "Trạng thái phòng không hợp lệ."

        return errors

    def _validate_search_filters(
        self,
        *,
        building_id: int | None,
        room_type_id: int | None,
        status: str | None,
        min_capacity: int | None,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}

        if building_id is not None and not is_positive_int(building_id):
            errors["building_id"] = "Khu nhà không hợp lệ."
        if room_type_id is not None and not is_positive_int(room_type_id):
            errors["room_type_id"] = "Loại phòng không hợp lệ."
        if status and status not in VALID_CLASSROOM_STATUSES:
            errors["status"] = "Trạng thái phòng không hợp lệ."
        if min_capacity is not None and not is_positive_int(min_capacity):
            errors["min_capacity"] = "Sức chứa tối thiểu phải lớn hơn 0."

        return errors

    def _require_room_manager(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not can_manage_classrooms(current_user):
            return ServiceResult.fail("Bạn không có quyền quản lý phòng học.")
        return None

    def _log(
        self,
        current_user_id: int,
        action: str,
        classroom: Classroom,
        description: str,
    ) -> None:
        self.log_repository.create(
            user_id=current_user_id,
            action=action,
            entity_type="classrooms",
            entity_id=classroom.id,
            description=description,
        )

    @staticmethod
    def _is_non_negative_int(value: object) -> bool:
        if isinstance(value, bool):
            return False
        try:
            converted = int(value)
            return converted >= 0 and str(value).strip() == str(converted)
        except (TypeError, ValueError, AttributeError):
            return False
