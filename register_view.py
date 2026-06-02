"""
Giao diện Đăng Ký (Register View).
Thiết kế chia đôi màn hình (Split Screen) tương tự màn hình Đăng Nhập.
Dành riêng cho giảng viên tự tạo tài khoản chờ quản trị viên phê duyệt.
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
    QScrollArea,
)
from PyQt6.QtGui import QFont, QLinearGradient, QPainter, QBrush, QColor
from app.views.login_view import GradientBannerWidget
from app.views.components.password_line_edit import PasswordLineEdit


class RegisterView(QWidget):
    """
    Lớp giao diện Đăng Ký tài khoản giảng viên.
    Gửi tín hiệu đăng ký kèm theo các trường thông tin ra MainController.
    """

    # Các tín hiệu tương tác giao diện
    register_submitted = pyqtSignal(dict)  # Gửi dictionary chứa data đăng ký
    go_to_login = pyqtSignal()             # Yêu cầu quay lại màn hình Login

    def __init__(self) -> None:
        super().__init__()
        self._init_ui()

    def _init_ui(self) -> None:
        """Khởi tạo cấu trúc layout chính chia đôi tương tự Login."""
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. BANNER BÊN TRÁI
        self.banner_widget = GradientBannerWidget(self)
        self._setup_banner_content()

        # 2. VÙNG CUỘN CHỨA FORM ĐĂNG KÝ BÊN PHẢI (Để tránh bị tràn nội dung trên màn hình nhỏ)
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setBorder(None) if hasattr(self.scroll_area, "setBorder") else None
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setObjectName("registerScrollArea")
        self.scroll_area.setStyleSheet("QScrollArea#registerScrollArea { background-color: #FFFFFF; }")

        self.form_widget = QWidget(self.scroll_area)
        self.form_widget.setObjectName("registerFormWidget")
        self.form_widget.setStyleSheet("QWidget#registerFormWidget { background-color: #FFFFFF; }")
        self._setup_form_content()
        self.scroll_area.setWidget(self.form_widget)

        main_layout.addWidget(self.banner_widget, stretch=6)
        main_layout.addWidget(self.scroll_area, stretch=5)

    def _setup_banner_content(self) -> None:
        """Thiết lập banner giới thiệu ngắn gọn."""
        banner_layout = QVBoxLayout(self.banner_widget)
        banner_layout.setContentsMargins(50, 50, 50, 50)
        banner_layout.addStretch(1)

        lbl_banner_title = QLabel("Đăng Ký", self.banner_widget)
        font_logo = QFont()
        font_logo.setPointSize(36)
        font_logo.setBold(True)
        lbl_banner_title.setFont(font_logo)
        lbl_banner_title.setStyleSheet("color: #FFFFFF; font-weight: 900;")

        lbl_banner_desc = QLabel("BẮT ĐẦU TRẢI NGHIỆM ĐĂNG KÝ PHÒNG HỌC THÔNG MINH", self.banner_widget)
        font_desc = QFont()
        font_desc.setPointSize(18)
        font_desc.setBold(True)
        lbl_banner_desc.setFont(font_desc)
        lbl_banner_desc.setStyleSheet("color: #FFFFFF;")
        lbl_banner_desc.setWordWrap(True)

        lbl_banner_sub = QLabel(
            "Tạo tài khoản Giảng viên để đăng ký sử dụng phòng lý thuyết, phòng thực hành "
            "hoặc phòng hội thảo phục vụ công tác giảng dạy một cách dễ dàng.",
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
        banner_layout.addStretch(1)

    def _setup_form_content(self) -> None:
        """Xây dựng các trường thông tin trong Form đăng ký."""
        form_layout = QVBoxLayout(self.form_widget)
        form_layout.setContentsMargins(60, 40, 60, 40)
        form_layout.setSpacing(12)

        # Tiêu đề Form
        lbl_title = QLabel("Tạo tài khoản mới", self.form_widget)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_desc = QLabel("Đăng ký tài khoản Giảng viên (sẽ duyệt bởi Ban quản trị)", self.form_widget)
        lbl_desc.setObjectName("lblSubTitle")

        form_layout.addWidget(lbl_title)
        form_layout.addWidget(lbl_desc)
        form_layout.addSpacing(10)

        # Họ và tên giảng viên
        lbl_fullname = QLabel("HỌ VÀ TÊN *", self.form_widget)
        lbl_fullname.setObjectName("lblFieldLabel")
        self.txt_fullname = QLineEdit(self.form_widget)
        self.txt_fullname.setPlaceholderText("Ví dụ: Nguyễn Văn A")
        self.txt_fullname.returnPressed.connect(self._on_register_clicked)

        # Tên tài khoản đăng nhập
        lbl_username = QLabel("TÊN ĐĂNG NHẬP *", self.form_widget)
        lbl_username.setObjectName("lblFieldLabel")
        self.txt_username = QLineEdit(self.form_widget)
        self.txt_username.setPlaceholderText("Ví dụ: nguyenvana")
        self.txt_username.returnPressed.connect(self._on_register_clicked)

        # Địa chỉ Email liên hệ
        lbl_email = QLabel("EMAIL *", self.form_widget)
        lbl_email.setObjectName("lblFieldLabel")
        self.txt_email = QLineEdit(self.form_widget)
        self.txt_email.setPlaceholderText("nguyenvana@school.edu.vn")
        self.txt_email.returnPressed.connect(self._on_register_clicked)

        # Số điện thoại liên lạc
        lbl_phone = QLabel("SỐ ĐIỆN THOẠI", self.form_widget)
        lbl_phone.setObjectName("lblFieldLabel")
        self.txt_phone = QLineEdit(self.form_widget)
        self.txt_phone.setPlaceholderText("Nhập số điện thoại di động...")
        self.txt_phone.returnPressed.connect(self._on_register_clicked)

        # Mật khẩu tài khoản
        lbl_password = QLabel("MẬT KHẨU *", self.form_widget)
        lbl_password.setObjectName("lblFieldLabel")
        self.txt_password = PasswordLineEdit(self.form_widget)
        self.txt_password.setPlaceholderText("Ít nhất 6 ký tự...")
        self.txt_password.returnPressed.connect(self._on_register_clicked)

        # Xác nhận mật khẩu
        lbl_confirm = QLabel("XÁC NHẬN MẬT KHẨU *", self.form_widget)
        lbl_confirm.setObjectName("lblFieldLabel")
        self.txt_confirm = PasswordLineEdit(self.form_widget)
        self.txt_confirm.setPlaceholderText("Nhập lại mật khẩu để kiểm tra...")
        self.txt_confirm.returnPressed.connect(self._on_register_clicked)

        # Thêm các thành phần nhập liệu vào layout
        form_layout.addWidget(lbl_fullname)
        form_layout.addWidget(self.txt_fullname)
        
        form_layout.addWidget(lbl_username)
        form_layout.addWidget(self.txt_username)
        
        form_layout.addWidget(lbl_email)
        form_layout.addWidget(self.txt_email)
        
        form_layout.addWidget(lbl_phone)
        form_layout.addWidget(self.txt_phone)
        
        form_layout.addWidget(lbl_password)
        form_layout.addWidget(self.txt_password)
        
        form_layout.addWidget(lbl_confirm)
        form_layout.addWidget(self.txt_confirm)

        # Nút hành động đăng ký
        self.btn_register = QPushButton("Đăng Ký Tài Khoản", self.form_widget)
        self.btn_register.setObjectName("btnPrimary")
        self.btn_register.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_register.clicked.connect(self._on_register_clicked)

        form_layout.addSpacing(10)
        form_layout.addWidget(self.btn_register)

        # Liên kết quay lại màn hình đăng nhập
        login_container = QHBoxLayout()
        login_container.addStretch()
        
        lbl_has_account = QLabel("Đã có tài khoản?", self.form_widget)
        lbl_has_account.setStyleSheet("color: #64748B; font-size: 13px;")
        
        self.btn_go_login = QPushButton("Đăng nhập tại đây", self.form_widget)
        self.btn_go_login.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_go_login.setStyleSheet(
            "color: #4F46E5; font-weight: bold; border: none; background: transparent; font-size: 13px;"
        )
        self.btn_go_login.clicked.connect(self.go_to_login.emit)

        login_container.addWidget(lbl_has_account)
        login_container.addWidget(self.btn_go_login)
        login_container.addStretch()

        form_layout.addLayout(login_container)

    def _on_register_clicked(self) -> None:
        """Xử lý sự kiện click Đăng ký, gom dữ liệu thành dict để gửi đi."""
        registration_data = {
            "username": self.txt_username.text().strip(),
            "password": self.txt_password.text().strip(),
            "confirm_password": self.txt_confirm.text().strip(),
            "full_name": self.txt_fullname.text().strip(),
            "email": self.txt_email.text().strip(),
            "phone": self.txt_phone.text().strip() if self.txt_phone.text().strip() else None,
        }
        self.register_submitted.emit(registration_data)

    def clear_inputs(self) -> None:
        """Làm trống form nhập liệu sau khi đăng ký thành công."""
        self.txt_username.clear()
        self.txt_password.clear()
        self.txt_confirm.clear()
        self.txt_password.hide_password()
        self.txt_confirm.hide_password()
        self.txt_fullname.clear()
        self.txt_email.clear()
        self.txt_phone.clear()
        self.txt_fullname.setFocus()
