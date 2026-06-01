"""
Điều khiển chính hệ thống (Main Controller).
Orchestrate luồng hoạt động giữa các Views và các Backend Services:
- AuthService: Xác thực, đăng ký.
- ClassroomService: Quản lý phòng học.
- DeviceService: Quản lý thiết bị.
- BookingService: Đăng ký & duyệt mượn phòng.
- MaintenanceService: Báo hỏng, sửa chữa thiết bị.
- StatisticService: Số liệu thống kê Dashboard.
- UserService: Cấp quyền, kích hoạt tài khoản.
- ActivityLogService: Ghi nhật ký.
- CategoryService: Lấy danh sách tòa nhà, thiết bị, học kỳ.
"""

from datetime import datetime

from app.views.main_window import MainWindow
from app.services.auth_service import AuthService
from app.services.classroom_service import ClassroomService
from app.services.device_service import DeviceService
from app.services.booking_service import BookingService
from app.services.maintenance_service import MaintenanceService
from app.services.statistic_service import StatisticService
from app.services.user_service import UserService
from app.services.activity_log_service import ActivityLogService
from app.services.category_service import CategoryService
from app.services.schedule_service import ScheduleService

from PyQt6.QtWidgets import QMessageBox
from app.utils.result import ServiceResult


class MainController:
    """
    Controller trung tâm điều phối và kết nối tầng Giao diện (View) với tầng Nghiệp vụ (Service).
    """

    def __init__(self) -> None:
        # Khởi tạo MainWindow
        self.main_window = MainWindow()
        self.current_user = None

        # Khởi tạo toàn bộ các Services từ backend
        self.auth_service = AuthService()
        self.classroom_service = ClassroomService()
        self.device_service = DeviceService()
        self.booking_service = BookingService()
        self.maintenance_service = MaintenanceService()
        self.statistic_service = StatisticService()
        self.user_service = UserService()
        self.log_service = ActivityLogService()
        self.category_service = CategoryService()
        self.schedule_service = ScheduleService()

        # Thiết lập liên kết tín hiệu (Signals) giữa Views và Controller
        self._connect_signals()

        # Hiển thị màn hình Login đầu tiên khi mở app
        self.main_window.show_login_screen()

    def show_main_window(self) -> None:
        """Hiển thị cửa sổ ứng dụng."""
        self.main_window.show()

    def _connect_signals(self) -> None:
        """Liên kết các sự kiện phát ra từ giao diện với các phương thức xử lý logic."""
        # 1. Điều hướng màn hình Auth (Đăng nhập / Đăng ký)
        self.main_window.login_view.login_submitted.connect(self._handle_login)
        self.main_window.login_view.go_to_register.connect(self.main_window.show_register_screen)
        
        self.main_window.register_view.register_submitted.connect(self._handle_register)
        self.main_window.register_view.go_to_login.connect(self.main_window.show_login_screen)

        # 2. Xử lý yêu cầu đăng xuất
        self.main_window.admin_view.logout_requested.connect(self._handle_logout)
        self.main_window.user_view.logout_requested.connect(self._handle_logout)

        # 3. Sự kiện tải dữ liệu Admin
        self.main_window.admin_view.refresh_stats_requested.connect(self._load_admin_dashboard)
        self.main_window.admin_view.load_classrooms_requested.connect(self._load_admin_classrooms)
        self.main_window.admin_view.load_devices_requested.connect(self._load_admin_devices)
        self.main_window.admin_view.load_bookings_requested.connect(self._load_admin_bookings)
        self.main_window.admin_view.load_maintenance_requested.connect(self._load_admin_maintenance)
        self.main_window.admin_view.load_users_requested.connect(self._load_admin_users)
        self.main_window.admin_view.load_logs_requested.connect(self._load_admin_logs)
        self.main_window.admin_view.action_trigger.connect(self._handle_admin_actions)

        # 4. Sự kiện tải và gửi dữ liệu Giảng viên (User)
        self.main_window.user_view.load_schedule_requested.connect(self._load_user_schedule)
        self.main_window.user_view.load_booking_history_requested.connect(self._load_user_booking_history)
        self.main_window.user_view.load_classrooms_list_requested.connect(self._load_user_classrooms)
        self.main_window.user_view.load_device_types_requested.connect(self._load_user_device_types)
        
        self.main_window.user_view.booking_submitted.connect(self._handle_user_booking_submit)
        self.main_window.user_view.maintenance_submitted.connect(self._handle_user_maintenance_submit)

    # ==========================================
    # PHẦN XỬ LÝ LOGIC ĐĂNG NHẬP / ĐĂNG KÝ
    # ==========================================
    def _handle_login(self, username: str, password: str) -> None:
        """Xử lý nghiệp vụ đăng nhập."""
        res = self.auth_service.login(username, password)
        if res.success:
            self.current_user = res.data
            self.main_window.show_toast(f"Đăng nhập thành công! Chào {self.current_user.full_name}", "success")
            
            # Phân quyền chuyển hướng giao diện tương ứng
            if self.current_user.role_code == "admin":
                self.main_window.show_admin_screen()
            else:
                self.main_window.show_user_screen(self.current_user.id, self.current_user.role_code)
        else:
            self.main_window.show_toast(res.message, "error")

    def _handle_register(self, data: dict) -> None:
        """Xử lý nghiệp vụ đăng ký tài khoản giảng viên mới."""
        res = self.auth_service.register_teacher(
            username=data["username"],
            password=data["password"],
            confirm_password=data["confirm_password"],
            full_name=data["full_name"],
            email=data["email"],
            phone=data["phone"]
        )
        if res.success:
            self.main_window.show_toast("Đăng ký thành công! Tài khoản đang chờ Admin phê duyệt.", "success")
            self.main_window.show_login_screen()
        else:
            # Hiện lỗi chi tiết hoặc lỗi chung qua Toast
            self.main_window.show_toast(res.message, "error")

    def _handle_logout(self) -> None:
        """Đăng xuất tài khoản hiện tại và đưa về màn hình đăng nhập."""
        self.current_user = None
        self.main_window.show_toast("Đã đăng xuất khỏi hệ thống.", "info")
        self.main_window.show_login_screen()

    # ==========================================
    # TẢI DỮ LIỆU CHO GIAO DIỆN ADMIN
    # ==========================================
    def _load_admin_dashboard(self) -> None:
        """Tải các chỉ số và hoạt động gần đây lên Admin Dashboard."""
        if not self.current_user:
            return
        stats_res = self.statistic_service.get_dashboard_summary(self.current_user.id)
        logs_res = self.log_service.get_logs(self.current_user.id, limit=10)
        
        # Lấy thêm phân phối để vẽ biểu đồ tròn (Pie Charts)
        room_stats_res = self.statistic_service.count_classrooms_by_status(self.current_user.id)
        booking_stats_res = self.statistic_service.count_booking_requests_by_status(self.current_user.id)
        building_stats_res = self.statistic_service.count_classrooms_by_building(self.current_user.id)
        maintenance_stats_res = self.statistic_service.count_maintenance_by_status(self.current_user.id)
        schedule_stats_res = self.statistic_service.count_schedules_by_month(self.current_user.id, datetime.now().year)
        
        stats_data = stats_res.data if stats_res.success else {}
        logs_data = logs_res.data if logs_res.success else []
        room_stats = room_stats_res.data if room_stats_res.success else []
        booking_stats = booking_stats_res.data if booking_stats_res.success else []
        building_stats = building_stats_res.data if building_stats_res.success else []
        maintenance_stats = maintenance_stats_res.data if maintenance_stats_res.success else []
        schedule_stats = schedule_stats_res.data if schedule_stats_res.success else []
        
        self.main_window.admin_view.update_dashboard_stats(
            stats_data,
            logs_data,
            room_stats,
            booking_stats,
            building_stats,
            maintenance_stats,
            schedule_stats,
        )

    def _load_admin_classrooms(self) -> None:
        """Tải danh sách phòng học lên giao diện Admin (có tìm kiếm, lọc và phân trang)."""
        if not self.current_user:
            return
        view = self.main_window.admin_view
        
        # Tự động nạp bộ lọc
        if not view.is_classroom_filters_populated():
            buildings_res = self.category_service.get_buildings()
            room_types_res = self.category_service.get_room_types()
            buildings = buildings_res.data if buildings_res.success else []
            room_types = room_types_res.data if room_types_res.success else []
            view.populate_classroom_filters(buildings, room_types)

        # Lấy các tham số lọc từ view
        keyword = view.get_classroom_search_keyword()
        building_id = view.get_classroom_filter_building()
        room_type_id = view.get_classroom_filter_type()
        status = view.get_classroom_filter_status()
        page = view.get_classroom_current_page()
        page_size = view.get_classroom_page_size()

        # Gọi service
        res = self.classroom_service.search_classrooms(
            keyword=keyword,
            building_id=building_id,
            room_type_id=room_type_id,
            status=status
        )
        if res.success:
            all_rooms = res.data
            total_items = len(all_rooms)
            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size
            paginated_rooms = all_rooms[start_idx:end_idx]
            
            view.update_classrooms_table(paginated_rooms, page, page_size, total_items)

    def _load_admin_devices(self) -> None:
        """Tải danh sách thiết bị phòng học lên giao diện Admin."""
        if not self.current_user:
            return
        view = self.main_window.admin_view
        if not getattr(view, "device_filters_populated", False):
            classrooms_res = self.classroom_service.get_all()
            device_types_res = self.category_service.get_device_types()
            classrooms = classrooms_res.data if classrooms_res.success else []
            device_types = device_types_res.data if device_types_res.success else []
            view.populate_device_options(classrooms, device_types)

        res = self.device_service.get_all_classroom_devices()
        if res.success:
            view.update_devices_table(res.data)

    def _load_admin_bookings(self) -> None:
        """Tải lịch sử đăng ký lên Admin."""
        if not self.current_user:
            return
        res = self.booking_service.get_all_requests(self.current_user.id)
        if res.success:
            self.main_window.admin_view.update_bookings_table(res.data)

    def _load_admin_maintenance(self) -> None:
        """Tải danh sách yêu cầu sự cố lên Admin."""
        if not self.current_user:
            return
        res = self.maintenance_service.get_all_tickets(self.current_user.id)
        if res.success:
            self.main_window.admin_view.update_maintenance_table(res.data)

    def _load_admin_users(self) -> None:
        """Tải danh sách người dùng lên Admin."""
        if not self.current_user:
            return
        res = self.user_service.get_all_users(self.current_user.id)
        if res.success:
            self.main_window.admin_view.update_users_table(res.data)

    def _load_admin_logs(self) -> None:
        """Tải nhật ký hoạt động hệ thống lên Admin."""
        if not self.current_user:
            return
        res = self.log_service.get_logs(self.current_user.id, limit=500)
        if res.success:
            self.main_window.admin_view.update_logs_table(res.data)

    def _handle_admin_actions(self, action: str, data: dict) -> None:
        """Điều hướng xử lý hành động thay đổi dữ liệu từ Admin."""
        if not self.current_user:
            return

        uid = self.current_user.id
        res = None

        if action == "approve_booking":
            res = self.booking_service.approve_request(data["booking_id"], uid)
            self._load_admin_bookings()
        elif action == "reject_booking":
            res = self.booking_service.reject_request(data["booking_id"], uid, data["reason"])
            self._load_admin_bookings()
        elif action == "update_maintenance_status":
            res = self.maintenance_service.update_status(
                uid,
                data["ticket_id"],
                data["status"],
                data.get("resolution_note"),
            )
            self._load_admin_maintenance()
        elif action == "approve_user":
            res = self.user_service.approve_user(uid, data["user_id"])
            self._load_admin_users()
        elif action == "lock_user":
            res = self.user_service.lock_user(uid, data["user_id"])
            self._load_admin_users()
        elif action == "unlock_user":
            res = self.user_service.unlock_user(uid, data["user_id"])
            self._load_admin_users()
        elif action == "reset_user_password":
            res = self.user_service.reset_password_to_default(uid, data["user_id"])
            self._load_admin_users()
        elif action == "add_user":
            role_id = self.user_service.user_repository.get_role_id_by_code(data["role_code"])
            if not role_id:
                res = ServiceResult.fail("Vai trò không hợp lệ.")
            else:
                res = self.user_service.create_user_by_admin(
                    uid,
                    role_id=role_id,
                    username=data["username"],
                    password=data["password"],
                    full_name=data["full_name"],
                    email=data["email"],
                    phone=data["phone"],
                    status=data.get("status", "active"),
                )
            self._load_admin_users()
        elif action == "edit_user":
            role_id = self.user_service.user_repository.get_role_id_by_code(data["role_code"])
            if not role_id:
                res = ServiceResult.fail("Vai trò không hợp lệ.")
            else:
                res = self.user_service.update_user(
                    uid,
                    user_id=data["user_id"],
                    full_name=data["full_name"],
                    email=data["email"],
                    phone=data["phone"],
                )
                if res.success:
                    res_role = self.user_service.change_user_role(
                        uid,
                        user_id=data["user_id"],
                        role_id=role_id
                    )
                    if not res_role.success:
                        res = res_role
            self._load_admin_users()
        elif action == "add_classroom":
            res = self.classroom_service.create_classroom(
                uid,
                building_id=data["building_id"],
                room_type_id=data["room_type_id"],
                code=data["code"],
                name=data["name"],
                floor=data["floor"],
                capacity=data["capacity"],
                status=data.get("status", "available"),
                note=data.get("note", "")
            )
            self._load_admin_classrooms()
        elif action == "edit_classroom":
            res = self.classroom_service.update_classroom(
                uid,
                classroom_id=data["classroom_id"],
                building_id=data["building_id"],
                room_type_id=data["room_type_id"],
                code=data["code"],
                name=data["name"],
                floor=data["floor"],
                capacity=data["capacity"],
                status=data["status"],
                note=data.get("note", "")
            )
            self._load_admin_classrooms()
        elif action == "delete_classroom":
            res = self.classroom_service.delete_classroom(uid, data["classroom_id"])
            self._load_admin_classrooms()
        elif action == "add_classroom_device":
            res = self.device_service.add_device_to_classroom(
                uid,
                classroom_id=data["classroom_id"],
                device_type_id=data["device_type_id"],
                quantity=data["quantity"],
                condition_status=data["condition_status"],
                note=data.get("note", ""),
            )
            self._load_admin_devices()
        elif action == "edit_classroom_device":
            res = self.device_service.update_classroom_device(
                uid,
                classroom_device_id=data["classroom_device_id"],
                quantity=data["quantity"],
                condition_status=data["condition_status"],
                note=data.get("note", ""),
            )
            self._load_admin_devices()
        elif action == "delete_classroom_device":
            res = self.device_service.remove_device_from_classroom(uid, data["classroom_device_id"])
            self._load_admin_devices()

        if res:
            if res.success:
                self.main_window.show_toast(res.message, "success")
            else:
                self.main_window.show_toast(res.message, "error")

    # ==========================================
    # TẢI DỮ LIỆU & SUBMIT CHO GIAO DIỆN USER (GIẢNG VIÊN)
    # ==========================================
    def _load_user_schedule(self) -> None:
        """Tải lịch dạy/học của giảng viên/sinh viên hiện tại."""
        if not self.current_user:
            return
        if self.role_code == "student" if hasattr(self, 'role_code') else (self.current_user.role_code == "student"):
            res = self.schedule_service.get_schedules_by_class("CNTT K18A")
        else:
            res = self.schedule_service.get_schedules_by_teacher(self.current_user.full_name)
            
        if res.success:
            self.main_window.user_view.update_schedule_table(res.data)

    def _load_user_booking_history(self) -> None:
        """Tải lịch sử mượn phòng của giảng viên hiện tại."""
        if not self.current_user:
            return
        res = self.booking_service.get_requests_by_user(self.current_user.id, self.current_user.id)
        if res.success:
            self.main_window.user_view.update_booking_history_table(res.data)

    def _load_user_classrooms(self) -> None:
        """Tải danh sách phòng học khả dụng để điền vào dropdown."""
        res = self.classroom_service.get_all()
        if res.success:
            # Lọc chỉ hiện phòng khả dụng cho việc đăng ký
            available_rooms = [r for r in res.data if r.status == "available"]
            self.main_window.user_view.populate_classrooms_combobox(available_rooms)
            # Điền thông tin tất cả phòng học cho trang thông tin phòng học
            self.main_window.user_view.update_classroom_info_table(res.data)

    def _load_user_device_types(self) -> None:
        """Tải danh sách loại thiết bị để điền vào dropdown sự cố báo lỗi."""
        res = self.category_service.get_device_types()
        if res.success:
            self.main_window.user_view.populate_device_types_combobox(res.data)

    def _handle_user_booking_submit(self, data: dict) -> None:
        """Xử lý khi giảng viên nhấn gửi phiếu mượn phòng."""
        if not self.current_user:
            return

        active_term = self.booking_service.term_repository.get_active_term()
        term_id = active_term.id if active_term else 1

        # Gọi service tạo yêu cầu mượn
        res = self.booking_service.create_request(
            requested_by=self.current_user.id,
            academic_term_id=term_id,
            classroom_id=data["classroom_id"],
            purpose=data["purpose"],
            booking_date=data["booking_date"],
            start_time=data["start_time"],
            end_time=data["end_time"]
        )

        if res.success:
            self.main_window.show_toast("Đã gửi yêu cầu mượn phòng thành công! Chờ phê duyệt.", "success")
            self._load_user_booking_history()
        else:
            if res.errors:
                error_details = ", ".join(str(v) for v in res.errors.values())
                self.main_window.show_toast(f"{res.message}: {error_details}", "error", duration=6000)
            else:
                self.main_window.show_toast(res.message, "error")

    def _handle_user_maintenance_submit(self, data: dict) -> None:
        """Xử lý khi giảng viên gửi báo lỗi sự cố thiết bị."""
        if not self.current_user:
            return

        res = self.maintenance_service.create_ticket(
            reported_by=self.current_user.id,
            classroom_id=data["classroom_id"],
            title=data["title"],
            description=data["description"],
            priority=data["priority"]
        )

        if res.success:
            self.main_window.show_toast("Đã gửi báo cáo sự cố thành công! Ban quản lý sẽ sớm xử lý.", "success")
        else:
            self.main_window.show_toast(res.message, "error")
