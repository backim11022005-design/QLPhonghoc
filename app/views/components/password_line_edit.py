"""Ô nhập mật khẩu có nút hiện/ẩn nội dung."""

from pathlib import Path

from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QLineEdit, QWidget


class PasswordLineEdit(QLineEdit):
    """
    QLineEdit chuyên dùng cho mật khẩu.

    Component tự quản lý action con mắt ở mép phải và chuyển đổi giữa chế độ ẩn/hiện.
    View chỉ cần dùng như QLineEdit bình thường nên dễ tái sử dụng cho login, đăng ký,
    đổi mật khẩu hoặc các form tài khoản sau này.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._password_visible = False
        self._eye_icon = self._load_icon("eye.svg")
        self._eye_off_icon = self._load_icon("eye-off.svg")

        self.setEchoMode(QLineEdit.EchoMode.Password)
        self.setClearButtonEnabled(False)

        self._toggle_action = QAction(self._eye_icon, "Hiện mật khẩu", self)
        self._toggle_action.triggered.connect(self.toggle_password_visibility)
        self.addAction(self._toggle_action, QLineEdit.ActionPosition.TrailingPosition)

    def toggle_password_visibility(self) -> None:
        """Đảo trạng thái ẩn/hiện mật khẩu và cập nhật icon tương ứng."""
        self._password_visible = not self._password_visible
        self.setCursorPosition(0)
        if self._password_visible:
            self.setEchoMode(QLineEdit.EchoMode.Normal)
            self._toggle_action.setIcon(self._eye_off_icon)
            self._toggle_action.setToolTip("Ẩn mật khẩu")
        else:
            self.setEchoMode(QLineEdit.EchoMode.Password)
            self._toggle_action.setIcon(self._eye_icon)
            self._toggle_action.setToolTip("Hiện mật khẩu")

    def hide_password(self) -> None:
        """Đưa ô nhập về trạng thái ẩn mật khẩu, dùng khi reset form."""
        if self._password_visible:
            self.toggle_password_visibility()

    def _load_icon(self, file_name: str) -> QIcon:
        """Nạp icon từ thư mục resources/icons bằng đường dẫn tuyệt đối ổn định."""
        icon_path = Path(__file__).resolve().parents[2] / "resources" / "icons" / file_name
        return QIcon(str(icon_path))
