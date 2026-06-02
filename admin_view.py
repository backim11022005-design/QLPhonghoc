"""
Giao diện quản trị viên (Admin View).
Bao gồm thanh Sidebar bên trái và vùng làm việc chính bên phải.
Phân vùng làm việc dùng QStackedWidget để chuyển đổi giữa các chức năng:
1. Dashboard (Tổng quan thống kê)
2. Quản lý phòng học (Classroom Management)
3. Quản lý thiết bị (Device Management)
4. Duyệt yêu cầu đặt phòng (Booking Approvals)
5. Quản lý sự cố bảo trì (Maintenance Management)
6. Quản lý người dùng (User Management)
7. Nhật ký hoạt động (System Logs)
"""

from datetime import datetime, timedelta
from PyQt6.QtCore import pyqtSignal, Qt, QEvent
from PyQt6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QScrollArea,
    QLineEdit,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QGraphicsDropShadowEffect,
    QAbstractItemView,
    QSizePolicy,
    QTabWidget,
)
from PyQt6.QtGui import QFont, QColor, QPainter
from PyQt6.QtCharts import QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView, QPieSeries, QValueAxis

from app.views.components.classrooms.classroom_form_dialog import ClassroomFormDialog
from app.views.components.devices.device_form_dialog import DeviceFormDialog
from app.views.components.dialogs.confirm_dialog import ConfirmDialog
from app.views.components.dialogs.text_input_dialog import TextInputDialog
from app.views.components.users.user_form_dialog import UserFormDialog


def utc_to_vietnam_str(utc_str: str) -> str:
    """
    Chuyển đổi thời gian từ UTC (SQLite) sang múi giờ Việt Nam (+7)
    và định dạng hiển thị đẹp mắt: DD/MM/YYYY HH:mm:ss.
    """
    if not utc_str:
        return ""
    try:
        clean_str = utc_str.replace("T", " ")
        if "." in clean_str:
            clean_str = clean_str.split(".")[0]
        dt = datetime.strptime(clean_str, "%Y-%m-%d %H:%M:%S")
        vn_dt = dt + timedelta(hours=7)
        return vn_dt.strftime("%d/%m/%Y %H:%M:%S")
    except Exception:
        return utc_str


