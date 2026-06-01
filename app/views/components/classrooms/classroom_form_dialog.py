"""Dialog thêm và chỉnh sửa thông tin phòng học."""

from typing import Any

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QStyledItemDelegate,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ClassroomFormDialog(QDialog):
    """
    Form dùng chung cho thêm mới và chỉnh sửa phòng học.

    Component này chỉ chịu trách nhiệm dựng giao diện và gom dữ liệu người dùng nhập.
    Việc validate nghiệp vụ và lưu dữ liệu vẫn nằm ở service/controller hiện tại.
    """

    STATUS_OPTIONS = [
        ("Trống", "available"),
        ("Đang sử dụng", "in_use"),
        ("Bảo trì", "maintenance"),
        ("Vô hiệu hóa", "disabled"),
    ]

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str,
        buildings: list[dict[str, Any]],
        room_types: list[dict[str, Any]],
        classroom: Any | None = None,
    ) -> None:
        super().__init__(parent)
        self.classroom = classroom
        self.setObjectName("classroomFormDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(700)

        self._build_ui(title, buildings, room_types)
        self._fill_initial_data(classroom)

    def _build_ui(
        self,
        title: str,
        buildings: list[dict[str, Any]],
        room_types: list[dict[str, Any]],
    ) -> None:
        """Dựng layout form theo dạng card sáng, tránh phụ thuộc theme tối của hệ điều hành."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(22, 22, 22, 20)
        root_layout.setSpacing(16)

        form_card = QFrame(self)
        form_card.setObjectName("dialogCard")
        card_layout = QVBoxLayout(form_card)
        card_layout.setContentsMargins(22, 20, 22, 20)
        card_layout.setSpacing(18)

        lbl_title = QLabel(title, form_card)
        lbl_title.setObjectName("dialogTitle")
        card_layout.addWidget(lbl_title)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(14)
        grid.setColumnStretch(0, 0)
        grid.setColumnStretch(1, 1)

        self.txt_code = self._create_input("VD: A101")
        self.txt_name = self._create_input("VD: Phòng học A101")
        self.cb_building = self._create_combo()
        self.cb_room_type = self._create_combo()
        self.txt_floor = self._create_input()
        self.txt_capacity = self._create_input()
        self.cb_status = self._create_combo()
        self.txt_note = self._create_input("Ghi chú thêm nếu có")

        for building in buildings:
            self.cb_building.addItem(f"{building['name']} ({building['code']})", building["id"])

        for room_type in room_types:
            self.cb_room_type.addItem(room_type["name"], room_type["id"])

        for label, value in self.STATUS_OPTIONS:
            self.cb_status.addItem(label, value)

        self._configure_combo_popup(self.cb_building)
        self._configure_combo_popup(self.cb_room_type)
        self._configure_combo_popup(self.cb_status)

        fields = [
            ("Mã phòng học (*)", self.txt_code),
            ("Tên phòng học (*)", self.txt_name),
            ("Tòa nhà (*)", self.cb_building),
            ("Loại phòng (*)", self.cb_room_type),
            ("Tầng", self.txt_floor),
            ("Sức chứa", self.txt_capacity),
            ("Trạng thái", self.cb_status),
            ("Ghi chú", self.txt_note),
        ]

        for row, (label, widget) in enumerate(fields):
            lbl = QLabel(label, form_card)
            lbl.setObjectName("dialogFieldLabel")
            lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            grid.addWidget(lbl, row, 0)
            grid.addWidget(widget, row, 1)

        card_layout.addLayout(grid)
        root_layout.addWidget(form_card)

        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(10)
        button_layout.addStretch()

        btn_cancel = QPushButton("Hủy", self)
        btn_cancel.setObjectName("dialogSecondaryButton")
        btn_cancel.setFixedHeight(42)
        btn_cancel.setMinimumWidth(112)
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton("Lưu", self)
        btn_save.setObjectName("dialogPrimaryButton")
        btn_save.setFixedHeight(42)
        btn_save.setMinimumWidth(112)
        btn_save.clicked.connect(self.accept)

        button_layout.addWidget(btn_cancel)
        button_layout.addWidget(btn_save)
        root_layout.addLayout(button_layout)

    def _fill_initial_data(self, classroom: Any | None) -> None:
        """Nạp dữ liệu mặc định cho form thêm mới hoặc dữ liệu hiện tại khi chỉnh sửa."""
        if classroom is None:
            self.txt_floor.setText("1")
            self.txt_capacity.setText("40")
            self._set_combo_by_data(self.cb_status, "available")
            return

        self.txt_code.setText(classroom.code)
        self.txt_name.setText(classroom.name)
        self._set_combo_by_data(self.cb_building, classroom.building_id)
        self._set_combo_by_data(self.cb_room_type, classroom.room_type_id)
        self.txt_floor.setText(str(classroom.floor))
        self.txt_capacity.setText(str(classroom.capacity))
        self._set_combo_by_data(self.cb_status, classroom.status)
        self.txt_note.setText(classroom.note or "")

    def get_payload(self) -> dict[str, Any]:
        """Trả về payload giữ nguyên cấu trúc mà AdminView đang gửi cho controller."""
        payload = {
            "building_id": self.cb_building.currentData(),
            "room_type_id": self.cb_room_type.currentData(),
            "code": self.txt_code.text().strip(),
            "name": self.txt_name.text().strip(),
            "floor": int(self.txt_floor.text().strip() or 1),
            "capacity": int(self.txt_capacity.text().strip() or 40),
            "status": self.cb_status.currentData(),
            "note": self.txt_note.text().strip(),
        }
        if self.classroom is not None:
            payload["classroom_id"] = self.classroom.id
        return payload

    def _create_input(self, placeholder: str = "") -> QLineEdit:
        """Tạo input đồng bộ objectName để QSS áp dụng nhất quán."""
        line_edit = QLineEdit(self)
        line_edit.setObjectName("dialogInput")
        line_edit.setFixedHeight(44)
        line_edit.setPlaceholderText(placeholder)
        return line_edit

    def _create_combo(self) -> QComboBox:
        """Tạo combobox dùng chung cho form phòng học."""
        combo = QComboBox(self)
        combo.setObjectName("dialogCombo")
        combo.setFixedHeight(44)
        combo.setMinimumWidth(440)
        combo.setMaxVisibleItems(8)
        return combo

    def _configure_combo_popup(self, combo: QComboBox) -> None:
        """
        Mở rộng popup combobox để danh mục dễ đọc và dễ chọn hơn.

        Qt thường để popup cao/thấp theo style hệ điều hành, nhất là trên macOS.
        Việc gán delegate và kích thước view giúp mỗi dòng dropdown có chiều cao
        ổn định, không bị bé như native popup mặc định.
        """
        combo.setItemDelegate(QStyledItemDelegate(combo))
        combo.view().setObjectName("dialogComboPopup")
        combo.view().setMinimumWidth(500)
        visible_rows = max(1, min(combo.count(), combo.maxVisibleItems()))
        combo.view().setMinimumHeight(visible_rows * 42 + 10)

    def _set_combo_by_data(self, combo: QComboBox, value: Any) -> None:
        """Chọn item theo userData, bỏ qua nếu dữ liệu không còn tồn tại trong danh mục."""
        for index in range(combo.count()):
            if combo.itemData(index) == value:
                combo.setCurrentIndex(index)
                return
