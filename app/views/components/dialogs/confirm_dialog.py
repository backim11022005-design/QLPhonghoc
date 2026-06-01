"""Hộp thoại xác nhận dùng chung cho các thao tác nhạy cảm."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class ConfirmDialog(QDialog):
    """
    Hộp thoại xác nhận dùng lại cho xóa, khóa, hủy hoặc các thao tác có rủi ro.

    Dialog tự quản lý giao diện và chỉ trả về Accepted/Rejected. Nhờ vậy các View
    chỉ cần truyền tiêu đề, nội dung và kiểm tra kết quả, không phải lặp lại code
    QMessageBox ở nhiều nơi.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str,
        message: str,
        confirm_text: str = "Xác nhận",
        cancel_text: str = "Hủy",
        danger: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("confirmDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(16)

        lbl_title = QLabel(title, self)
        lbl_title.setObjectName("dialogTitle")
        lbl_title.setWordWrap(True)
        layout.addWidget(lbl_title)

        lbl_message = QLabel(message, self)
        lbl_message.setObjectName("dialogMessage")
        lbl_message.setWordWrap(True)
        lbl_message.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        layout.addWidget(lbl_message)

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
        btn_confirm.setObjectName("dialogDangerButton" if danger else "dialogPrimaryButton")
        btn_confirm.setFixedHeight(40)
        btn_confirm.setMinimumWidth(112)
        btn_confirm.clicked.connect(self.accept)

        button_layout.addWidget(btn_cancel)
        button_layout.addWidget(btn_confirm)
        layout.addLayout(button_layout)

    @staticmethod
    def confirm_delete(
        parent: QWidget | None,
        *,
        title: str,
        message: str,
        confirm_text: str = "Xóa",
        danger: bool = True,
    ) -> bool:
        """Hiển thị hộp thoại xác nhận và trả về True nếu người dùng đồng ý."""
        dialog = ConfirmDialog(
            parent,
            title=title,
            message=message,
            confirm_text=confirm_text,
            cancel_text="Hủy",
            danger=danger,
        )
        return dialog.exec() == QDialog.DialogCode.Accepted
