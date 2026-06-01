# Quan ly phong hoc trong truong hoc

Du an Python theo mo hinh MVC, su dung PyQt6 va Qt Designer de xay dung phan mem quan ly phong hoc trong truong hoc.

## Cau truc chinh

- `app/models`: lop du lieu va entity.
- `app/views`: man hinh PyQt6, nap giao dien tu file `.ui`.
- `app/controllers`: xu ly su kien va dieu phoi giua View, Model, Service.
- `app/services`: nghiep vu ung dung.
- `app/repositories`: truy xuat du lieu.
- `app/database`: ket noi, migration, seed du lieu.
- `app/resources/ui`: file Qt Designer `.ui`.
- `app/resources/styles`: stylesheet Qt.
- `tests`: test tu dong.

## Chay ung dung

```bash
python -m app.main
```

Lan chay dau tien se tu tao database SQLite va nap du lieu mau neu bang
`users` dang trong.

Tai khoan quan tri mac dinh:

- Ten dang nhap: `admin`
- Mat khau: `admin123`

Mat khau duoc luu bang PBKDF2 hash, khong luu plain text trong database.
