"""
Giao diện Đăng Nhập (Login View).
Thiết kế chia đôi màn hình (Split Screen) hiện đại.
- Bên trái: Banner Gradient giới thiệu hệ thống Quản lý phòng học.
- Bên phải: Form nhập thông tin đăng nhập.
"""

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QFrame,
    QSpacerItem,
    QSizePolicy,
)
from PyQt6.QtGui import QFont, QLinearGradient, QPainter, QBrush, QColor

from app.views.components.password_line_edit import PasswordLineEdit


class GradientBannerWidget(QWidget):
    """
    Widget hiển thị dải màu Gradient rực rỡ bên trái của màn hình đăng nhập.
    Tạo điểm nhấn thẩm mỹ mạnh mẽ cho người dùng ngay khi mở ứng dụng.
    """

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Tạo dải màu chuyển sắc từ Indigo (#4F46E5) sang Cyan (#06B6D4) rực rỡ
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0.0, QColor("#4F46E5"))
        gradient.setColorAt(1.0, QColor("#06B6D4"))
        
        brush = QBrush(gradient)
        painter.fillRect(self.rect(), brush)


class LoginView(QWidget):
    """
    Lớp giao diện Đăng Nhập chính, kế thừa QWidget.
    Cung cấp tín hiệu khi người dùng click Đăng nhập hoặc muốn chuyển sang Đăng ký.
    """

    # Định nghĩa các tín hiệu để truyền dữ liệu ra Controller ngoài
    login_submitted = pyqtSignal(str, str)  # Gửi (username, password)
    go_to_register = pyqtSignal()            # Yêu cầu chuyển màn hình Đăng ký

    def __init__(self) -> None:
        super().__init__()
        self._init_ui()

    def _init_ui(self) -> None:
        """Khởi tạo cấu trúc layout chính."""
        # Sử dụng QHBoxLayout để chia đôi màn hình ngang (Trái - Phải)
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. BẢN BANNER BÊN TRÁI (Gradient Banner)
        self.banner_widget = GradientBannerWidget(self)
        self._setup_banner_content()

        # 2. FORM ĐĂNG NHẬP BÊN PHẢI
        self.form_widget = QWidget(self)
        self.form_widget.setObjectName("loginFormWidget")
        self.form_widget.setStyleSheet("QWidget#loginFormWidget { background-color: #FFFFFF; }")
        self._setup_form_content()

        # Đưa hai vùng chính vào bố cục tổng (tỷ lệ 1.2 : 1 để banner rộng hơn chút)
        main_layout.addWidget(self.banner_widget, stretch=6)
        main_layout.addWidget(self.form_widget, stretch=5)

    def _setup_banner_content(self) -> None:
        """Thiết lập các nhãn chữ thông tin trên Banner bên trái."""
        banner_layout = QVBoxLayout(self.banner_widget)
        banner_layout.setContentsMargins(50, 50, 50, 50)
        
        # Spacer đẩy chữ xuống giữa
        banner_layout.addStretch(1)

        # Tiêu đề hệ thống trên banner
        lbl_banner_title = QLabel("QLPH", self.banner_widget)
        font_logo = QFont()
        font_logo.setPointSize(36)
        font_logo.setBold(True)
        lbl_banner_title.setFont(font_logo)
        lbl_banner_title.setStyleSheet("color: #FFFFFF; font-weight: 900;")
        
        lbl_banner_desc = QLabel("HỆ THỐNG QUẢN LÝ PHÒNG HỌC THÔNG MINH", self.banner_widget)
        font_desc = QFont()
        font_desc.setPointSize(18)
        font_desc.setBold(True)
        lbl_banner_desc.setFont(font_desc)
        lbl_banner_desc.setStyleSheet("color: #FFFFFF;")
        lbl_banner_desc.setWordWrap(True)

        lbl_banner_sub = QLabel(
            "Tối ưu hóa tài nguyên lớp học, đăng ký mượn phòng nhanh chóng, "
            "báo cáo sự cố tức thời và quản lý lịch trình giảng dạy thông minh.",
            self.banner_widget
        )
        font_sub = QFont()
        font_sub.setPointSize(11)
        lbl_banner_sub.setFont(font_sub)
        lbl_banner_sub.setStyleSheet("color: #E0F2FE; line-height: 1.5;")
        lbl_banner_sub.setWordWrap(True)

        banner_layout.addWidget(lbl_banner_title)
        banner_layout.addWidget(lbl_banner_desc)
        banner_layout.addWidget(lbl_banner_sub)
        
        # Spacer đẩy nội dung lên
        banner_layout.addStretch(1)

        # Chú thích chân trang ở banner
        lbl_footer = QLabel("© 2026 Hệ thống Quản Lý Trường Học thông minh.", self.banner_widget)
        lbl_footer.setStyleSheet("color: #E0F2FE; font-size: 11px;")
        banner_layout.addWidget(lbl_footer)

    def _setup_form_content(self) -> None:
        """Xây dựng form nhập liệu đăng nhập bên phải."""
        form_layout = QVBoxLayout(self.form_widget)
        form_layout.setContentsMargins(60, 60, 60, 60)
        form_layout.setSpacing(15)

        form_layout.addStretch(1)

        # Lời chào / Tiêu đề Form
        lbl_welcome = QLabel("Chào mừng trở lại!", self.form_widget)
        lbl_welcome.setObjectName("lblHeaderTitle")
        
        lbl_prompt = QLabel("Vui lòng đăng nhập tài khoản của bạn để tiếp tục", self.form_widget)
        lbl_prompt.setObjectName("lblSubTitle")

        form_layout.addWidget(lbl_welcome)
        form_layout.addWidget(lbl_prompt)
        form_layout.addSpacing(10)

        # Ô nhập Tên đăng nhập
        lbl_username = QLabel("TÊN ĐĂNG NHẬP", self.form_widget)
        lbl_username.setObjectName("lblFieldLabel")
        self.txt_username = QLineEdit(self.form_widget)
        self.txt_username.setPlaceholderText("Nhập tên đăng nhập hoặc email...")
        self.txt_username.returnPressed.connect(self._on_login_clicked)

        # Ô nhập Mật khẩu
        lbl_password = QLabel("MẬT KHẨU", self.form_widget)
        lbl_password.setObjectName("lblFieldLabel")
        self.txt_password = PasswordLineEdit(self.form_widget)
        self.txt_password.setPlaceholderText("••••••••")
        self.txt_password.returnPressed.connect(self._on_login_clicked)

        form_layout.addWidget(lbl_username)
        form_layout.addWidget(self.txt_username)
        form_layout.addWidget(lbl_password)
        form_layout.addWidget(self.txt_password)

        # Nút Đăng nhập (Màu Indigo rực rỡ)
        self.btn_login = QPushButton("Đăng Nhập", self.form_widget)
        self.btn_login.setObjectName("btnPrimary")
        self.btn_login.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_login.clicked.connect(self._on_login_clicked)

        form_layout.addSpacing(10)
        form_layout.addWidget(self.btn_login)

        # Liên kết chuyển đổi sang trang đăng ký tài khoản mới
        register_container = QHBoxLayout()
        register_container.setSpacing(5)
        register_container.addStretch()
        
        lbl_no_account = QLabel("Chưa có tài khoản giảng viên?", self.form_widget)
        lbl_no_account.setStyleSheet("color: #64748B; font-size: 13px;")
        
        self.btn_go_register = QPushButton("Đăng ký ngay", self.form_widget)
        self.btn_go_register.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_go_register.setStyleSheet(
            "color: #4F46E5; font-weight: bold; border: none; background: transparent; font-size: 13px;"
        )
        self.btn_go_register.clicked.connect(self.go_to_register.emit)

        register_container.addWidget(lbl_no_account)
        register_container.addWidget(self.btn_go_register)
        register_container.addStretch()

        form_layout.addLayout(register_container)
        form_layout.addStretch(1)

    def _on_login_clicked(self) -> None:
        """Xử lý sự kiện click Đăng nhập, phát ra tín hiệu kèm dữ liệu nhập."""
        username = self.txt_username.text().strip()
        password = self.txt_password.text().strip()
        self.login_submitted.emit(username, password)

    def clear_inputs(self) -> None:
        """Xóa sạch các ô nhập liệu (thường gọi sau khi đăng xuất hoặc chuyển trang)."""
        self.txt_username.clear()
        self.txt_password.clear()
        self.txt_password.hide_password()
        self.txt_username.setFocus()
