PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_id INTEGER NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE,
    phone TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'active', 'locked')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT,
    FOREIGN KEY (role_id) REFERENCES roles(id)
);

CREATE TABLE IF NOT EXISTS academic_terms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    school_year TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'inactive'
        CHECK (status IN ('active', 'inactive', 'closed')),
    CHECK (date(start_date) <= date(end_date))
);

CREATE TABLE IF NOT EXISTS buildings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    address TEXT,
    note TEXT
);

CREATE TABLE IF NOT EXISTS room_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS classrooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    building_id INTEGER NOT NULL,
    room_type_id INTEGER NOT NULL,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    floor INTEGER NOT NULL DEFAULT 1,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    status TEXT NOT NULL DEFAULT 'available'
        CHECK (status IN ('available', 'in_use', 'maintenance', 'disabled')),
    note TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT,
    FOREIGN KEY (building_id) REFERENCES buildings(id),
    FOREIGN KEY (room_type_id) REFERENCES room_types(id)
);

CREATE TABLE IF NOT EXISTS device_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS classroom_devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    classroom_id INTEGER NOT NULL,
    device_type_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    condition_status TEXT NOT NULL DEFAULT 'good'
        CHECK (condition_status IN ('good', 'broken', 'repairing', 'lost')),
    note TEXT,
    FOREIGN KEY (classroom_id) REFERENCES classrooms(id) ON DELETE CASCADE,
    FOREIGN KEY (device_type_id) REFERENCES device_types(id),
    UNIQUE (classroom_id, device_type_id)
);

CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    academic_term_id INTEGER NOT NULL,
    classroom_id INTEGER NOT NULL,
    created_by INTEGER NOT NULL,
    subject_name TEXT NOT NULL,
    teacher_name TEXT NOT NULL,
    class_name TEXT NOT NULL,
    study_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    purpose TEXT,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'cancelled')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT,
    FOREIGN KEY (academic_term_id) REFERENCES academic_terms(id),
    FOREIGN KEY (classroom_id) REFERENCES classrooms(id),
    FOREIGN KEY (created_by) REFERENCES users(id),
    CHECK (time(start_time) < time(end_time))
);

CREATE TABLE IF NOT EXISTS booking_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    academic_term_id INTEGER NOT NULL,
    classroom_id INTEGER NOT NULL,
    requested_by INTEGER NOT NULL,
    approved_by INTEGER,
    purpose TEXT NOT NULL,
    booking_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
    reject_reason TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    approved_at TEXT,
    FOREIGN KEY (academic_term_id) REFERENCES academic_terms(id),
    FOREIGN KEY (classroom_id) REFERENCES classrooms(id),
    FOREIGN KEY (requested_by) REFERENCES users(id),
    FOREIGN KEY (approved_by) REFERENCES users(id),
    CHECK (time(start_time) < time(end_time))
);

CREATE TABLE IF NOT EXISTS maintenance_tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    classroom_id INTEGER NOT NULL,
    reported_by INTEGER NOT NULL,
    assigned_to INTEGER,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'medium'
        CHECK (priority IN ('low', 'medium', 'high')),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'resolved', 'cancelled')),
    reported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TEXT,
    resolution_note TEXT,
    FOREIGN KEY (classroom_id) REFERENCES classrooms(id),
    FOREIGN KEY (reported_by) REFERENCES users(id),
    FOREIGN KEY (assigned_to) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id INTEGER,
    description TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_users_role_id ON users(role_id);
CREATE INDEX IF NOT EXISTS idx_users_status ON users(status);

CREATE INDEX IF NOT EXISTS idx_classrooms_building_id ON classrooms(building_id);
CREATE INDEX IF NOT EXISTS idx_classrooms_room_type_id ON classrooms(room_type_id);
CREATE INDEX IF NOT EXISTS idx_classrooms_status ON classrooms(status);
CREATE INDEX IF NOT EXISTS idx_classrooms_capacity ON classrooms(capacity);

CREATE INDEX IF NOT EXISTS idx_classroom_devices_classroom_id ON classroom_devices(classroom_id);
CREATE INDEX IF NOT EXISTS idx_classroom_devices_device_type_id ON classroom_devices(device_type_id);

