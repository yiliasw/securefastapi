from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def get_auth_headers():
    res = client.post("/token", data={"username": "admin", "password": "securepassword123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_unauthorized_access():
    res = client.get("/tracts/")
    assert res.status_code == 401


def test_users_me():
    headers = get_auth_headers()
    res = client.get("/users/me", headers=headers)
    assert res.status_code == 200
    assert res.json() == {"username": "admin"}


def test_get_single_tract():
    headers = get_auth_headers()
    res = client.get("/tracts/06037102107", headers=headers)
    assert res.status_code == 200
    assert res.json()["census_tract"] == "06037102107"