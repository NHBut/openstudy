from fastapi.testclient import TestClient


def _register_and_get_token(client: TestClient, email: str, name: str) -> str:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "full_name": name, "password": "password123"},
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_create_list_search_and_permissions(client: TestClient) -> None:
    token_a = _register_and_get_token(client, "author@example.com", "Tác Giả A")
    token_b = _register_and_get_token(client, "other@example.com", "Bạn Học B")

    create_res = client.post(
        "/api/resources",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "Tổng hợp công thức Giải tích 12",
            "description": "Tài liệu tóm tắt đầy đủ đạo hàm, tích phân và ứng dụng cho kỳ thi THPT.",
            "subject": "Toán học",
            "grade_level": "THPT",
            "resource_type": "Tài liệu",
            "url": "https://vi.khanacademy.org/math",
        },
    )
    assert create_res.status_code == 201
    resource_id = create_res.json()["id"]

    # Second resource for filter/search tests
    client.post(
        "/api/resources",
        headers={"Authorization": f"Bearer {token_b}"},
        json={
            "title": "Python cơ bản cho người mới bắt đầu",
            "description": "Tài liệu chính thức hướng dẫn từng bước học Python từ con số 0.",
            "subject": "Tin học & Lập trình",
            "grade_level": "Tự do",
            "resource_type": "Khóa học",
            "url": "https://docs.python.org/3/tutorial/",
        },
    )

    # Search by keyword (including accent-insensitive Vietnamese search)
    search_res = client.get("/api/resources", params={"q": "Giải tích"})
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1
    assert search_res.json()["items"][0]["id"] == resource_id

    no_accent_res = client.get("/api/resources", params={"q": "giai tich"})
    assert no_accent_res.status_code == 200
    assert no_accent_res.json()["total"] == 1

    # Duplicate URL should return 409 Conflict
    dup_res = client.post(
        "/api/resources",
        headers={"Authorization": f"Bearer {token_b}"},
        json={
            "title": "Link trùng lặp",
            "description": "Thử gửi lại một đường dẫn đã tồn tại trên hệ thống.",
            "subject": "Toán học",
            "grade_level": "THPT",
            "resource_type": "Tài liệu",
            "url": "https://vi.khanacademy.org/math",
        },
    )
    assert dup_res.status_code == 409

    # Filter by subject
    filter_res = client.get("/api/resources", params={"subject": "Tin học & Lập trình"})
    assert filter_res.status_code == 200
    assert filter_res.json()["total"] == 1

    # Non-owner cannot edit or delete
    forbidden_patch = client.patch(
        f"/api/resources/{resource_id}",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"title": "Cố tình sửa"},
    )
    assert forbidden_patch.status_code == 403

    # Owner can edit
    ok_patch = client.patch(
        f"/api/resources/{resource_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"title": "Tổng hợp Giải tích 12 (Bản mới)"},
    )
    assert ok_patch.status_code == 200
    assert ok_patch.json()["title"] == "Tổng hợp Giải tích 12 (Bản mới)"

    # Owner can delete
    ok_delete = client.delete(
        f"/api/resources/{resource_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert ok_delete.status_code == 204
    assert client.get(f"/api/resources/{resource_id}").status_code == 404
