from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def _register(client: TestClient, email: str, name: str) -> str:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "full_name": name, "password": "password123"},
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_vote_toggle_and_moderator_report_flow(client: TestClient, db_session: Session) -> None:
    learner_token = _register(client, "learner@example.com", "Người Học")
    mod_token = _register(client, "mod@example.com", "Kiểm Duyệt Viên")

    # Promote mod user in DB
    mod_user = db_session.scalar(select(User).where(User.email == "mod@example.com"))
    assert mod_user is not None
    mod_user.role = "moderator"
    db_session.commit()

    res = client.post(
        "/api/resources",
        headers={"Authorization": f"Bearer {learner_token}"},
        json={
            "title": "Đề cương ôn tập Vật lý 12",
            "description": "Tổng hợp lý thuyết và bài tập trắc nghiệm Vật lý 12 có đáp án.",
            "subject": "Vật lý",
            "grade_level": "THPT",
            "resource_type": "Đề thi",
            "url": "https://vi.khanacademy.org/science/physics",
        },
    )
    assert res.status_code == 201
    resource_id = res.json()["id"]

    # Upvote then un-vote
    v1 = client.post(
        f"/api/resources/{resource_id}/vote",
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    assert v1.status_code == 200
    assert v1.json() == {"resource_id": resource_id, "voted": True, "vote_count": 1}

    v2 = client.post(
        f"/api/resources/{resource_id}/vote",
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    assert v2.status_code == 200
    assert v2.json() == {"resource_id": resource_id, "voted": False, "vote_count": 0}

    # Report resource
    rep = client.post(
        f"/api/resources/{resource_id}/report",
        headers={"Authorization": f"Bearer {learner_token}"},
        json={"reason": "Link bị lỗi 404 hoặc không truy cập được"},
    )
    assert rep.status_code == 201
    report_id = rep.json()["id"]

    # Learner cannot view moderation queue
    assert client.get(
        "/api/moderation/reports",
        headers={"Authorization": f"Bearer {learner_token}"},
    ).status_code == 403

    # Moderator views and hides the reported resource
    queue = client.get(
        "/api/moderation/reports",
        headers={"Authorization": f"Bearer {mod_token}"},
    )
    assert queue.status_code == 200
    assert len(queue.json()) == 1

    resolve = client.post(
        f"/api/moderation/reports/{report_id}/resolve",
        headers={"Authorization": f"Bearer {mod_token}"},
        json={"action": "hide"},
    )
    assert resolve.status_code == 200
    assert resolve.json()["resource_status"] == "hidden"

    # Hidden resource is no longer listed publicly
    list_res = client.get("/api/resources")
    assert list_res.json()["total"] == 0


def test_comments_and_stats(client: TestClient) -> None:
    token_a = _register(client, "a@example.com", "Bạn A")
    token_b = _register(client, "b@example.com", "Bạn B")

    create_res = client.post(
        "/api/resources",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "Tài liệu Hóa hữu cơ 12",
            "description": "Tổng hợp phản ứng este, lipit và amin kèm ví dụ minh họa.",
            "subject": "Hóa học",
            "grade_level": "THPT",
            "resource_type": "Tài liệu",
            "url": "https://vi.khanacademy.org/science/chemistry",
        },
    )
    resource_id = create_res.json()["id"]

    # Create comment
    c_res = client.post(
        f"/api/resources/{resource_id}/comments",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"content": "Tài liệu rất dễ hiểu, cảm ơn bạn đã chia sẻ!"},
    )
    assert c_res.status_code == 201
    comment_id = c_res.json()["id"]

    # List comments
    list_c = client.get(f"/api/resources/{resource_id}/comments")
    assert list_c.status_code == 200
    assert len(list_c.json()) == 1

    # Other user cannot delete someone else's comment
    assert (
        client.delete(
            f"/api/comments/{comment_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        ).status_code
        == 403
    )

    # Stats reflect real counts
    stats = client.get("/api/stats")
    assert stats.status_code == 200
    assert stats.json() == {
        "total_resources": 1,
        "total_votes": 0,
        "total_users": 2,
        "total_comments": 1,
    }

    # Author of comment can delete it
    assert (
        client.delete(
            f"/api/comments/{comment_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 204
    )


def test_register_rate_limit(client: TestClient) -> None:
    for idx in range(5):
        res = client.post(
            "/api/auth/register",
            json={
                "email": f"spam{idx}@example.com",
                "full_name": f"User {idx}",
                "password": "password123",
            },
        )
        assert res.status_code == 201

    blocked = client.post(
        "/api/auth/register",
        json={
            "email": "spam5@example.com",
            "full_name": "User 5",
            "password": "password123",
        },
    )
    assert blocked.status_code == 429