CREATE INDEX IF NOT EXISTS idx_schedules_classroom_date ON schedules(classroom_id, study_date);
CREATE INDEX IF NOT EXISTS idx_schedules_term_id ON schedules(academic_term_id);
CREATE INDEX IF NOT EXISTS idx_schedules_status ON schedules(status);

CREATE INDEX IF NOT EXISTS idx_booking_requests_classroom_date ON booking_requests(classroom_id, booking_date);
CREATE INDEX IF NOT EXISTS idx_booking_requests_requested_by ON booking_requests(requested_by);
CREATE INDEX IF NOT EXISTS idx_booking_requests_status ON booking_requests(status);

CREATE INDEX IF NOT EXISTS idx_maintenance_classroom_id ON maintenance_tickets(classroom_id);
CREATE INDEX IF NOT EXISTS idx_maintenance_reported_by ON maintenance_tickets(reported_by);
CREATE INDEX IF NOT EXISTS idx_maintenance_status ON maintenance_tickets(status);
CREATE INDEX IF NOT EXISTS idx_maintenance_priority ON maintenance_tickets(priority);

CREATE INDEX IF NOT EXISTS idx_activity_logs_user_id ON activity_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_activity_logs_entity ON activity_logs(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_activity_logs_created_at ON activity_logs(created_at);

CREATE TRIGGER IF NOT EXISTS trg_schedules_no_overlap_insert
BEFORE INSERT ON schedules
WHEN NEW.status = 'active'
BEGIN
    SELECT RAISE(ABORT, 'Schedule time overlaps with an existing schedule')
    WHERE EXISTS (
        SELECT 1
        FROM schedules
        WHERE classroom_id = NEW.classroom_id
          AND study_date = NEW.study_date
          AND status = 'active'
          AND time(NEW.start_time) < time(end_time)
          AND time(NEW.end_time) > time(start_time)
    );
END;

CREATE TRIGGER IF NOT EXISTS trg_schedules_no_overlap_update
BEFORE UPDATE OF classroom_id, study_date, start_time, end_time, status ON schedules
WHEN NEW.status = 'active'
BEGIN
    SELECT RAISE(ABORT, 'Schedule time overlaps with an existing schedule')
    WHERE EXISTS (
        SELECT 1
        FROM schedules
        WHERE id <> NEW.id
          AND classroom_id = NEW.classroom_id
          AND study_date = NEW.study_date
          AND status = 'active'
          AND time(NEW.start_time) < time(end_time)
          AND time(NEW.end_time) > time(start_time)
    );
END;

CREATE TRIGGER IF NOT EXISTS trg_booking_requests_no_overlap_insert
BEFORE INSERT ON booking_requests
WHEN NEW.status IN ('pending', 'approved')
BEGIN
    SELECT RAISE(ABORT, 'Booking request time overlaps with an existing approved schedule')
    WHERE EXISTS (
        SELECT 1
        FROM schedules
        WHERE classroom_id = NEW.classroom_id
          AND study_date = NEW.booking_date
          AND status = 'active'
          AND time(NEW.start_time) < time(end_time)
          AND time(NEW.end_time) > time(start_time)
    );
END;

INSERT OR IGNORE INTO roles (code, name, description) VALUES
    ('admin', 'Quan tri vien', 'Quan ly toan bo he thong'),
    ('staff', 'Nhan vien quan ly phong', 'Quan ly phong hoc, lich phong va yeu cau muon phong'),
    ('teacher', 'Giang vien', 'Tra cuu va dang ky muon phong');

INSERT OR IGNORE INTO room_types (code, name, description) VALUES
    ('lecture', 'Phòng lý thuyết', 'Phong hoc ly thuyet thong thuong'),
    ('lab', 'Phòng thực hành', 'Phong may tinh hoac phong thi nghiem'),
    ('meeting', 'Phòng họp', 'Phong hop, phong hoi thao');

INSERT OR IGNORE INTO device_types (code, name, description) VALUES
    ('projector', 'Máy chiếu', 'Thiet bi trinh chieu'),
    ('air_conditioner', 'Điều hòa', 'Thiet bi dieu hoa khong khi'),
    ('speaker', 'Loa', 'Thiet bi am thanh'),
    ('computer', 'Máy tính', 'May tinh trong phong hoc'),
    ('smart_board', 'Bảng thông minh', 'Bang tuong tac thong minh');

