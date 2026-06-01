"""
Cửa sổ chính ứng dụng (Main Application Window).
Đóng vai trò là Router chính chứa QStackedWidget để chuyển đổi giữa các View:
- Đăng nhập (LoginView)
- Đăng ký (RegisterView)
- Giao diện Admin (AdminView)
- Giao diện Giảng viên (UserView)
Đọc và áp dụng style sheet dùng chung (app.qss).
"""

from pathlib import Path
from PyQt6.QtWidgets import QMainWindow, QStackedWidget, QWidget, QVBoxLayout
from app.config import UI_DIR
from app.views.login_view import LoginView
from app.views.register_view import RegisterView
from app.views.admin_view import AdminView
from app.views.user_view import UserView
from app.views.toast import ToastNotification


class MainWindow(QMainWindow):
    """
    Cửa sổ chính quản lý luồng điều hướng các trang màn hình.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Hệ Thống Quản Lý Phòng Học Trong Trường Học (QLPH)")
        self.resize(1100, 700) # Đặt kích thước mặc định cân đối, dễ nhìn

        # Khởi tạo widget chứa toàn bộ
        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        
        main_layout = QVBoxLayout(self.central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Sử dụng QStackedWidget làm Router chuyển trang
        self.stacked_widget = QStackedWidget(self.central_widget)
        main_layout.addWidget(self.stacked_widget)

        # Khởi tạo các Views con
        self.login_view = LoginView()
        self.register_view = RegisterView()
        self.admin_view = AdminView()
        self.user_view = UserView()

        # Thêm các Views vào Stacked Widget
        self.stacked_widget.addWidget(self.login_view)     # Index 0
        self.stacked_widget.addWidget(self.register_view)  # Index 1
        self.stacked_widget.addWidget(self.admin_view)     # Index 2
        self.stacked_widget.addWidget(self.user_view)      # Index 3

        # Đọc file stylesheet dùng chung để cấu hình UI rực rỡ
        self._load_stylesheet()

    def _load_stylesheet(self) -> None:
        """Đọc file style.qss và áp dụng stylesheet chung cho toàn bộ app."""
        style_path = Path(__file__).resolve().parent.parent / "resources" / "styles" / "app.qss"
        if style_path.exists():
            with open(style_path, "r", encoding="utf-8") as f:
                qss = f.read()
            icons_dir = Path(__file__).resolve().parent.parent / "resources" / "icons"
            qss = qss.replace(
                "url(app/resources/icons/chevron-down.svg)",
                f'url("{(icons_dir / "chevron-down.svg").as_posix()}")',
            )
            self.setStyleSheet(qss)

    def show_login_screen(self) -> None:
        """Hiển thị màn hình đăng nhập."""
        self.login_view.clear_inputs()
        self.stacked_widget.setCurrentWidget(self.login_view)

    def show_register_screen(self) -> None:
        """Hiển thị màn hình đăng ký tài khoản."""
        self.register_view.clear_inputs()
        self.stacked_widget.setCurrentWidget(self.register_view)

    def show_admin_screen(self) -> None:
        """Hiển thị không gian làm việc của ADMIN."""
        self.stacked_widget.setCurrentWidget(self.admin_view)
        # Tự động refresh trang dashboard admin khi mới đăng nhập vào
        self.admin_view.switch_tab(0)

    def show_user_screen(self, user_id: int, role_code: str = "teacher") -> None:
        """Hiển thị không gian làm việc của Giảng viên / Sinh viên."""
        self.user_view.current_user_id = user_id
        self.user_view.set_role(role_code)
        self.stacked_widget.setCurrentWidget(self.user_view)
        # Mặc định load tab đầu tiên (Lịch giảng dạy/Lịch học)
        self.user_view.switch_tab(0)

    def show_toast(self, message: str, toast_type: str = "success", duration: int = 3000) -> None:
        """
        Hiện thông báo Toast bay lên với hiệu ứng bắt mắt.
        
        :param message: Nội dung thông báo.
        :param toast_type: success, error, warning hoặc info.
        :param duration: Thời gian hiển thị.
        """
        # Tạo widget toast nổi trên giao diện chính
        ToastNotification(self, message, toast_type, duration)
