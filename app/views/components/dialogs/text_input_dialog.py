"""Hộp thoại nhập một đoạn nội dung ngắn dùng lại trong app."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class TextInputDialog(QDialog):
    """
    Dialog nhập text một dòng, dùng cho các nghiệp vụ cần lý do hoặc ghi chú nhanh.

    Component chỉ quản lý UI và trả về text đã trim. Nghiệp vụ bắt buộc/không bắt
    buộc vẫn được service xử lý để tránh lệch rule giữa UI và backend.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str,
        label: str,
        placeholder: str = "",
        confirm_text: str = "Xác nhận",
        cancel_text: str = "Hủy",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("textInputDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)

        lbl_title = QLabel(title, self)
        lbl_title.setObjectName("dialogTitle")
        layout.addWidget(lbl_title)

        lbl_label = QLabel(label, self)
        lbl_label.setObjectName("dialogMessage")
        lbl_label.setWordWrap(True)
        layout.addWidget(lbl_label)

        self.txt_value = QLineEdit(self)
        self.txt_value.setObjectName("dialogInput")
        self.txt_value.setFixedHeight(44)
        self.txt_value.setPlaceholderText(placeholder)
        self.txt_value.returnPressed.connect(self.accept)
        layout.addWidget(self.txt_value)

        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(0, 8, 0, 0)
        button_layout.setSpacing(10)
        button_layout.addStretch()

        btn_cancel = QPushButton(cancel_text, self)
        btn_cancel.setObjectName("dialogSecondaryButton")
        btn_cancel.setFixedHeight(40)
        btn_cancel.setMinimumWidth(104)
        btn_cancel.clicked.connect(self.reject)

        btn_confirm = QPushButton(confirm_text, self)
        btn_confirm.setObjectName("dialogPrimaryButton")
        btn_confirm.setFixedHeight(40)
        btn_confirm.setMinimumWidth(112)
        btn_confirm.clicked.connect(self.accept)

        button_layout.addWidget(btn_cancel)
        button_layout.addWidget(btn_confirm)
        layout.addLayout(button_layout)

        self.txt_value.setFocus(Qt.FocusReason.ActiveWindowFocusReason)

    def value(self) -> str:
        """Trả về nội dung người dùng nhập, đã loại bỏ khoảng trắng hai đầu."""
        return self.txt_value.text().strip()
