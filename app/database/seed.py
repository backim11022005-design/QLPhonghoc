"""
Khởi tạo dữ liệu mẫu và tự động kiểm tra/tạo tài khoản ADMIN mặc định.
Hỗ trợ tạo tự động 30 bản ghi dữ liệu mẫu (fake data) cho từng bảng quan trọng:
- Người dùng (users)
- Phòng học (classrooms)
- Thiết bị phòng học (classroom_devices)
- Lịch học chính khóa (schedules)
- Yêu cầu đặt phòng (booking_requests)
- Sự cố thiết bị (maintenance_tickets)
- Nhật ký hoạt động (activity_logs)
"""

from __future__ import annotations
import random
from sqlite3 import Connection
from app.utils.security import hash_password


def seed_if_empty(connection: Connection) -> None:
    """
    Điểm khởi tạo dữ liệu chính.
    Đảm bảo luôn có tài khoản Admin mặc định và sinh đủ 30 bản ghi mẫu cho các bảng.
    """
    # 1. Đảm bảo vai trò (Roles) tồn tại (Nếu SQL schema chưa tạo)
    _ensure_roles(connection)
    
    # Cập nhật thời hạn Học kỳ 2 kéo dài tới hết tháng 8/2026 để phục vụ thi cử, học hè và chấm điểm
    connection.execute(
        "UPDATE academic_terms SET end_date = '2026-08-31' WHERE code = 'HK2-2025-2026'"
    )
    
    # Cập nhật tiếng Việt có dấu cho các loại thiết bị và loại phòng học
    connection.execute("UPDATE device_types SET name = 'Máy chiếu' WHERE code = 'projector'")
    connection.execute("UPDATE device_types SET name = 'Điều hòa' WHERE code = 'air_conditioner'")
    connection.execute("UPDATE device_types SET name = 'Loa' WHERE code = 'speaker'")
    connection.execute("UPDATE device_types SET name = 'Máy tính' WHERE code = 'computer'")
    connection.execute("UPDATE device_types SET name = 'Bảng thông minh' WHERE code = 'smart_board'")
    
    connection.execute("UPDATE room_types SET name = 'Phòng lý thuyết' WHERE code = 'lecture'")
    connection.execute("UPDATE room_types SET name = 'Phòng thực hành' WHERE code = 'lab'")
    connection.execute("UPDATE room_types SET name = 'Phòng họp' WHERE code = 'meeting'")

    # 2. Đảm bảo tài khoản Admin mặc định tồn tại
    _ensure_admin_user(connection)

    # 3. Tự động sinh thêm người dùng cho đủ tối thiểu 30 tài khoản
    _seed_fake_users(connection)

    # 4. Đảm bảo khu nhà và loại phòng tồn tại
    _ensure_buildings_and_room_types(connection)

    # 5. Tự động sinh tối thiểu 30 phòng học
    _seed_fake_classrooms(connection)

    # 6. Đảm bảo loại thiết bị và sinh thiết bị phòng học
    _ensure_device_types_and_seed_devices(connection)

    # 6.5 Đảm bảo có học kỳ học thuật
    _ensure_academic_terms(connection)

    # 7. Sinh 30 lịch học chính khóa mẫu
    _seed_fake_schedules(connection)

    # 8. Sinh 30 yêu cầu đặt phòng mẫu
    _seed_fake_booking_requests(connection)

    # 9. Sinh 30 phiếu báo cáo sự cố thiết bị mẫu
    _seed_fake_maintenance_tickets(connection)

    # 10. Sinh 30 nhật ký hoạt động mẫu
    _seed_fake_activity_logs(connection)


def _ensure_roles(connection: Connection) -> None:
    """Tự động chèn vai trò nếu trống."""
    roles = [
        ("admin", "Quan tri vien", "Quan ly toan bo he thong"),
        ("staff", "Nhan vien quan ly phong", "Quan ly phong hoc, lich phong va muon phong"),
        ("teacher", "Giang vien", "Tra cuu va dang ky muon phong"),
        ("student", "Hoc sinh", "Tra cuu va dang ky muon phong (Hoc sinh)")
    ]
    for code, name, desc in roles:
        connection.execute(
            "INSERT OR IGNORE INTO roles (code, name, description) VALUES (?, ?, ?)",
            (code, name, desc)
        )


