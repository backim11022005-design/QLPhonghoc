"""Create a student user account from the terminal."""

from pathlib import Path
import sys
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.config import DATABASE_PATH
from app.utils.security import hash_password

def main() -> None:
    print("=== TẠO TÀI KHOẢN SINH VIÊN BẰNG TERMINAL ===")
    username = input("Tên đăng nhập (username): ").strip()
    if not username:
        print("Lỗi: Tên đăng nhập không được để trống!")
        return

    password = input("Mật khẩu: ").strip()
    if len(password) < 6:
        print("Lỗi: Mật khẩu phải có ít nhất 6 ký tự!")
        return

    full_name = input("Họ và tên sinh viên: ").strip()
    if not full_name:
        print("Lỗi: Họ và tên không được để trống!")
        return

    email = input("Email (bỏ qua nếu không có): ").strip() or None
    phone = input("Số điện thoại (bỏ qua nếu không có): ").strip() or None

    conn = sqlite3.connect(DATABASE_PATH)
    try:
        # Lấy role student
        role_row = conn.execute("SELECT id FROM roles WHERE code = 'student'").fetchone()
        if not role_row:
            print("Lỗi: Không tìm thấy vai trò 'student' trong Database. Vui lòng chạy init_db.py trước!")
            return
        role_id = role_row[0]

        # Kiểm tra trùng username
        existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if existing:
            print(f"Lỗi: Tên đăng nhập '{username}' đã tồn tại!")
            return

        conn.execute(
            """
            INSERT INTO users (role_id, username, password_hash, full_name, email, phone, status)
            VALUES (?, ?, ?, ?, ?, ?, 'active')
            """,
            (role_id, username, hash_password(password), full_name, email, phone)
        )
        conn.commit()
        print(f"Thành công: Tài khoản sinh viên '{username}' đã được tạo và kích hoạt!")
    except Exception as e:
        print(f"Lỗi hệ thống: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
