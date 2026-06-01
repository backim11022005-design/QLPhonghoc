# Thiet ke database SQLite

Database duoc thiet ke theo huong 3NF:

- Tach danh muc vai tro, toa nha, loai phong, loai thiet bi thanh bang rieng.
- Bang nghiep vu chi luu khoa ngoai den bang danh muc, khong lap lai ten danh muc.
- Moi bang luu mot nhom du lieu ro rang: tai khoan, phong hoc, thiet bi, lich phong, yeu cau muon phong, bao tri.

## Bang chinh

### roles

Luu vai tro nguoi dung: quan tri vien, nhan vien, giang vien.

### users

Luu tai khoan dang nhap. Mat khau chi luu dang hash, khong luu plain text.

### academic_terms

Luu hoc ky va nam hoc de gom nhom lich phong, yeu cau muon phong va thong ke.

### buildings

Luu toa nha/khu nha. Phong hoc tham chieu den bang nay.

### room_types

Danh muc loai phong: phong ly thuyet, phong thuc hanh, phong hop.

### classrooms

Luu thong tin phong hoc: ma phong, ten phong, toa nha, tang, suc chua, loai phong, trang thai.

### device_types

Danh muc loai thiet bi: may chieu, dieu hoa, loa, may tinh, bang thong minh.

### classroom_devices

Bang trung gian giua phong hoc va loai thiet bi. Moi phong co the co nhieu loai thiet bi, moi loai co so luong va tinh trang.

### schedules

Luu lich su dung phong da duoc xac nhan.

### booking_requests

Luu yeu cau muon phong cua giang vien/nhan vien. Khi duyet thanh cong co the tao ban ghi tuong ung trong `schedules`.

### maintenance_tickets

Luu su co, bao tri phong hoc va thiet bi.

### activity_logs

Luu lich su thao tac co ban.

## Index quan trong

- `users(role_id)`, `users(status)`: loc tai khoan theo vai tro/trang thai.
- `classrooms(building_id)`, `classrooms(room_type_id)`, `classrooms(status)`, `classrooms(capacity)`: tim phong theo toa nha, loai phong, trang thai, suc chua.
- `schedules(classroom_id, study_date)`: kiem tra lich phong theo ngay.
- `booking_requests(classroom_id, booking_date)`, `booking_requests(status)`: xu ly yeu cau muon phong.
- `maintenance_tickets(classroom_id)`, `maintenance_tickets(status)`, `maintenance_tickets(priority)`: loc su co can xu ly.

## Rang buoc nghiep vu

- `CHECK` gio bat dau phai nho hon gio ket thuc.
- `CHECK` trang thai chi nhan cac gia tri hop le.
- `UNIQUE` ma phong, username, email, ma danh muc.
- Trigger chan trung lich trong bang `schedules`.
- Trigger chan tao yeu cau muon phong trung voi lich da xac nhan.

