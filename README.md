# OpenStudy — Kho Tài Liệu & Đề Thi Mở

Nền tảng chia sẻ tài liệu học tập, đề thi và khóa học miễn phí cho học sinh, sinh viên — xây dựng bằng **Python + FastAPI + SQLAlchemy 2.0**.

## Tính năng chính
- **Tìm kiếm & Lọc thông minh:** Tìm theo từ khóa (hỗ trợ cả tiếng Việt không dấu), môn học, cấp học, loại tài liệu, sắp xếp theo mới nhất hoặc hữu ích nhất, phân trang đầy đủ.
- **Xác thực, Đổi mật khẩu & Phân quyền (JWT):** Đăng ký/đăng nhập bảo mật (`bcrypt` + `PyJWT`) với 2 vai trò `learner` và `moderator`, chặn chạy production với `SECRET_KEY` mặc định.
- **Đóng góp & Chống trùng / Chống spam:** Tạo, sửa, xóa tài liệu của chính mình, chặn trùng URL (`409 Conflict`), giới hạn tần suất thao tác (rate limiting).
- **Cộng đồng kiểm chứng chất lượng:** Bình chọn (`▲` upvote toggle), thảo luận/nhận xét, kiểm tra link sống (`POST /api/resources/{id}/check-link`), báo cáo link hỏng cho kiểm duyệt viên.
- **Database Migration & Sẵn sàng Deploy:** Hỗ trợ `Alembic` migration, driver PostgreSQL `psycopg[binary]`, `Dockerfile` và `render.yaml`.

## Chạy ở máy local (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Nạp dữ liệu học tập mẫu vào SQLite (openstudy.db)
python -m app.seed

# Chạy server phát triển
uvicorn app.main:app --reload
```
Truy cập:
- Giao diện web: `http://127.0.0.1:8000`
- Tài liệu API (Swagger UI): `http://127.0.0.1:8000/docs`

### Tài khoản mẫu sau khi seed
- **Người học (`learner`):** `hocsinh@openstudy.vn` / `OpenStudy@2026`
- **Kiểm duyệt viên (`moderator`):** `mod@openstudy.vn` / `ModOpenStudy@2026`

## Chạy kiểm thử (Tests)
```powershell
python -m pytest -v
```

## Deploy lên Cloud (Render / Railway + PostgreSQL)
1. Tạo biến môi trường:
   - `DATABASE_URL`: chuỗi kết nối PostgreSQL (ví dụ `postgresql+psycopg://...`, cần thêm `psycopg[binary]` vào `requirements.txt` khi dùng Postgres).
   - `SECRET_KEY`: chuỗi ngẫu nhiên dài tối thiểu 32 ký tự.
2. Lệnh khởi chạy production:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
3. Chạy `python -m app.seed` một lần nếu muốn nạp sẵn bộ tài liệu khởi đầu.
