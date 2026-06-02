"""
Thành phần thông báo Toast dùng chung (Toast Notification Component).
Hỗ trợ các loại thông báo: success, error, warning, info với hiệu ứng trượt (Slide) và mờ dần (Fade).
Được thiết kế theo phong cách giao diện Web phẳng, bo góc và màu sắc tương phản cao.
"""

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QPoint, QEasingCurve
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QGraphicsOpacityEffect, QFrame
from PyQt6.QtGui import QFont


class ToastNotification(QWidget):
    """
    Widget Toast thông báo tự động ẩn và có hiệu ứng animation mượt mà.
    Thường được hiển thị đè lên trên cửa sổ chính (MainWindow).
    """

    def __init__(
        self,
        parent: QWidget,
        message: str,
        toast_type: str = "success",
        duration: int = 3000,
    ) -> None:
        """
        Khởi tạo Toast Notification.
        
        :param parent: Widget cha (thường là MainWindow) để làm mốc định vị.
        :param message: Nội dung thông báo hiển thị.
        :param toast_type: Loại thông báo ('success', 'error', 'warning', 'info').
        :param duration: Thời gian hiển thị (mili giây) trước khi tự ẩn.
        """
        super().__init__(parent)
        
        # Đặt cờ cửa sổ ẩn viền mặc định của OS để tự vẽ viền bo tròn tùy biến.
        # Widget ngoài giữ nền trong suốt, phần card bên trong chịu trách nhiệm vẽ màu.
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.SubWindow)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setObjectName("ToastNotification")

        # Bảng màu theo chuẩn web app: nền nhạt dễ đọc, viền rõ, accent mạnh.
        # Không dùng emoji để tránh lỗi render font trên macOS/PyQt.
        colors = {
            "success": {
                "bg": "#ECFDF5",
                "border": "#A7F3D0",
                "accent": "#10B981",
                "text": "#064E3B",
                "icon_bg": "#D1FAE5",
                "icon": "OK",
            },
            "error": {
                "bg": "#FEF2F2",
                "border": "#FECACA",
                "accent": "#EF4444",
                "text": "#7F1D1D",
                "icon_bg": "#FEE2E2",
                "icon": "ERR",
            },
            "warning": {
                "bg": "#FFFBEB",
                "border": "#FDE68A",
                "accent": "#F59E0B",
                "text": "#78350F",
                "icon_bg": "#FEF3C7",
                "icon": "!",
            },
            "info": {
                "bg": "#EFF6FF",
                "border": "#BFDBFE",
                "accent": "#2563EB",
                "text": "#1E3A8A",
                "icon_bg": "#DBEAFE",
                "icon": "i",
            }
        }

        # Lấy cấu hình màu sắc tương ứng hoặc dùng mặc định là info
        cfg = colors.get(toast_type, colors["info"])

        outer_layout = QHBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.card = QFrame(self)
        self.card.setObjectName("toastCard")
        self.card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer_layout.addWidget(self.card)

        # Thiết lập bố cục ngang cho nội dung toast.
        layout = QHBoxLayout(self.card)
        layout.setContentsMargins(14, 12, 16, 12)
        layout.setSpacing(10)

        # Nhãn trạng thái ngắn, dùng chữ thay vì emoji để render ổn định.
        self.lbl_icon = QLabel(cfg["icon"], self)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_icon.setFixedSize(34, 28)
        self.lbl_icon.setStyleSheet(f"""
            QLabel {{
                background-color: {cfg['icon_bg']};
                color: {cfg['accent']};
                border: 1px solid {cfg['border']};
                border-radius: 8px;
                font-size: 11px;
                font-weight: 900;
            }}
        """)
        font_icon = QFont()
        font_icon.setPointSize(10)
        font_icon.setBold(True)
        self.lbl_icon.setFont(font_icon)

        # Label hiển thị thông điệp văn bản
        self.lbl_msg = QLabel(message, self)
        self.lbl_msg.setWordWrap(True)
        self.lbl_msg.setMinimumWidth(240)
        self.lbl_msg.setMaximumWidth(420)
        font_msg = QFont()
        font_msg.setBold(True)
        font_msg.setPointSize(10)
        self.lbl_msg.setFont(font_msg)
        self.lbl_msg.setStyleSheet(f"color: {cfg['text']}; background: transparent; border: none;")

        # Thêm các widget vào layout
        layout.addWidget(self.lbl_icon)
        layout.addWidget(self.lbl_msg)

        # Định dạng style sheet nhắm mục tiêu chính xác vào ToastNotification bằng ID
        self.card.setStyleSheet(f"""
            QFrame#toastCard {{
                background-color: {cfg['bg']};
                border: 1px solid {cfg['border']};
                border-left: 5px solid {cfg['accent']};
                border-radius: 10px;
            }}
        """)

        # Tạo hiệu ứng mờ dần (Opacity Effect) phục vụ Fade animation
        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)

        # Bộ hẹn giờ (QTimer) để tự động ẩn Toast sau khoảng thời gian duration
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.fade_out)
        self.timer.start(duration)

        # Tự động tính toán kích thước vừa vặn với nội dung text bên trong
        self.adjustSize()
        
        # Kích hoạt hiệu ứng xuất hiện trượt và mờ dần
        self.show_toast()

    def show_toast(self) -> None:
        """
        Thực hiện tính toán vị trí và chạy animation xuất hiện (Slide từ trên xuống & Fade In).
        """
        if not self.parent():
            return

        # Tính toán vị trí hiển thị: Góc trên bên phải cửa sổ cha, cách lề 20px
        parent_width = self.parent().width()
        toast_width = self.width()
        toast_height = self.height()

        start_x = parent_width - toast_width - 20
        start_y = -toast_height  # Bắt đầu từ vị trí ẩn phía trên màn hình
        end_y = 20               # Dừng lại cách mép trên 20px

        # Di chuyển widget tới vị trí bắt đầu ngoài khung nhìn
        self.move(start_x, start_y)
        self.show()

        # Animation trượt xuống (Slide)
        self.anim_slide = QPropertyAnimation(self, b"pos")
        self.anim_slide.setDuration(450)
        self.anim_slide.setStartValue(QPoint(start_x, start_y))
        self.anim_slide.setEndValue(QPoint(start_x, end_y))
        # Sử dụng đường cong OutBack tạo hiệu ứng nẩy nhẹ ở điểm dừng cực chuyên nghiệp
        self.anim_slide.setEasingCurve(QEasingCurve.Type.OutBack)

        # Animation mờ dần vào (Fade In)
        self.anim_fade = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.anim_fade.setDuration(350)
        self.anim_fade.setStartValue(0.0)
        self.anim_fade.setEndValue(1.0)

        # Chạy đồng thời cả 2 animation
        self.anim_slide.start()
        self.anim_fade.start()

    def fade_out(self) -> None:
        """
        Thực hiện hiệu ứng ẩn dần (Fade Out) và tự hủy giải phóng tài nguyên.
        """
        # Tạo hiệu ứng mờ dần về 0
        self.anim_fade_out = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.anim_fade_out.setDuration(300)
        self.anim_fade_out.setStartValue(1.0)
        self.anim_fade_out.setEndValue(0.0)
        # Khi kết thúc animation thì đóng và xóa widget khỏi bộ nhớ
        self.anim_fade_out.finished.connect(self.close)
        self.anim_fade_out.start()
