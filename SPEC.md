# Spec: OpenStudy — Kho Tài Liệu & Đề Thi Mở (V1)

## Objective
Xây dựng nền tảng **OpenStudy** giúp học sinh, sinh viên (đặc biệt ở khu vực khó khăn) tìm kiếm, chia sẻ và đánh giá miễn phí tài liệu học tập, đề thi thử và ghi chú theo môn học & cấp học.
Mục tiêu kép:
1. **Học Backend thực tế:** Nắm vững RESTful API với FastAPI, thiết kế CSDL quan hệ (SQLAlchemy 2.0 + SQLite, sẵn sàng chuyển PostgreSQL), xác thực JWT, phân quyền (Learner / Moderator), phân trang/tìm kiếm, validation với Pydantic v2, và viết test tự động với `pytest`.
2. **Tạo sản phẩm có ích cho xã hội:** Có giao diện web gọn nhẹ đi kèm để người dùng thật có thể duyệt, tìm kiếm, đóng góp và bình chọn tài liệu ngay sau khi deploy.

## Assumptions
1. **Ngôn ngữ & Runtime:** Python 3.10+ (`venv`), quản lý gói qua `pip` và `requirements.txt`.
2. **Database:** Dùng SQLite (`openstudy.db`) ở môi trường local để chạy ngay không cần cài thêm server; dùng SQLAlchemy 2.0 ORM + `DATABASE_URL` env var để dễ chuyển sang PostgreSQL khi deploy.
3. **Lưu trữ tài liệu (V1):** Tài liệu được chia sẻ qua URL (Google Drive, PDF link, YouTube, GitHub, v.v.) kèm metadata (môn học, cấp học, loại tài liệu) để tránh rủi ro lưu trữ file lớn và bản quyền phức tạp ở V1.
4. **Xác thực:** JWT Bearer token (`PyJWT`) + hash mật khẩu (`bcrypt`). Phân quyền gồm `learner` (mặc định) và `moderator`.
5. **Giao diện (V1):** HTML/CSS/Vanilla JS tĩnh phục vụ trực tiếp từ FastAPI (`static/index.html`) — không cần Node/build tool, đủ để demo, kiểm thử và sử dụng thật.

## Commands
```powershell
# Tạo và kích hoạt virtualenv
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Cài đặt dependencies
pip install -r requirements.txt

# Chạy server local (dev)
uvicorn app.main:app --reload

# Nạp dữ liệu mẫu (seed)
python -m app.seed

# Chạy toàn bộ tests
pytest -v
```

## Project Structure
```text
openstudy/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app, mount static, routers, /health
│   ├── config.py        # Settings (DATABASE_URL, SECRET_KEY, ...)
│   ├── database.py      # SQLAlchemy engine, SessionLocal, Base, get_db
│   ├── models.py        # User, Resource, Vote, Report ORM models
│   ├── schemas.py       # Pydantic v2 request/response schemas
│   ├── auth.py          # Password hashing, JWT create/verify, get_current_user
│   ├── seed.py          # Script tạo dữ liệu mẫu tiếng Việt
│   └── routers/
│       ├── __init__.py
│       ├── auth.py      # /api/auth/register, /login, /me
│       ├── resources.py # /api/resources CRUD, search, filter, pagination
│       └── community.py # /api/resources/{id}/vote, /report, moderator queue
├── static/
│   ├── index.html       # Giao diện web tối giản cho người học & đóng góp
│   ├── styles.css
│   └── app.js
├── tests/
│   ├── conftest.py      # TestClient + in-memory/temp SQLite DB fixture
│   ├── test_health.py
│   ├── test_auth.py
│   ├── test_resources.py
│   └── test_community.py
├── .env.example
├── .gitignore
├── requirements.txt
└── SPEC.md
```

## Implementation Slices (Từng bước vừa làm vừa học)
- **Slice 1 — Khung dự án & Database:** Khởi tạo FastAPI, cấu hình SQLAlchemy + SQLite, endpoint `GET /health`, test đầu tiên với `pytest`.
- **Slice 2 — Xác thực & Phân quyền:** Model `User`, đăng ký/đăng nhập trả JWT, middleware lấy user hiện tại, phân biệt `learner` và `moderator`.
- **Slice 3 — Quản lý & Tìm kiếm Tài liệu:** Model `Resource`, API tạo/sửa/xóa (chỉ tác giả hoặc moderator), tìm kiếm theo từ khóa, lọc theo `subject`, `grade_level`, `resource_type`, phân trang (`limit`, `offset`).
- **Slice 4 — Cộng đồng kiểm duyệt chất lượng:** Model `Vote` (upvote 1 lần/user, toggle), `Report` (báo cáo link hỏng/sai nội dung), API cho moderator xem danh sách bị báo cáo và ẩn/duyệt tài liệu.
- **Slice 5 — Giao diện Web & Dữ liệu mẫu:** Xây dựng `static/` kết nối API và `app/seed.py` để trải nghiệm hoàn chỉnh trên trình duyệt.

## Testing Strategy
- Dùng `pytest` + `fastapi.testclient.TestClient` với SQLite tách biệt cho test (`tests/conftest.py`).
- Test đầy đủ các luồng nghiệp vụ: đăng ký/đăng nhập sai mật khẩu, tạo/sửa/xóa tài liệu sai quyền (403), tìm kiếm & phân trang, vote toggle không bị trùng, báo cáo & moderator ẩn bài.

## Boundaries
- **Always do:** Validate input qua Pydantic, không trả `hashed_password` trong response, chạy `pytest` sau mỗi slice.
- **Ask first:** Thay đổi schema lớn khi đã có dữ liệu, thêm thư viện nặng mới ngoài danh sách cơ bản.
- **Never do:** Commit `.env` hoặc `SECRET_KEY` thật, lưu mật khẩu dạng plain-text, bỏ qua kiểm tra quyền sở hữu khi sửa/xóa tài liệu.
