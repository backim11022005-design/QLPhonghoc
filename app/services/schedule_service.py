"""Business logic for classroom schedules."""

from __future__ import annotations

from datetime import datetime
import sqlite3

from app.models.schedule import Schedule
from app.repositories.academic_term_repository import AcademicTermRepository
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.classroom_repository import ClassroomRepository
from app.repositories.schedule_repository import ScheduleRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import can_manage_schedules, is_admin
from app.utils.result import ServiceResult
from app.utils.validators import (
    is_positive_int,
    is_required,
    is_time_range_valid,
    is_valid_date,
    is_valid_time,
)


DATE_FORMAT = "%Y-%m-%d"


class ScheduleService:
    def __init__(
        self,
        schedule_repository: ScheduleRepository | None = None,
        classroom_repository: ClassroomRepository | None = None,
        term_repository: AcademicTermRepository | None = None,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.schedule_repository = schedule_repository or ScheduleRepository()
        self.classroom_repository = classroom_repository or ClassroomRepository()
        self.term_repository = term_repository or AcademicTermRepository()
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def create_schedule(
        self,
        *,
        academic_term_id: int,
        classroom_id: int,
        created_by: int,
        subject_name: str,
        teacher_name: str,
        class_name: str,
        study_date: str,
        start_time: str,
        end_time: str,
        purpose: str | None = None,
    ) -> ServiceResult:
        permission = self._require_schedule_manager(created_by)
        if permission:
            return permission

        errors = self._validate_payload(
            academic_term_id=academic_term_id,
            classroom_id=classroom_id,
            subject_name=subject_name,
            teacher_name=teacher_name,
            class_name=class_name,
            study_date=study_date,
            start_time=start_time,
            end_time=end_time,
        )
        if not errors:
            errors.update(
                self._validate_business_rules(
                    academic_term_id=int(academic_term_id),
                    classroom_id=int(classroom_id),
                    study_date=study_date.strip(),
                    start_time=start_time.strip(),
                    end_time=end_time.strip(),
                )
            )
        if errors:
            return ServiceResult.fail("Thông tin lịch sử dụng phòng chưa hợp lệ.", errors)

        try:
            schedule = self.schedule_repository.create(
                academic_term_id=int(academic_term_id),
                classroom_id=int(classroom_id),
                created_by=int(created_by),
                subject_name=subject_name.strip(),
                teacher_name=teacher_name.strip(),
                class_name=class_name.strip(),
                study_date=study_date.strip(),
                start_time=start_time.strip(),
                end_time=end_time.strip(),
                purpose=self._clean_optional(purpose),
            )
        except sqlite3.IntegrityError as exc:
            return ServiceResult.fail("Lịch sử dụng phòng bị trùng hoặc dữ liệu không hợp lệ.", {"schedule": str(exc)})

        self._log(created_by, "create_schedule", schedule, f"Tạo lịch phòng {schedule.classroom_code}")
        return ServiceResult.ok("Tạo lịch sử dụng phòng thành công.", schedule)

    def update_schedule(
        self,
        current_user_id: int,
        schedule_id: int,
        *,
        academic_term_id: int,
        classroom_id: int,
        subject_name: str,
        teacher_name: str,
        class_name: str,
        study_date: str,
        start_time: str,
        end_time: str,
        purpose: str | None = None,
    ) -> ServiceResult:
        permission = self._require_schedule_manager(current_user_id)
        if permission:
            return permission
        if not is_positive_int(schedule_id):
            return ServiceResult.fail("Lịch sử dụng phòng không hợp lệ.", {"schedule_id": "Lịch không hợp lệ."})

        schedule = self.schedule_repository.find_by_id(int(schedule_id))
        if schedule is None:
            return ServiceResult.fail("Không tìm thấy lịch sử dụng phòng.")

        current_user = self.user_repository.find_by_id(current_user_id)
        if schedule.status == "cancelled" and not is_admin(current_user):
            return ServiceResult.fail("Chỉ quản trị viên được sửa lịch đã hủy.")

        errors = self._validate_payload(
            academic_term_id=academic_term_id,
            classroom_id=classroom_id,
            subject_name=subject_name,
            teacher_name=teacher_name,
            class_name=class_name,
            study_date=study_date,
            start_time=start_time,
            end_time=end_time,
        )
        if not errors:
            errors.update(
                self._validate_business_rules(
                    academic_term_id=int(academic_term_id),
                    classroom_id=int(classroom_id),
                    study_date=study_date.strip(),
                    start_time=start_time.strip(),
                    end_time=end_time.strip(),
                    exclude_schedule_id=int(schedule_id),
                )
            )
        if errors:
            return ServiceResult.fail("Thông tin lịch sử dụng phòng chưa hợp lệ.", errors)

        try:
            updated = self.schedule_repository.update(
                schedule_id=int(schedule_id),
                academic_term_id=int(academic_term_id),
                classroom_id=int(classroom_id),
                subject_name=subject_name.strip(),
                teacher_name=teacher_name.strip(),
                class_name=class_name.strip(),
                study_date=study_date.strip(),
                start_time=start_time.strip(),
                end_time=end_time.strip(),
                purpose=self._clean_optional(purpose),
            )
        except sqlite3.IntegrityError as exc:
            return ServiceResult.fail("Lịch sử dụng phòng bị trùng hoặc dữ liệu không hợp lệ.", {"schedule": str(exc)})

        self._log(current_user_id, "update_schedule", schedule, f"Cập nhật lịch phòng {updated.classroom_code}")
        return ServiceResult.ok("Cập nhật lịch sử dụng phòng thành công.", updated)

    def cancel_schedule(
        self,
        current_user_id: int,
        schedule_id: int,
        reason: str | None = None,
    ) -> ServiceResult:
        permission = self._require_schedule_manager(current_user_id)
        if permission:
            return permission
        if not is_positive_int(schedule_id):
            return ServiceResult.fail("Lịch sử dụng phòng không hợp lệ.", {"schedule_id": "Lịch không hợp lệ."})

        schedule = self.schedule_repository.find_by_id(int(schedule_id))
        if schedule is None:
            return ServiceResult.fail("Không tìm thấy lịch sử dụng phòng.")
        if schedule.status == "cancelled":
            return ServiceResult.ok("Lịch sử dụng phòng đã được hủy trước đó.", schedule)

        cancelled = self.schedule_repository.cancel(int(schedule_id))
        description = f"Hủy lịch phòng {schedule.classroom_code}"
        if reason:
            description = f"{description}: {reason.strip()}"
        self._log(current_user_id, "cancel_schedule", schedule, description)
        return ServiceResult.ok("Hủy lịch sử dụng phòng thành công.", cancelled)

    def get_schedule_by_classroom(
        self,
        classroom_id: int,
        date_from: str,
        date_to: str,
    ) -> ServiceResult:
        errors: dict[str, str] = {}
        if not is_positive_int(classroom_id):
            errors["classroom_id"] = "Phòng học không hợp lệ."
        elif self.classroom_repository.find_by_id(int(classroom_id)) is None:
            errors["classroom_id"] = "Không tìm thấy phòng học."
        if not is_valid_date(date_from):
            errors["date_from"] = "Ngày bắt đầu phải có định dạng YYYY-MM-DD."
        if not is_valid_date(date_to):
            errors["date_to"] = "Ngày kết thúc phải có định dạng YYYY-MM-DD."
        if is_valid_date(date_from) and is_valid_date(date_to) and self._parse_date(date_from) > self._parse_date(date_to):
            errors["date_range"] = "Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc."
        if errors:
            return ServiceResult.fail("Điều kiện tra cứu lịch chưa hợp lệ.", errors)

        schedules = self.schedule_repository.get_by_classroom(int(classroom_id), date_from.strip(), date_to.strip())
        return ServiceResult.ok("Tra cứu lịch theo phòng thành công.", schedules)

    def get_schedule_by_date(self, study_date: str) -> ServiceResult:
        if not is_valid_date(study_date):
            return ServiceResult.fail("Ngày học không hợp lệ.", {"study_date": "Ngày học phải có định dạng YYYY-MM-DD."})
        return ServiceResult.ok(
            "Tra cứu lịch theo ngày thành công.",
            self.schedule_repository.get_by_date(study_date.strip()),
        )

    def get_schedule_by_term(self, academic_term_id: int) -> ServiceResult:
        if not is_positive_int(academic_term_id):
            return ServiceResult.fail("Học kỳ không hợp lệ.", {"academic_term_id": "Học kỳ không hợp lệ."})
        if self.term_repository.find_by_id(int(academic_term_id)) is None:
            return ServiceResult.fail("Không tìm thấy học kỳ.")
        return ServiceResult.ok(
            "Tra cứu lịch theo học kỳ thành công.",
            self.schedule_repository.get_by_term(int(academic_term_id)),
        )

    def is_room_available(
        self,
        classroom_id: int,
        study_date: str,
        start_time: str,
        end_time: str,
    ) -> ServiceResult:
        errors = self._validate_availability_payload(classroom_id, study_date, start_time, end_time)
        if errors:
            return ServiceResult.fail("Thông tin kiểm tra phòng trống chưa hợp lệ.", errors)

        classroom = self.classroom_repository.find_by_id(int(classroom_id))
        if classroom.status in {"maintenance", "disabled"}:
            return ServiceResult.ok("Phòng không khả dụng.", False)
        if self.schedule_repository.has_schedule_overlap(
            classroom_id=int(classroom_id),
            study_date=study_date.strip(),
            start_time=start_time.strip(),
            end_time=end_time.strip(),
        ):
            return ServiceResult.ok("Phòng đã có lịch trong khung giờ này.", False)
        if self.schedule_repository.has_approved_booking_overlap(
            classroom_id=int(classroom_id),
            study_date=study_date.strip(),
            start_time=start_time.strip(),
            end_time=end_time.strip(),
        ):
            return ServiceResult.ok("Phòng đã có yêu cầu mượn được duyệt trong khung giờ này.", False)
        return ServiceResult.ok("Phòng còn trống trong khung giờ này.", True)

    def find_available_rooms(
        self,
        study_date: str,
        start_time: str,
        end_time: str,
        capacity: int | None = None,
        room_type_id: int | None = None,
    ) -> ServiceResult:
        errors: dict[str, str] = {}
        if not is_valid_date(study_date):
            errors["study_date"] = "Ngày học phải có định dạng YYYY-MM-DD."
        if not is_valid_time(start_time):
            errors["start_time"] = "Giờ bắt đầu không hợp lệ."
        if not is_valid_time(end_time):
            errors["end_time"] = "Giờ kết thúc không hợp lệ."
        if is_valid_time(start_time) and is_valid_time(end_time) and not is_time_range_valid(start_time, end_time):
            errors["time_range"] = "Giờ bắt đầu phải nhỏ hơn giờ kết thúc."
        if capacity is not None and not is_positive_int(capacity):
            errors["capacity"] = "Sức chứa phải là số nguyên lớn hơn 0."
        if room_type_id is not None:
            if not is_positive_int(room_type_id):
                errors["room_type_id"] = "Loại phòng không hợp lệ."
            elif not self.classroom_repository.room_type_exists(int(room_type_id)):
                errors["room_type_id"] = "Loại phòng không tồn tại."
        if errors:
            return ServiceResult.fail("Điều kiện tìm phòng trống chưa hợp lệ.", errors)

        rooms = self.schedule_repository.find_available_rooms(
            study_date=study_date.strip(),
            start_time=start_time.strip(),
            end_time=end_time.strip(),
            capacity=int(capacity) if capacity is not None else None,
            room_type_id=int(room_type_id) if room_type_id is not None else None,
        )
        return ServiceResult.ok("Tìm phòng trống thành công.", rooms)

    def _validate_payload(
        self,
        *,
        academic_term_id: int,
        classroom_id: int,
        subject_name: str,
        teacher_name: str,
        class_name: str,
        study_date: str,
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

        if not is_required(subject_name):
            errors["subject_name"] = "Tên môn học không được để trống."
        if not is_required(teacher_name):
            errors["teacher_name"] = "Tên giảng viên không được để trống."
        if not is_required(class_name):
            errors["class_name"] = "Tên lớp không được để trống."

        if not is_valid_date(study_date):
            errors["study_date"] = "Ngày học phải có định dạng YYYY-MM-DD."
        if not is_valid_time(start_time):
            errors["start_time"] = "Giờ bắt đầu không hợp lệ."
        if not is_valid_time(end_time):
            errors["end_time"] = "Giờ kết thúc không hợp lệ."
        if is_valid_time(start_time) and is_valid_time(end_time) and not is_time_range_valid(start_time, end_time):
            errors["time_range"] = "Giờ bắt đầu phải nhỏ hơn giờ kết thúc."

        return errors

    def _validate_business_rules(
        self,
        *,
        academic_term_id: int,
        classroom_id: int,
        study_date: str,
        start_time: str,
        end_time: str,
        exclude_schedule_id: int | None = None,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        term = self.term_repository.find_by_id(academic_term_id)
        classroom = self.classroom_repository.find_by_id(classroom_id)

        if classroom.status == "maintenance":
            errors["classroom_id"] = "Phòng học đang bảo trì, không thể tạo lịch."
        elif classroom.status == "disabled":
            errors["classroom_id"] = "Phòng học đã bị vô hiệu hóa, không thể tạo lịch."

        study_day = self._parse_date(study_date)
        if not (self._parse_date(term.start_date) <= study_day <= self._parse_date(term.end_date)):
            errors["study_date"] = "Ngày học phải nằm trong khoảng thời gian của học kỳ."

        if self.schedule_repository.has_schedule_overlap(
            classroom_id=classroom_id,
            study_date=study_date,
            start_time=start_time,
            end_time=end_time,
            exclude_schedule_id=exclude_schedule_id,
        ):
            errors["time_range"] = "Phòng đã có lịch trong khung giờ này."

        if self.schedule_repository.has_approved_booking_overlap(
            classroom_id=classroom_id,
            study_date=study_date,
            start_time=start_time,
            end_time=end_time,
        ):
            errors["booking"] = "Phòng đã có yêu cầu mượn được duyệt trong khung giờ này."

        return errors

    def _validate_availability_payload(
        self,
        classroom_id: int,
        study_date: str,
        start_time: str,
        end_time: str,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        if not is_positive_int(classroom_id):
            errors["classroom_id"] = "Phòng học không hợp lệ."
        elif self.classroom_repository.find_by_id(int(classroom_id)) is None:
            errors["classroom_id"] = "Không tìm thấy phòng học."
        if not is_valid_date(study_date):
            errors["study_date"] = "Ngày học phải có định dạng YYYY-MM-DD."
        if not is_valid_time(start_time):
            errors["start_time"] = "Giờ bắt đầu không hợp lệ."
        if not is_valid_time(end_time):
            errors["end_time"] = "Giờ kết thúc không hợp lệ."
        if is_valid_time(start_time) and is_valid_time(end_time) and not is_time_range_valid(start_time, end_time):
            errors["time_range"] = "Giờ bắt đầu phải nhỏ hơn giờ kết thúc."
        return errors

    def _require_schedule_manager(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not can_manage_schedules(current_user):
            return ServiceResult.fail("Bạn không có quyền quản lý lịch sử dụng phòng.")
        return None

    def _log(
        self,
        current_user_id: int,
        action: str,
        schedule: Schedule,
        description: str,
    ) -> None:
        self.log_repository.create(
            user_id=current_user_id,
            action=action,
            entity_type="schedules",
            entity_id=schedule.id,
            description=description,
        )

    @staticmethod
    def _parse_date(value: str) -> datetime:
        return datetime.strptime(value.strip(), DATE_FORMAT)

    @staticmethod
    def _clean_optional(value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    def get_schedules_by_teacher(self, teacher_name: str) -> ServiceResult:
        if not is_required(teacher_name):
            return ServiceResult.fail("Tên giảng viên không được để trống.")
        schedules = self.schedule_repository.get_by_teacher(teacher_name)
        return ServiceResult.ok("Lấy danh sách lịch giảng dạy thành công.", schedules)

    def get_schedules_by_class(self, class_name: str) -> ServiceResult:
        if not is_required(class_name):
            return ServiceResult.fail("Tên lớp học không được để trống.")
        schedules = self.schedule_repository.get_by_class_name(class_name)
        return ServiceResult.ok("Lấy danh sách lịch học thành công.", schedules)
