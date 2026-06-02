"""
Giao diện người dùng (User/Teacher View) dành cho Giảng viên.
Tập trung vào tính năng: xem lịch giảng dạy, đăng ký mượn phòng học mới,
xem lịch sử đăng ký, và báo sự cố hỏng hóc thiết bị phòng học.
"""

from PyQt6.QtCore import pyqtSignal, Qt, QDate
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
    QLineEdit,
    QComboBox,
    QTextEdit,
    QDateEdit,
    QFormLayout,
    QMessageBox,
    QCalendarWidget,
    QAbstractItemView,
    QGraphicsDropShadowEffect,
    QToolButton,
    QDialog,
)
from PyQt6.QtGui import QFont, QColor, QPainter


class ScheduleDetailDialog(QDialog):
    """Popup hiển thị bảng chi tiết lịch học/dạy của một ngày cụ thể."""
    def __init__(self, date_str: str, schedules: list, role_code: str = "teacher", parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Chi tiết lịch học/dạy ngày {date_str}")
        self.setObjectName("classroomFormDialog") # Sử dụng form card style đồng bộ của Dialogs
        self.resize(560, 380)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        
        lbl_title = QLabel(f"Lịch trình ngày: {date_str}", self)
        lbl_title.setObjectName("lblHeaderTitle")
        lbl_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #0F172A;")
        layout.addWidget(lbl_title)
        
        if not schedules:
            lbl_empty = QLabel("Không có lịch trình trong ngày này.", self)
            lbl_empty.setStyleSheet("color: #64748B; font-size: 14px; font-style: italic; padding: 30px 0;")
            lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(lbl_empty)
        else:
            table = QTableWidget(self)
            table.setObjectName("userTable")
            table.setColumnCount(4)
            table.setHorizontalHeaderLabels(["Giờ học", "Môn học", "Lớp", "Phòng"])
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch) # Môn học stretch
            
            # Configure style matching user table
            table.verticalHeader().setVisible(False)
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setShowGrid(False)
            table.setAlternatingRowColors(True)
            table.verticalHeader().setDefaultSectionSize(48)
            table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            
            table.setRowCount(len(schedules))
            for i, s in enumerate(schedules):
                table.setItem(i, 0, QTableWidgetItem(f"{s.start_time[:-3]} - {s.end_time[:-3]}"))
                table.setItem(i, 1, QTableWidgetItem(s.subject_name))
                table.setItem(i, 2, QTableWidgetItem(s.class_name))
                table.setItem(i, 3, QTableWidgetItem(s.classroom_name))
            
            layout.addWidget(table)
            
        btn_close = QPushButton("Đóng", self)
        btn_close.setObjectName("primaryButton")
        btn_close.setFixedHeight(44)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)


class ScheduleCalendarWidget(QCalendarWidget):
    """Lịch hiển thị dạng tháng có đánh dấu chấm tròn ở những ngày có lịch dạy."""
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.highlighted_dates = set()

    def set_highlighted_dates(self, dates: set) -> None:
        self.highlighted_dates = set(dates)
        self.update()  # Kích hoạt vẽ lại toàn bộ lịch để hiển thị các chấm đỏ/xanh

    def paintCell(self, painter: QPainter, rect, date: QDate) -> None:
        super().paintCell(painter, rect, date)
        
        date_str = date.toString("yyyy-MM-dd")
        if date_str in self.highlighted_dates:
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            
            # Vẽ chấm tròn màu xanh lam ở chính giữa sát mép dưới của ngày
            dot_color = QColor("#2563EB")
            painter.setBrush(dot_color)
            painter.setPen(Qt.PenStyle.NoPen)
            
            dot_radius = 3.5
            center_x = rect.x() + rect.width() // 2
            center_y = rect.y() + rect.height() - 7
            painter.drawEllipse(center_x - int(dot_radius), center_y - int(dot_radius), int(dot_radius * 2), int(dot_radius * 2))
            
            painter.restore()


