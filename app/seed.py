"""Seed the real SQLite database with curated, free educational resources."""

from sqlalchemy import select

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import Comment, Resource, User, Vote
from app.utils import normalize_vi

REAL_RESOURCES = [
    {
        "title": "Khan Academy Tiếng Việt — Toán học từ Tiểu học đến THPT",
        "description": "Hệ thống bài giảng video và bài tập tương tác hoàn toàn miễn phí bằng tiếng Việt: Số học, Đại số, Hình học, Giải tích và Xác suất thống kê.",
        "subject": "Toán học",
        "grade_level": "THPT",
        "resource_type": "Khóa học",
        "url": "https://vi.khanacademy.org/math",
    },
    {
        "title": "Khan Academy Tiếng Việt — Vật lý & Khoa học tự nhiên",
        "description": "Tổng hợp kiến thức Cơ học, Điện từ học, Quang học và Vật lý hiện đại trực quan, phù hợp ôn thi THPT và tự học.",
        "subject": "Vật lý",
        "grade_level": "THPT",
        "resource_type": "Khóa học",
        "url": "https://vi.khanacademy.org/science/physics",
    },
    {
        "title": "Khan Academy Tiếng Việt — Hóa học cơ bản đến nâng cao",
        "description": "Bài giảng chi tiết về cấu tạo nguyên tử, liên kết hóa học, cân bằng phương trình, axit-bazơ và hóa hữu cơ.",
        "subject": "Hóa học",
        "grade_level": "THPT",
        "resource_type": "Khóa học",
        "url": "https://vi.khanacademy.org/science/chemistry",
    },
    {
        "title": "Python Official Tutorial — Tài liệu học Python chuẩn từ cơ bản",
        "description": "Hướng dẫn chính thức từ Python Software Foundation về cú pháp, cấu trúc dữ liệu, module, file I/O và lập trình hướng đối tượng.",
        "subject": "Tin học & Lập trình",
        "grade_level": "Tự do",
        "resource_type": "Tài liệu",
        "url": "https://docs.python.org/3/tutorial/",
    },
    {
        "title": "FastAPI Documentation — Xây dựng REST API hiện đại với Python",
        "description": "Tài liệu chính thức kèm ví dụ thực hành từng bước về routing, Pydantic validation, dependency injection và xác thực JWT.",
        "subject": "Tin học & Lập trình",
        "grade_level": "Đại học",
        "resource_type": "Tài liệu",
        "url": "https://fastapi.tiangolo.com/tutorial/",
    },
    {
        "title": "MDN Web Docs (Tiếng Việt) — HTML, CSS & JavaScript nền tảng",
        "description": "Kho tài liệu chuẩn mực do Mozilla và cộng đồng duy trì, giúp người mới tự học lập trình web từ con số 0.",
        "subject": "Tin học & Lập trình",
        "grade_level": "Tự do",
        "resource_type": "Tài liệu",
        "url": "https://developer.mozilla.org/vi/docs/Learn_web_development",
    },
    {
        "title": "roadmap.sh — Lộ trình tự học Backend, Frontend & DevOps",
        "description": "Bản đồ kiến thức trực quan, cập nhật theo chuẩn ngành giúp sinh viên IT biết cần học gì theo từng giai đoạn.",
        "subject": "Kỹ năng & Hướng nghiệp",
        "grade_level": "Đại học",
        "resource_type": "Công cụ",
        "url": "https://roadmap.sh/",
    },
    {
        "title": "freeCodeCamp — Khóa học Lập trình & Thuật toán miễn phí",
        "description": "Chương trình học thực hành trực tiếp trên trình duyệt (Responsive Web Design, Python, SQL, Machine Learning) có chứng chỉ miễn phí.",
        "subject": "Tin học & Lập trình",
        "grade_level": "Tự do",
        "resource_type": "Khóa học",
        "url": "https://www.freecodecamp.org/learn/",
    },
    {
        "title": "MIT OpenCourseWare — Toán & Khoa học Máy tính bậc Đại học",
        "description": "Bài giảng, giáo trình, bài tập và đề thi thật từ Viện Công nghệ Massachusetts (MIT) chia sẻ miễn phí cho toàn thế giới.",
        "subject": "Toán học",
        "grade_level": "Đại học",
        "resource_type": "Đề thi",
        "url": "https://ocw.mit.edu/search/?t=Mathematics",
    },
    {
        "title": "British Council LearnEnglish — Tự học Tiếng Anh giao tiếp & Ngữ pháp",
        "description": "Kho bài luyện nghe, đọc, từ vựng và ngữ pháp theo từng trình độ A1–C1 miễn phí từ Hội đồng Anh.",
        "subject": "Tiếng Anh",
        "grade_level": "Tự do",
        "resource_type": "Khóa học",
        "url": "https://learnenglish.britishcouncil.org/",
    },
    {
        "title": "Khan Academy — Kinh tế học Vi mô & Vĩ mô cho người mới",
        "description": "Giải thích dễ hiểu về cung cầu, lạm phát, chính sách tiền tệ và tài chính cá nhân căn bản.",
        "subject": "Kinh tế & Xã hội",
        "grade_level": "Đại học",
        "resource_type": "Khóa học",
        "url": "https://www.khanacademy.org/economics-finance-domain",
    },
    {
        "title": "SQLBolt — Thực hành truy vấn SQL tương tác trong 1 ngày",
        "description": "Chuỗi bài học ngắn gọn kèm trình chạy SQL trực tiếp trên web giúp nắm vững SELECT, JOIN, GROUP BY nhanh chóng.",
        "subject": "Tin học & Lập trình",
        "grade_level": "Tự do",
        "resource_type": "Công cụ",
        "url": "https://sqlbolt.com/",
    },
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        learner = db.scalar(select(User).where(User.email == "hocsinh@openstudy.vn"))
        if learner is None:
            learner = User(
                email="hocsinh@openstudy.vn",
                full_name="Minh Anh (Tình nguyện viên)",
                hashed_password=hash_password("OpenStudy@2026"),
                role="learner",
            )
            db.add(learner)

        moderator = db.scalar(select(User).where(User.email == "mod@openstudy.vn"))
        if moderator is None:
            moderator = User(
                email="mod@openstudy.vn",
                full_name="Ban Kiểm Duyệt OpenStudy",
                hashed_password=hash_password("ModOpenStudy@2026"),
                role="moderator",
            )
            db.add(moderator)

        db.commit()
        db.refresh(learner)
        db.refresh(moderator)

        existing_urls = set(db.scalars(select(Resource.url)).all())
        added_count = 0
        for idx, item in enumerate(REAL_RESOURCES):
            if item["url"] in existing_urls:
                continue
            author = moderator if idx % 2 == 0 else learner
            resource = Resource(
                title=item["title"],
                description=item["description"],
                subject=item["subject"],
                grade_level=item["grade_level"],
                resource_type=item["resource_type"],
                url=item["url"],
                search_text=normalize_vi(f"{item['title']} {item['description']} {item['subject']}"),
                status="approved",
                author_id=author.id,
            )
            db.add(resource)
            db.flush()
            # Give initial community votes to featured items
            if idx < 5:
                db.add(Vote(user_id=learner.id, resource_id=resource.id))
            if idx < 3:
                db.add(Vote(user_id=moderator.id, resource_id=resource.id))
            added_count += 1

        db.commit()

        existing_comments = db.scalar(select(Comment.id))
        if existing_comments is None:
            first_resources = db.scalars(select(Resource).order_by(Resource.id).limit(3)).all()
            sample_notes = [
                "Bài giảng ngắn gọn, có bài tập luyện ngay sau mỗi video nên rất dễ nắm.",
                "Rất hữu ích cho các bạn tự học từ đầu hoặc ôn lại kiến thức nền.",
                "Mình đã dùng bộ tài liệu này ôn thi và thấy cấu trúc rất rõ ràng.",
            ]
            for r, note in zip(first_resources, sample_notes):
                db.add(Comment(user_id=learner.id, resource_id=r.id, content=note))
            db.commit()

        print(f"Seed hoàn tất: đã thêm {added_count} tài liệu thực tế vào database.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
