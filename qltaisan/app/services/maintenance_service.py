"""Business logic for maintenance tickets."""

from __future__ import annotations

from app.models.maintenance_ticket import MaintenanceTicket
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.classroom_repository import ClassroomRepository
from app.repositories.maintenance_repository import MaintenanceRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import can_manage_maintenance, can_report_maintenance, can_view_all_maintenance, is_staff
from app.utils.result import ServiceResult
from app.utils.validators import is_positive_int, is_required


VALID_PRIORITIES = {"low", "medium", "high"}
VALID_TICKET_STATUSES = {"pending", "processing", "resolved", "cancelled"}


class MaintenanceService:
    def __init__(
        self,
        maintenance_repository: MaintenanceRepository | None = None,
        classroom_repository: ClassroomRepository | None = None,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.maintenance_repository = maintenance_repository or MaintenanceRepository()
        self.classroom_repository = classroom_repository or ClassroomRepository()
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def create_ticket(
        self,
        *,
        classroom_id: int,
        reported_by: int,
        title: str,
        description: str,
        priority: str = "medium",
    ) -> ServiceResult:
        reporter = self.user_repository.find_by_id(reported_by) if is_positive_int(reported_by) else None
        if reporter is None:
            return ServiceResult.fail("Không tìm thấy tài khoản báo sự cố.")
        if reporter.status != "active":
            return ServiceResult.fail("Tài khoản báo sự cố không hoạt động.")
        if not can_report_maintenance(reporter):
            return ServiceResult.fail("Bạn không có quyền báo sự cố phòng học.")

        errors = self._validate_ticket_payload(
            classroom_id=classroom_id,
            title=title,
            description=description,
            priority=priority,
        )
        if errors:
            return ServiceResult.fail("Thông tin sự cố chưa hợp lệ.", errors)

        ticket = self.maintenance_repository.create_ticket(
            classroom_id=int(classroom_id),
            reported_by=int(reported_by),
            title=title.strip(),
            description=description.strip(),
            priority=priority,
        )

        if priority == "high":
            self.classroom_repository.update_status(int(classroom_id), "maintenance")

        self._log(reported_by, "create_maintenance_ticket", ticket, f"Báo sự cố phòng {ticket.classroom_code}")
        return ServiceResult.ok("Báo sự cố thành công.", ticket)

    def get_all_tickets(self, current_user_id: int) -> ServiceResult:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        reporter_id = None if can_view_all_maintenance(current_user) else current_user.id
        return ServiceResult.ok(
            "Lấy danh sách sự cố thành công.",
            self.maintenance_repository.get_all(reported_by=reporter_id),
        )

    def get_tickets_by_classroom(self, current_user_id: int, classroom_id: int) -> ServiceResult:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if not is_positive_int(classroom_id):
            return ServiceResult.fail("Phòng học không hợp lệ.", {"classroom_id": "Phòng học không hợp lệ."})
        if self.classroom_repository.find_by_id(int(classroom_id)) is None:
            return ServiceResult.fail("Không tìm thấy phòng học.")

        reporter_id = None if can_view_all_maintenance(current_user) else current_user.id
        return ServiceResult.ok(
            "Lấy danh sách sự cố theo phòng thành công.",
            self.maintenance_repository.get_by_classroom(int(classroom_id), reported_by=reporter_id),
        )

    def get_tickets_by_status(self, current_user_id: int, status: str) -> ServiceResult:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if status not in VALID_TICKET_STATUSES:
            return ServiceResult.fail("Trạng thái sự cố không hợp lệ.", {"status": "Trạng thái không hợp lệ."})

        reporter_id = None if can_view_all_maintenance(current_user) else current_user.id
        return ServiceResult.ok(
            "Lấy danh sách sự cố theo trạng thái thành công.",
            self.maintenance_repository.get_by_status(status, reported_by=reporter_id),
        )

    def get_tickets_by_priority(self, current_user_id: int, priority: str) -> ServiceResult:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if priority not in VALID_PRIORITIES:
            return ServiceResult.fail("Mức độ sự cố không hợp lệ.", {"priority": "Mức độ không hợp lệ."})

        reporter_id = None if can_view_all_maintenance(current_user) else current_user.id
        return ServiceResult.ok(
            "Lấy danh sách sự cố theo mức độ thành công.",
            self.maintenance_repository.get_by_priority(priority, reported_by=reporter_id),
        )

    def get_my_reported_tickets(self, user_id: int) -> ServiceResult:
        if not is_positive_int(user_id):
            return ServiceResult.fail("Người dùng không hợp lệ.", {"user_id": "Người dùng không hợp lệ."})
        if self.user_repository.find_by_id(int(user_id)) is None:
            return ServiceResult.fail("Không tìm thấy người dùng.")
        return ServiceResult.ok(
            "Lấy danh sách sự cố đã báo thành công.",
            self.maintenance_repository.get_by_reporter(int(user_id)),
        )

    def assign_ticket(
        self,
        current_user_id: int,
        ticket_id: int,
        assigned_to: int,
    ) -> ServiceResult:
        permission = self._require_maintenance_manager(current_user_id)
        if permission:
            return permission
        if not is_positive_int(ticket_id):
            return ServiceResult.fail("Sự cố không hợp lệ.", {"ticket_id": "Sự cố không hợp lệ."})
        if not is_positive_int(assigned_to):
            return ServiceResult.fail("Người xử lý không hợp lệ.", {"assigned_to": "Người xử lý không hợp lệ."})

        ticket = self.maintenance_repository.find_by_id(int(ticket_id))
        if ticket is None:
            return ServiceResult.fail("Không tìm thấy sự cố.")
        if ticket.status in {"resolved", "cancelled"}:
            return ServiceResult.fail("Không thể phân công sự cố đã kết thúc hoặc đã hủy.")

        assignee = self.user_repository.find_by_id(int(assigned_to))
        if assignee is None:
            return ServiceResult.fail("Không tìm thấy người xử lý.")
        if not is_staff(assignee):
            return ServiceResult.fail("Người được phân công phải là nhân viên đang hoạt động.")

        assigned = self.maintenance_repository.assign_ticket(int(ticket_id), int(assigned_to))
        self._log(current_user_id, "assign_maintenance_ticket", assigned, f"Phân công xử lý sự cố phòng {assigned.classroom_code}")
        return ServiceResult.ok("Phân công xử lý sự cố thành công.", assigned)

    def update_status(
        self,
        current_user_id: int,
        ticket_id: int,
        status: str,
        resolution_note: str | None = None,
    ) -> ServiceResult:
        permission = self._require_maintenance_manager(current_user_id)
        if permission:
            return permission
        if not is_positive_int(ticket_id):
            return ServiceResult.fail("Sự cố không hợp lệ.", {"ticket_id": "Sự cố không hợp lệ."})
        if status not in VALID_TICKET_STATUSES:
            return ServiceResult.fail("Trạng thái sự cố không hợp lệ.", {"status": "Trạng thái không hợp lệ."})
        if status == "resolved" and not is_required(resolution_note):
            return ServiceResult.fail(
                "Ghi chú xử lý không được để trống khi hoàn tất sự cố.",
                {"resolution_note": "Ghi chú xử lý không được để trống."},
            )

        ticket = self.maintenance_repository.find_by_id(int(ticket_id))
        if ticket is None:
            return ServiceResult.fail("Không tìm thấy sự cố.")

        updated = self.maintenance_repository.update_status(
            ticket_id=int(ticket_id),
            status=status,
            resolution_note=self._clean_optional(resolution_note),
        )

        if ticket.priority == "high" and status in {"resolved", "cancelled"}:
            has_open_high = self.maintenance_repository.has_open_high_priority_ticket(
                ticket.classroom_id,
                exclude_ticket_id=ticket.id,
            )
            classroom = self.classroom_repository.find_by_id(ticket.classroom_id)
            if not has_open_high and classroom and classroom.status == "maintenance":
                self.classroom_repository.update_status(ticket.classroom_id, "available")

        self._log(current_user_id, "update_maintenance_status", updated, f"Cập nhật trạng thái sự cố phòng {updated.classroom_code}")
        return ServiceResult.ok("Cập nhật trạng thái sự cố thành công.", updated)

    def _validate_ticket_payload(
        self,
        *,
        classroom_id: int,
        title: str,
        description: str,
        priority: str,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        if not is_positive_int(classroom_id):
            errors["classroom_id"] = "Phòng học không hợp lệ."
        elif self.classroom_repository.find_by_id(int(classroom_id)) is None:
            errors["classroom_id"] = "Không tìm thấy phòng học."
        if not is_required(title):
            errors["title"] = "Tiêu đề sự cố không được để trống."
        if not is_required(description):
            errors["description"] = "Mô tả sự cố không được để trống."
        if priority not in VALID_PRIORITIES:
            errors["priority"] = "Mức độ sự cố không hợp lệ."
        return errors

    def _require_maintenance_manager(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not can_manage_maintenance(current_user):
            return ServiceResult.fail("Bạn không có quyền quản lý sự cố phòng học.")
        return None

    def _log(
        self,
        current_user_id: int,
        action: str,
        ticket: MaintenanceTicket,
        description: str,
    ) -> None:
        self.log_repository.create(
            user_id=current_user_id,
            action=action,
            entity_type="maintenance_tickets",
            entity_id=ticket.id,
            description=description,
        )

    @staticmethod
    def _clean_optional(value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None