def _ensure_admin_user(connection: Connection) -> None:
    """Tự động kiểm tra nếu chưa có tài khoản admin thì tạo mới (admin / admin123)."""
    admin_row = connection.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()
    if not admin_row:
        role_id = connection.execute("SELECT id FROM roles WHERE code = 'admin'").fetchone()[0]
        connection.execute(
            """
            INSERT INTO users (role_id, username, password_hash, full_name, email, phone, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (role_id, "admin", hash_password("admin123"), "Nguyễn Admin Tổng", "admin@school.edu.vn", "0900000000", "active")
        )


def _seed_fake_users(connection: Connection) -> None:
    """Sinh đủ 30 tài khoản giảng viên & nhân viên mẫu để thao tác."""
    role_student = connection.execute("SELECT id FROM roles WHERE code = 'student'").fetchone()[0]
    # Đảm bảo có các tài khoản sinh viên mẫu từ student.1 đến student.5 với mật khẩu student123
    for i in range(1, 6):
        student_username = f"student.{i}"
        student_row = connection.execute("SELECT id FROM users WHERE username = ?", (student_username,)).fetchone()
        if not student_row:
            connection.execute(
                """
                INSERT INTO users (role_id, username, password_hash, full_name, email, phone, status)
                VALUES (?, ?, ?, ?, ?, ?, 'active')
                """,
                (role_student, student_username, hash_password("student123"), f"Nguyễn Sinh Viên {i}", f"student{i}@school.edu.vn", f"092222222{i}")
            )

    user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count >= 30:
        return

    role_teacher = connection.execute("SELECT id FROM roles WHERE code = 'teacher'").fetchone()[0]
    role_staff = connection.execute("SELECT id FROM roles WHERE code = 'staff'").fetchone()[0]

    first_names = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Võ", "Phan", "Đỗ", "Bùi", "Đặng"]
    middle_names = ["Thị", "Văn", "Đức", "Hoàng", "Thanh", "Ngọc", "Minh", "Hữu", "Anh", "Xuân"]
    last_names = ["Nam", "Hương", "Sơn", "Mai", "An", "Lan", "Đức", "Cường", "Trang", "Tuấn", "Hùng", "Hải"]

    # Tạo thêm khoảng 35 người dùng để tổng số lớn hơn 30
    for i in range(1, 35):
        role_id = role_teacher if i % 4 != 0 else role_staff
        username = f"user.{i}"
        
        # Kiểm tra trùng username
        exists = connection.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if exists:
            continue

        full_name = f"{random.choice(first_names)} {random.choice(middle_names)} {random.choice(last_names)}"
        email = f"user{i}@school.edu.vn"
        phone = f"0912345{i:03d}"
        status = "active" if i % 10 != 0 else "pending"

        connection.execute(
            """
            INSERT INTO users (role_id, username, password_hash, full_name, email, phone, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (role_id, username, hash_password(f"user123"), full_name, email, phone, status)
        )


def _ensure_buildings_and_room_types(connection: Connection) -> None:
    """Đảm bảo danh mục tòa nhà và loại phòng có sẵn."""
    buildings = [
        ("A", "Khu nhà A", "Cổng chính", "Khu học lý thuyết"),
        ("B", "Khu nhà B", "Phía sau thư viện", "Khu phòng máy tính"),
        ("C", "Khu nhà C", "Bên cạnh nhà thi đấu", "Khu giảng đường lớn")
    ]
    for code, name, addr, note in buildings:
        connection.execute(
            "INSERT OR IGNORE INTO buildings (code, name, address, note) VALUES (?, ?, ?, ?)",
            (code, name, addr, note)
        )

    room_types = [
        ("lecture", "Phòng lý thuyết", "Bàn ghế tiêu chuẩn"),
        ("lab", "Phòng máy thực hành", "Trang bị PC cấu hình cao"),
        ("meeting", "Phòng hội họp", "Có máy chiếu & bàn họp tròn")
    ]
    for code, name, desc in room_types:
        connection.execute(
            "INSERT OR IGNORE INTO room_types (code, name, description) VALUES (?, ?, ?)",
            (code, name, desc)
        )


def _ensure_academic_terms(connection: Connection) -> None:
    """Đảm bảo các học kỳ học thuật mẫu có sẵn trong DB."""
    terms = [
        ("HK1-2025-2026", "Học kỳ 1", "2025-2026", "2025-08-18", "2025-12-28", "closed"),
        ("HK2-2025-2026", "Học kỳ 2", "2025-2026", "2026-01-05", "2026-08-31", "active"),
        ("HE-2025-2026", "Học kỳ hè", "2025-2026", "2026-06-08", "2026-08-31", "inactive"),
    ]
    for code, name, year, start, end, status in terms:
        connection.execute(
            """
            INSERT OR IGNORE INTO academic_terms (code, name, school_year, start_date, end_date, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (code, name, year, start, end, status)
        )


def _seed_fake_classrooms(connection: Connection) -> None:
    """Sinh tối thiểu 30 phòng học."""
    room_count = connection.execute("SELECT COUNT(*) FROM classrooms").fetchone()[0]
    if room_count >= 30:
        return

    b_a = connection.execute("SELECT id FROM buildings WHERE code = 'A'").fetchone()[0]
    b_b = connection.execute("SELECT id FROM buildings WHERE code = 'B'").fetchone()[0]
    b_c = connection.execute("SELECT id FROM buildings WHERE code = 'C'").fetchone()[0]
    buildings_list = [b_a, b_b, b_c]

    t_lec = connection.execute("SELECT id FROM room_types WHERE code = 'lecture'").fetchone()[0]
    t_lab = connection.execute("SELECT id FROM room_types WHERE code = 'lab'").fetchone()[0]
    t_meet = connection.execute("SELECT id FROM room_types WHERE code = 'meeting'").fetchone()[0]
    types_list = [t_lec, t_lab, t_meet]

    statuses = ["available", "in_use", "maintenance"]

    for i in range(101, 135):
        building_id = random.choice(buildings_list)
        room_type_id = random.choice(types_list)
        
        # Chọn ký tự tòa nhà dựa vào ID
        b_code = "A" if building_id == b_a else ("B" if building_id == b_b else "C")
        code = f"{b_code}{i}"
        
        exists = connection.execute("SELECT id FROM classrooms WHERE code = ?", (code,)).fetchone()
        if exists:
            continue

        name = f"Phòng học {code}"
        floor = int(str(i)[0])
        capacity = random.choice([30, 45, 60, 80, 120])
        status = random.choice(statuses)

        connection.execute(
            """
            INSERT INTO classrooms (building_id, room_type_id, code, name, floor, capacity, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (building_id, room_type_id, code, name, floor, capacity, status)
        )


def _ensure_device_types_and_seed_devices(connection: Connection) -> None:
    """Đảm bảo loại thiết bị và tự động liên kết thiết bị cho tất cả phòng học."""
    dev_types = [
        ("projector", "Máy chiếu", "Trình chiếu slide"),
        ("air_conditioner", "Điều hòa", "Làm mát phòng"),
        ("speaker", "Hệ thống loa", "Khuếch đại âm thanh"),
        ("computer", "Máy tính bàn", "Dùng thực hành")
    ]
    for code, name, desc in dev_types:
        connection.execute(
            "INSERT OR IGNORE INTO device_types (code, name, description) VALUES (?, ?, ?)",
            (code, name, desc)
        )

    # Lấy toàn bộ phòng học & loại thiết bị
    classrooms = [r[0] for r in connection.execute("SELECT id FROM classrooms").fetchall()]
    d_types = [dt[0] for dt in connection.execute("SELECT id FROM device_types").fetchall()]

    for cid in classrooms:
        for dtid in d_types:
            # Random xem phòng đó có thiết bị này không
            if random.random() > 0.3:
                qty = random.randint(1, 2) if dtid != 4 else random.randint(30, 45) # computer thì nhiều
                cond = random.choice(["good", "broken", "repairing"])
                connection.execute(
                    """
                    INSERT OR IGNORE INTO classroom_devices (classroom_id, device_type_id, quantity, condition_status)
                    VALUES (?, ?, ?, ?)
                    """,
                    (cid, dtid, qty, cond)
                )


def _seed_fake_schedules(connection: Connection) -> None:
    """Tự động sinh 30 lịch học chính khóa mẫu."""
    sched_count = connection.execute("SELECT COUNT(*) FROM schedules").fetchone()[0]
    if sched_count >= 30:
        return

    term_id = connection.execute("SELECT id FROM academic_terms LIMIT 1").fetchone()[0]
    classrooms = [r[0] for r in connection.execute("SELECT id FROM classrooms").fetchall()]
    
    # Lấy danh sách giảng viên thực sự (role 'teacher')
    teachers = connection.execute(
        "SELECT id, full_name FROM users WHERE role_id = (SELECT id FROM roles WHERE code = 'teacher')"
    ).fetchall()
    
    if not teachers:
        return

    # Lấy thông tin user.1
    user1_info = connection.execute(
        "SELECT id, full_name FROM users WHERE username = 'user.1'"
    ).fetchone()
    
    subjects = ["Lập trình Python", "Cấu trúc dữ liệu", "Cơ sở dữ liệu", "Mạng máy tính", "Trí tuệ nhân tạo", "Phát triển Web"]
    classes = ["CNTT K18A", "CNTT K18B", "CNTT K19A", "QTKD K18A", "Kế toán K17B"]

    # Đảm bảo user.1 có ít nhất 15 lịch dạy trong tháng 5 năm 2026
    if user1_info:
        u1_id, u1_name = user1_info
        for i in range(1, 28, 2):  # Các ngày lẻ: 1, 3, 5, ..., 27
            classroom_id = random.choice(classrooms)
            subject = random.choice(subjects)
            cls_name = random.choice(classes)
            study_date = f"2026-05-{i:02d}"
            
            # Chọn ca học ngẫu nhiên
            start_time, end_time = random.choice([
                ("07:30:00", "09:45:00"),
                ("09:50:00", "12:05:00"),
                ("13:30:00", "15:45:00"),
                ("15:50:00", "18:05:00")
            ])
            
            try:
                connection.execute(
                    """
                    INSERT INTO schedules (academic_term_id, classroom_id, created_by, subject_name, teacher_name, class_name, study_date, start_time, end_time, purpose)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (term_id, classroom_id, u1_id, subject, u1_name, cls_name, study_date, start_time, end_time, "Lịch giảng dạy chính khóa")
                )
            except Exception:
                pass

    # Sinh thêm lịch cho các giảng viên khác cho đủ
    for i in range(1, 35):
        classroom_id = random.choice(classrooms)
        user_id, teacher_name = random.choice(teachers)
        subject = random.choice(subjects)
        cls_name = random.choice(classes)
        study_date = f"2026-05-{i:02d}"
        
        start_time, end_time = random.choice([
            ("07:30:00", "09:45:00"),
            ("09:50:00", "12:05:00"),
            ("13:30:00", "15:45:00"),
            ("15:50:00", "18:05:00")
        ])

        try:
            connection.execute(
                """
                INSERT INTO schedules (academic_term_id, classroom_id, created_by, subject_name, teacher_name, class_name, study_date, start_time, end_time, purpose)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (term_id, classroom_id, user_id, subject, teacher_name, cls_name, study_date, start_time, end_time, "Lịch giảng dạy chính khóa")
            )
        except Exception:
            pass


def _seed_fake_booking_requests(connection: Connection) -> None:
    """Sinh 30 yêu cầu mượn phòng mẫu."""
    booking_count = connection.execute("SELECT COUNT(*) FROM booking_requests").fetchone()[0]
    if booking_count >= 30:
        return

    term_id = connection.execute("SELECT id FROM academic_terms LIMIT 1").fetchone()[0]
    classrooms = [r[0] for r in connection.execute("SELECT id FROM classrooms").fetchall()]
    
    # Lấy giảng viên
    teachers = [u[0] for u in connection.execute("SELECT id FROM users WHERE role_id = (SELECT id FROM roles WHERE code = 'teacher')").fetchall()]
    admin_id = connection.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()[0]
    
    # Lấy user.1 và student.1
    user1_id = connection.execute("SELECT id FROM users WHERE username = 'user.1'").fetchone()
    if user1_id:
        user1_id = user1_id[0]
    student1_id = connection.execute("SELECT id FROM users WHERE username = 'student.1'").fetchone()
    if student1_id:
        student1_id = student1_id[0]

    purposes = ["Dạy bù chuyên đề", "Họp nhóm nghiên cứu", "Seminar công nghệ mới", "Sinh hoạt lớp chủ nhiệm"]

    # Đảm bảo user.1 có 10 yêu cầu mượn phòng
    if user1_id:
        for i in range(1, 11):
            classroom_id = random.choice(classrooms)
            purpose = random.choice(purposes)
            booking_date = f"2026-06-{i:02d}"
            status = ["pending", "approved", "rejected"][i % 3]
            approved_by = admin_id if status != "pending" else None
            
            try:
                connection.execute(
                    """
                    INSERT INTO booking_requests (academic_term_id, classroom_id, requested_by, approved_by, purpose, booking_date, start_time, end_time, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (term_id, classroom_id, user1_id, approved_by, purpose, booking_date, "13:00:00", "15:15:00", status)
                )
            except Exception:
                pass

    # Đảm bảo student.1 có 10 yêu cầu mượn phòng (học nhóm)
    if student1_id:
        for i in range(1, 11):
            classroom_id = random.choice(classrooms)
            purpose = "Học nhóm thảo luận bài tập lớn"
            booking_date = f"2026-06-{i:02d}"
            status = ["pending", "approved", "rejected"][i % 3]
            approved_by = admin_id if status != "pending" else None
            
            try:
                connection.execute(
                    """
                    INSERT INTO booking_requests (academic_term_id, classroom_id, requested_by, approved_by, purpose, booking_date, start_time, end_time, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (term_id, classroom_id, student1_id, approved_by, purpose, booking_date, "15:30:00", "17:45:00", status)
                )
            except Exception:
                pass

    # Sinh thêm yêu cầu cho các giáo viên khác
    for i in range(1, 30):
        if not teachers:
            break
        classroom_id = random.choice(classrooms)
        requested_by = random.choice(teachers)
        purpose = random.choice(purposes)
        booking_date = f"2026-06-{(i+10):02d}"
        
        status = random.choice(["pending", "approved", "rejected"])
        approved_by = admin_id if status != "pending" else None

        try:
            connection.execute(
                """
                INSERT INTO booking_requests (academic_term_id, classroom_id, requested_by, approved_by, purpose, booking_date, start_time, end_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (term_id, classroom_id, requested_by, approved_by, purpose, booking_date, "13:00:00", "15:15:00", status)
            )
        except Exception:
            pass


def _seed_fake_maintenance_tickets(connection: Connection) -> None:
    """Sinh 30 phiếu báo cáo sự cố thiết bị mẫu."""
    ticket_count = connection.execute("SELECT COUNT(*) FROM maintenance_tickets").fetchone()[0]
    if ticket_count >= 30:
        return

    classrooms = [r[0] for r in connection.execute("SELECT id FROM classrooms").fetchall()]
    
    # Lấy user.1 và student.1
    user1_id = connection.execute("SELECT id FROM users WHERE username = 'user.1'").fetchone()
    if user1_id:
        user1_id = user1_id[0]
    student1_id = connection.execute("SELECT id FROM users WHERE username = 'student.1'").fetchone()
    if student1_id:
        student1_id = student1_id[0]
        
    users = [u[0] for u in connection.execute("SELECT id FROM users").fetchall()]

    issues = [
        ("Máy chiếu mờ", "Hình ảnh mờ không thể nhìn rõ chữ từ xa."),
        ("Hỏng điều hòa", "Bật nhưng không mát và kêu to."),
        ("Hỏng mic âm thanh", "Micro không phát ra tiếng."),
        ("Mất kết nối mạng", "Không kết nối được mạng LAN hoặc Wifi.")
    ]

    # Đảm bảo user.1 báo một số sự cố
    if user1_id:
        for i in range(1, 6):
            classroom_id = random.choice(classrooms)
            title, desc = random.choice(issues)
            priority = ["low", "medium", "high"][i % 3]
            status = ["pending", "processing", "resolved"][i % 3]
            
            connection.execute(
                """
                INSERT INTO maintenance_tickets (classroom_id, reported_by, title, description, priority, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (classroom_id, user1_id, f"{title} - Giảng viên báo lỗi", desc, priority, status)
            )

    # Đảm bảo student.1 báo một số sự cố
    if student1_id:
        for i in range(1, 6):
            classroom_id = random.choice(classrooms)
            title, desc = random.choice(issues)
            priority = ["low", "medium", "high"][i % 3]
            status = ["pending", "processing", "resolved"][i % 3]
            
            connection.execute(
                """
                INSERT INTO maintenance_tickets (classroom_id, reported_by, title, description, priority, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (classroom_id, student1_id, f"{title} - Sinh viên báo lỗi", desc, priority, status)
            )

    # Sinh thêm sự cố cho người dùng khác
    for i in range(1, 30):
        classroom_id = random.choice(classrooms)
        reported_by = random.choice(users)
        title, desc = random.choice(issues)
        
        priority = random.choice(["low", "medium", "high"])
        status = random.choice(["pending", "processing", "resolved"])

        connection.execute(
            """
            INSERT INTO maintenance_tickets (classroom_id, reported_by, title, description, priority, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (classroom_id, reported_by, f"{title} - Lần {i}", desc, priority, status)
        )


def _seed_fake_activity_logs(connection: Connection) -> None:
    """Sinh 30 nhật ký hoạt động mẫu."""
    log_count = connection.execute("SELECT COUNT(*) FROM activity_logs").fetchone()[0]
    if log_count >= 30:
        return

    users = [u[0] for u in connection.execute("SELECT id FROM users").fetchall()]
    actions = ["login", "create_booking", "report_issue", "approve_booking", "lock_user"]

    for i in range(1, 35):
        user_id = random.choice(users)
        action = random.choice(actions)
        connection.execute(
            """
            INSERT INTO activity_logs (user_id, action, entity_type, entity_id, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, action, "system", i, f"Người dùng thực hiện hành động {action} mẫu lần thứ {i}")
        )
