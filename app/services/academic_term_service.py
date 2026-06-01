"""Business logic for academic terms."""

from __future__ import annotations

from datetime import datetime
import sqlite3

from app.models.academic_term import AcademicTerm
from app.repositories.academic_term_repository import AcademicTermRepository
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import is_admin
from app.utils.result import ServiceResult
from app.utils.validators import is_positive_int, is_required, is_valid_date


VALID_TERM_STATUSES = {"active", "inactive", "closed"}
DATE_FORMAT = "%Y-%m-%d"


class AcademicTermService:
    def __init__(
        self,
        term_repository: AcademicTermRepository | None = None,
        user_repository: UserRepository | None = None,
        log_repository: ActivityLogRepository | None = None,
    ) -> None:
        self.term_repository = term_repository or AcademicTermRepository()
        self.user_repository = user_repository or UserRepository()
        self.log_repository = log_repository or ActivityLogRepository()

    def create_term(
        self,
        current_user_id: int,
        *,
        code: str,
        name: str,
        school_year: str,
        start_date: str,
        end_date: str,
        status: str = "inactive",
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission

        errors = self._validate_payload(
            code=code,
            name=name,
            school_year=school_year,
            start_date=start_date,
            end_date=end_date,
            status=status,
        )
        if is_required(code) and self.term_repository.code_exists(code.strip()):
            errors["code"] = "Mã học kỳ đã tồn tại."
        if errors:
            return ServiceResult.fail("Thông tin học kỳ chưa hợp lệ.", errors)

        try:
            term = self.term_repository.create(
                code=code.strip().upper(),
                name=name.strip(),
                school_year=school_year.strip(),
                start_date=start_date.strip(),
                end_date=end_date.strip(),
                status=status,
            )
        except sqlite3.IntegrityError:
            return ServiceResult.fail("Mã học kỳ đã tồn tại.", {"code": "Mã học kỳ đã tồn tại."})

        self._log(current_user_id, "create_academic_term", term, f"Tạo học kỳ {term.code}")
        return ServiceResult.ok("Tạo học kỳ thành công.", term)

    def update_term(
        self,
        current_user_id: int,
        term_id: int,
        *,
        code: str,
        name: str,
        school_year: str,
        start_date: str,
        end_date: str,
        status: str,
    ) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if not is_positive_int(term_id):
            return ServiceResult.fail("Học kỳ không hợp lệ.", {"term_id": "Học kỳ không hợp lệ."})

        term = self.term_repository.find_by_id(int(term_id))
        if term is None:
            return ServiceResult.fail("Không tìm thấy học kỳ.")

        errors = self._validate_payload(
            code=code,
            name=name,
            school_year=school_year,
            start_date=start_date,
            end_date=end_date,
            status=status,
        )
        if is_required(code) and self.term_repository.code_exists(code.strip(), exclude_id=int(term_id)):
            errors["code"] = "Mã học kỳ đã tồn tại."
        if errors:
            return ServiceResult.fail("Thông tin học kỳ chưa hợp lệ.", errors)

        try:
            updated = self.term_repository.update(
                term_id=int(term_id),
                code=code.strip().upper(),
                name=name.strip(),
                school_year=school_year.strip(),
                start_date=start_date.strip(),
                end_date=end_date.strip(),
                status=status,
            )
        except sqlite3.IntegrityError:
            return ServiceResult.fail("Mã học kỳ đã tồn tại.", {"code": "Mã học kỳ đã tồn tại."})

        self._log(current_user_id, "update_academic_term", term, f"Cập nhật học kỳ {code.strip().upper()}")
        return ServiceResult.ok("Cập nhật học kỳ thành công.", updated)

    def close_term(self, current_user_id: int, term_id: int) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if not is_positive_int(term_id):
            return ServiceResult.fail("Học kỳ không hợp lệ.", {"term_id": "Học kỳ không hợp lệ."})

        term = self.term_repository.find_by_id(int(term_id))
        if term is None:
            return ServiceResult.fail("Không tìm thấy học kỳ.")
        if term.status == "closed":
            return ServiceResult.ok("Học kỳ đã ở trạng thái kết thúc.", term)

        closed = self.term_repository.close_term(int(term_id))
        self._log(current_user_id, "close_academic_term", term, f"Kết thúc học kỳ {term.code}")
        return ServiceResult.ok("Kết thúc học kỳ thành công.", closed)

    def set_active_term(self, current_user_id: int, term_id: int) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if not is_positive_int(term_id):
            return ServiceResult.fail("Học kỳ không hợp lệ.", {"term_id": "Học kỳ không hợp lệ."})

        term = self.term_repository.find_by_id(int(term_id))
        if term is None:
            return ServiceResult.fail("Không tìm thấy học kỳ.")
        if term.status == "closed":
            return ServiceResult.fail("Không thể kích hoạt học kỳ đã kết thúc.")

        active = self.term_repository.set_active_term(int(term_id))
        self._log(current_user_id, "set_active_academic_term", term, f"Kích hoạt học kỳ {term.code}")
        return ServiceResult.ok("Kích hoạt học kỳ thành công.", active)

    def get_active_term(self) -> ServiceResult:
        term = self.term_repository.get_active_term()
        if term is None:
            return ServiceResult.fail("Chưa có học kỳ đang áp dụng.")
        return ServiceResult.ok("Lấy học kỳ đang áp dụng thành công.", term)

    def get_all_terms(self) -> ServiceResult:
        return ServiceResult.ok("Lấy danh sách học kỳ thành công.", self.term_repository.get_all_terms())

    def delete_term(self, current_user_id: int, term_id: int) -> ServiceResult:
        permission = self._require_admin(current_user_id)
        if permission:
            return permission
        if not is_positive_int(term_id):
            return ServiceResult.fail("Học kỳ không hợp lệ.", {"term_id": "Học kỳ không hợp lệ."})

        term = self.term_repository.find_by_id(int(term_id))
        if term is None:
            return ServiceResult.fail("Không tìm thấy học kỳ.")
        if self.term_repository.has_schedule_or_booking(int(term_id)):
            return ServiceResult.fail("Không thể xóa học kỳ đã có lịch học hoặc yêu cầu mượn phòng.")

        self.term_repository.delete_term(int(term_id))
        self._log(current_user_id, "delete_academic_term", term, f"Xóa học kỳ {term.code}")
        return ServiceResult.ok("Xóa học kỳ thành công.")

    def _validate_payload(
        self,
        *,
        code: str,
        name: str,
        school_year: str,
        start_date: str,
        end_date: str,
        status: str,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}

        if not is_required(code):
            errors["code"] = "Mã học kỳ không được để trống."
        if not is_required(name):
            errors["name"] = "Tên học kỳ không được để trống."
        if not is_required(school_year):
            errors["school_year"] = "Năm học không được để trống."

        if not is_valid_date(start_date):
            errors["start_date"] = "Ngày bắt đầu phải có định dạng YYYY-MM-DD."
        if not is_valid_date(end_date):
            errors["end_date"] = "Ngày kết thúc phải có định dạng YYYY-MM-DD."
        if is_valid_date(start_date) and is_valid_date(end_date):
            parsed_start = datetime.strptime(start_date.strip(), DATE_FORMAT)
            parsed_end = datetime.strptime(end_date.strip(), DATE_FORMAT)
            if parsed_start > parsed_end:
                errors["date_range"] = "Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc."

        if status not in VALID_TERM_STATUSES:
            errors["status"] = "Trạng thái học kỳ không hợp lệ."

        return errors

    def _require_admin(self, current_user_id: int) -> ServiceResult | None:
        current_user = self.user_repository.find_by_id(current_user_id)
        if current_user is None:
            return ServiceResult.fail("Không tìm thấy tài khoản đang thao tác.")
        if current_user.status != "active":
            return ServiceResult.fail("Tài khoản đang thao tác không hoạt động.")
        if not is_admin(current_user):
            return ServiceResult.fail("Bạn không có quyền quản lý học kỳ.")
        return None

    def _log(
        self,
        current_user_id: int,
        action: str,
        term: AcademicTerm,
        description: str,
    ) -> None:
        self.log_repository.create(
            user_id=current_user_id,
            action=action,
            entity_type="academic_terms",
            entity_id=term.id,
            description=description,
        )
