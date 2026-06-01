"""Business logic for classroom booking requests."""

from __future__ import annotations

from datetime import datetime
import sqlite3

from app.models.booking_request import BookingRequest
from app.repositories.academic_term_repository import AcademicTermRepository
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.booking_repository import BookingRepository
from app.repositories.classroom_repository import ClassroomRepository
from app.repositories.schedule_repository import ScheduleRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import can_approve_booking, can_create_booking, can_view_all_bookings
from app.utils.result import ServiceResult
from app.utils.validators import (
    is_positive_int,
    is_required,
    is_time_range_valid,
    is_valid_date,
    is_valid_time,
)


VALID_BOOKING_STATUSES = {"pending", "approved", "rejected", "cancelled"}
DATE_FORMAT = "%Y-%m-%d"


class BookingService:
    def __init__(
        self,
        booking_repository: BookingRepository | None = None,
        schedule_repository: ScheduleRepository | None = None,
        classroom_repository: ClassroomRepository | None = None,
        term_repository: AcademicTermRepository | None = None,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.booking_repository = booking_repository or BookingRepository()
        self.schedule_repository = schedule_repository or ScheduleRepository()
        self.classroom_repository = classroom_repository or ClassroomRepository()
        self.term_repository = term_repository or AcademicTermRepository()
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def create_request(
        self,
        *,
        academic_term_id: int,
        classroom_id: int,
        requested_by: int,
        purpose: str,
        booking_date: str,
        start_time: str,
        end_time: str,
    ) -> ServiceResult:
        user = self.user_repository.find_by_id(requested_by) if is_positive_int(requested_by) else None
        if user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản yêu cầu.")
        if user.status != "active":
            return ServiceResult.fail("Tài khoản yêu cầu không hoạt động.")
        if not can_create_booking(user):
            return ServiceResult.fail("Bạn không có quyền tạo yêu cầu mượn phòng.")

        errors = self._validate_request_payload(
            academic_term_id=academic_term_id,
            classroom_id=classroom_id,
            purpose=purpose,
            booking_date=booking_date,
            start_time=start_time,
            end_time=end_time,
        )
        if not errors:
            errors.update(
                self._validate_booking_business_rules(
                    academic_term_id=int(academic_term_id),
                    classroom_id=int(classroom_id),
                    booking_date=booking_date.strip(),
                    start_time=start_time.strip(),
                    end_time=end_time.strip(),
                )
            )
        if errors:
            return ServiceResult.fail("Thông tin yêu cầu mượn phòng chưa hợp lệ.", errors)

        try:
            request = self.booking_repository.create_request(
                academic_term_id=int(academic_term_id),
                classroom_id=int(classroom_id),
                requested_by=int(requested_by),
                purpose=purpose.strip(),
                booking_date=booking_date.strip(),
                start_time=start_time.strip(),
                end_time=end_time.strip(),
            )
        except sqlite3.IntegrityError as exc:
            return ServiceResult.fail("Yêu cầu mượn phòng bị trùng hoặc dữ liệu không hợp lệ.", {"booking": str(exc)})

        self._log(requested_by, "create_booking_request", request, f"Tạo yêu cầu mượn phòng {request.classroom_code}")
        return ServiceResult.ok("Tạo yêu cầu mượn phòng thành công.", request)

    def get_all_requests(self, current_user_id: int) -> ServiceResult:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if can_view_all_bookings(current_user):
            data = self.booking_repository.get_all()
        else:
            data = self.booking_repository.get_by_user(current_user_id)
        return ServiceResult.ok("Lấy danh sách yêu cầu mượn phòng thành công.", data)

    def get_requests_by_status(self, current_user_id: int, status: str) -> ServiceResult:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if status not in VALID_BOOKING_STATUSES:
            return ServiceResult.fail("Trạng thái yêu cầu không hợp lệ.", {"status": "Trạng thái không hợp lệ."})
        if can_view_all_bookings(current_user):
            data = self.booking_repository.get_by_status(status)
        else:
            data = self.booking_repository.get_by_user_and_status(current_user_id, status)
        return ServiceResult.ok("Lấy yêu cầu mượn phòng theo trạng thái thành công.", data)

    def get_requests_by_user(self, current_user_id: int, user_id: int) -> ServiceResult:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if not is_positive_int(user_id):
            return ServiceResult.fail("Người dùng không hợp lệ.", {"user_id": "Người dùng không hợp lệ."})
        if not can_view_all_bookings(current_user) and current_user.id != int(user_id):
            return ServiceResult.fail("Bạn chỉ được xem yêu cầu mượn phòng của chính mình.")
        if self.user_repository.find_by_id(int(user_id)) is None:
            return ServiceResult.fail("Không tìm thấy người dùng.")
        return ServiceResult.ok(
            "Lấy yêu cầu mượn phòng theo người dùng thành công.",
            self.booking_repository.get_by_user(int(user_id)),
        )

    def get_pending_requests(self, current_user_id: int) -> ServiceResult:
        return self.get_requests_by_status(current_user_id, "pending")

    def approve_request(self, request_id: int, approved_by: int) -> ServiceResult:
        permission = self._require_booking_manager(approved_by)
        if permission:
            return permission
        if not is_positive_int(request_id):
            return ServiceResult.fail("Yêu cầu mượn phòng không hợp lệ.", {"request_id": "Yêu cầu không hợp lệ."})

        request = self.booking_repository.find_by_id(int(request_id))
        if request is None:
            return ServiceResult.fail("Không tìm thấy yêu cầu mượn phòng.")
        if request.status != "pending":
            return ServiceResult.fail("Chỉ có thể duyệt yêu cầu đang chờ xử lý.")

        errors = self._validate_booking_business_rules(
            academic_term_id=request.academic_term_id,
            classroom_id=request.classroom_id,
            booking_date=request.booking_date,
            start_time=request.start_time,
            end_time=request.end_time,
            exclude_request_id=request.id,
        )
        if errors:
            return ServiceResult.fail("Không thể duyệt yêu cầu mượn phòng.", errors)

        try:
            self.booking_repository.approve_request_and_create_schedule(
                request_id=request.id,
                approved_by=int(approved_by),
                subject_name="Mượn phòng",
                teacher_name=request.requested_by_full_name,
                class_name="Theo yêu cầu",
            )
        except sqlite3.IntegrityError as exc:
            return ServiceResult.fail("Không thể duyệt vì lịch phòng bị trùng.", {"booking": str(exc)})

        approved = self.booking_repository.find_by_id(request.id)
        self._log(approved_by, "approve_booking_request", approved, f"Duyệt yêu cầu mượn phòng {approved.classroom_code}")
        return ServiceResult.ok("Duyệt yêu cầu mượn phòng thành công.", approved)

    def reject_request(self, request_id: int, approved_by: int, reason: str) -> ServiceResult:
        permission = self._require_booking_manager(approved_by)
        if permission:
            return permission
        if not is_positive_int(request_id):
            return ServiceResult.fail("Yêu cầu mượn phòng không hợp lệ.", {"request_id": "Yêu cầu không hợp lệ."})
        if not is_required(reason):
            return ServiceResult.fail("Lý do từ chối không được để trống.", {"reason": "Lý do từ chối không được để trống."})

        request = self.booking_repository.find_by_id(int(request_id))
        if request is None:
            return ServiceResult.fail("Không tìm thấy yêu cầu mượn phòng.")
        if request.status != "pending":
            return ServiceResult.fail("Chỉ có thể từ chối yêu cầu đang chờ xử lý.")

        rejected = self.booking_repository.reject_request(int(request_id), int(approved_by), reason.strip())
        self._log(approved_by, "reject_booking_request", rejected, f"Từ chối yêu cầu mượn phòng {rejected.classroom_code}")
        return ServiceResult.ok("Từ chối yêu cầu mượn phòng thành công.", rejected)

    def cancel_request(self, request_id: int, user_id: int) -> ServiceResult:
        if not is_positive_int(request_id):
            return ServiceResult.fail("Yêu cầu mượn phòng không hợp lệ.", {"request_id": "Yêu cầu không hợp lệ."})
        current_user = self.user_repository.find_by_id(user_id) if is_positive_int(user_id) else None
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")

        request = self.booking_repository.find_by_id(int(request_id))
        if request is None:
            return ServiceResult.fail("Không tìm thấy yêu cầu mượn phòng.")
        if request.status == "approved":
            return ServiceResult.fail("Không thể hủy yêu cầu đã được duyệt.")
        if request.status != "pending":
            return ServiceResult.fail("Chỉ có thể hủy yêu cầu đang chờ xử lý.")
        if not can_view_all_bookings(current_user) and request.requested_by != current_user.id:
            return ServiceResult.fail("Bạn không có quyền hủy yêu cầu mượn phòng này.")

        cancelled = self.booking_repository.cancel_request(int(request_id))
        self._log(user_id, "cancel_booking_request", cancelled, f"Hủy yêu cầu mượn phòng {cancelled.classroom_code}")
        return ServiceResult.ok("Hủy yêu cầu mượn phòng thành công.", cancelled)

    def _validate_request_payload(
        self,
        *,
        academic_term_id: int,
        classroom_id: int,
        purpose: str,
        booking_date: str,
        start_time: str,
        end_time: str,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        if not is_positive_int(academic_term_id):
            errors["academic_term_id"] = "Học kỳ không hợp lệ."
        elif self.term_repository.find_by_id(int(academic_term_id)) is None:
            errors["academic_term_id"] = "Không tìm thấy học kỳ."
        if not is_positive_int(classroom_id):
            errors["classroom_id"] = "Phòng học không hợp lệ."
        elif self.classroom_repository.find_by_id(int(classroom_id)) is None:
            errors["classroom_id"] = "Không tìm thấy phòng học."
        if not is_required(purpose):
            errors["purpose"] = "Mục đích mượn phòng không được để trống."
        if not is_valid_date(booking_date):
            errors["booking_date"] = "Ngày mượn phải có định dạng YYYY-MM-DD."
        if not is_valid_time(start_time):
            errors["start_time"] = "Giờ bắt đầu không hợp lệ."
        if not is_valid_time(end_time):
            errors["end_time"] = "Giờ kết thúc không hợp lệ."
        if is_valid_time(start_time) and is_valid_time(end_time) and not is_time_range_valid(start_time, end_time):
            errors["time_range"] = "Giờ bắt đầu phải nhỏ hơn giờ kết thúc."
        return errors

    def _validate_booking_business_rules(
        self,
        *,
        academic_term_id: int,
        classroom_id: int,
        booking_date: str,
        start_time: str,
        end_time: str,
        exclude_request_id: int | None = None,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        term = self.term_repository.find_by_id(academic_term_id)
        classroom = self.classroom_repository.find_by_id(classroom_id)

        if classroom.status == "maintenance":
            errors["classroom_id"] = "Phòng học đang bảo trì, không thể mượn."
        elif classroom.status == "disabled":
            errors["classroom_id"] = "Phòng học đã bị vô hiệu hóa, không thể mượn."

        booking_day = self._parse_date(booking_date)
        if not (self._parse_date(term.start_date) <= booking_day <= self._parse_date(term.end_date)):
            errors["booking_date"] = "Ngày mượn phải nằm trong khoảng thời gian của học kỳ."

        if self.schedule_repository.has_schedule_overlap(
            classroom_id=classroom_id,
            study_date=booking_date,
            start_time=start_time,
            end_time=end_time,
        ):
            errors["time_range"] = "Phòng đã có lịch trong khung giờ này."

        if self.booking_repository.has_active_request_overlap(
            classroom_id=classroom_id,
            booking_date=booking_date,
            start_time=start_time,
            end_time=end_time,
            exclude_request_id=exclude_request_id,
        ):
            errors["booking"] = "Phòng đã có yêu cầu mượn đang chờ hoặc đã duyệt trong khung giờ này."

        return errors

    def _require_booking_manager(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not can_approve_booking(current_user):
            return ServiceResult.fail("Bạn không có quyền duyệt yêu cầu mượn phòng.")
        return None

    def _log(
        self,
        current_user_id: int,
        action: str,
        request: BookingRequest,
        description: str,
    ) -> None:
        self.log_repository.create(
            user_id=current_user_id,
            action=action,
            entity_type="booking_requests",
            entity_id=request.id,
            description=description,
        )

    @staticmethod
    def _parse_date(value: str) -> datetime:
        return datetime.strptime(value.strip(), DATE_FORMAT)
