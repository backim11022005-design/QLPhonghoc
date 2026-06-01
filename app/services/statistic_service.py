"""Business logic for dashboard statistics."""

from __future__ import annotations

from app.repositories.statistic_repository import StatisticRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import can_view_statistics
from app.utils.result import ServiceResult


class StatisticService:
    def __init__(
        self,
        statistic_repository: StatisticRepository | None = None,
        user_repository: UserRepository | None = None,
    ) -> None:
        self.statistic_repository = statistic_repository or StatisticRepository()
        self.user_repository = user_repository or UserRepository()

    def get_dashboard_summary(self, current_user_id: int) -> ServiceResult:
        permission = self._require_statistic_viewer(current_user_id)
        if permission:
            return permission
        return ServiceResult.ok(
            "Lấy thống kê tổng quan thành công.",
            self.statistic_repository.get_dashboard_summary(),
        )

    def count_classrooms_by_status(self, current_user_id: int) -> ServiceResult:
        permission = self._require_statistic_viewer(current_user_id)
        if permission:
            return permission
        return ServiceResult.ok(
            "Thống kê phòng học theo trạng thái thành công.",
            self.statistic_repository.count_classrooms_by_status(),
        )

    def count_classrooms_by_building(self, current_user_id: int) -> ServiceResult:
        permission = self._require_statistic_viewer(current_user_id)
        if permission:
            return permission
        return ServiceResult.ok(
            "Thống kê phòng học theo khu nhà thành công.",
            self.statistic_repository.count_classrooms_by_building(),
        )

    def count_booking_requests_by_status(self, current_user_id: int) -> ServiceResult:
        permission = self._require_statistic_viewer(current_user_id)
        if permission:
            return permission
        return ServiceResult.ok(
            "Thống kê yêu cầu mượn phòng theo trạng thái thành công.",
            self.statistic_repository.count_booking_requests_by_status(),
        )

    def count_maintenance_by_status(self, current_user_id: int) -> ServiceResult:
        permission = self._require_statistic_viewer(current_user_id)
        if permission:
            return permission
        return ServiceResult.ok(
            "Thống kê sự cố theo trạng thái thành công.",
            self.statistic_repository.count_maintenance_by_status(),
        )

    def count_schedules_by_month(self, current_user_id: int, year: int) -> ServiceResult:
        permission = self._require_statistic_viewer(current_user_id)
        if permission:
            return permission
        if not self._is_valid_year(year):
            return ServiceResult.fail("Năm thống kê không hợp lệ.", {"year": "Năm phải nằm trong khoảng 2000-2100."})
        return ServiceResult.ok(
            "Thống kê lịch sử dụng phòng theo tháng thành công.",
            self.statistic_repository.count_schedules_by_month(int(year)),
        )

    def _require_statistic_viewer(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not can_view_statistics(current_user):
            return ServiceResult.fail("Bạn không có quyền xem thống kê tổng quan.")
        return None

    @staticmethod
    def _is_valid_year(year: int) -> bool:
        if isinstance(year, bool):
            return False
        try:
            converted = int(year)
        except (TypeError, ValueError):
            return False
        return 2000 <= converted <= 2100