class DashboardBarChart(QWidget):
    """Widget biểu đồ cột nhẹ, vẽ bằng QPainter để dashboard hiển thị ổn định trên mọi môi trường."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = ""
        self.data: list[dict[str, int | str]] = []
        self.setMinimumHeight(320)
        self.setObjectName("dashboardChart")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def set_data(self, title: str, data: list[dict[str, int | str]]) -> None:
        self.title = title
        self.data = list(data)
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(24, 24, -24, -24)
        painter.setPen(QColor("#334155"))
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(12)
        painter.setFont(title_font)
        painter.drawText(rect.left(), rect.top(), rect.width(), 24, Qt.AlignmentFlag.AlignCenter, self.title)

        plot = rect.adjusted(36, 56, -12, -36)
        if plot.width() <= 0 or plot.height() <= 0:
            return

        values = [int(item.get("total", 0) or 0) for item in self.data]
        labels = [str(item.get("label", "")) for item in self.data]
        max_value = max(values + [1])

        painter.setFont(QFont())
        painter.setPen(QColor("#E2E8F0"))
        for index in range(6):
            y = plot.bottom() - int(plot.height() * index / 5)
            painter.drawLine(plot.left(), y, plot.right(), y)
            painter.setPen(QColor("#64748B"))
            painter.drawText(0, y - 8, plot.left() - 8, 18, Qt.AlignmentFlag.AlignRight, str(round(max_value * index / 5)))
            painter.setPen(QColor("#E2E8F0"))

        if not values:
            painter.setPen(QColor("#94A3B8"))
            painter.drawText(plot, Qt.AlignmentFlag.AlignCenter, "Chưa có dữ liệu")
            return

        slot_width = plot.width() / max(1, len(values))
        bar_width = max(22, min(58, int(slot_width * 0.48)))
        colors = ["#2563EB", "#10B981", "#F59E0B", "#EF4444", "#06B6D4", "#8B5CF6"]

        for index, value in enumerate(values):
            x = int(plot.left() + slot_width * index + (slot_width - bar_width) / 2)
            height = int(plot.height() * value / max_value)
            y = plot.bottom() - height
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(colors[index % len(colors)]))
            painter.drawRoundedRect(x, y, bar_width, height, 6, 6)

            painter.setPen(QColor("#1E293B"))
            painter.drawText(x - 12, y - 20, bar_width + 24, 18, Qt.AlignmentFlag.AlignCenter, str(value))
            painter.setPen(QColor("#475569"))
            painter.drawText(
                int(plot.left() + slot_width * index),
                plot.bottom() + 8,
                int(slot_width),
                28,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                labels[index],
            )


class AdminView(QWidget):
    """
    Giao diện Quản trị của Admin.
    Cung cấp các tín hiệu tương tác dữ liệu ra MainController để gọi các Services.
    """
    logout_requested = pyqtSignal()
    
    # Các tín hiệu tương tác dữ liệu
    refresh_stats_requested = pyqtSignal()
    load_classrooms_requested = pyqtSignal()
    load_devices_requested = pyqtSignal()
    load_bookings_requested = pyqtSignal()
    load_maintenance_requested = pyqtSignal()
    load_users_requested = pyqtSignal()
    load_logs_requested = pyqtSignal()

    # Tín hiệu hành động sửa đổi dữ liệu (sẽ được nối với controller)
    action_trigger = pyqtSignal(str, dict)  # (action_name, data_payload)

    def __init__(self) -> None:
        super().__init__()
        self._init_ui()

    def _apply_shadow(self, widget: QWidget, color: QColor = QColor(148, 163, 184, 60), blur_radius: int = 15, x_offset: int = 0, y_offset: int = 4) -> None:
        """Áp dụng hiệu ứng đổ bóng mềm mại kiểu Web cho Widget."""
        shadow = QGraphicsDropShadowEffect(widget)
        shadow.setColor(color)
        shadow.setBlurRadius(blur_radius)
        shadow.setOffset(x_offset, y_offset)
        widget.setGraphicsEffect(shadow)

    def _init_ui(self) -> None:
        """Thiết lập Layout ngang chính."""
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. THANH SIDEBAR BÊN TRÁI
        self.sidebar = QFrame(self)
        self.sidebar.setObjectName("sidebarContainer")
        self.sidebar.setFixedWidth(240)
        self._setup_sidebar()

        # 2. VÙNG NỘI DUNG CHÍNH BÊN PHẢI (QStackedWidget quản lý các sub-views)
        self.content_stack = QStackedWidget(self)
        self.content_stack.setObjectName("adminContentStack")
        
        # Khởi tạo các trang con trong stack
        self._init_sub_views()

        # Thêm vào layout tổng
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.content_stack)

        # Mặc định mở trang Dashboard đầu tiên
        self.switch_tab(0)

    def _setup_sidebar(self) -> None:
        """Cấu trúc thanh điều hướng Sidebar phía bên trái."""
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(15, 30, 15, 30)
        sidebar_layout.setSpacing(8)

        # Logo / Tiêu đề Admin
        lbl_logo = QLabel("Hệ thống QLPH", self.sidebar)
        lbl_logo.setStyleSheet("font-size: 20px; font-weight: 900; color: #4F46E5; padding-bottom: 20px;")
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(lbl_logo)

        # Định nghĩa các nút điều hướng menu
        self.menu_buttons = []
        menus = [
            ("📊  Trang tổng quan", 0),
            ("🏫  Quản lý phòng học", 1),
            ("🔌  Quản lý thiết bị", 2),
            ("📅  Duyệt yêu cầu đặt phòng", 3),
            ("🔧  Quản lý sự cố bảo trì", 4),
            ("👥  Quản lý người dùng", 5),
            ("📜  Nhật ký hoạt động", 6)
        ]

        for text, index in menus:
            btn = QPushButton(text, self.sidebar)
            btn.setObjectName("btnMenu")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            # Bind sự kiện chuyển trang kèm đổi trạng thái nút active
            btn.clicked.connect(lambda checked, idx=index: self.switch_tab(idx))
            sidebar_layout.addWidget(btn)
            self.menu_buttons.append(btn)

        sidebar_layout.addStretch(1)

        # Nút Đăng xuất ở dưới cùng Sidebar (Màu đỏ rực rỡ)
        self.btn_logout = QPushButton("🚪  Đăng xuất", self.sidebar)
        self.btn_logout.setObjectName("btnDanger")
        self.btn_logout.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_logout.clicked.connect(self.logout_requested.emit)
        sidebar_layout.addWidget(self.btn_logout)

    def switch_tab(self, index: int) -> None:
        """Chuyển màn hình tương ứng với tab được click trên Sidebar."""
        self.content_stack.setCurrentIndex(index)
        
        # Cập nhật trạng thái check các button trên sidebar để đổi màu QSS tương ứng
        for i, btn in enumerate(self.menu_buttons):
            btn.setChecked(i == index)

        # Phát tín hiệu tải lại dữ liệu khi chuyển trang
        if index == 0:
            self.refresh_stats_requested.emit()
        elif index == 1:
            self.load_classrooms_requested.emit()
        elif index == 2:
            self.load_devices_requested.emit()
        elif index == 3:
            self.load_bookings_requested.emit()
        elif index == 4:
            self.load_maintenance_requested.emit()
        elif index == 5:
            self.load_users_requested.emit()
        elif index == 6:
            self.load_logs_requested.emit()

    def _init_sub_views(self) -> None:
        """Khởi tạo toàn bộ các widget trang con để đưa vào QStackedWidget."""
        # Trang 0: Dashboard
        self.tab_dashboard = QWidget(self)
        self._setup_dashboard_tab()
        self.content_stack.addWidget(self.tab_dashboard)

        # Trang 1: Classrooms
        self.tab_classrooms = QWidget(self)
        self._setup_classrooms_tab()
        self.content_stack.addWidget(self.tab_classrooms)

        # Trang 2: Devices
        self.tab_devices = QWidget(self)
        self._setup_devices_tab()
        self.content_stack.addWidget(self.tab_devices)

        # Trang 3: Bookings
        self.tab_bookings = QWidget(self)
        self._setup_bookings_tab()
        self.content_stack.addWidget(self.tab_bookings)

        # Trang 4: Maintenance
        self.tab_maintenance = QWidget(self)
        self._setup_maintenance_tab()
        self.content_stack.addWidget(self.tab_maintenance)

        # Trang 5: Users
        self.tab_users = QWidget(self)
        self._setup_users_tab()
        self.content_stack.addWidget(self.tab_users)

        # Trang 6: Logs
        self.tab_logs = QWidget(self)
        self._setup_logs_tab()
        self.content_stack.addWidget(self.tab_logs)

    # ----------------------------------------------------
    # TRANG 0: DASHBOARD (TỔNG QUAN)
    # ----------------------------------------------------
    def _setup_dashboard_tab(self) -> None:
        # Bọc toàn bộ Dashboard vào QScrollArea để hỗ trợ co giãn tốt trên mọi kích thước màn hình
        scroll = QScrollArea(self.tab_dashboard)
        self.dashboard_scroll = scroll
        scroll.setObjectName("dashboardScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        scroll.viewport().setObjectName("dashboardScrollViewport")
        
        container = QWidget(scroll)
        container.setObjectName("dashboardContainer")
        container.setStyleSheet("background-color: #F8FAFC;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(25)

        # Tiêu đề
        lbl_title = QLabel("Bảng Điều Khiển Tổng Quan", container)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #0F172A; margin-bottom: 5px;")
        layout.addWidget(lbl_title)

        # Hàng Thống Kê nhanh (4 thẻ rực rỡ với đường viền trái màu sắc khác biệt)
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(20)

        # Định nghĩa các thẻ chứa thông tin thống kê với màu viền rực rỡ tương phản
        self.card_users = self._create_stat_card("TỔNG NGƯỜI DÙNG", "0", stats_layout, "#3B82F6")     # Blue
        self.card_rooms = self._create_stat_card("TỔNG PHÒNG HỌC", "0", stats_layout, "#10B981")     # Emerald Green
        self.card_pending = self._create_stat_card("YÊU CẦU ĐỢI DUYỆT", "0", stats_layout, "#F59E0B") # Amber
        self.card_tickets = self._create_stat_card("SỰ CỐ THIẾT BỊ", "0", stats_layout, "#EF4444")    # Red
        
        layout.addLayout(stats_layout)

        # PHẦN BIỂU ĐỒ (nhiều biểu đồ thống kê đặt theo lưới, có thể cuộn bằng con lăn)
        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(20)

        # Biểu đồ 1: Trạng thái phòng học
        self.chart_view_rooms = DashboardBarChart(container)
        self.chart_view_rooms.setMinimumHeight(320)
        self.chart_view_rooms.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        self._enable_dashboard_wheel_scroll(self.chart_view_rooms)
        charts_layout.addWidget(self.chart_view_rooms)

        # Biểu đồ 2: Trạng thái duyệt mượn phòng
        self.chart_view_bookings = DashboardBarChart(container)
        self.chart_view_bookings.setMinimumHeight(320)
        self.chart_view_bookings.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        self._enable_dashboard_wheel_scroll(self.chart_view_bookings)
        charts_layout.addWidget(self.chart_view_bookings)

        layout.addLayout(charts_layout)

        charts_layout_2 = QHBoxLayout()
        charts_layout_2.setSpacing(20)

        self.chart_view_buildings = DashboardBarChart(container)
        self.chart_view_buildings.setMinimumHeight(320)
        self.chart_view_buildings.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        self._enable_dashboard_wheel_scroll(self.chart_view_buildings)
        charts_layout_2.addWidget(self.chart_view_buildings)

        self.chart_view_maintenance = DashboardBarChart(container)
        self.chart_view_maintenance.setMinimumHeight(320)
        self.chart_view_maintenance.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        self._enable_dashboard_wheel_scroll(self.chart_view_maintenance)
        charts_layout_2.addWidget(self.chart_view_maintenance)

        layout.addLayout(charts_layout_2)

        self.chart_view_schedules = DashboardBarChart(container)
        self.chart_view_schedules.setMinimumHeight(340)
        self.chart_view_schedules.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;")
        self._enable_dashboard_wheel_scroll(self.chart_view_schedules)
        layout.addWidget(self.chart_view_schedules)

        # Container bọc bảng hiển thị tóm tắt nhật ký hoạt động mới nhất cho sang xịn mịn
        self.log_card = QFrame(container)
        self.log_card.setObjectName("logCardContainer")
        self.log_card.setStyleSheet("""
            QFrame#logCardContainer {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
            }
        """)
        
        log_card_layout = QVBoxLayout(self.log_card)
        log_card_layout.setContentsMargins(20, 20, 20, 20)
        log_card_layout.setSpacing(15)

        lbl_log_title = QLabel("Hoạt động hệ thống gần đây nhất", self.log_card)
        lbl_log_title.setStyleSheet("font-size: 16px; font-weight: 800; color: #0F172A;")
        log_card_layout.addWidget(lbl_log_title)

        self.tbl_dashboard_logs = QTableWidget(self.log_card)
        self.tbl_dashboard_logs.setColumnCount(3)
        self.tbl_dashboard_logs.setHorizontalHeaderLabels(["Thời gian", "Người thực hiện", "Hành động"])
        self.tbl_dashboard_logs.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tbl_dashboard_logs.verticalHeader().setVisible(False) # Ẩn cột số dòng thô kệch
        self.tbl_dashboard_logs.setMinimumHeight(240)
        self.tbl_dashboard_logs.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_dashboard_logs.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_dashboard_logs.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tbl_dashboard_logs.setShowGrid(False) # Ẩn lưới để giống giao diện web modern
        self.tbl_dashboard_logs.verticalHeader().setDefaultSectionSize(42) # Chiều cao dòng thông thoáng
        self._enable_dashboard_wheel_scroll(self.tbl_dashboard_logs.viewport())
        
        # Stylesheet riêng cho bảng log của dashboard để không có viền thô
        self.tbl_dashboard_logs.setStyleSheet("""
            QTableWidget {
                background-color: #FFFFFF;
                border: none;
            }
            QHeaderView::section {
                background-color: #F8FAFC;
                color: #475569;
                font-weight: bold;
                border: none;
                border-bottom: 2px solid #E2E8F0;
                padding: 10px;
            }
        """)
        log_card_layout.addWidget(self.tbl_dashboard_logs)

        layout.addWidget(self.log_card)

        scroll.setWidget(container)
        
        # Bố cục chính của tab
        tab_layout = QVBoxLayout(self.tab_dashboard)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.addWidget(scroll)

    def _enable_dashboard_wheel_scroll(self, widget: QWidget) -> None:
        """Cho phép cuộn dashboard bằng con lăn ngay cả khi trỏ chuột nằm trên chart/bảng."""
        widget.setProperty("forwardDashboardWheel", True)
        widget.installEventFilter(self)

    def eventFilter(self, watched, event):
        if (
            event.type() == QEvent.Type.Wheel
            and watched.property("forwardDashboardWheel")
            and hasattr(self, "dashboard_scroll")
        ):
            delta = event.angleDelta().y()
            if delta:
                scrollbar = self.dashboard_scroll.verticalScrollBar()
                scrollbar.setValue(scrollbar.value() - delta)
                event.accept()
                return True
        return super().eventFilter(watched, event)

    def _create_stat_card(self, title: str, val: str, parent_layout: QHBoxLayout, border_color: str = "#4F46E5") -> QFrame:
        """Helper tạo ra một thẻ thống kê bo tròn, nổi bật, có viền trái rực rỡ."""
        card = QFrame(self.tab_dashboard)
        card.setObjectName("statCard")
        card.setStyleSheet(f"""
            QFrame#statCard {{
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-left: 6px solid {border_color};
                border-radius: 12px;
            }}
        """)
        
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(8)

        lbl_t = QLabel(title, card)
        lbl_t.setObjectName("statTitle")
        lbl_t.setStyleSheet("font-size: 12px; font-weight: bold; color: #64748B; background: transparent;")
        
        lbl_v = QLabel(val, card)
        lbl_v.setObjectName("statValue")
        lbl_v.setStyleSheet("font-size: 28px; font-weight: 800; color: #0F172A; background: transparent;")

        card_layout.addWidget(lbl_t)
        card_layout.addWidget(lbl_v)
        parent_layout.addWidget(card)
        return card

    def _create_pie_chart(self, title: str, data_list: list) -> QChart:
        """Tạo biểu đồ tròn (Pie Chart) với chú thích đầy đủ."""
        chart = QChart()
        chart.setTitle(title)
        chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        chart.setBackgroundVisible(False)  # Tắt nền mặc định để hiển thị border-radius của QChartView đẹp mắt
        
        # Đặt font chữ cho tiêu đề biểu đồ
        font = QFont()
        font.setBold(True)
        font.setPointSize(12)
        chart.setTitleFont(font)

        series = QPieSeries()
        
        # Bảng màu rực rỡ tương phản cho các phần biểu đồ
        colors = ["#4F46E5", "#10B981", "#F59E0B", "#EF4444", "#06B6D4", "#EC4899"]
        
        for i, item in enumerate(data_list):
            label = item.get("label", "")
            total = item.get("total", 0)
            
            # Map trạng thái tiếng Anh sang tiếng Việt cho trực quan
            label_vi = {
                "available": "Trống",
                "in_use": "Đang sử dụng",
                "maintenance": "Bảo trì",
                "disabled": "Vô hiệu hóa",
                "pending": "Chờ duyệt",
                "approved": "Đã duyệt",
                "rejected": "Từ chối",
                "cancelled": "Đã hủy",
                "processing": "Đang xử lý",
                "resolved": "Đã xử lý",
            }.get(label, label)

            slice_item = series.append(f"{label_vi} ({total})", total)
            # Chọn màu rực rỡ tương phản
            slice_item.setBrush(QColor(colors[i % len(colors)]))
            slice_item.setBorderColor(QColor("#FFFFFF"))
            slice_item.setBorderWidth(2)
            # Hiển thị nhãn trực tiếp trên biểu đồ
            slice_item.setLabelVisible(False)

        chart.addSeries(series)
        series.setPieSize(0.68)
        
        # Cấu hình Legend (chú thích biểu đồ) nằm ở cạnh phải
        chart.legend().setVisible(True)
        chart.legend().setAlignment(Qt.AlignmentFlag.AlignRight)
        
        return chart

    def _create_bar_chart(self, title: str, data_list: list, *, label_key: str = "label") -> QChart:
        """Tạo biểu đồ cột dùng cho thống kê theo khu nhà hoặc theo tháng."""
        chart = QChart()
        chart.setTitle(title)
        chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        chart.setBackgroundVisible(False)

        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(12)
        chart.setTitleFont(title_font)

        values = [int(item.get("total", 0) or 0) for item in data_list]
        categories = [self._chart_label_text(str(item.get(label_key, ""))) for item in data_list]

        bar_set = QBarSet("Số lượng")
        for value in values:
            bar_set.append(value)
        bar_set.setColor(QColor("#2563EB"))
        bar_set.setBorderColor(QColor("#1D4ED8"))

        series = QBarSeries()
        series.append(bar_set)
        series.setBarWidth(0.55)
        chart.addSeries(series)

        axis_x = QBarCategoryAxis()
        axis_x.append(categories)
        chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        series.attachAxis(axis_x)

        axis_y = QValueAxis()
        axis_y.setRange(0, max(values + [1]))
        axis_y.setTickCount(6)
        axis_y.setLabelFormat("%d")
        chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(axis_y)

        chart.legend().setVisible(False)
        return chart

    def _chart_label_text(self, label: str) -> str:
        """Chuẩn hóa nhãn biểu đồ sang tiếng Việt để dashboard dễ đọc."""
        return {
            "available": "Trống",
            "in_use": "Đang dùng",
            "maintenance": "Bảo trì",
            "disabled": "Vô hiệu",
            "pending": "Chờ duyệt",
            "approved": "Đã duyệt",
            "rejected": "Từ chối",
            "cancelled": "Đã hủy",
            "processing": "Đang xử lý",
            "resolved": "Đã xử lý",
        }.get(label, label)

    def update_dashboard_stats(
        self,
        data: dict,
        recent_logs: list,
        room_stats: list = None,
        booking_stats: list = None,
        building_stats: list = None,
        maintenance_stats: list = None,
        schedule_stats: list = None,
    ) -> None:
        """Cập nhật dữ liệu từ Controller vào Dashboard, bao gồm cả hai biểu đồ."""
        # Cập nhật nhãn số liệu thống kê bằng các key chuẩn từ StatisticService
        self.card_users.findChild(QLabel, "statValue").setText(str(data.get("active_users", 0)))
        self.card_rooms.findChild(QLabel, "statValue").setText(str(data.get("total_classrooms", 0)))
        self.card_pending.findChild(QLabel, "statValue").setText(str(data.get("pending_booking_requests", 0)))
        self.card_tickets.findChild(QLabel, "statValue").setText(str(data.get("pending_maintenance_tickets", 0)))

        # Nạp bảng nhật ký gần đây (recent_logs chứa danh sách đối tượng ActivityLog)
        self.tbl_dashboard_logs.setRowCount(0)
        for i, log in enumerate(recent_logs):
            self.tbl_dashboard_logs.insertRow(i)
            # Chuyển đổi thời gian UTC sang Việt Nam (GMT+7)
            vn_time = utc_to_vietnam_str(log.created_at)
            self.tbl_dashboard_logs.setItem(i, 0, QTableWidgetItem(vn_time))
            self.tbl_dashboard_logs.setItem(i, 1, QTableWidgetItem(log.username or "Hệ thống"))
            self.tbl_dashboard_logs.setItem(i, 2, QTableWidgetItem(log.description or ""))

        # Cập nhật biểu đồ trạng thái phòng học
        if room_stats:
            self.chart_view_rooms.set_data("Trạng thái phòng học", self._normalize_chart_data(room_stats))

        # Cập nhật biểu đồ yêu cầu đặt phòng
        if booking_stats:
            self.chart_view_bookings.set_data("Tình trạng duyệt yêu cầu mượn phòng", self._normalize_chart_data(booking_stats))

        if building_stats:
            self.chart_view_buildings.set_data("Số phòng theo khu nhà", self._normalize_chart_data(building_stats))

        if maintenance_stats:
            self.chart_view_maintenance.set_data("Trạng thái sự cố bảo trì", self._normalize_chart_data(maintenance_stats))

        if schedule_stats:
            month_data = [
                {"label": f"T{item.get('month')}", "total": item.get("total", 0)}
                for item in schedule_stats
            ]
            self.chart_view_schedules.set_data("Lịch sử dụng phòng theo tháng", month_data)

    def _normalize_chart_data(self, data_list: list) -> list[dict[str, int | str]]:
        """Đổi nhãn thống kê sang tiếng Việt trước khi đưa vào biểu đồ tự vẽ."""
        return [
            {
                "label": self._chart_label_text(str(item.get("label", ""))),
                "total": int(item.get("total", 0) or 0),
            }
            for item in data_list
        ]

    # ----------------------------------------------------
    # TRANG 1: QUẢN LÝ PHÒNG HỌC (CLASSROOMS)
    # ----------------------------------------------------
    def _setup_classrooms_tab(self) -> None:
        self.classroom_page = 1
        self.classroom_page_size = 8
        self.buildings_list = []
        self.room_types_list = []
        self.filters_populated = False

        self.tab_classrooms.setObjectName("classroomsPage")
        layout = QVBoxLayout(self.tab_classrooms)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)
        
        # 1. Header (Tiêu đề + Nút thêm mới)
        header_layout = QHBoxLayout()
        lbl_title = QLabel("Danh sách Phòng học trong trường", self.tab_classrooms)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #0F172A;")
        header_layout.addWidget(lbl_title)
        header_layout.addStretch()

        self.btn_add_room = QPushButton("Thêm phòng mới", self.tab_classrooms)
        self.btn_add_room.setObjectName("primaryButton")
        self.btn_add_room.setFixedHeight(44)
        self.btn_add_room.setMinimumWidth(160)
        self.btn_add_room.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_room.clicked.connect(self._on_add_classroom_clicked)
        header_layout.addWidget(self.btn_add_room)
        layout.addLayout(header_layout)

        # 2. Bộ lọc tìm kiếm (Search & Filter Bar)
        filter_card = QFrame(self.tab_classrooms)
        filter_card.setObjectName("filterCard")
        self._apply_shadow(filter_card, QColor(148, 163, 184, 24), 18, 0, 6)
        
        filter_layout = QHBoxLayout(filter_card)
        filter_layout.setContentsMargins(24, 18, 24, 18)
        filter_layout.setSpacing(12)

        # Tìm kiếm text
        self.txt_search_room = QLineEdit(filter_card)
        self.txt_search_room.setObjectName("searchInput")
        self.txt_search_room.setPlaceholderText("Tìm kiếm mã phòng, tên phòng...")
        self.txt_search_room.setFixedHeight(44)
        self.txt_search_room.setMinimumWidth(280)
        self.txt_search_room.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_search_room.returnPressed.connect(self._trigger_classroom_search)
        filter_layout.addWidget(self.txt_search_room, 1)

        # Combo Tòa nhà
        self.cb_filter_building = QComboBox(filter_card)
        self.cb_filter_building.setObjectName("filterCombo")
        self.cb_filter_building.addItem("Tất cả tòa nhà", None)
        self.cb_filter_building.setMinimumWidth(170)
        self.cb_filter_building.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.cb_filter_building.setFixedHeight(44)
        self.cb_filter_building.currentIndexChanged.connect(self._trigger_classroom_search)
        filter_layout.addWidget(self.cb_filter_building)

        # Combo Loại phòng
        self.cb_filter_type = QComboBox(filter_card)
        self.cb_filter_type.setObjectName("filterCombo")
        self.cb_filter_type.addItem("Tất cả loại phòng", None)
        self.cb_filter_type.setMinimumWidth(170)
        self.cb_filter_type.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.cb_filter_type.setFixedHeight(44)
        self.cb_filter_type.currentIndexChanged.connect(self._trigger_classroom_search)
        filter_layout.addWidget(self.cb_filter_type)

        # Combo Trạng thái
        self.cb_filter_status = QComboBox(filter_card)
        self.cb_filter_status.setObjectName("filterCombo")
        self.cb_filter_status.addItem("Tất cả trạng thái", None)
        self.cb_filter_status.addItem("Trống", "available")
        self.cb_filter_status.addItem("Đang sử dụng", "in_use")
        self.cb_filter_status.addItem("Bảo trì", "maintenance")
        self.cb_filter_status.addItem("Vô hiệu hóa", "disabled")
        self.cb_filter_status.setMinimumWidth(170)
        self.cb_filter_status.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.cb_filter_status.setFixedHeight(44)
        self.cb_filter_status.currentIndexChanged.connect(self._trigger_classroom_search)
        filter_layout.addWidget(self.cb_filter_status)

        # Nút Lọc/Tìm kiếm
        btn_filter = QPushButton("Tìm kiếm", filter_card)
        btn_filter.setObjectName("primaryButton")
        btn_filter.setFixedHeight(44)
        btn_filter.setMinimumWidth(128)
        btn_filter.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        btn_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_filter.clicked.connect(self._trigger_classroom_search)
        filter_layout.addWidget(btn_filter)

        layout.addWidget(filter_card)

        # 3. Card chứa Bảng dữ liệu phòng học
        table_card = QFrame(self.tab_classrooms)
        table_card.setObjectName("tableCard")
        self._apply_shadow(table_card, QColor(148, 163, 184, 24), 18, 0, 6)
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(20, 20, 20, 20)
        table_card_layout.setSpacing(0)

        self.tbl_rooms = QTableWidget(table_card)
        self.tbl_rooms.setObjectName("roomTable")
        self.tbl_rooms.setColumnCount(8)
        self.tbl_rooms.setHorizontalHeaderLabels([
            "Mã phòng", "Tên phòng", "Tòa nhà", "Loại phòng", "Tầng", "Sức chứa", "Trạng thái", "Hành động"
        ])
        
        # Thiết lập cột co giãn thông minh
        header = self.tbl_rooms.horizontalHeader()
        header.setObjectName("roomTableHeader")
        header.setVisible(True)
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setMinimumHeight(48)
        header.setFixedHeight(48)
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Fixed)
        self.tbl_rooms.setColumnWidth(0, 92)
        self.tbl_rooms.setColumnWidth(2, 130)
        self.tbl_rooms.setColumnWidth(3, 150)
        self.tbl_rooms.setColumnWidth(4, 72)
        self.tbl_rooms.setColumnWidth(5, 100)
        self.tbl_rooms.setColumnWidth(6, 150)
        self.tbl_rooms.setColumnWidth(7, 190)

        self.tbl_rooms.verticalHeader().setVisible(False)
        self.tbl_rooms.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_rooms.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_rooms.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tbl_rooms.setShowGrid(False)
        self.tbl_rooms.setAlternatingRowColors(True)
        self.tbl_rooms.verticalHeader().setDefaultSectionSize(64)
        self.tbl_rooms.setWordWrap(False)
        self.tbl_rooms.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tbl_rooms.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.tbl_rooms.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        
        table_card_layout.addWidget(self.tbl_rooms)
        layout.addWidget(table_card)

        # 4. Phân trang (Pagination Bar)
        pagination_layout = QHBoxLayout()
        pagination_layout.setContentsMargins(8, 4, 8, 0)
        
        self.lbl_pagination_info = QLabel("Đang tải dữ liệu...", self.tab_classrooms)
        self.lbl_pagination_info.setStyleSheet("color: #64748B; font-weight: bold; font-size: 13px;")
        pagination_layout.addWidget(self.lbl_pagination_info)
        pagination_layout.addStretch()

        self.btn_prev_page = QPushButton("Trang trước", self.tab_classrooms)
        self.btn_prev_page.setObjectName("btnSecondary")
        self.btn_prev_page.setFixedHeight(38)
        self.btn_prev_page.setMinimumWidth(120)
        self.btn_prev_page.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev_page.clicked.connect(self._on_prev_page_clicked)
        pagination_layout.addWidget(self.btn_prev_page)

        self.btn_next_page = QPushButton("Trang sau", self.tab_classrooms)
        self.btn_next_page.setObjectName("btnSecondary")
        self.btn_next_page.setFixedHeight(38)
        self.btn_next_page.setMinimumWidth(120)
        self.btn_next_page.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next_page.clicked.connect(self._on_next_page_clicked)
        pagination_layout.addWidget(self.btn_next_page)
        
        layout.addLayout(pagination_layout)

    def get_classroom_search_keyword(self) -> str:
        return self.txt_search_room.text().strip()

    def get_classroom_filter_building(self) -> int | None:
        idx = self.cb_filter_building.currentIndex()
        if idx <= 0:
            return None
        return self.cb_filter_building.itemData(idx)

    def get_classroom_filter_type(self) -> int | None:
        idx = self.cb_filter_type.currentIndex()
        if idx <= 0:
            return None
        return self.cb_filter_type.itemData(idx)

    def get_classroom_filter_status(self) -> str | None:
        idx = self.cb_filter_status.currentIndex()
        if idx <= 0:
            return None
        return self.cb_filter_status.itemData(idx)

    def get_classroom_current_page(self) -> int:
        return getattr(self, "classroom_page", 1)

    def get_classroom_page_size(self) -> int:
        return getattr(self, "classroom_page_size", 8)

    def is_classroom_filters_populated(self) -> bool:
        return getattr(self, "filters_populated", False)

    def populate_classroom_filters(self, buildings: list, room_types: list) -> None:
        self.buildings_list = buildings
        self.room_types_list = room_types
        
        self.cb_filter_building.blockSignals(True)
        self.cb_filter_type.blockSignals(True)
        
        self.cb_filter_building.clear()
        self.cb_filter_building.addItem("Tất cả tòa nhà", None)
        for b in buildings:
            self.cb_filter_building.addItem(f"{b['name']} ({b['code']})", b["id"])
            
        self.cb_filter_type.clear()
        self.cb_filter_type.addItem("Tất cả loại phòng", None)
        for t in room_types:
            self.cb_filter_type.addItem(t["name"], t["id"])
            
        self.cb_filter_building.blockSignals(False)
        self.cb_filter_type.blockSignals(False)
        self.filters_populated = True

    def _trigger_classroom_search(self) -> None:
        self.classroom_page = 1
        self.load_classrooms_requested.emit()

    def _on_prev_page_clicked(self) -> None:
        if self.classroom_page > 1:
            self.classroom_page -= 1
            self.load_classrooms_requested.emit()

    def _on_next_page_clicked(self) -> None:
        if self.classroom_page < getattr(self, "classroom_total_pages", 1):
            self.classroom_page += 1
            self.load_classrooms_requested.emit()

    def _create_pagination_bar(self, parent: QWidget, prev_slot, next_slot) -> tuple[QHBoxLayout, QLabel, QPushButton, QPushButton]:
        """Tạo thanh phân trang dùng chung cho các bảng quản trị."""
        pagination_layout = QHBoxLayout()
        pagination_layout.setContentsMargins(8, 4, 8, 0)

        label = QLabel("Đang tải dữ liệu...", parent)
        label.setObjectName("paginationLabel")
        label.setStyleSheet("color: #64748B; font-weight: bold; font-size: 13px;")
        pagination_layout.addWidget(label)
        pagination_layout.addStretch()

        btn_prev = QPushButton("Trang trước", parent)
        btn_prev.setObjectName("btnSecondary")
        btn_prev.setFixedHeight(38)
        btn_prev.setMinimumWidth(120)
        btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_prev.clicked.connect(prev_slot)
        pagination_layout.addWidget(btn_prev)

        btn_next = QPushButton("Trang sau", parent)
        btn_next.setObjectName("btnSecondary")
        btn_next.setFixedHeight(38)
        btn_next.setMinimumWidth(120)
        btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_next.clicked.connect(next_slot)
        pagination_layout.addWidget(btn_next)
        return pagination_layout, label, btn_prev, btn_next

    def _paginate_items(
        self,
        items: list,
        *,
        page_attr: str,
        page_size_attr: str,
        total_pages_attr: str,
    ) -> tuple[list, int, int, int, int]:
        """Cắt dữ liệu theo trang hiện tại và tự hiệu chỉnh nếu trang vượt quá tổng trang."""
        import math

        page_size = getattr(self, page_size_attr, 10)
        total_items = len(items)
        total_pages = max(1, math.ceil(total_items / page_size))
        page = min(max(1, getattr(self, page_attr, 1)), total_pages)
        setattr(self, page_attr, page)
        setattr(self, total_pages_attr, total_pages)

        start = (page - 1) * page_size
        return items[start:start + page_size], page, total_pages, total_items, page_size

    def _update_pagination_state(
        self,
        label: QLabel,
        btn_prev: QPushButton,
        btn_next: QPushButton,
        *,
        page: int,
        total_pages: int,
        total_items: int,
        unit_name: str,
    ) -> None:
        """Cập nhật nhãn và trạng thái nút phân trang theo dữ liệu đã lọc."""
        label.setText(f"Trang {page} / {total_pages} (Tổng {total_items} {unit_name})")
        btn_prev.setEnabled(page > 1)
        btn_next.setEnabled(page < total_pages)

    def update_classrooms_table(self, rooms: list, page: int = 1, page_size: int = 8, total_items: int = 0) -> None:
        """Nạp dữ liệu phòng học lên bảng kèm phân trang và nút hành động."""
        self.classroom_page = page
        self.classroom_page_size = page_size
        
        import math
        total_pages = math.ceil(total_items / page_size) if total_items > 0 else 1
        self.classroom_total_pages = total_pages
        
        self.lbl_pagination_info.setText(f"Trang {page} / {total_pages} (Tổng {total_items} phòng)")
        self.btn_prev_page.setEnabled(page > 1)
        self.btn_next_page.setEnabled(page < total_pages)

        self.tbl_rooms.setRowCount(0)
        for i, r in enumerate(rooms):
            self.tbl_rooms.insertRow(i)
            self.tbl_rooms.setRowHeight(i, 64)
            
            # Căn giữa các cột mã phòng, tầng, sức chứa
            item_code = QTableWidgetItem(r.code)
            item_code.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_rooms.setItem(i, 0, item_code)
            
            self.tbl_rooms.setItem(i, 1, QTableWidgetItem(r.name))
            self.tbl_rooms.setItem(i, 2, QTableWidgetItem(r.building_name))
            self.tbl_rooms.setItem(i, 3, QTableWidgetItem(r.room_type_name))
            
            item_floor = QTableWidgetItem(str(r.floor))
            item_floor.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_rooms.setItem(i, 4, item_floor)
            
            item_capacity = QTableWidgetItem(str(r.capacity))
            item_capacity.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_rooms.setItem(i, 5, item_capacity)

            # Cột trạng thái: Vẽ badge bo tròn màu sắc dịu nhẹ
            status = r.status
            status_text = {
                "available": "Trống",
                "in_use": "Đang sử dụng",
                "maintenance": "Bảo trì",
                "disabled": "Vô hiệu hóa"
            }.get(status, status)
            
            badge_widget = QWidget(self.tbl_rooms)
            badge_layout = QHBoxLayout(badge_widget)
            badge_layout.setContentsMargins(0, 0, 0, 0)
            badge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            lbl_status = QLabel(status_text, badge_widget)
            lbl_status.setObjectName("roomStatusBadge")
            lbl_status.setProperty("status", status)
            lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_status.setMinimumWidth(104)
            lbl_status.setFixedHeight(28)
            lbl_status.setStyleSheet(self._status_badge_stylesheet(status))
            
            badge_layout.addWidget(lbl_status)
            self.tbl_rooms.setCellWidget(i, 6, badge_widget)

            # Cột cuối: Nút hành động Sửa / Xóa đồng bộ chiều cao và khoảng cách
            actions_widget = QWidget(self.tbl_rooms)
            actions_widget.setObjectName("tableActionWidget")
            action_layout = QHBoxLayout(actions_widget)
            action_layout.setContentsMargins(4, 0, 4, 0)
            action_layout.setSpacing(8)
            action_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            btn_edit = QPushButton("Sửa", actions_widget)
            btn_edit.setObjectName("editButton")
            btn_edit.setFixedSize(76, 34)
            btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_edit.clicked.connect(lambda _, item=r: self._on_edit_classroom_clicked(item))

            btn_delete = QPushButton("Xóa", actions_widget)
            btn_delete.setObjectName("deleteButton")
            btn_delete.setFixedSize(76, 34)
            btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_delete.clicked.connect(lambda _, item=r: self._on_delete_classroom_clicked(item))

            action_layout.addWidget(btn_edit)
            action_layout.addWidget(btn_delete)
            self.tbl_rooms.setCellWidget(i, 7, actions_widget)

        self.tbl_rooms.resizeRowsToContents()
        for row in range(self.tbl_rooms.rowCount()):
            self.tbl_rooms.setRowHeight(row, 64)

    def _status_badge_stylesheet(self, status: str) -> str:
        styles = {
            "available": ("#DCFCE7", "#16A34A"),
            "in_use": ("#FEE2E2", "#DC2626"),
            "maintenance": ("#FEF3C7", "#D97706"),
            "disabled": ("#F1F5F9", "#64748B"),
        }
        background, color = styles.get(status, ("#E2E8F0", "#475569"))
        return f"""
            QLabel#roomStatusBadge {{
                background-color: {background};
                color: {color};
                border: none;
                border-radius: 14px;
                padding: 0 10px;
                font-size: 12px;
                font-weight: 700;
            }}
        """

    def _on_add_classroom_clicked(self) -> None:
        """Mở form thêm phòng học và phát signal với payload giữ nguyên contract cũ."""
        dialog = ClassroomFormDialog(
            self,
            title="Thêm phòng học mới",
            buildings=self.buildings_list,
            room_types=self.room_types_list,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.action_trigger.emit("add_classroom", dialog.get_payload())

    def _on_edit_classroom_clicked(self, classroom) -> None:
        """Mở form chỉnh sửa phòng học và phát signal với payload giữ nguyên contract cũ."""
        dialog = ClassroomFormDialog(
            self,
            title=f"Chỉnh sửa phòng học - {classroom.code}",
            buildings=self.buildings_list,
            room_types=self.room_types_list,
            classroom=classroom,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.action_trigger.emit("edit_classroom", dialog.get_payload())

    def _on_delete_classroom_clicked(self, classroom) -> None:
        """Xác nhận trước khi xóa phòng học bằng dialog dùng chung."""
        confirmed = ConfirmDialog.confirm_delete(
            self,
            title="Xác nhận xóa phòng học",
            message=f"Bạn có chắc chắn muốn xóa phòng học {classroom.code} - {classroom.name}?\n\n"
            "Nếu phòng học đã có lịch giảng dạy hoặc đăng ký mượn, hệ thống sẽ tự động vô hiệu hóa (disabled) phòng học này để bảo toàn dữ liệu.",
        )
        if confirmed:
            self.action_trigger.emit("delete_classroom", {"classroom_id": classroom.id})

    # ----------------------------------------------------
    # TRANG 2: QUẢN LÝ THIẾT BỊ (DEVICES)
    # ----------------------------------------------------
    def _setup_devices_tab(self) -> None:
        self.device_classrooms_list = []
        self.device_types_list = []
        self.all_devices_list = []
        self.device_page = 1
        self.device_page_size = 8
        self.device_filters_populated = False

        self.tab_devices.setObjectName("devicesPage")
        layout = QVBoxLayout(self.tab_devices)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        header_layout = QHBoxLayout()
        lbl_title = QLabel("Quản lý thiết bị trong phòng học", self.tab_devices)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #0F172A;")
        header_layout.addWidget(lbl_title)
        header_layout.addStretch()

        self.btn_add_device = QPushButton("Thêm thiết bị", self.tab_devices)
        self.btn_add_device.setObjectName("primaryButton")
        self.btn_add_device.setFixedHeight(44)
        self.btn_add_device.setMinimumWidth(150)
        self.btn_add_device.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_device.clicked.connect(self._on_add_device_clicked)
        header_layout.addWidget(self.btn_add_device)
        layout.addLayout(header_layout)

        filter_card = QFrame(self.tab_devices)
        filter_card.setObjectName("filterCard")
        self._apply_shadow(filter_card, QColor(148, 163, 184, 24), 18, 0, 6)
        filter_layout = QHBoxLayout(filter_card)
        filter_layout.setContentsMargins(24, 18, 24, 18)
        filter_layout.setSpacing(12)

        self.txt_search_device = QLineEdit(filter_card)
        self.txt_search_device.setObjectName("searchInput")
        self.txt_search_device.setPlaceholderText("Tìm theo phòng, mã phòng, loại thiết bị...")
        self.txt_search_device.setFixedHeight(44)
        self.txt_search_device.setMinimumWidth(280)
        self.txt_search_device.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_search_device.returnPressed.connect(self._apply_device_filters)
        filter_layout.addWidget(self.txt_search_device, 1)

        self.cb_filter_device_classroom = QComboBox(filter_card)
        self.cb_filter_device_classroom.setObjectName("filterCombo")
        self.cb_filter_device_classroom.addItem("Tất cả phòng", None)
        self.cb_filter_device_classroom.setMinimumWidth(190)
        self.cb_filter_device_classroom.setFixedHeight(44)
        self.cb_filter_device_classroom.currentIndexChanged.connect(self._apply_device_filters)
        filter_layout.addWidget(self.cb_filter_device_classroom)

        self.cb_filter_device_type = QComboBox(filter_card)
        self.cb_filter_device_type.setObjectName("filterCombo")
        self.cb_filter_device_type.addItem("Tất cả thiết bị", None)
        self.cb_filter_device_type.setMinimumWidth(190)
        self.cb_filter_device_type.setFixedHeight(44)
        self.cb_filter_device_type.currentIndexChanged.connect(self._apply_device_filters)
        filter_layout.addWidget(self.cb_filter_device_type)

        self.cb_filter_device_condition = QComboBox(filter_card)
        self.cb_filter_device_condition.setObjectName("filterCombo")
        self.cb_filter_device_condition.addItem("Tất cả tình trạng", None)
        for text, value in DeviceFormDialog.CONDITION_OPTIONS:
            self.cb_filter_device_condition.addItem(text, value)
        self.cb_filter_device_condition.setMinimumWidth(180)
        self.cb_filter_device_condition.setFixedHeight(44)
        self.cb_filter_device_condition.currentIndexChanged.connect(self._apply_device_filters)
        filter_layout.addWidget(self.cb_filter_device_condition)

        btn_filter = QPushButton("Tìm kiếm", filter_card)
        btn_filter.setObjectName("primaryButton")
        btn_filter.setFixedHeight(44)
        btn_filter.setMinimumWidth(128)
        btn_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_filter.clicked.connect(self._apply_device_filters)
        filter_layout.addWidget(btn_filter)
        layout.addWidget(filter_card)

        table_card = QFrame(self.tab_devices)
        table_card.setObjectName("tableCard")
        self._apply_shadow(table_card, QColor(148, 163, 184, 24), 18, 0, 6)
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(20, 20, 20, 20)
        table_card_layout.setSpacing(0)

        self.tbl_devices = QTableWidget(table_card)
        self.tbl_devices.setObjectName("deviceTable")
        self.tbl_devices.setColumnCount(7)
        self.tbl_devices.setHorizontalHeaderLabels([
            "Mã phòng", "Tên phòng", "Loại thiết bị", "Số lượng", "Tình trạng", "Ghi chú", "Hành động"
        ])
        header = self.tbl_devices.horizontalHeader()
        header.setObjectName("deviceTableHeader")
        header.setVisible(True)
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setMinimumHeight(48)
        header.setFixedHeight(48)
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self.tbl_devices.setColumnWidth(0, 100)
        self.tbl_devices.setColumnWidth(2, 180)
        self.tbl_devices.setColumnWidth(3, 100)
        self.tbl_devices.setColumnWidth(4, 150)
        self.tbl_devices.setColumnWidth(6, 190)
        self.tbl_devices.verticalHeader().setVisible(False)
        self.tbl_devices.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_devices.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_devices.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tbl_devices.setShowGrid(False)
        self.tbl_devices.setAlternatingRowColors(True)
        self.tbl_devices.verticalHeader().setDefaultSectionSize(64)
        self.tbl_devices.setWordWrap(False)
        self.tbl_devices.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tbl_devices.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.tbl_devices.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        table_card_layout.addWidget(self.tbl_devices)
        layout.addWidget(table_card)

        device_pagination, self.lbl_device_pagination_info, self.btn_device_prev_page, self.btn_device_next_page = self._create_pagination_bar(
            self.tab_devices,
            self._on_prev_device_page_clicked,
            self._on_next_device_page_clicked,
        )
        layout.addLayout(device_pagination)

    def populate_device_options(self, classrooms: list, device_types: list) -> None:
        """Nạp danh mục phòng và loại thiết bị cho filter/form thiết bị."""
        self.device_classrooms_list = classrooms
        self.device_types_list = device_types
        self.cb_filter_device_classroom.blockSignals(True)
        self.cb_filter_device_type.blockSignals(True)
        self.cb_filter_device_classroom.clear()
        self.cb_filter_device_classroom.addItem("Tất cả phòng", None)
        for classroom in classrooms:
            self.cb_filter_device_classroom.addItem(f"{classroom.code} - {classroom.name}", classroom.id)
        self.cb_filter_device_type.clear()
        self.cb_filter_device_type.addItem("Tất cả thiết bị", None)
        for device_type in device_types:
            self.cb_filter_device_type.addItem(device_type["name"], device_type["id"])
        self.cb_filter_device_classroom.blockSignals(False)
        self.cb_filter_device_type.blockSignals(False)
        self.device_filters_populated = True

    def update_devices_table(self, devices: list) -> None:
        """Cập nhật dữ liệu thiết bị phòng học lên bảng."""
        self.all_devices_list = list(devices)
        self.device_page = 1
        self._render_devices_table(self._filter_devices(self.all_devices_list))

    def _apply_device_filters(self) -> None:
        self.device_page = 1
        self._render_devices_table(self._filter_devices(self.all_devices_list))

    def _filter_devices(self, devices: list) -> list:
        keyword = self.txt_search_device.text().strip().lower()
        classroom_id = self.cb_filter_device_classroom.currentData()
        device_type_id = self.cb_filter_device_type.currentData()
        condition = self.cb_filter_device_condition.currentData()
        filtered = []
        for device in devices:
            haystack = " ".join([
                device.classroom_code,
                device.classroom_name,
                device.device_type_name,
                device.note or "",
            ]).lower()
            if keyword and keyword not in haystack:
                continue
            if classroom_id is not None and device.classroom_id != classroom_id:
                continue
            if device_type_id is not None and device.device_type_id != device_type_id:
                continue
            if condition is not None and device.condition_status != condition:
                continue
            filtered.append(device)
        return filtered

    def _render_devices_table(self, devices: list) -> None:
        devices, page, total_pages, total_items, _ = self._paginate_items(
            devices,
            page_attr="device_page",
            page_size_attr="device_page_size",
            total_pages_attr="device_total_pages",
        )
        self._update_pagination_state(
            self.lbl_device_pagination_info,
            self.btn_device_prev_page,
            self.btn_device_next_page,
            page=page,
            total_pages=total_pages,
            total_items=total_items,
            unit_name="thiết bị",
        )
        self.tbl_devices.setRowCount(0)
        for i, d in enumerate(devices):
            self.tbl_devices.insertRow(i)
            self.tbl_devices.setRowHeight(i, 64)
            item_code = QTableWidgetItem(d.classroom_code)
            item_code.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_devices.setItem(i, 0, item_code)
            self.tbl_devices.setItem(i, 1, QTableWidgetItem(d.classroom_name))
            self.tbl_devices.setItem(i, 2, QTableWidgetItem(d.device_type_name))
            item_quantity = QTableWidgetItem(str(d.quantity))
            item_quantity.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_devices.setItem(i, 3, item_quantity)

            badge_widget = QWidget(self.tbl_devices)
            badge_layout = QHBoxLayout(badge_widget)
            badge_layout.setContentsMargins(0, 0, 0, 0)
            badge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_condition = QLabel(self._device_condition_text(d.condition_status), badge_widget)
            lbl_condition.setObjectName("deviceConditionBadge")
            lbl_condition.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_condition.setMinimumWidth(104)
            lbl_condition.setFixedHeight(28)
            lbl_condition.setStyleSheet(self._device_condition_stylesheet(d.condition_status))
            badge_layout.addWidget(lbl_condition)
            self.tbl_devices.setCellWidget(i, 4, badge_widget)
            self.tbl_devices.setItem(i, 5, QTableWidgetItem(d.note or ""))

            actions_widget = QWidget(self.tbl_devices)
            actions_widget.setObjectName("tableActionWidget")
            action_layout = QHBoxLayout(actions_widget)
            action_layout.setContentsMargins(4, 0, 4, 0)
            action_layout.setSpacing(8)
            action_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            btn_edit = QPushButton("Sửa", actions_widget)
            btn_edit.setObjectName("editButton")
            btn_edit.setFixedSize(76, 34)
            btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_edit.clicked.connect(lambda _, item=d: self._on_edit_device_clicked(item))
            btn_delete = QPushButton("Xóa", actions_widget)
            btn_delete.setObjectName("deleteButton")
            btn_delete.setFixedSize(76, 34)
            btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_delete.clicked.connect(lambda _, item=d: self._on_delete_device_clicked(item))
            action_layout.addWidget(btn_edit)
            action_layout.addWidget(btn_delete)
            self.tbl_devices.setCellWidget(i, 6, actions_widget)

    def _on_prev_device_page_clicked(self) -> None:
        if self.device_page > 1:
            self.device_page -= 1
            self._render_devices_table(self._filter_devices(self.all_devices_list))

    def _on_next_device_page_clicked(self) -> None:
        if self.device_page < getattr(self, "device_total_pages", 1):
            self.device_page += 1
            self._render_devices_table(self._filter_devices(self.all_devices_list))

    def _on_add_device_clicked(self) -> None:
        """Mở form thêm thiết bị vào phòng học."""
        dialog = DeviceFormDialog(
            self,
            title="Thêm thiết bị vào phòng",
            classrooms=self.device_classrooms_list,
            device_types=self.device_types_list,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.action_trigger.emit("add_classroom_device", dialog.get_payload())

    def _on_edit_device_clicked(self, classroom_device) -> None:
        """Mở form chỉnh sửa số lượng và tình trạng thiết bị trong phòng."""
        dialog = DeviceFormDialog(
            self,
            title=f"Cập nhật thiết bị - {classroom_device.classroom_code}",
            classrooms=self.device_classrooms_list,
            device_types=self.device_types_list,
            classroom_device=classroom_device,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.action_trigger.emit("edit_classroom_device", dialog.get_payload())

    def _on_delete_device_clicked(self, classroom_device) -> None:
        """Xác nhận trước khi xóa thiết bị khỏi phòng."""
        confirmed = ConfirmDialog.confirm_delete(
            self,
            title="Xác nhận xóa thiết bị",
            message=(
                f"Bạn có chắc chắn muốn xóa {classroom_device.device_type_name} "
                f"khỏi phòng {classroom_device.classroom_code}?"
            ),
        )
        if confirmed:
            self.action_trigger.emit("delete_classroom_device", {"classroom_device_id": classroom_device.id})

    def _device_condition_text(self, condition: str) -> str:
        return {
            "good": "Tốt",
            "repairing": "Đang sửa",
            "broken": "Hỏng",
            "lost": "Thất lạc",
        }.get(condition, condition)

    def _device_condition_stylesheet(self, condition: str) -> str:
        styles = {
            "good": ("#DCFCE7", "#16A34A"),
            "repairing": ("#FEF3C7", "#D97706"),
            "broken": ("#FEE2E2", "#DC2626"),
            "lost": ("#F1F5F9", "#64748B"),
        }
        background, color = styles.get(condition, ("#E2E8F0", "#475569"))
        return f"""
            QLabel#deviceConditionBadge {{
                background-color: {background};
                color: {color};
                border: none;
                border-radius: 14px;
                padding: 0 10px;
                font-size: 12px;
                font-weight: 700;
            }}
        """

    # ----------------------------------------------------
    # TRANG 3: DUYỆT YÊU CẦU ĐẶT PHÒNG (BOOKINGS)
    # ----------------------------------------------------
    def _setup_bookings_tab(self) -> None:
        self.all_bookings_list = []
        self.booking_page = 1
        self.booking_page_size = 8
        self.tab_bookings.setObjectName("bookingsPage")
        layout = QVBoxLayout(self.tab_bookings)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        lbl_title = QLabel("Duyệt yêu cầu mượn phòng học", self.tab_bookings)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #0F172A;")
        layout.addWidget(lbl_title)

        filter_card = QFrame(self.tab_bookings)
        filter_card.setObjectName("filterCard")
        self._apply_shadow(filter_card, QColor(148, 163, 184, 24), 18, 0, 6)
        filter_layout = QHBoxLayout(filter_card)
        filter_layout.setContentsMargins(24, 18, 24, 18)
        filter_layout.setSpacing(12)

        self.txt_search_booking = QLineEdit(filter_card)
        self.txt_search_booking.setObjectName("searchInput")
        self.txt_search_booking.setPlaceholderText("Tìm theo người đăng ký, phòng, mục đích...")
        self.txt_search_booking.setFixedHeight(44)
        self.txt_search_booking.setMinimumWidth(320)
        self.txt_search_booking.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_search_booking.returnPressed.connect(self._apply_booking_filters)
        filter_layout.addWidget(self.txt_search_booking, 1)

        self.cb_filter_booking_status = QComboBox(filter_card)
        self.cb_filter_booking_status.setObjectName("filterCombo")
        self.cb_filter_booking_status.addItem("Tất cả trạng thái", None)
        self.cb_filter_booking_status.addItem("Chờ duyệt", "pending")
        self.cb_filter_booking_status.addItem("Đã duyệt", "approved")
        self.cb_filter_booking_status.addItem("Từ chối", "rejected")
        self.cb_filter_booking_status.addItem("Đã hủy", "cancelled")
        self.cb_filter_booking_status.setMinimumWidth(180)
        self.cb_filter_booking_status.setFixedHeight(44)
        self.cb_filter_booking_status.currentIndexChanged.connect(self._apply_booking_filters)
        filter_layout.addWidget(self.cb_filter_booking_status)

        btn_filter = QPushButton("Tìm kiếm", filter_card)
        btn_filter.setObjectName("primaryButton")
        btn_filter.setFixedHeight(44)
        btn_filter.setMinimumWidth(128)
        btn_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_filter.clicked.connect(self._apply_booking_filters)
        filter_layout.addWidget(btn_filter)
        layout.addWidget(filter_card)

        table_card = QFrame(self.tab_bookings)
        table_card.setObjectName("tableCard")
        self._apply_shadow(table_card, QColor(148, 163, 184, 24), 18, 0, 6)
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(20, 20, 20, 20)
        table_card_layout.setSpacing(0)

        self.tbl_bookings = QTableWidget(table_card)
        self.tbl_bookings.setObjectName("bookingTable")
        self.tbl_bookings.setColumnCount(8)
        self.tbl_bookings.setHorizontalHeaderLabels([
            "ID", "Người đăng ký", "Phòng học", "Ngày mượn", "Thời gian", "Mục đích", "Trạng thái", "Hành động"
        ])
        header = self.tbl_bookings.horizontalHeader()
        header.setObjectName("bookingTableHeader")
        header.setVisible(True)
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setMinimumHeight(48)
        header.setFixedHeight(48)
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Fixed)
        self.tbl_bookings.setColumnWidth(0, 72)
        self.tbl_bookings.setColumnWidth(1, 170)
        self.tbl_bookings.setColumnWidth(3, 120)
        self.tbl_bookings.setColumnWidth(4, 140)
        self.tbl_bookings.setColumnWidth(6, 140)
        self.tbl_bookings.setColumnWidth(7, 190)
        self.tbl_bookings.verticalHeader().setVisible(False)
        self.tbl_bookings.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_bookings.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_bookings.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tbl_bookings.setShowGrid(False)
        self.tbl_bookings.setAlternatingRowColors(True)
        self.tbl_bookings.verticalHeader().setDefaultSectionSize(64)
        self.tbl_bookings.setWordWrap(False)
        self.tbl_bookings.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table_card_layout.addWidget(self.tbl_bookings)
        layout.addWidget(table_card)

        booking_pagination, self.lbl_booking_pagination_info, self.btn_booking_prev_page, self.btn_booking_next_page = self._create_pagination_bar(
            self.tab_bookings,
            self._on_prev_booking_page_clicked,
            self._on_next_booking_page_clicked,
        )
        layout.addLayout(booking_pagination)

    def update_bookings_table(self, bookings: list) -> None:
        """Nạp danh sách đặt phòng và vẽ nút Duyệt / Từ chối."""
        self.all_bookings_list = list(bookings)
        self.booking_page = 1
        self._render_bookings_table(self._filter_bookings(self.all_bookings_list))

    def _apply_booking_filters(self) -> None:
        self.booking_page = 1
        self._render_bookings_table(self._filter_bookings(self.all_bookings_list))

    def _filter_bookings(self, bookings: list) -> list:
        keyword = self.txt_search_booking.text().strip().lower()
        status = self.cb_filter_booking_status.currentData()
        filtered = []
        for booking in bookings:
            haystack = " ".join([
                str(booking.id),
                booking.requested_by_full_name,
                booking.classroom_code,
                booking.classroom_name,
                booking.purpose,
            ]).lower()
            if keyword and keyword not in haystack:
                continue
            if status is not None and booking.status != status:
                continue
            filtered.append(booking)
        return filtered

    def _render_bookings_table(self, bookings: list) -> None:
        bookings, page, total_pages, total_items, _ = self._paginate_items(
            bookings,
            page_attr="booking_page",
            page_size_attr="booking_page_size",
            total_pages_attr="booking_total_pages",
        )
        self._update_pagination_state(
            self.lbl_booking_pagination_info,
            self.btn_booking_prev_page,
            self.btn_booking_next_page,
            page=page,
            total_pages=total_pages,
            total_items=total_items,
            unit_name="yêu cầu",
        )
        self.tbl_bookings.setRowCount(0)
        for i, b in enumerate(bookings):
            self.tbl_bookings.insertRow(i)
            self.tbl_bookings.setRowHeight(i, 64)
            item_id = QTableWidgetItem(str(b.id))
            item_id.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_bookings.setItem(i, 0, item_id)
            self.tbl_bookings.setItem(i, 1, QTableWidgetItem(b.requested_by_full_name))
            self.tbl_bookings.setItem(i, 2, QTableWidgetItem(f"{b.classroom_code} - {b.classroom_name}"))
            self.tbl_bookings.setItem(i, 3, QTableWidgetItem(b.booking_date))
            self.tbl_bookings.setItem(i, 4, QTableWidgetItem(f"{b.start_time} - {b.end_time}"))
            self.tbl_bookings.setItem(i, 5, QTableWidgetItem(b.purpose))

            badge_widget = QWidget(self.tbl_bookings)
            badge_layout = QHBoxLayout(badge_widget)
            badge_layout.setContentsMargins(0, 0, 0, 0)
            badge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_status = QLabel(self._booking_status_text(b.status), badge_widget)
            lbl_status.setObjectName("bookingStatusBadge")
            lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_status.setMinimumWidth(104)
            lbl_status.setFixedHeight(28)
            lbl_status.setStyleSheet(self._booking_status_stylesheet(b.status))
            badge_layout.addWidget(lbl_status)
            self.tbl_bookings.setCellWidget(i, 6, badge_widget)

            if b.status == "pending":
                actions_widget = QWidget(self.tbl_bookings)
                actions_widget.setObjectName("tableActionWidget")
                action_layout = QHBoxLayout(actions_widget)
                action_layout.setContentsMargins(4, 0, 4, 0)
                action_layout.setSpacing(8)
                action_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
                btn_approve = QPushButton("Duyệt", actions_widget)
                btn_approve.setObjectName("approveButton")
                btn_approve.setFixedSize(76, 34)
                btn_approve.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_approve.clicked.connect(lambda _, item=b: self._on_approve_booking(item.id))
                btn_reject = QPushButton("Từ chối", actions_widget)
                btn_reject.setObjectName("deleteButton")
                btn_reject.setFixedSize(76, 34)
                btn_reject.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_reject.clicked.connect(lambda _, item=b: self._on_reject_booking(item.id))
                action_layout.addWidget(btn_approve)
                action_layout.addWidget(btn_reject)
                self.tbl_bookings.setCellWidget(i, 7, actions_widget)
            else:
                self.tbl_bookings.setItem(i, 7, QTableWidgetItem("Đã xử lý"))

    def _on_prev_booking_page_clicked(self) -> None:
        if self.booking_page > 1:
            self.booking_page -= 1
            self._render_bookings_table(self._filter_bookings(self.all_bookings_list))

    def _on_next_booking_page_clicked(self) -> None:
        if self.booking_page < getattr(self, "booking_total_pages", 1):
            self.booking_page += 1
            self._render_bookings_table(self._filter_bookings(self.all_bookings_list))

    def _on_approve_booking(self, booking_id: int) -> None:
        confirmed = ConfirmDialog.confirm_delete(
            self,
            title="Xác nhận duyệt yêu cầu",
            message="Bạn có chắc chắn muốn duyệt yêu cầu mượn phòng này? Hệ thống sẽ tạo lịch sử dụng phòng tương ứng.",
            confirm_text="Duyệt",
        )
        if confirmed:
            self.action_trigger.emit("approve_booking", {"booking_id": booking_id})

    def _on_reject_booking(self, booking_id: int) -> None:
        dialog = TextInputDialog(
            self,
            title="Từ chối yêu cầu mượn phòng",
            label="Nhập lý do từ chối để người đăng ký biết cần điều chỉnh gì:",
            placeholder="Ví dụ: Phòng đã được ưu tiên cho lịch học chính khóa...",
            confirm_text="Từ chối",
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.action_trigger.emit("reject_booking", {
                "booking_id": booking_id,
                "reason": dialog.value(),
            })

    def _booking_status_text(self, status: str) -> str:
        return {
            "pending": "Chờ duyệt",
            "approved": "Đã duyệt",
            "rejected": "Từ chối",
            "cancelled": "Đã hủy",
        }.get(status, status)

    def _booking_status_stylesheet(self, status: str) -> str:
        styles = {
            "pending": ("#FEF3C7", "#D97706"),
            "approved": ("#DCFCE7", "#16A34A"),
            "rejected": ("#FEE2E2", "#DC2626"),
            "cancelled": ("#F1F5F9", "#64748B"),
        }
        background, color = styles.get(status, ("#E2E8F0", "#475569"))
        return f"""
            QLabel#bookingStatusBadge {{
                background-color: {background};
                color: {color};
                border: none;
                border-radius: 14px;
                padding: 0 10px;
                font-size: 12px;
                font-weight: 700;
            }}
        """

    # ----------------------------------------------------
    # TRANG 4: QUẢN LÝ SỰ CỐ BẢO TRÌ (MAINTENANCE)
    # ----------------------------------------------------
    def _setup_maintenance_tab(self) -> None:
        self.all_maintenance_list = []
        self.maintenance_page = 1
        self.maintenance_page_size = 8
        self.tab_maintenance.setObjectName("maintenancePage")
        layout = QVBoxLayout(self.tab_maintenance)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        lbl_title = QLabel("Quản lý sự cố bảo trì phòng học", self.tab_maintenance)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #0F172A;")
        layout.addWidget(lbl_title)

        filter_card = QFrame(self.tab_maintenance)
        filter_card.setObjectName("filterCard")
        self._apply_shadow(filter_card, QColor(148, 163, 184, 24), 18, 0, 6)
        filter_layout = QHBoxLayout(filter_card)
        filter_layout.setContentsMargins(24, 18, 24, 18)
        filter_layout.setSpacing(12)

        self.txt_search_maintenance = QLineEdit(filter_card)
        self.txt_search_maintenance.setObjectName("searchInput")
        self.txt_search_maintenance.setPlaceholderText("Tìm theo phòng, người báo, tiêu đề, mô tả...")
        self.txt_search_maintenance.setFixedHeight(44)
        self.txt_search_maintenance.setMinimumWidth(320)
        self.txt_search_maintenance.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_search_maintenance.returnPressed.connect(self._apply_maintenance_filters)
        filter_layout.addWidget(self.txt_search_maintenance, 1)

        self.cb_filter_maintenance_priority = QComboBox(filter_card)
        self.cb_filter_maintenance_priority.setObjectName("filterCombo")
        self.cb_filter_maintenance_priority.addItem("Tất cả mức độ", None)
        self.cb_filter_maintenance_priority.addItem("Thấp", "low")
        self.cb_filter_maintenance_priority.addItem("Trung bình", "medium")
        self.cb_filter_maintenance_priority.addItem("Cao", "high")
        self.cb_filter_maintenance_priority.setMinimumWidth(160)
        self.cb_filter_maintenance_priority.setFixedHeight(44)
        self.cb_filter_maintenance_priority.currentIndexChanged.connect(self._apply_maintenance_filters)
        filter_layout.addWidget(self.cb_filter_maintenance_priority)

        self.cb_filter_maintenance_status = QComboBox(filter_card)
        self.cb_filter_maintenance_status.setObjectName("filterCombo")
        self.cb_filter_maintenance_status.addItem("Tất cả trạng thái", None)
        self.cb_filter_maintenance_status.addItem("Chờ xử lý", "pending")
        self.cb_filter_maintenance_status.addItem("Đang xử lý", "processing")
        self.cb_filter_maintenance_status.addItem("Đã xử lý", "resolved")
        self.cb_filter_maintenance_status.addItem("Đã hủy", "cancelled")
        self.cb_filter_maintenance_status.setMinimumWidth(180)
        self.cb_filter_maintenance_status.setFixedHeight(44)
        self.cb_filter_maintenance_status.currentIndexChanged.connect(self._apply_maintenance_filters)
        filter_layout.addWidget(self.cb_filter_maintenance_status)

        btn_filter = QPushButton("Tìm kiếm", filter_card)
        btn_filter.setObjectName("primaryButton")
        btn_filter.setFixedHeight(44)
        btn_filter.setMinimumWidth(128)
        btn_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_filter.clicked.connect(self._apply_maintenance_filters)
        filter_layout.addWidget(btn_filter)
        layout.addWidget(filter_card)

        table_card = QFrame(self.tab_maintenance)
        table_card.setObjectName("tableCard")
        self._apply_shadow(table_card, QColor(148, 163, 184, 24), 18, 0, 6)
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(20, 20, 20, 20)
        table_card_layout.setSpacing(0)

        self.tbl_maintenance = QTableWidget(table_card)
        self.tbl_maintenance.setObjectName("maintenanceTable")
        self.tbl_maintenance.setColumnCount(8)
        self.tbl_maintenance.setHorizontalHeaderLabels([
            "ID", "Phòng", "Người báo", "Tiêu đề", "Mức độ", "Trạng thái", "Ghi chú xử lý", "Hành động"
        ])
        header = self.tbl_maintenance.horizontalHeader()
        header.setObjectName("maintenanceTableHeader")
        header.setVisible(True)
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setMinimumHeight(48)
        header.setFixedHeight(48)
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Fixed)
        self.tbl_maintenance.setColumnWidth(0, 72)
        self.tbl_maintenance.setColumnWidth(2, 160)
        self.tbl_maintenance.setColumnWidth(4, 120)
        self.tbl_maintenance.setColumnWidth(5, 140)
        self.tbl_maintenance.setColumnWidth(7, 260)
        self.tbl_maintenance.verticalHeader().setVisible(False)
        self.tbl_maintenance.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_maintenance.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_maintenance.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tbl_maintenance.setShowGrid(False)
        self.tbl_maintenance.setAlternatingRowColors(True)
        self.tbl_maintenance.verticalHeader().setDefaultSectionSize(64)
        self.tbl_maintenance.setWordWrap(False)
        self.tbl_maintenance.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table_card_layout.addWidget(self.tbl_maintenance)
        layout.addWidget(table_card)

        maintenance_pagination, self.lbl_maintenance_pagination_info, self.btn_maintenance_prev_page, self.btn_maintenance_next_page = self._create_pagination_bar(
            self.tab_maintenance,
            self._on_prev_maintenance_page_clicked,
            self._on_next_maintenance_page_clicked,
        )
        layout.addLayout(maintenance_pagination)

    def update_maintenance_table(self, tickets: list) -> None:
        """Cập nhật dữ liệu lỗi và nút phân công xử lý sự cố."""
        self.all_maintenance_list = list(tickets)
        self.maintenance_page = 1
        self._render_maintenance_table(self._filter_maintenance(self.all_maintenance_list))

    def _apply_maintenance_filters(self) -> None:
        self.maintenance_page = 1
        self._render_maintenance_table(self._filter_maintenance(self.all_maintenance_list))

    def _filter_maintenance(self, tickets: list) -> list:
        keyword = self.txt_search_maintenance.text().strip().lower()
        priority = self.cb_filter_maintenance_priority.currentData()
        status = self.cb_filter_maintenance_status.currentData()
        filtered = []
        for ticket in tickets:
            haystack = " ".join([
                str(ticket.id),
                ticket.classroom_code,
                ticket.classroom_name,
                ticket.reported_by_full_name,
                ticket.title,
                ticket.description,
                ticket.resolution_note or "",
            ]).lower()
            if keyword and keyword not in haystack:
                continue
            if priority is not None and ticket.priority != priority:
                continue
            if status is not None and ticket.status != status:
                continue
            filtered.append(ticket)
        return filtered

    def _render_maintenance_table(self, tickets: list) -> None:
        tickets, page, total_pages, total_items, _ = self._paginate_items(
            tickets,
            page_attr="maintenance_page",
            page_size_attr="maintenance_page_size",
            total_pages_attr="maintenance_total_pages",
        )
        self._update_pagination_state(
            self.lbl_maintenance_pagination_info,
            self.btn_maintenance_prev_page,
            self.btn_maintenance_next_page,
            page=page,
            total_pages=total_pages,
            total_items=total_items,
            unit_name="sự cố",
        )
        self.tbl_maintenance.setRowCount(0)
        for i, t in enumerate(tickets):
            self.tbl_maintenance.insertRow(i)
            self.tbl_maintenance.setRowHeight(i, 64)
            item_id = QTableWidgetItem(str(t.id))
            item_id.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_maintenance.setItem(i, 0, item_id)
            self.tbl_maintenance.setItem(i, 1, QTableWidgetItem(f"{t.classroom_code} - {t.classroom_name}"))
            self.tbl_maintenance.setItem(i, 2, QTableWidgetItem(t.reported_by_full_name))
            self.tbl_maintenance.setItem(i, 3, QTableWidgetItem(t.title))
            self.tbl_maintenance.setCellWidget(i, 4, self._create_maintenance_badge(
                self._maintenance_priority_text(t.priority),
                self._maintenance_priority_stylesheet(t.priority),
                "maintenancePriorityBadge",
            ))
            self.tbl_maintenance.setCellWidget(i, 5, self._create_maintenance_badge(
                self._maintenance_status_text(t.status),
                self._maintenance_status_stylesheet(t.status),
                "maintenanceStatusBadge",
            ))
            self.tbl_maintenance.setItem(i, 6, QTableWidgetItem(t.resolution_note or ""))
            self.tbl_maintenance.setCellWidget(i, 7, self._create_maintenance_actions(t))

    def _on_prev_maintenance_page_clicked(self) -> None:
        if self.maintenance_page > 1:
            self.maintenance_page -= 1
            self._render_maintenance_table(self._filter_maintenance(self.all_maintenance_list))

    def _on_next_maintenance_page_clicked(self) -> None:
        if self.maintenance_page < getattr(self, "maintenance_total_pages", 1):
            self.maintenance_page += 1
            self._render_maintenance_table(self._filter_maintenance(self.all_maintenance_list))

    def _create_maintenance_badge(self, text: str, stylesheet: str, object_name: str) -> QWidget:
        widget = QWidget(self.tbl_maintenance)
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label = QLabel(text, widget)
        label.setObjectName(object_name)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setMinimumWidth(92)
        label.setFixedHeight(28)
        label.setStyleSheet(stylesheet)
        layout.addWidget(label)
        return widget

    def _create_maintenance_actions(self, ticket) -> QWidget:
        widget = QWidget(self.tbl_maintenance)
        widget.setObjectName("tableActionWidget")
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if ticket.status == "pending":
            btn_process = QPushButton("Xử lý", widget)
            btn_process.setObjectName("approveButton")
            btn_process.setFixedSize(76, 34)
            btn_process.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_process.clicked.connect(lambda _, item=ticket: self._on_process_maintenance_clicked(item.id))
            layout.addWidget(btn_process)
        if ticket.status in {"pending", "processing"}:
            btn_resolve = QPushButton("Hoàn tất", widget)
            btn_resolve.setObjectName("approveButton")
            btn_resolve.setFixedSize(76, 34)
            btn_resolve.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_resolve.clicked.connect(lambda _, item=ticket: self._on_resolve_maintenance_clicked(item.id))
            btn_cancel = QPushButton("Hủy", widget)
            btn_cancel.setObjectName("deleteButton")
            btn_cancel.setFixedSize(76, 34)
            btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_cancel.clicked.connect(lambda _, item=ticket: self._on_cancel_maintenance_clicked(item.id))
            layout.addWidget(btn_resolve)
            layout.addWidget(btn_cancel)
        if ticket.status in {"resolved", "cancelled"}:
            label = QLabel("Đã xử lý", widget)
            label.setStyleSheet("color: #64748B; font-weight: 700; background: transparent;")
            layout.addWidget(label)
        return widget

    def _on_process_maintenance_clicked(self, ticket_id: int) -> None:
        self.action_trigger.emit("update_maintenance_status", {
            "ticket_id": ticket_id,
            "status": "processing",
            "resolution_note": None,
        })

    def _on_resolve_maintenance_clicked(self, ticket_id: int) -> None:
        dialog = TextInputDialog(
            self,
            title="Hoàn tất xử lý sự cố",
            label="Nhập ghi chú xử lý để lưu lại kết quả bảo trì:",
            placeholder="Ví dụ: Đã thay dây HDMI và kiểm tra hoạt động ổn định...",
            confirm_text="Hoàn tất",
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.action_trigger.emit("update_maintenance_status", {
                "ticket_id": ticket_id,
                "status": "resolved",
                "resolution_note": dialog.value(),
            })

    def _on_cancel_maintenance_clicked(self, ticket_id: int) -> None:
        confirmed = ConfirmDialog.confirm_delete(
            self,
            title="Xác nhận hủy sự cố",
            message="Bạn có chắc chắn muốn hủy phiếu sự cố này? Trạng thái sẽ chuyển sang đã hủy.",
            confirm_text="Hủy phiếu",
        )
        if confirmed:
            self.action_trigger.emit("update_maintenance_status", {
                "ticket_id": ticket_id,
                "status": "cancelled",
                "resolution_note": "Hủy phiếu xử lý sự cố.",
            })

    def _maintenance_priority_text(self, priority: str) -> str:
        return {"low": "Thấp", "medium": "Trung bình", "high": "Cao"}.get(priority, priority)

    def _maintenance_status_text(self, status: str) -> str:
        return {
            "pending": "Chờ xử lý",
            "processing": "Đang xử lý",
            "resolved": "Đã xử lý",
            "cancelled": "Đã hủy",
        }.get(status, status)

    def _maintenance_priority_stylesheet(self, priority: str) -> str:
        styles = {
            "low": ("#DCFCE7", "#16A34A"),
            "medium": ("#FEF3C7", "#D97706"),
            "high": ("#FEE2E2", "#DC2626"),
        }
        background, color = styles.get(priority, ("#E2E8F0", "#475569"))
        return self._badge_stylesheet("maintenancePriorityBadge", background, color)

    def _maintenance_status_stylesheet(self, status: str) -> str:
        styles = {
            "pending": ("#FEF3C7", "#D97706"),
            "processing": ("#DBEAFE", "#2563EB"),
            "resolved": ("#DCFCE7", "#16A34A"),
            "cancelled": ("#F1F5F9", "#64748B"),
        }
        background, color = styles.get(status, ("#E2E8F0", "#475569"))
        return self._badge_stylesheet("maintenanceStatusBadge", background, color)

    def _badge_stylesheet(self, object_name: str, background: str, color: str) -> str:
        return f"""
            QLabel#{object_name} {{
                background-color: {background};
                color: {color};
                border: none;
                border-radius: 14px;
                padding: 0 10px;
                font-size: 12px;
                font-weight: 700;
            }}
        """

    # ----------------------------------------------------
    # TRANG 5: QUẢN LÝ NGƯỜI DÙNG (USER MANAGEMENT)
    # ----------------------------------------------------
    def _setup_users_tab(self) -> None:
        self.all_users_list = []
        self.user_page = 1
        self.user_page_size = 8
        self.tab_users.setObjectName("usersPage")
        layout = QVBoxLayout(self.tab_users)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        # Header (Tiêu đề + Nút thêm người dùng)
        header_layout = QHBoxLayout()
        lbl_title = QLabel("Quản lý tài khoản người dùng", self.tab_users)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #0F172A;")
        header_layout.addWidget(lbl_title)
        header_layout.addStretch()

        self.btn_add_user = QPushButton("Thêm tài khoản mới", self.tab_users)
        self.btn_add_user.setObjectName("primaryButton")
        self.btn_add_user.setFixedHeight(44)
        self.btn_add_user.setMinimumWidth(180)
        self.btn_add_user.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_user.clicked.connect(self._on_add_user_clicked)
        header_layout.addWidget(self.btn_add_user)
        layout.addLayout(header_layout)

        filter_card = QFrame(self.tab_users)
        filter_card.setObjectName("filterCard")
        self._apply_shadow(filter_card, QColor(148, 163, 184, 24), 18, 0, 6)
        filter_layout = QHBoxLayout(filter_card)
        filter_layout.setContentsMargins(24, 18, 24, 18)
        filter_layout.setSpacing(12)

        self.txt_search_user = QLineEdit(filter_card)
        self.txt_search_user.setObjectName("searchInput")
        self.txt_search_user.setPlaceholderText("Tìm theo tên đăng nhập, họ tên, email, số điện thoại...")
        self.txt_search_user.setFixedHeight(44)
        self.txt_search_user.setMinimumWidth(320)
        self.txt_search_user.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_search_user.returnPressed.connect(self._apply_user_filters)
        filter_layout.addWidget(self.txt_search_user, 1)

        self.cb_filter_user_role = QComboBox(filter_card)
        self.cb_filter_user_role.setObjectName("filterCombo")
        self.cb_filter_user_role.addItem("Tất cả vai trò", None)
        self.cb_filter_user_role.addItem("Admin", "admin")
        self.cb_filter_user_role.addItem("Nhân viên", "staff")
        self.cb_filter_user_role.addItem("Giảng viên", "teacher")
        self.cb_filter_user_role.addItem("Học sinh", "student")
        self.cb_filter_user_role.setMinimumWidth(160)
        self.cb_filter_user_role.setFixedHeight(44)
        self.cb_filter_user_role.currentIndexChanged.connect(self._apply_user_filters)
        filter_layout.addWidget(self.cb_filter_user_role)

        self.cb_filter_user_status = QComboBox(filter_card)
        self.cb_filter_user_status.setObjectName("filterCombo")
        self.cb_filter_user_status.addItem("Tất cả trạng thái", None)
        self.cb_filter_user_status.addItem("Chờ duyệt", "pending")
        self.cb_filter_user_status.addItem("Hoạt động", "active")
        self.cb_filter_user_status.addItem("Bị khóa", "locked")
        self.cb_filter_user_status.setMinimumWidth(170)
        self.cb_filter_user_status.setFixedHeight(44)
        self.cb_filter_user_status.currentIndexChanged.connect(self._apply_user_filters)
        filter_layout.addWidget(self.cb_filter_user_status)

        btn_filter = QPushButton("Tìm kiếm", filter_card)
        btn_filter.setObjectName("primaryButton")
        btn_filter.setFixedHeight(44)
        btn_filter.setMinimumWidth(128)
        btn_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_filter.clicked.connect(self._apply_user_filters)
        filter_layout.addWidget(btn_filter)
        layout.addWidget(filter_card)

        self.user_tabs = QTabWidget(self.tab_users)
        self.user_tabs.setObjectName("userTabs")

        profile_card = QFrame(self.user_tabs)
        profile_card.setObjectName("tableCard")
        self._apply_shadow(profile_card, QColor(148, 163, 184, 20), 14, 0, 4)
        profile_layout = QVBoxLayout(profile_card)
        profile_layout.setContentsMargins(20, 20, 20, 20)
        profile_layout.setSpacing(0)

        self.tbl_user_profiles = QTableWidget(profile_card)
        self.tbl_user_profiles.setObjectName("userTable")
        self.tbl_user_profiles.setColumnCount(7)
        self.tbl_user_profiles.setHorizontalHeaderLabels([
            "ID", "Họ tên", "Tên đăng nhập", "Email", "SĐT", "Vai trò", "Trạng thái"
        ])
        profile_header = self.tbl_user_profiles.horizontalHeader()
        profile_header.setObjectName("userTableHeader")
        profile_header.setVisible(True)
        profile_header.setHighlightSections(False)
        profile_header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        profile_header.setMinimumHeight(48)
        profile_header.setFixedHeight(48)
        profile_header.setStretchLastSection(False)
        profile_header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        profile_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        profile_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        profile_header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        profile_header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        profile_header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        profile_header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        profile_header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self.tbl_user_profiles.setColumnWidth(0, 72)
        self.tbl_user_profiles.setColumnWidth(2, 150)
        self.tbl_user_profiles.setColumnWidth(4, 130)
        self.tbl_user_profiles.setColumnWidth(5, 120)
        self.tbl_user_profiles.setColumnWidth(6, 130)
        self._configure_user_table(self.tbl_user_profiles)
        profile_layout.addWidget(self.tbl_user_profiles)

        account_card = QFrame(self.user_tabs)
        account_card.setObjectName("tableCard")
        self._apply_shadow(account_card, QColor(148, 163, 184, 20), 14, 0, 4)
        account_layout = QVBoxLayout(account_card)
        account_layout.setContentsMargins(20, 20, 20, 20)
        account_layout.setSpacing(0)

        self.tbl_users = QTableWidget(account_card)
        self.tbl_users.setObjectName("userTable")
        self.tbl_users.setColumnCount(8)
        self.tbl_users.setHorizontalHeaderLabels([
            "ID", "Tên đăng nhập", "Họ tên", "Email", "SĐT", "Vai trò", "Trạng thái", "Hành động"
        ])
        header = self.tbl_users.horizontalHeader()
        header.setObjectName("userTableHeader")
        header.setVisible(True)
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setMinimumHeight(48)
        header.setFixedHeight(48)
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Fixed)
        self.tbl_users.setColumnWidth(0, 72)
        self.tbl_users.setColumnWidth(1, 150)
        self.tbl_users.setColumnWidth(4, 130)
        self.tbl_users.setColumnWidth(5, 120)
        self.tbl_users.setColumnWidth(6, 130)
        self.tbl_users.setColumnWidth(7, 320)
        self._configure_user_table(self.tbl_users)
        account_layout.addWidget(self.tbl_users)

        self.user_tabs.addTab(profile_card, "Thông tin cơ bản")
        self.user_tabs.addTab(account_card, "Tài khoản")
        layout.addWidget(self.user_tabs)

        user_pagination, self.lbl_user_pagination_info, self.btn_user_prev_page, self.btn_user_next_page = self._create_pagination_bar(
            self.tab_users,
            self._on_prev_user_page_clicked,
            self._on_next_user_page_clicked,
        )
        layout.addLayout(user_pagination)

    def _configure_user_table(self, table: QTableWidget) -> None:
        """Áp dụng cấu hình bảng người dùng thống nhất cho cả hai tab."""
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setDefaultSectionSize(64)
        table.setWordWrap(False)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def update_users_table(self, users: list) -> None:
        """Cập nhật danh sách tài khoản kèm nút phê duyệt/khóa."""
        self.all_users_list = list(users)
        self.user_page = 1
        filtered = self._filter_users(self.all_users_list)
        self._render_paginated_users(filtered)

    def _apply_user_filters(self) -> None:
        self.user_page = 1
        filtered = self._filter_users(self.all_users_list)
        self._render_paginated_users(filtered)

    def _filter_users(self, users: list) -> list:
        keyword = self.txt_search_user.text().strip().lower()
        role_code = self.cb_filter_user_role.currentData()
        status = self.cb_filter_user_status.currentData()
        filtered = []
        for user in users:
            haystack = " ".join([
                user.username,
                user.full_name,
                user.email or "",
                user.phone or "",
            ]).lower()
            if keyword and keyword not in haystack:
                continue
            if role_code is not None and user.role_code != role_code:
                continue
            if status is not None and user.status != status:
                continue
            filtered.append(user)
        return filtered

    def _render_paginated_users(self, users: list) -> None:
        users, page, total_pages, total_items, _ = self._paginate_items(
            users,
            page_attr="user_page",
            page_size_attr="user_page_size",
            total_pages_attr="user_total_pages",
        )
        self._update_pagination_state(
            self.lbl_user_pagination_info,
            self.btn_user_prev_page,
            self.btn_user_next_page,
            page=page,
            total_pages=total_pages,
            total_items=total_items,
            unit_name="người dùng",
        )
        self._render_user_profiles_table(users)
        self._render_users_table(users)

    def _on_prev_user_page_clicked(self) -> None:
        if self.user_page > 1:
            self.user_page -= 1
            self._render_paginated_users(self._filter_users(self.all_users_list))

    def _on_next_user_page_clicked(self) -> None:
        if self.user_page < getattr(self, "user_total_pages", 1):
            self.user_page += 1
            self._render_paginated_users(self._filter_users(self.all_users_list))

    def _render_user_profiles_table(self, users: list) -> None:
        """Render tab chỉ xem thông tin cơ bản, không có thao tác tài khoản."""
        self.tbl_user_profiles.setRowCount(0)
        for i, u in enumerate(users):
            self.tbl_user_profiles.insertRow(i)
            self.tbl_user_profiles.setRowHeight(i, 64)
            item_id = QTableWidgetItem(str(u.id))
            item_id.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_user_profiles.setItem(i, 0, item_id)
            self.tbl_user_profiles.setItem(i, 1, QTableWidgetItem(u.full_name))
            self.tbl_user_profiles.setItem(i, 2, QTableWidgetItem(u.username))
            self.tbl_user_profiles.setItem(i, 3, QTableWidgetItem(u.email or ""))
            self.tbl_user_profiles.setItem(i, 4, QTableWidgetItem(u.phone or ""))
            self.tbl_user_profiles.setCellWidget(i, 5, self._create_user_badge(
                self._user_role_text(u.role_code),
                self._user_role_stylesheet(u.role_code),
                "userRoleBadge",
                self.tbl_user_profiles,
            ))
            self.tbl_user_profiles.setCellWidget(i, 6, self._create_user_badge(
                self._user_status_text(u.status),
                self._user_status_stylesheet(u.status),
                "userStatusBadge",
                self.tbl_user_profiles,
            ))

    def _render_users_table(self, users: list) -> None:
        self.tbl_users.setRowCount(0)
        for i, u in enumerate(users):
            self.tbl_users.insertRow(i)
            self.tbl_users.setRowHeight(i, 64)
            item_id = QTableWidgetItem(str(u.id))
            item_id.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_users.setItem(i, 0, item_id)
            self.tbl_users.setItem(i, 1, QTableWidgetItem(u.username))
            self.tbl_users.setItem(i, 2, QTableWidgetItem(u.full_name))
            self.tbl_users.setItem(i, 3, QTableWidgetItem(u.email or ""))
            self.tbl_users.setItem(i, 4, QTableWidgetItem(u.phone or ""))
            self.tbl_users.setCellWidget(i, 5, self._create_user_badge(
                self._user_role_text(u.role_code),
                self._user_role_stylesheet(u.role_code),
                "userRoleBadge",
                self.tbl_users,
            ))
            self.tbl_users.setCellWidget(i, 6, self._create_user_badge(
                self._user_status_text(u.status),
                self._user_status_stylesheet(u.status),
                "userStatusBadge",
                self.tbl_users,
            ))
            self.tbl_users.setCellWidget(i, 7, self._create_user_actions(u))

    def _create_user_badge(self, text: str, stylesheet: str, object_name: str, parent_table: QTableWidget) -> QWidget:
        widget = QWidget(parent_table)
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label = QLabel(text, widget)
        label.setObjectName(object_name)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setMinimumWidth(92)
        label.setFixedHeight(28)
        label.setStyleSheet(stylesheet)
        layout.addWidget(label)
        return widget

    def _create_user_actions(self, user) -> QWidget:
        widget = QWidget(self.tbl_users)
        widget.setObjectName("tableActionWidget")
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Nút Sửa tài khoản người dùng
        btn_edit = QPushButton("Sửa", widget)
        btn_edit.setObjectName("editButton")
        btn_edit.setFixedSize(76, 34)
        btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_edit.clicked.connect(lambda _, item=user: self._on_edit_user_clicked(item))
        layout.addWidget(btn_edit)

        if user.status == "pending":
            btn_approve = QPushButton("Duyệt", widget)
            btn_approve.setObjectName("approveButton")
            btn_approve.setFixedSize(76, 34)
            btn_approve.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_approve.clicked.connect(lambda _, item=user: self._on_approve_user_clicked(item))
            layout.addWidget(btn_approve)
            layout.addWidget(self._create_reset_password_button(widget, user))
        elif user.status == "active":
            if user.role_code == "admin":
                # Admin không cần khóa/mở khóa hay reset mật khẩu của chính mình
                pass
            else:
                btn_lock = QPushButton("Khóa", widget)
                btn_lock.setObjectName("deleteButton")
                btn_lock.setFixedSize(76, 34)
                btn_lock.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_lock.clicked.connect(lambda _, item=user: self._on_lock_user_clicked(item))
                layout.addWidget(btn_lock)
                layout.addWidget(self._create_reset_password_button(widget, user))
        else:
            btn_unlock = QPushButton("Mở khóa", widget)
            btn_unlock.setObjectName("approveButton")
            btn_unlock.setFixedSize(86, 34)
            btn_unlock.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_unlock.clicked.connect(lambda _, item=user: self._on_unlock_user_clicked(item))
            layout.addWidget(btn_unlock)
            layout.addWidget(self._create_reset_password_button(widget, user))
        return widget

    def _create_reset_password_button(self, parent: QWidget, user) -> QPushButton:
        """Tạo nút reset mật khẩu về mặc định, không hiển thị mật khẩu hiện tại."""
        btn_reset = QPushButton("Reset MK", parent)
        btn_reset.setObjectName("resetButton")
        btn_reset.setFixedSize(88, 34)
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset.clicked.connect(lambda _, item=user: self._on_reset_user_password_clicked(item))
        return btn_reset

    def _on_approve_user_clicked(self, user) -> None:
        confirmed = ConfirmDialog.confirm_delete(
            self,
            title="Xác nhận duyệt tài khoản",
            message=f"Bạn có chắc chắn muốn duyệt tài khoản {user.username} - {user.full_name}?",
            confirm_text="Duyệt",
            danger=False,
        )
        if confirmed:
            self.action_trigger.emit("approve_user", {"user_id": user.id})

    def _on_lock_user_clicked(self, user) -> None:
        confirmed = ConfirmDialog.confirm_delete(
            self,
            title="Xác nhận khóa tài khoản",
            message=f"Bạn có chắc chắn muốn khóa tài khoản {user.username} - {user.full_name}?",
            confirm_text="Khóa",
        )
        if confirmed:
            self.action_trigger.emit("lock_user", {"user_id": user.id})

    def _on_unlock_user_clicked(self, user) -> None:
        confirmed = ConfirmDialog.confirm_delete(
            self,
            title="Xác nhận mở khóa tài khoản",
            message=f"Bạn có chắc chắn muốn mở khóa tài khoản {user.username} - {user.full_name}?",
            confirm_text="Mở khóa",
            danger=False,
        )
        if confirmed:
            self.action_trigger.emit("unlock_user", {"user_id": user.id})

    def _on_reset_user_password_clicked(self, user) -> None:
        confirmed = ConfirmDialog.confirm_delete(
            self,
            title="Xác nhận reset mật khẩu",
            message=(
                f"Bạn có chắc chắn muốn reset mật khẩu tài khoản {user.username} - {user.full_name}?\n\n"
                "Mật khẩu mới sẽ là: Aa123456"
            ),
            confirm_text="Reset",
            danger=False,
        )
        if confirmed:
            self.action_trigger.emit("reset_user_password", {"user_id": user.id})

    def _on_add_user_clicked(self) -> None:
        """Mở form thêm người dùng mới và phát signal."""
        dialog = UserFormDialog(self, title="Thêm tài khoản người dùng mới")
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.action_trigger.emit("add_user", dialog.get_payload())

    def _on_edit_user_clicked(self, user) -> None:
        """Mở form chỉnh sửa người dùng và phát signal."""
        dialog = UserFormDialog(self, title=f"Chỉnh sửa tài khoản - {user.username}", user=user)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.action_trigger.emit("edit_user", dialog.get_payload())

    def _user_role_text(self, role_code: str) -> str:
        return {"admin": "Admin", "staff": "Nhân viên", "teacher": "Giảng viên", "student": "Học sinh"}.get(role_code, role_code)

    def _user_status_text(self, status: str) -> str:
        return {"pending": "Chờ duyệt", "active": "Hoạt động", "locked": "Bị khóa"}.get(status, status)

    def _user_role_stylesheet(self, role_code: str) -> str:
        styles = {
            "admin": ("#E0E7FF", "#4F46E5"),
            "staff": ("#DBEAFE", "#2563EB"),
            "teacher": ("#F1F5F9", "#475569"),
            "student": ("#ECFDF5", "#059669"),
        }
        background, color = styles.get(role_code, ("#E2E8F0", "#475569"))
        return self._badge_stylesheet("userRoleBadge", background, color)

    def _user_status_stylesheet(self, status: str) -> str:
        styles = {
            "pending": ("#FEF3C7", "#D97706"),
            "active": ("#DCFCE7", "#16A34A"),
            "locked": ("#FEE2E2", "#DC2626"),
        }
        background, color = styles.get(status, ("#E2E8F0", "#475569"))
        return self._badge_stylesheet("userStatusBadge", background, color)

    # ----------------------------------------------------
    # TRANG 6: NHẬT KÝ HOẠT ĐỘNG (SYSTEM LOGS)
    # ----------------------------------------------------
    def _setup_logs_tab(self) -> None:
        self.all_logs_list = []
        self.log_page = 1
        self.log_page_size = 10
        self.tab_logs.setObjectName("logsPage")
        layout = QVBoxLayout(self.tab_logs)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        lbl_title = QLabel("Lịch sử hoạt động hệ thống", self.tab_logs)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: 800; color: #0F172A;")
        layout.addWidget(lbl_title)

        filter_card = QFrame(self.tab_logs)
        filter_card.setObjectName("filterCard")
        self._apply_shadow(filter_card, QColor(148, 163, 184, 24), 18, 0, 6)
        filter_layout = QHBoxLayout(filter_card)
        filter_layout.setContentsMargins(24, 18, 24, 18)
        filter_layout.setSpacing(12)

        self.txt_search_log = QLineEdit(filter_card)
        self.txt_search_log.setObjectName("searchInput")
        self.txt_search_log.setPlaceholderText("Tìm theo người dùng, hành động, đối tượng, nội dung...")
        self.txt_search_log.setFixedHeight(44)
        self.txt_search_log.setMinimumWidth(360)
        self.txt_search_log.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.txt_search_log.returnPressed.connect(self._apply_log_filters)
        filter_layout.addWidget(self.txt_search_log, 1)

        self.cb_filter_log_entity = QComboBox(filter_card)
        self.cb_filter_log_entity.setObjectName("filterCombo")
        self.cb_filter_log_entity.addItem("Tất cả đối tượng", None)
        for text, value in [
            ("Tài khoản", "users"),
            ("Phòng học", "classrooms"),
            ("Thiết bị", "classroom_devices"),
            ("Yêu cầu mượn phòng", "booking_requests"),
            ("Bảo trì", "maintenance_tickets"),
            ("Lịch phòng", "schedules"),
            ("Danh mục", "categories"),
        ]:
            self.cb_filter_log_entity.addItem(text, value)
        self.cb_filter_log_entity.setMinimumWidth(190)
        self.cb_filter_log_entity.setFixedHeight(44)
        self.cb_filter_log_entity.currentIndexChanged.connect(self._apply_log_filters)
        filter_layout.addWidget(self.cb_filter_log_entity)

        btn_filter = QPushButton("Tìm kiếm", filter_card)
        btn_filter.setObjectName("primaryButton")
        btn_filter.setFixedHeight(44)
        btn_filter.setMinimumWidth(128)
        btn_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_filter.clicked.connect(self._apply_log_filters)
        filter_layout.addWidget(btn_filter)
        layout.addWidget(filter_card)

        table_card = QFrame(self.tab_logs)
        table_card.setObjectName("tableCard")
        self._apply_shadow(table_card, QColor(148, 163, 184, 24), 18, 0, 6)
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(20, 20, 20, 20)
        table_card_layout.setSpacing(0)

        self.tbl_logs = QTableWidget(table_card)
        self.tbl_logs.setObjectName("logTable")
        self.tbl_logs.setColumnCount(6)
        self.tbl_logs.setHorizontalHeaderLabels([
            "ID", "Thời gian", "Người dùng", "Hành động", "Đối tượng", "Chi tiết"
        ])
        header = self.tbl_logs.horizontalHeader()
        header.setObjectName("logTableHeader")
        header.setVisible(True)
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setMinimumHeight(48)
        header.setFixedHeight(48)
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.tbl_logs.setColumnWidth(0, 72)
        self.tbl_logs.setColumnWidth(1, 170)
        self.tbl_logs.setColumnWidth(2, 180)
        self.tbl_logs.setColumnWidth(3, 190)
        self.tbl_logs.setColumnWidth(4, 150)
        self.tbl_logs.verticalHeader().setVisible(False)
        self.tbl_logs.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_logs.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_logs.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tbl_logs.setShowGrid(False)
        self.tbl_logs.setAlternatingRowColors(True)
        self.tbl_logs.verticalHeader().setDefaultSectionSize(56)
        self.tbl_logs.setWordWrap(False)
        self.tbl_logs.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table_card_layout.addWidget(self.tbl_logs)
        layout.addWidget(table_card)

        log_pagination, self.lbl_log_pagination_info, self.btn_log_prev_page, self.btn_log_next_page = self._create_pagination_bar(
            self.tab_logs,
            self._on_prev_log_page_clicked,
            self._on_next_log_page_clicked,
        )
        layout.addLayout(log_pagination)

    def update_logs_table(self, logs: list) -> None:
        self.all_logs_list = sorted(list(logs), key=lambda item: item.id, reverse=True)
        self.log_page = 1
        self._render_logs_table(self._filter_logs(self.all_logs_list))

    def _apply_log_filters(self) -> None:
        self.log_page = 1
        self._render_logs_table(self._filter_logs(self.all_logs_list))

    def _filter_logs(self, logs: list) -> list:
        keyword = self.txt_search_log.text().strip().lower()
        entity_type = self.cb_filter_log_entity.currentData()
        filtered = []
        for log in logs:
            haystack = " ".join([
                str(log.id),
                log.username or "",
                log.full_name or "",
                log.action,
                log.entity_type,
                str(log.entity_id or ""),
                log.description or "",
            ]).lower()
            if keyword and keyword not in haystack:
                continue
            if entity_type is not None and log.entity_type != entity_type:
                continue
            filtered.append(log)
        return filtered

    def _render_logs_table(self, logs: list) -> None:
        logs, page, total_pages, total_items, _ = self._paginate_items(
            logs,
            page_attr="log_page",
            page_size_attr="log_page_size",
            total_pages_attr="log_total_pages",
        )
        self._update_pagination_state(
            self.lbl_log_pagination_info,
            self.btn_log_prev_page,
            self.btn_log_next_page,
            page=page,
            total_pages=total_pages,
            total_items=total_items,
            unit_name="nhật ký",
        )
        self.tbl_logs.setRowCount(0)
        for i, log in enumerate(logs):
            self.tbl_logs.insertRow(i)
            self.tbl_logs.setRowHeight(i, 56)
            item_id = QTableWidgetItem(str(log.id))
            item_id.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_logs.setItem(i, 0, item_id)
            vn_time = utc_to_vietnam_str(log.created_at)
            self.tbl_logs.setItem(i, 1, QTableWidgetItem(vn_time))
            self.tbl_logs.setItem(i, 2, QTableWidgetItem(log.full_name or log.username or "Hệ thống"))
            self.tbl_logs.setItem(i, 3, QTableWidgetItem(self._activity_action_text(log.action)))
            self.tbl_logs.setItem(i, 4, QTableWidgetItem(self._activity_entity_text(log.entity_type)))
            self.tbl_logs.setItem(i, 5, QTableWidgetItem(log.description or ""))

    def _on_prev_log_page_clicked(self) -> None:
        if self.log_page > 1:
            self.log_page -= 1
            self._render_logs_table(self._filter_logs(self.all_logs_list))

    def _on_next_log_page_clicked(self) -> None:
        if self.log_page < getattr(self, "log_total_pages", 1):
            self.log_page += 1
            self._render_logs_table(self._filter_logs(self.all_logs_list))

    def _activity_entity_text(self, entity_type: str) -> str:
        return {
            "users": "Tài khoản",
            "classrooms": "Phòng học",
            "classroom_devices": "Thiết bị",
            "device_types": "Loại thiết bị",
            "booking_requests": "Mượn phòng",
            "maintenance_tickets": "Bảo trì",
            "schedules": "Lịch phòng",
            "buildings": "Khu nhà",
            "categories": "Danh mục",
            "auth": "Xác thực",
        }.get(entity_type, entity_type)

    def _activity_action_text(self, action: str) -> str:
        return {
            "login": "Đăng nhập",
            "register_teacher": "Đăng ký giảng viên",
            "approve_user": "Duyệt tài khoản",
            "lock_user": "Khóa tài khoản",
            "unlock_user": "Mở khóa tài khoản",
            "reset_user_password": "Reset mật khẩu",
            "create_classroom": "Tạo phòng",
            "update_classroom": "Cập nhật phòng",
            "delete_classroom": "Xóa phòng",
            "add_classroom_device": "Thêm thiết bị",
            "update_classroom_device": "Cập nhật thiết bị",
            "delete_classroom_device": "Xóa thiết bị",
            "create_booking_request": "Tạo yêu cầu",
            "approve_booking_request": "Duyệt yêu cầu",
            "reject_booking_request": "Từ chối yêu cầu",
            "cancel_booking_request": "Hủy yêu cầu",
            "create_maintenance_ticket": "Báo sự cố",
            "assign_maintenance_ticket": "Phân công sự cố",
            "update_maintenance_status": "Cập nhật sự cố",
            "create_schedule": "Tạo lịch",
            "update_schedule": "Cập nhật lịch",
            "cancel_schedule": "Hủy lịch",
        }.get(action, action)
