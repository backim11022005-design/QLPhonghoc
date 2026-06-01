"""Dialog thêm và chỉnh sửa tài khoản người dùng."""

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

from app.views.components.password_line_edit import PasswordLineEdit


class UserFormDialog(QDialog):
    """
    Form dùng chung cho thêm mới và chỉnh sửa tài khoản người dùng.
    """

    ROLE_OPTIONS = [
        ("Học sinh", "student"),
        ("Giảng viên", "teacher"),
        ("Nhân viên", "staff"),
        ("Admin", "admin"),
    ]

    STATUS_OPTIONS = [
        ("Hoạt động", "active"),
        ("Chờ duyệt", "pending"),
        ("Bị khóa", "locked"),
    ]

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str,
        user: Any | None = None,
    ) -> None:
        super().__init__(parent)
        self.user = user
        self.setObjectName("userFormDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(700)

        self._build_ui(title)
        self._fill_initial_data(user)

    def _build_ui(self, title: str) -> None:
        """Dựng layout form theo dạng card sáng, giống ClassroomFormDialog."""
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

        self.txt_username = self._create_input("VD: nguyenvanad")
        self.txt_full_name = self._create_input("VD: Nguyễn Văn A")
        self.txt_password = PasswordLineEdit(self)
        self.txt_password.setObjectName("dialogInput")
        self.txt_password.setFixedHeight(44)
        self.txt_password.setPlaceholderText("Nhập mật khẩu (tối thiểu 6 ký tự)")

        self.txt_email = self._create_input("VD: email@school.edu.vn")
        self.txt_phone = self._create_input("VD: 0912345678")

        self.cb_role = self._create_combo()
        self.cb_status = self._create_combo()

        for label, value in self.ROLE_OPTIONS:
            self.cb_role.addItem(label, value)

        for label, value in self.STATUS_OPTIONS:
            self.cb_status.addItem(label, value)

        self._configure_combo_popup(self.cb_role)
        self._configure_combo_popup(self.cb_status)

        fields = [
            ("Tên đăng nhập (*)", self.txt_username),
            ("Họ tên (*)", self.txt_full_name),
            ("Mật khẩu (*)", self.txt_password),
            ("Email", self.txt_email),
            ("Số điện thoại", self.txt_phone),
            ("Vai trò (*)", self.cb_role),
            ("Trạng thái", self.cb_status),
        ]

        # Nếu đang chỉnh sửa, ẩn trường mật khẩu và vô hiệu hóa sửa tên đăng nhập
        if self.user is not None:
            self.txt_username.setEnabled(False)
            # Không hiển thị trường mật khẩu
            fields = [f for f in fields if f[1] != self.txt_password]
            self.txt_password.hide()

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

    def _fill_initial_data(self, user: Any | None) -> None:
        """Nạp dữ liệu mặc định."""
        if user is None:
            self._set_combo_by_data(self.cb_role, "student")
            self._set_combo_by_data(self.cb_status, "active")
            return

        self.txt_username.setText(user.username)
        self.txt_full_name.setText(user.full_name)
        self.txt_email.setText(user.email or "")
        self.txt_phone.setText(user.phone or "")
        self._set_combo_by_data(self.cb_role, user.role_code)
        self._set_combo_by_data(self.cb_status, user.status)

    def get_payload(self) -> dict[str, Any]:
        """Trả về payload dữ liệu người dùng."""
        payload = {
            "username": self.txt_username.text().strip(),
            "full_name": self.txt_full_name.text().strip(),
            "email": self.txt_email.text().strip() or None,
            "phone": self.txt_phone.text().strip() or None,
            "role_code": self.cb_role.currentData(),
            "status": self.cb_status.currentData(),
        }
        if self.user is None:
            payload["password"] = self.txt_password.text()
        else:
            payload["user_id"] = self.user.id
        return payload

    def _create_input(self, placeholder: str = "") -> QLineEdit:
        line_edit = QLineEdit(self)
        line_edit.setObjectName("dialogInput")
        line_edit.setFixedHeight(44)
        line_edit.setPlaceholderText(placeholder)
        return line_edit

    def _create_combo(self) -> QComboBox:
        combo = QComboBox(self)
        combo.setObjectName("dialogCombo")
        combo.setFixedHeight(44)
        combo.setMinimumWidth(440)
        combo.setMaxVisibleItems(8)
        return combo

    def _configure_combo_popup(self, combo: QComboBox) -> None:
        combo.setItemDelegate(QStyledItemDelegate(combo))
        combo.view().setObjectName("dialogComboPopup")
        combo.view().setMinimumWidth(500)
        visible_rows = max(1, min(combo.count(), combo.maxVisibleItems()))
        combo.view().setMinimumHeight(visible_rows * 42 + 10)

    def _set_combo_by_data(self, combo: QComboBox, value: Any) -> None:
        for index in range(combo.count()):
            if combo.itemData(index) == value:
                combo.setCurrentIndex(index)
                return
