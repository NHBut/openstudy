from fastapi.testclient import TestClient


def test_register_login_and_me(client: TestClient) -> None:
    register_res = client.post(
        "/api/auth/register",
        json={
            "email": "HocSinh@Example.com",
            "full_name": "Nguyễn Văn An",
            "password": "matkhau123",
        },
    )
    assert register_res.status_code == 201
    data = register_res.json()
    assert data["user"]["email"] == "hocsinh@example.com"
    assert data["user"]["role"] == "learner"
    assert "hashed_password" not in data["user"]
    token = data["access_token"]

    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Nguyễn Văn An"

    login_res = client.post(
        "/api/auth/login",
        json={"email": "hocsinh@example.com", "password": "matkhau123"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["access_token"]


def test_duplicate_email_and_bad_login(client: TestClient) -> None:
    payload = {"email": "an@example.com", "full_name": "An", "password": "secret123"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409

    bad_login = client.post(
        "/api/auth/login",
        json={"email": "an@example.com", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    no_auth = client.get("/api/auth/me")
    assert no_auth.status_code == 401
