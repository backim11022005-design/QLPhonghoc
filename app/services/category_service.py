"""Business logic for lookup/category data."""

from __future__ import annotations

import sqlite3
from sqlite3 import Row

from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import is_admin
from app.utils.result import ServiceResult
from app.utils.validators import is_positive_int, is_required


class CategoryService:
    def __init__(
        self,
        category_repository: CategoryRepository | None = None,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.category_repository = category_repository or CategoryRepository()
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def get_roles(self) -> ServiceResult:
        return ServiceResult.ok(
            "Lấy danh sách vai trò thành công.",
            self._rows_to_dicts(self.category_repository.get_roles()),
        )

    def get_buildings(self) -> ServiceResult:
        return ServiceResult.ok(
            "Lấy danh sách khu nhà thành công.",
            self._rows_to_dicts(self.category_repository.get_buildings()),
        )

    def get_room_types(self) -> ServiceResult:
        return ServiceResult.ok(
            "Lấy danh sách loại phòng thành công.",
            self._rows_to_dicts(self.category_repository.get_room_types()),
        )

    def get_device_types(self) -> ServiceResult:
        return ServiceResult.ok(
            "Lấy danh sách loại thiết bị thành công.",
            self._rows_to_dicts(self.category_repository.get_device_types()),
        )

    def get_academic_terms(self) -> ServiceResult:
        return ServiceResult.ok(
            "Lấy danh sách học kỳ thành công.",
            self._rows_to_dicts(self.category_repository.get_academic_terms()),
        )

    def create_building(
        self,
        current_user_id: int,
        *,
        code: str,
        name: str,
        address: str | None = None,
        note: str | None = None,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission

        errors = self._validate_code_name("buildings", code=code, name=name)
        if errors:
            return ServiceResult.fail("Thông tin khu nhà chưa hợp lệ.", errors)

        try:
            row = self.category_repository.create_building(
                code=code.strip().upper(),
                name=name.strip(),
                address=self._clean_optional(address),
                note=self._clean_optional(note),
            )
        except sqlite3.IntegrityError:
            return self._unique_error_result("khu nhà")

        self._log(current_user_id, "create_building", "buildings", row["id"], f"Tạo khu nhà {row['code']}")
        return ServiceResult.ok("Tạo khu nhà thành công.", dict(row))

    def update_building(
        self,
        current_user_id: int,
        building_id: int,
        *,
        code: str,
        name: str,
        address: str | None = None,
        note: str | None = None,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if not is_positive_int(building_id):
            return ServiceResult.fail("Khu nhà không hợp lệ.", {"building_id": "Khu nhà không hợp lệ."})

        current = self.category_repository.find_building_by_id(int(building_id))
        if current is None:
            return ServiceResult.fail("Không tìm thấy khu nhà.")

        errors = self._validate_code_name("buildings", code=code, name=name, exclude_id=int(building_id))
        if errors:
            return ServiceResult.fail("Thông tin khu nhà chưa hợp lệ.", errors)

        try:
            row = self.category_repository.update_building(
                building_id=int(building_id),
                code=code.strip().upper(),
                name=name.strip(),
                address=self._clean_optional(address),
                note=self._clean_optional(note),
            )
        except sqlite3.IntegrityError:
            return self._unique_error_result("khu nhà")

        self._log(current_user_id, "update_building", "buildings", int(building_id), f"Cập nhật khu nhà {code.strip().upper()}")
        return ServiceResult.ok("Cập nhật khu nhà thành công.", dict(row))

    def delete_building(self, current_user_id: int, building_id: int) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if not is_positive_int(building_id):
            return ServiceResult.fail("Khu nhà không hợp lệ.", {"building_id": "Khu nhà không hợp lệ."})

        row = self.category_repository.find_building_by_id(int(building_id))
        if row is None:
            return ServiceResult.fail("Không tìm thấy khu nhà.")
        if self.category_repository.is_building_used(int(building_id)):
            return ServiceResult.fail("Không thể xóa khu nhà đang được sử dụng bởi phòng học.")

        self.category_repository.delete_building(int(building_id))
        self._log(current_user_id, "delete_building", "buildings", int(building_id), f"Xóa khu nhà {row['code']}")
        return ServiceResult.ok("Xóa khu nhà thành công.")

    def create_room_type(
        self,
        current_user_id: int,
        *,
        code: str,
        name: str,
        description: str | None = None,
    ) -> ServiceResult:
        return self._create_simple_category(
            current_user_id,
            table="room_types",
            label="loại phòng",
            action="create_room_type",
            code=code,
            name=name,
            description=description,
            create_func=self.category_repository.create_room_type,
        )

    def update_room_type(
        self,
        current_user_id: int,
        room_type_id: int,
        *,
        code: str,
        name: str,
        description: str | None = None,
    ) -> ServiceResult:
        return self._update_simple_category(
            current_user_id,
            item_id=room_type_id,
            table="room_types",
            label="loại phòng",
            action="update_room_type",
            code=code,
            name=name,
            description=description,
            find_func=self.category_repository.find_room_type_by_id,
            update_func=self.category_repository.update_room_type,
            id_param="room_type_id",
        )

    def delete_room_type(self, current_user_id: int, room_type_id: int) -> ServiceResult:
        return self._delete_simple_category(
            current_user_id,
            item_id=room_type_id,
            id_field="room_type_id",
            label="loại phòng",
            action="delete_room_type",
            find_func=self.category_repository.find_room_type_by_id,
            is_used_func=self.category_repository.is_room_type_used,
            delete_func=self.category_repository.delete_room_type,
        )

    def create_device_type(
        self,
        current_user_id: int,
        *,
        code: str,
        name: str,
        description: str | None = None,
    ) -> ServiceResult:
        return self._create_simple_category(
            current_user_id,
            table="device_types",
            label="loại thiết bị",
            action="create_device_type",
            code=code,
            name=name,
            description=description,
            create_func=self.category_repository.create_device_type,
        )

    def update_device_type(
        self,
        current_user_id: int,
        device_type_id: int,
        *,
        code: str,
        name: str,
        description: str | None = None,
    ) -> ServiceResult:
        return self._update_simple_category(
            current_user_id,
            item_id=device_type_id,
            table="device_types",
            label="loại thiết bị",
            action="update_device_type",
            code=code,
            name=name,
            description=description,
            find_func=self.category_repository.find_device_type_by_id,
            update_func=self.category_repository.update_device_type,
            id_param="device_type_id",
        )

    def delete_device_type(self, current_user_id: int, device_type_id: int) -> ServiceResult:
        return self._delete_simple_category(
            current_user_id,
            item_id=device_type_id,
            id_field="device_type_id",
            label="loại thiết bị",
            action="delete_device_type",
            find_func=self.category_repository.find_device_type_by_id,
            is_used_func=self.category_repository.is_device_type_used,
            delete_func=self.category_repository.delete_device_type,
        )

    def _create_simple_category(
        self,
        current_user_id: int,
        *,
        table: str,
        label: str,
        action: str,
        code: str,
        name: str,
        description: str | None,
        create_func,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission

        errors = self._validate_code_name(table, code=code, name=name)
        if errors:
            return ServiceResult.fail(f"Thông tin {label} chưa hợp lệ.", errors)

        try:
            row = create_func(
                code=code.strip(),
                name=name.strip(),
                description=self._clean_optional(description),
            )
        except sqlite3.IntegrityError:
            return self._unique_error_result(label)

        self._log(current_user_id, action, table, row["id"], f"Tạo {label} {row['name']}")
        return ServiceResult.ok(f"Tạo {label} thành công.", dict(row))

    def _update_simple_category(
        self,
        current_user_id: int,
        *,
        item_id: int,
        table: str,
        label: str,
        action: str,
        code: str,
        name: str,
        description: str | None,
        find_func,
        update_func,
        id_param: str,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if not is_positive_int(item_id):
            return ServiceResult.fail(f"{label.capitalize()} không hợp lệ.", {id_param: f"{label.capitalize()} không hợp lệ."})

        current = find_func(int(item_id))
        if current is None:
            return ServiceResult.fail(f"Không tìm thấy {label}.")

        errors = self._validate_code_name(table, code=code, name=name, exclude_id=int(item_id))
        if errors:
            return ServiceResult.fail(f"Thông tin {label} chưa hợp lệ.", errors)

        try:
            row = update_func(
                **{
                    id_param: int(item_id),
                    "code": code.strip(),
                    "name": name.strip(),
                    "description": self._clean_optional(description),
                }
            )
        except sqlite3.IntegrityError:
            return self._unique_error_result(label)

        self._log(current_user_id, action, table, int(item_id), f"Cập nhật {label} {code.strip()}")
        return ServiceResult.ok(f"Cập nhật {label} thành công.", dict(row))

    def _delete_simple_category(
        self,
        current_user_id: int,
        *,
        item_id: int,
        id_field: str,
        label: str,
        action: str,
        find_func,
        is_used_func,
        delete_func,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if not is_positive_int(item_id):
            return ServiceResult.fail(f"{label.capitalize()} không hợp lệ.", {id_field: f"{label.capitalize()} không hợp lệ."})

        row = find_func(int(item_id))
        if row is None:
            return ServiceResult.fail(f"Không tìm thấy {label}.")
        if is_used_func(int(item_id)):
            return ServiceResult.fail(f"Không thể xóa {label} đang được sử dụng.")

        delete_func(int(item_id))
        self._log(current_user_id, action, "categories", int(item_id), f"Xóa {label} {row['code']}")
        return ServiceResult.ok(f"Xóa {label} thành công.")

    def _validate_code_name(
        self,
        table: str,
        *,
        code: str,
        name: str,
        exclude_id: int | None = None,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}

        if not is_required(code):
            errors["code"] = "Mã danh mục không được để trống."
        elif self.category_repository.code_exists(table, code.strip(), exclude_id):
            errors["code"] = "Mã danh mục đã tồn tại."

        if not is_required(name):
            errors["name"] = "Tên danh mục không được để trống."
        elif self.category_repository.name_exists(table, name.strip(), exclude_id):
            errors["name"] = "Tên danh mục đã tồn tại."

        return errors

    def _require_admin(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not is_admin(current_user):
            return ServiceResult.fail("Bạn không có quyền quản lý danh mục.")
        return None

    def _log(
        self,
        current_user_id: int,
        action: str,
        entity_type: str,
        entity_id: int,
        description: str,
    ) -> None:
        self.log_repository.create(
            user_id=current_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
        )

    @staticmethod
    def _rows_to_dicts(rows: list[Row]) -> list[dict]:
        return [dict(row) for row in rows]

    @staticmethod
    def _clean_optional(value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @staticmethod
    def _unique_error_result(label: str) -> ServiceResult:
        return ServiceResult.fail(
            f"Mã hoặc tên {label} đã tồn tại.",
            {"category": f"Mã hoặc tên {label} đã tồn tại."},
        )