class UserView(QWidget):
    """
    Giao diện làm việc chính của Giảng viên.
    Cung cấp các tín hiệu tương tác dữ liệu ra MainController.
    """
    logout_requested = pyqtSignal()
    
    # Tín hiệu tải dữ liệu từ Database thông qua Controller
    load_schedule_requested = pyqtSignal()
    load_booking_history_requested = pyqtSignal()
    load_classrooms_list_requested = pyqtSignal()
    load_device_types_requested = pyqtSignal()

    # Tín hiệu submit dữ liệu lên Database
    booking_submitted = pyqtSignal(dict)
    maintenance_submitted = pyqtSignal(dict)

    def __init__(self) -> None:
        super().__init__()
        self.current_user_id = None
        self.role_code = "teacher"
        self._init_ui()

    def set_role(self, role_code: str) -> None:
        self.role_code = role_code
        if role_code == "student":
            self.lbl_logo.setText("Sinh Viên")
            self.lbl_title_schedule.setText("Lịch học tập của tôi")
            
            for btn in self.menu_buttons:
                idx = btn.property("target_index")
                if idx == 0:
                    btn.setText("📅  Lịch học tập")
                    btn.setVisible(True)
                elif idx in (1, 2):
                    btn.setVisible(False)
                elif idx in (3, 4):
                    btn.setVisible(True)
        else:
            self.lbl_logo.setText("Giảng Viên")
            self.lbl_title_schedule.setText("Lịch giảng dạy của tôi")
            
            for btn in self.menu_buttons:
                idx = btn.property("target_index")
                if idx == 0:
                    btn.setText("📅  Lịch giảng dạy")
                    btn.setVisible(True)
                elif idx in (1, 2, 3):
                    btn.setVisible(True)
                elif idx == 4:
                    btn.setVisible(False)

    def _apply_shadow(self, widget: QWidget, color: QColor = QColor(148, 163, 184, 60), blur_radius: int = 15, x_offset: int = 0, y_offset: int = 4) -> None:
        """Áp dụng hiệu ứng đổ bóng mềm mại kiểu Web cho Widget."""
        shadow = QGraphicsDropShadowEffect(widget)
        shadow.setColor(color)
        shadow.setBlurRadius(blur_radius)
        shadow.setOffset(x_offset, y_offset)
        widget.setGraphicsEffect(shadow)

    def _configure_table(self, table: QTableWidget) -> None:
        """Cấu hình bảng đồng bộ kiểu với Admin."""
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setDefaultSectionSize(56)
        table.setWordWrap(False)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def _init_ui(self) -> None:
        """Khởi tạo layout ngang chính."""
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. SIDEBAR BÊN TRÁI
        self.sidebar = QFrame(self)
        self.sidebar.setObjectName("sidebarContainer")
        self.sidebar.setFixedWidth(240)
        self._setup_sidebar()

        # 2. VÙNG HIỂN THỊ NỘI DUNG PHẢI
        self.content_stack = QStackedWidget(self)
        self.content_stack.setObjectName("userContentStack")
        
        self._init_sub_views()

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.content_stack)

        self.switch_tab(0)

    def _setup_sidebar(self) -> None:
        """Xây dựng thanh menu chức năng của Giảng viên."""
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(15, 30, 15, 30)
        sidebar_layout.setSpacing(8)

        self.lbl_logo = QLabel("Giảng Viên", self.sidebar)
        self.lbl_logo.setStyleSheet("font-size: 20px; font-weight: 900; color: #06B6D4; padding-bottom: 20px;")
        self.lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(self.lbl_logo)

        # Nút chuyển trang con
        self.menu_buttons = []
        menus = [
            ("📅  Lịch giảng dạy", 0),
            ("✍️  Đăng ký mượn phòng", 1),
            ("📜  Lịch sử mượn phòng", 2),
            ("🏫  Thông tin phòng học", 4),
            ("⚠️  Báo hỏng thiết bị", 3)
        ]

        for text, index in menus:
            btn = QPushButton(text, self.sidebar)
            btn.setObjectName("btnMenu")
            btn.setCheckable(True)
            btn.setProperty("target_index", index)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, idx=index: self.switch_tab(idx))
            sidebar_layout.addWidget(btn)
            self.menu_buttons.append(btn)

        sidebar_layout.addStretch(1)

        self.btn_logout = QPushButton("🚪  Đăng xuất", self.sidebar)
        self.btn_logout.setObjectName("btnDanger")
        self.btn_logout.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_logout.clicked.connect(self.logout_requested.emit)
        sidebar_layout.addWidget(self.btn_logout)

    def switch_tab(self, index: int) -> None:
        """Hoán đổi cửa sổ chức năng và phát tín hiệu tải lại dữ liệu thích hợp."""
        self.content_stack.setCurrentIndex(index)
        
        for btn in self.menu_buttons:
            target_idx = btn.property("target_index")
            btn.setChecked(target_idx == index)

        if index == 0:
            self.load_schedule_requested.emit()
        elif index == 1:
            self.load_classrooms_list_requested.emit()
        elif index == 2:
            self.load_booking_history_requested.emit()
        elif index == 3:
            self.load_classrooms_list_requested.emit()
            self.load_device_types_requested.emit()
        elif index == 4:
            self.load_classrooms_list_requested.emit()

    def _init_sub_views(self) -> None:
        """Khởi động toàn bộ các trang con."""
        # Trang 0: Lịch giảng dạy
        self.tab_schedule = QWidget(self)
        self._setup_schedule_tab()
        self.content_stack.addWidget(self.tab_schedule)

        # Trang 1: Đăng ký mượn phòng
        self.tab_booking_form = QWidget(self)
        self._setup_booking_form_tab()
        self.content_stack.addWidget(self.tab_booking_form)

        # Trang 2: Lịch sử mượn phòng
        self.tab_booking_history = QWidget(self)
        self._setup_booking_history_tab()
        self.content_stack.addWidget(self.tab_booking_history)

        # Trang 3: Báo hỏng thiết bị
        self.tab_maintenance_form = QWidget(self)
        self._setup_maintenance_form_tab()
        self.content_stack.addWidget(self.tab_maintenance_form)

        # Trang 4: Thông tin phòng học
        self.tab_classroom_info = QWidget(self)
        self._setup_classroom_info_tab()
        self.content_stack.addWidget(self.tab_classroom_info)

    # ----------------------------------------------------
    # TRANG 0: LỊCH GIẢNG DẠY (SCHEDULE)
    # ----------------------------------------------------
    def _setup_schedule_tab(self) -> None:
        self.current_schedules_list = []
        layout = QVBoxLayout(self.tab_schedule)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)
        
        # Header layout với bộ chọn hiển thị
        header_layout = QHBoxLayout()
        self.lbl_title_schedule = QLabel("Lịch giảng dạy của tôi", self.tab_schedule)
        self.lbl_title_schedule.setObjectName("lblHeaderTitle")
        self.lbl_title_schedule.setStyleSheet("font-size: 22px; font-weight: 800; color: #0F172A;")
        header_layout.addWidget(self.lbl_title_schedule)
        header_layout.addStretch()

        lbl_view_mode = QLabel("Chế độ hiển thị:", self.tab_schedule)
        lbl_view_mode.setStyleSheet("font-weight: bold; color: #475569; font-size: 13px;")
        header_layout.addWidget(lbl_view_mode)

        self.cb_view_mode = QComboBox(self.tab_schedule)
        self.cb_view_mode.setObjectName("filterCombo")
        self.cb_view_mode.addItem("Dạng danh sách (Ngang)", "list")
        self.cb_view_mode.addItem("Dạng lịch tháng", "calendar")
        self.cb_view_mode.setFixedWidth(220)
        self.cb_view_mode.setFixedHeight(44)
        header_layout.addWidget(self.cb_view_mode)
        
        layout.addLayout(header_layout)

        # Ngăn xếp Stacked Widget cho 2 View
        self.schedule_stack = QStackedWidget(self.tab_schedule)
        
        # View 1: Danh sách dạng ngang
        self.list_view_widget = QWidget(self.schedule_stack)
        list_layout = QVBoxLayout(self.list_view_widget)
        list_layout.setContentsMargins(0, 0, 0, 0)
        
        table_card = QFrame(self.list_view_widget)
        table_card.setObjectName("tableCard")
        self._apply_shadow(table_card, QColor(148, 163, 184, 24), 18, 0, 6)
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(20, 20, 20, 20)
        table_layout.setSpacing(0)
        
        self.tbl_schedule = QTableWidget(table_card)
        self.tbl_schedule.setObjectName("userTable")
        self.tbl_schedule.setColumnCount(6)
        self.tbl_schedule.setHorizontalHeaderLabels([
            "Ngày học", "Môn học", "Lớp học", "Phòng học", "Giờ học", "Trạng thái"
        ])
        self.tbl_schedule.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._configure_table(self.tbl_schedule)
        
        table_layout.addWidget(self.tbl_schedule)
        list_layout.addWidget(table_card)
        self.schedule_stack.addWidget(self.list_view_widget)

        # View 2: Dạng lịch
        self.calendar_view_widget = QWidget(self.schedule_stack)
        calendar_layout = QHBoxLayout(self.calendar_view_widget)
        calendar_layout.setContentsMargins(0, 0, 0, 0)
        calendar_layout.setSpacing(20)

        # Trái: Lịch tháng
        self.calendar_widget = ScheduleCalendarWidget(self.calendar_view_widget)
        self.calendar_widget.setGridVisible(False)
        self.calendar_widget.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self._apply_shadow(self.calendar_widget, QColor(148, 163, 184, 24), 18, 0, 6)
        self.calendar_widget.clicked.connect(self._on_calendar_date_clicked)
        calendar_layout.addWidget(self.calendar_widget, 3)

        # Phải: Card chi tiết và mượn phòng nhanh
        self.detail_card = QFrame(self.calendar_view_widget)
        self.detail_card.setObjectName("cardContainer")
        self._apply_shadow(self.detail_card, QColor(148, 163, 184, 24), 18, 0, 6)
        
        detail_layout = QVBoxLayout(self.detail_card)
        detail_layout.setContentsMargins(20, 20, 20, 20)
        detail_layout.setSpacing(15)

        self.lbl_selected_date = QLabel("Chi tiết ngày đã chọn", self.detail_card)
        self.lbl_selected_date.setStyleSheet("font-size: 16px; font-weight: bold; color: #0F172A;")
        detail_layout.addWidget(self.lbl_selected_date)

        self.tbl_selected_day_schedule = QTableWidget(self.detail_card)
        self.tbl_selected_day_schedule.setObjectName("userTable")
        self.tbl_selected_day_schedule.setColumnCount(4)
        self.tbl_selected_day_schedule.setHorizontalHeaderLabels(["Giờ học", "Môn học", "Lớp", "Phòng"])
        self.tbl_selected_day_schedule.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_selected_day_schedule.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch) # Môn học stretch
        self._configure_table(self.tbl_selected_day_schedule)
        self.tbl_selected_day_schedule.verticalHeader().setDefaultSectionSize(48)
        self.tbl_selected_day_schedule.setMaximumHeight(220)
        detail_layout.addWidget(self.tbl_selected_day_schedule)

        # Placeholder label khi không có lịch dạy
        self.lbl_no_schedule = QLabel("Không có lịch dạy trong ngày này", self.detail_card)
        self.lbl_no_schedule.setStyleSheet("color: #64748B; font-size: 13px; font-style: italic; padding: 20px 0;")
        self.lbl_no_schedule.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_no_schedule.setVisible(False)
        detail_layout.addWidget(self.lbl_no_schedule)

        # Co dãn khoảng trống đẩy nút xuống cuối card và bảng lên đầu
        detail_layout.addStretch(1)

        self.btn_book_selected_date = QPushButton("Đăng ký mượn phòng ngày này", self.detail_card)
        self.btn_book_selected_date.setObjectName("primaryButton")
        self.btn_book_selected_date.setFixedHeight(44)
        self.btn_book_selected_date.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_book_selected_date.clicked.connect(self._on_book_selected_date_clicked)
        detail_layout.addWidget(self.btn_book_selected_date)

        calendar_layout.addWidget(self.detail_card, 2)
        self.schedule_stack.addWidget(self.calendar_view_widget)

        layout.addWidget(self.schedule_stack)

        # Connect signal and set default mode to calendar view
        self.cb_view_mode.currentIndexChanged.connect(self._on_view_mode_changed)
        self.cb_view_mode.setCurrentIndex(1)
        self._on_view_mode_changed()

    def _on_view_mode_changed(self) -> None:
        view_mode = self.cb_view_mode.currentData()
        if view_mode == "list":
            self.schedule_stack.setCurrentIndex(0)
        else:
            self.schedule_stack.setCurrentIndex(1)
            self._update_calendar_details(self.calendar_widget.selectedDate())

    def _on_calendar_date_clicked(self, qdate: QDate) -> None:
        self._update_calendar_details(qdate)
        
        # Hiển thị popup chi tiết lịch trình của ngày đã chọn
        date_str = qdate.toString("yyyy-MM-dd")
        display_date = qdate.toString("dd/MM/yyyy")
        day_schedules = [s for s in self.current_schedules_list if s.study_date == date_str]
        
        dialog = ScheduleDetailDialog(display_date, day_schedules, self.role_code, self)
        dialog.exec()

    def _update_calendar_details(self, qdate: QDate) -> None:
        date_str = qdate.toString("yyyy-MM-dd")
        display_date = qdate.toString("dd/MM/yyyy")
        prefix = "Lịch học ngày" if self.role_code == "student" else "Lịch dạy ngày"
        self.lbl_selected_date.setText(f"{prefix}: {display_date}")

        # Lọc danh sách lịch dạy cục bộ theo ngày được chọn
        day_schedules = [s for s in self.current_schedules_list if s.study_date == date_str]

        self.tbl_selected_day_schedule.setRowCount(0)
        
        if len(day_schedules) == 0:
            self.tbl_selected_day_schedule.setVisible(False)
            no_sched_text = "Không có lịch học trong ngày này" if self.role_code == "student" else "Không có lịch dạy trong ngày này"
            self.lbl_no_schedule.setText(no_sched_text)
            self.lbl_no_schedule.setVisible(True)
        else:
            self.tbl_selected_day_schedule.setVisible(True)
            self.lbl_no_schedule.setVisible(False)
            
            for i, s in enumerate(day_schedules):
                self.tbl_selected_day_schedule.insertRow(i)
                self.tbl_selected_day_schedule.setItem(i, 0, QTableWidgetItem(f"{s.start_time[:-3]} - {s.end_time[:-3]}"))
                self.tbl_selected_day_schedule.setItem(i, 1, QTableWidgetItem(s.subject_name))
                self.tbl_selected_day_schedule.setItem(i, 2, QTableWidgetItem(s.class_name))
                self.tbl_selected_day_schedule.setItem(i, 3, QTableWidgetItem(s.classroom_name))
                
            # Điều chỉnh chiều cao bảng vừa khít với số dòng dữ liệu để không tạo khoảng trắng thừa
            row_count = len(day_schedules)
            header_height = self.tbl_selected_day_schedule.horizontalHeader().height()
            if header_height <= 0:
                header_height = 36
            row_height = 48
            total_height = header_height + (row_height * row_count) + 6
            self.tbl_selected_day_schedule.setFixedHeight(min(220, total_height))

    def _on_book_selected_date_clicked(self) -> None:
        selected_date = self.calendar_widget.selectedDate()
        self.switch_tab(1) # Chuyển sang Tab 1: Đăng ký mượn phòng
        self.date_booking_day.setDate(selected_date)

    def update_schedule_table(self, schedules: list) -> None:
        self.current_schedules_list = list(schedules)
        
        self.tbl_schedule.setRowCount(0)
        for i, s in enumerate(schedules):
            self.tbl_schedule.insertRow(i)
            
            # Format ngày hiển thị sang DD/MM/YYYY
            try:
                dt = QDate.fromString(s.study_date, "yyyy-MM-dd")
                date_display = dt.toString("dd/MM/yyyy")
            except Exception:
                date_display = s.study_date
                
            self.tbl_schedule.setItem(i, 0, QTableWidgetItem(date_display))
            self.tbl_schedule.setItem(i, 1, QTableWidgetItem(s.subject_name))
            self.tbl_schedule.setItem(i, 2, QTableWidgetItem(s.class_name))
            self.tbl_schedule.setItem(i, 3, QTableWidgetItem(s.classroom_name))
            self.tbl_schedule.setItem(i, 4, QTableWidgetItem(f"{s.start_time[:-3]} - {s.end_time[:-3]}"))

            status = s.status
            status_item = QTableWidgetItem("Hoạt động" if status == "active" else "Đã hủy")
            status_item.setForeground(QColor("#10B981") if status == "active" else QColor("#EF4444"))
            self.tbl_schedule.setItem(i, 5, status_item)

        # Cập nhật danh sách ngày có lịch dạy trên Lịch tháng để tô điểm chấm tròn
        if hasattr(self, 'calendar_widget'):
            highlighted = {s.study_date for s in schedules}
            self.calendar_widget.set_highlighted_dates(highlighted)
            self._update_calendar_details(self.calendar_widget.selectedDate())

    # ----------------------------------------------------
    # TRANG 1: ĐĂNG KÝ MƯỢN PHÒNG (BOOKING FORM)
    # ----------------------------------------------------
    def _setup_booking_form_tab(self) -> None:
        layout = QVBoxLayout(self.tab_booking_form)
        layout.setContentsMargins(24, 24, 24, 20)
        
        lbl_title = QLabel("Phiếu đăng ký mượn phòng học", self.tab_booking_form)
        lbl_title.setObjectName("lblHeaderTitle")
        layout.addWidget(lbl_title)
        layout.addSpacing(10)

        # Căn giữa Form Card với kích thước vừa phải và cân đối
        center_layout = QHBoxLayout()
        center_layout.addStretch(1)
        
        card_form = QFrame(self.tab_booking_form)
        card_form.setObjectName("cardContainer")
        card_form.setFixedWidth(560)
        self._apply_shadow(card_form, QColor(148, 163, 184, 24), 18, 0, 6)
        
        form_layout = QVBoxLayout(card_form)
        form_layout.setContentsMargins(35, 35, 35, 35)
        form_layout.setSpacing(16)

        # 1. Trường Phòng Học
        lbl_room = QLabel("Chọn phòng học trống:", card_form)
        lbl_room.setObjectName("lblFieldLabel")
        self.cmb_booking_room = QComboBox(card_form)
        self.cmb_booking_room.setFixedHeight(40)
        form_layout.addWidget(lbl_room)
        form_layout.addWidget(self.cmb_booking_room)

        # 2. Trường Ngày Sử Dụng
        lbl_day = QLabel("Chọn ngày sử dụng:", card_form)
        lbl_day.setObjectName("lblFieldLabel")
        self.date_booking_day = QDateEdit(card_form)
        self.date_booking_day.setCalendarPopup(True)
        self.date_booking_day.setDate(QDate.currentDate())
        self.date_booking_day.setFixedHeight(40)
        form_layout.addWidget(lbl_day)
        form_layout.addWidget(self.date_booking_day)

        # 3. Trường Ca Sử Dụng
        lbl_slot = QLabel("Chọn ca sử dụng:", card_form)
        lbl_slot.setObjectName("lblFieldLabel")
        self.cmb_booking_time_slot = QComboBox(card_form)
        self.cmb_booking_time_slot.addItems([
            "07:00 - 09:15 (Ca 1)",
            "09:30 - 11:45 (Ca 2)",
            "13:00 - 15:15 (Ca 3)",
            "15:30 - 17:45 (Ca 4)",
            "18:00 - 20:15 (Ca tối)"
        ])
        self.cmb_booking_time_slot.setFixedHeight(40)
        form_layout.addWidget(lbl_slot)
        form_layout.addWidget(self.cmb_booking_time_slot)

        # 4. Trường Lý Do
        lbl_purpose = QLabel("Lý do sử dụng phòng:", card_form)
        lbl_purpose.setObjectName("lblFieldLabel")
        self.txt_booking_purpose = QLineEdit(card_form)
        self.txt_booking_purpose.setPlaceholderText("Ví dụ: Dạy bù chuyên đề, Họp nhóm học tập...")
        self.txt_booking_purpose.setFixedHeight(40)
        form_layout.addWidget(lbl_purpose)
        form_layout.addWidget(self.txt_booking_purpose)

        form_layout.addSpacing(10)

        # Nút Đăng Ký
        self.btn_submit_booking = QPushButton("Gửi yêu cầu mượn phòng", card_form)
        self.btn_submit_booking.setObjectName("primaryButton")
        self.btn_submit_booking.setFixedHeight(44)
        self.btn_submit_booking.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_submit_booking.clicked.connect(self._on_submit_booking_clicked)
        form_layout.addWidget(self.btn_submit_booking)

        center_layout.addWidget(card_form)
        center_layout.addStretch(1)
        
        layout.addLayout(center_layout)
        layout.addStretch(1)

    def populate_classrooms_combobox(self, classrooms: list) -> None:
        """Điền dữ liệu phòng học vào dropdown ở cả hai Form (Mượn phòng & Báo sự cố)."""
        self.cmb_booking_room.clear()
        self.cmb_maint_room.clear()
        for r in classrooms:
            data_id = r.id
            display_name = f"{r.name} (Tòa {r.building_name} - Sức chứa: {r.capacity})"
            self.cmb_booking_room.addItem(display_name, data_id)
            self.cmb_maint_room.addItem(f"Phòng {r.name}", data_id)

    def _on_submit_booking_clicked(self) -> None:
        """Gửi dữ liệu đăng ký mượn phòng qua controller."""
        room_id = self.cmb_booking_room.currentData()
        if not room_id:
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn phòng học cần mượn.")
            return

        purpose = self.txt_booking_purpose.text().strip()
        if not purpose:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập lý do mượn phòng học.")
            return

        date_str = self.date_booking_day.date().toString("yyyy-MM-dd")
        time_slot = self.cmb_booking_time_slot.currentText()
        
        # Phân tách khung giờ dựa theo ca đã chọn
        time_map = {
            0: ("07:00:00", "09:15:00"),
            1: ("09:30:00", "11:45:00"),
            2: ("13:00:00", "15:15:00"),
            3: ("15:30:00", "17:45:00"),
            4: ("18:00:00", "20:15:00")
        }
        start_time, end_time = time_map.get(self.cmb_booking_time_slot.currentIndex(), ("07:00:00", "09:15:00"))

        payload = {
            "classroom_id": room_id,
            "booking_date": date_str,
            "start_time": start_time,
            "end_time": end_time,
            "purpose": purpose
        }
        self.booking_submitted.emit(payload)
        self.txt_booking_purpose.clear()

    # ----------------------------------------------------
    # TRANG 2: LỊCH SỬ MƯỢN PHÒNG (BOOKING HISTORY)
    # ----------------------------------------------------
    def _setup_booking_history_tab(self) -> None:
        layout = QVBoxLayout(self.tab_booking_history)
        layout.setContentsMargins(24, 24, 24, 20)
        
        lbl_title = QLabel("Lịch sử yêu cầu mượn phòng của tôi", self.tab_booking_history)
        lbl_title.setObjectName("lblHeaderTitle")
        layout.addWidget(lbl_title)
        layout.addSpacing(10)

        table_card = QFrame(self.tab_booking_history)
        table_card.setObjectName("tableCard")
        self._apply_shadow(table_card, QColor(148, 163, 184, 24), 18, 0, 6)
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(20, 20, 20, 20)
        table_layout.setSpacing(0)

        self.tbl_booking_history = QTableWidget(table_card)
        self.tbl_booking_history.setObjectName("userTable")
        self.tbl_booking_history.setColumnCount(6)
        self.tbl_booking_history.setHorizontalHeaderLabels([
            "ID", "Phòng học", "Ngày mượn", "Giờ mượn", "Mục đích", "Trạng thái"
        ])
        self.tbl_booking_history.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._configure_table(self.tbl_booking_history)
        
        table_layout.addWidget(self.tbl_booking_history)
        layout.addWidget(table_card)

    def update_booking_history_table(self, bookings: list) -> None:
        self.tbl_booking_history.setRowCount(0)
        for i, b in enumerate(bookings):
            self.tbl_booking_history.insertRow(i)
            self.tbl_booking_history.setItem(i, 0, QTableWidgetItem(str(b.id)))
            self.tbl_booking_history.setItem(i, 1, QTableWidgetItem(b.classroom_name))
            self.tbl_booking_history.setItem(i, 2, QTableWidgetItem(b.booking_date))
            self.tbl_booking_history.setItem(i, 3, QTableWidgetItem(f"{b.start_time} - {b.end_time}"))
            self.tbl_booking_history.setItem(i, 4, QTableWidgetItem(b.purpose))

            status = b.status
            status_map = {
                "approved": "ĐÃ DUYỆT",
                "pending": "CHỜ DUYỆT",
                "rejected": "BỊ TỪ CHỐI",
                "cancelled": "ĐÃ HỦY"
            }
            vietnamese_status = status_map.get(status.lower(), status.upper())
            status_item = QTableWidgetItem(vietnamese_status)
            if status == "approved":
                status_item.setForeground(QColor("#10B981"))
            elif status == "pending":
                status_item.setForeground(QColor("#F59E0B"))
            else:
                status_item.setForeground(QColor("#EF4444"))
            self.tbl_booking_history.setItem(i, 5, status_item)

    # ----------------------------------------------------
    # TRANG 3: BÁO HỎNG THIẾT BỊ (MAINTENANCE FORM)
    # ----------------------------------------------------
    def _setup_maintenance_form_tab(self) -> None:
        layout = QVBoxLayout(self.tab_maintenance_form)
        layout.setContentsMargins(24, 24, 24, 20)
        
        lbl_title = QLabel("Báo cáo thiết bị hỏng hóc", self.tab_maintenance_form)
        lbl_title.setObjectName("lblHeaderTitle")
        layout.addWidget(lbl_title)
        layout.addSpacing(10)

        # Căn giữa Form Card với kích thước vừa phải và cân đối
        center_layout = QHBoxLayout()
        center_layout.addStretch(1)

        card_form = QFrame(self.tab_maintenance_form)
        card_form.setObjectName("cardContainer")
        card_form.setFixedWidth(560)
        self._apply_shadow(card_form, QColor(148, 163, 184, 24), 18, 0, 6)
        
        form_layout = QVBoxLayout(card_form)
        form_layout.setContentsMargins(35, 35, 35, 35)
        form_layout.setSpacing(16)

        # 1. Trường chọn phòng
        lbl_room = QLabel("Chọn phòng học xảy ra sự cố:", card_form)
        lbl_room.setObjectName("lblFieldLabel")
        self.cmb_maint_room = QComboBox(card_form)
        self.cmb_maint_room.setFixedHeight(40)
        form_layout.addWidget(lbl_room)
        form_layout.addWidget(self.cmb_maint_room)

        # 2. Trường loại thiết bị
        lbl_dev = QLabel("Loại thiết bị gặp sự cố:", card_form)
        lbl_dev.setObjectName("lblFieldLabel")
        self.cmb_maint_device_type = QComboBox(card_form)
        self.cmb_maint_device_type.setFixedHeight(40)
        form_layout.addWidget(lbl_dev)
        form_layout.addWidget(self.cmb_maint_device_type)

        # 3. Trường tên sự cố
        lbl_title_field = QLabel("Tên sự cố (Tóm tắt ngắn gọn):", card_form)
        lbl_title_field.setObjectName("lblFieldLabel")
        self.txt_maint_title = QLineEdit(card_form)
        self.txt_maint_title.setPlaceholderText("Ví dụ: Máy chiếu không lên nguồn, Điều hòa chảy nước...")
        self.txt_maint_title.setFixedHeight(40)
        form_layout.addWidget(lbl_title_field)
        form_layout.addWidget(self.txt_maint_title)

        # 4. Trường mô tả sự cố
        lbl_desc = QLabel("Mô tả chi tiết tình trạng lỗi:", card_form)
        lbl_desc.setObjectName("lblFieldLabel")
        self.txt_maint_desc = QTextEdit(card_form)
        self.txt_maint_desc.setPlaceholderText("Mô tả cụ thể biểu hiện lỗi của thiết bị...")
        self.txt_maint_desc.setMaximumHeight(85)
        form_layout.addWidget(lbl_desc)
        form_layout.addWidget(self.txt_maint_desc)

        # 5. Trường độ ưu tiên
        lbl_priority = QLabel("Mức độ ưu tiên xử lý:", card_form)
        lbl_priority.setObjectName("lblFieldLabel")
        self.cmb_maint_priority = QComboBox(card_form)
        self.cmb_maint_priority.addItems(["Thấp (Low) - Chưa gấp", "Trung bình (Medium) - Khá gấp", "Khẩn cấp (High) - Cần xử lý ngay"])
        self.cmb_maint_priority.setCurrentIndex(1)
        self.cmb_maint_priority.setFixedHeight(40)
        form_layout.addWidget(lbl_priority)
        form_layout.addWidget(self.cmb_maint_priority)

        form_layout.addSpacing(10)

        # Nút Gửi sự cố
        self.btn_submit_maint = QPushButton("Gửi báo cáo sự cố", card_form)
        self.btn_submit_maint.setObjectName("primaryButton")
        self.btn_submit_maint.setFixedHeight(44)
        self.btn_submit_maint.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_submit_maint.clicked.connect(self._on_submit_maintenance_clicked)
        form_layout.addWidget(self.btn_submit_maint)

        center_layout.addWidget(card_form)
        center_layout.addStretch(1)
        
        layout.addLayout(center_layout)
        layout.addStretch(1)

    def populate_device_types_combobox(self, device_types: list) -> None:
        self.cmb_maint_device_type.clear()
        for d in device_types:
            self.cmb_maint_device_type.addItem(d.get("name"), d.get("id"))

    def _on_submit_maintenance_clicked(self) -> None:
        """Gửi phiếu báo cáo bảo trì lên Database thông qua Controller."""
        room_id = self.cmb_maint_room.currentData()
        title = self.txt_maint_title.text().strip()
        desc = self.txt_maint_desc.toPlainText().strip()
        
        if not room_id or not title or not desc:
            QMessageBox.warning(self, "Lỗi nhập liệu", "Vui lòng nhập đầy đủ thông tin sự cố.")
            return

        priority_map = {0: "low", 1: "medium", 2: "high"}
        priority = priority_map.get(self.cmb_maint_priority.currentIndex(), "medium")

        payload = {
            "classroom_id": room_id,
            "title": title,
            "description": desc,
            "priority": priority
        }
        self.maintenance_submitted.emit(payload)
        
        # Clear form
        self.txt_maint_title.clear()
        self.txt_maint_desc.clear()
        self.cmb_maint_priority.setCurrentIndex(1)

    # ----------------------------------------------------
    # TRANG 4: THÔNG TIN PHÒNG HỌC (CLASSROOM INFO)
    # ----------------------------------------------------
    def _setup_classroom_info_tab(self) -> None:
        layout = QVBoxLayout(self.tab_classroom_info)
        layout.setContentsMargins(24, 24, 24, 20)
        
        lbl_title = QLabel("Thông tin & Tình trạng phòng học", self.tab_classroom_info)
        lbl_title.setObjectName("lblHeaderTitle")
        layout.addWidget(lbl_title)
        layout.addSpacing(10)

        table_card = QFrame(self.tab_classroom_info)
        table_card.setObjectName("tableCard")
        self._apply_shadow(table_card, QColor(148, 163, 184, 24), 18, 0, 6)
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(20, 20, 20, 20)
        table_layout.setSpacing(0)

        self.tbl_classroom_info = QTableWidget(table_card)
        self.tbl_classroom_info.setObjectName("userTable")
        self.tbl_classroom_info.setColumnCount(6)
        self.tbl_classroom_info.setHorizontalHeaderLabels([
            "Tên phòng học", "Tòa nhà", "Loại phòng", "Tầng", "Sức chứa", "Trạng thái"
        ])
        self.tbl_classroom_info.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._configure_table(self.tbl_classroom_info)
        
        table_layout.addWidget(self.tbl_classroom_info)
        layout.addWidget(table_card)

    def update_classroom_info_table(self, classrooms: list) -> None:
        self.tbl_classroom_info.setRowCount(0)
        
        status_map = {
            "available": ("Trống (Khả dụng)", "#10B981"),
            "in_use": ("Đang giảng dạy", "#3B82F6"),
            "maintenance": ("Bảo trì / Hỏng hóc", "#EF4444"),
            "disabled": ("Tạm dừng sử dụng", "#64748B")
        }
        
        for i, r in enumerate(classrooms):
            self.tbl_classroom_info.insertRow(i)
            self.tbl_classroom_info.setItem(i, 0, QTableWidgetItem(r.name))
            self.tbl_classroom_info.setItem(i, 1, QTableWidgetItem(r.building_name))
            self.tbl_classroom_info.setItem(i, 2, QTableWidgetItem(r.room_type_name))
            self.tbl_classroom_info.setItem(i, 3, QTableWidgetItem(f"Tầng {r.floor}"))
            self.tbl_classroom_info.setItem(i, 4, QTableWidgetItem(f"{r.capacity} chỗ ngồi"))

            status = r.status
            status_text, status_color = status_map.get(status, (status, "#000000"))
            status_item = QTableWidgetItem(status_text)
            status_item.setForeground(QColor(status_color))
            self.tbl_classroom_info.setItem(i, 5, status_item)
