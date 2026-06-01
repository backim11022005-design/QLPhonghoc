"""Dialog thêm và chỉnh sửa thiết bị trong phòng học."""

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
    QPushButton,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)


class DeviceFormDialog(QDialog):
    """
    Form dùng chung cho thêm mới và chỉnh sửa thiết bị trong phòng.

    Khi thêm mới, người dùng được chọn phòng và loại thiết bị. Khi chỉnh sửa, hai
    trường này bị khóa vì backend hiện chỉ cho sửa số lượng, tình trạng và ghi chú.
    """

    CONDITION_OPTIONS = [
        ("Tốt", "good"),
        ("Đang sửa", "repairing"),
        ("Hỏng", "broken"),
        ("Thất lạc", "lost"),
    ]

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str,
        classrooms: list[Any],
        device_types: list[dict[str, Any]],
        classroom_device: Any | None = None,
    ) -> None:
        super().__init__(parent)
        self.classroom_device = classroom_device
        self.setObjectName("deviceFormDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(700)

        self._build_ui(title, classrooms, device_types)
        self._fill_initial_data(classroom_device)

    def _build_ui(
        self,
        title: str,
        classrooms: list[Any],
        device_types: list[dict[str, Any]],
    ) -> None:
        """Dựng form theo style dialog sáng dùng chung của hệ thống."""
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

        self.cb_classroom = self._create_combo()
        self.cb_device_type = self._create_combo()
        self.txt_quantity = self._create_input("VD: 1")
        self.cb_condition = self._create_combo()
        self.txt_note = self._create_input("Ghi chú thêm nếu có")

        for classroom in classrooms:
            self.cb_classroom.addItem(f"{classroom.code} - {classroom.name}", classroom.id)

        for device_type in device_types:
            self.cb_device_type.addItem(device_type["name"], device_type["id"])

        for label, value in self.CONDITION_OPTIONS:
            self.cb_condition.addItem(label, value)

        for combo in (self.cb_classroom, self.cb_device_type, self.cb_condition):
            self._configure_combo_popup(combo)

        fields = [
            ("Phòng học (*)", self.cb_classroom),
            ("Loại thiết bị (*)", self.cb_device_type),
            ("Số lượng (*)", self.txt_quantity),
            ("Tình trạng (*)", self.cb_condition),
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

    def _fill_initial_data(self, classroom_device: Any | None) -> None:
        """Nạp dữ liệu mặc định cho form thêm mới hoặc dữ liệu hiện tại khi chỉnh sửa."""
        if classroom_device is None:
            self.txt_quantity.setText("1")
            self._set_combo_by_data(self.cb_condition, "good")
            return

        self._set_combo_by_data(self.cb_classroom, classroom_device.classroom_id)
        self._set_combo_by_data(self.cb_device_type, classroom_device.device_type_id)
        self.txt_quantity.setText(str(classroom_device.quantity))
        self._set_combo_by_data(self.cb_condition, classroom_device.condition_status)
        self.txt_note.setText(classroom_device.note or "")

        self.cb_classroom.setEnabled(False)
        self.cb_device_type.setEnabled(False)

    def get_payload(self) -> dict[str, Any]:
        """Trả về payload theo đúng contract mà controller gửi cho DeviceService."""
        payload = {
            "classroom_id": self.cb_classroom.currentData(),
            "device_type_id": self.cb_device_type.currentData(),
            "quantity": int(self.txt_quantity.text().strip() or 1),
            "condition_status": self.cb_condition.currentData(),
            "note": self.txt_note.text().strip(),
        }
        if self.classroom_device is not None:
            payload["classroom_device_id"] = self.classroom_device.id
        return payload

    def _create_input(self, placeholder: str = "") -> QLineEdit:
        """Tạo input đồng bộ với QSS dialog dùng chung."""
        line_edit = QLineEdit(self)
        line_edit.setObjectName("dialogInput")
        line_edit.setFixedHeight(44)
        line_edit.setPlaceholderText(placeholder)
        return line_edit

    def _create_combo(self) -> QComboBox:
        """Tạo combobox rộng, popup lớn để đọc danh mục phòng/thiết bị dễ hơn."""
        combo = QComboBox(self)
        combo.setObjectName("dialogCombo")
        combo.setFixedHeight(44)
        combo.setMinimumWidth(440)
        combo.setMaxVisibleItems(8)
        return combo

    def _configure_combo_popup(self, combo: QComboBox) -> None:
        """Ổn định chiều cao item dropdown thay vì dùng native popup quá bé."""
        combo.setItemDelegate(QStyledItemDelegate(combo))
        combo.view().setObjectName("dialogComboPopup")
        combo.view().setMinimumWidth(500)
        visible_rows = max(1, min(combo.count(), combo.maxVisibleItems()))
        combo.view().setMinimumHeight(visible_rows * 42 + 10)

    def _set_combo_by_data(self, combo: QComboBox, value: Any) -> None:
        """Chọn item theo userData nếu dữ liệu còn tồn tại trong danh mục."""
        for index in range(combo.count()):
            if combo.itemData(index) == value:
                combo.setCurrentIndex(index)
                return
