def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["database"] == "ok"
    assert body["redis"] == "ok"


def test_register_duplicate(client):
    payload = {"email": "dup@nusadb.id", "password": "rahasia123", "full_name": "Dup"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409


def test_login_wrong_password(client, token):
    r = client.post("/api/auth/login", json={"email": "pytest@nusadb.id",
                                             "password": "salah"})
    assert r.status_code == 401


def test_me(client, auth):
    r = client.get("/api/auth/me", headers=auth)
    assert r.status_code == 200
    assert r.json()["email"] == "pytest@nusadb.id"


def test_projects_require_auth(client):
    assert client.get("/api/projects").status_code == 401


def test_create_and_list_project(client, auth):
    r = client.post("/api/projects", json={"name": "Proyek Tes"}, headers=auth)
    assert r.status_code == 201
    assert r.json()["slug"] == "proyek-tes"
    lst = client.get("/api/projects", headers=auth)
    assert any(p["id"] == r.json()["id"] for p in lst.json())


def test_slug_is_unique(client, auth):
    a = client.post("/api/projects", json={"name": "Sama"}, headers=auth)
    b = client.post("/api/projects", json={"name": "Sama"}, headers=auth)
    assert a.status_code == 201 and b.status_code == 201
    assert a.json()["slug"] != b.json()["slug"]


def test_record_crud(client, auth):
    p = client.post("/api/projects", json={"name": "Record Test"}, headers=auth).json()
    r = client.post(f"/api/projects/{p['id']}/records",
                    json={"key": "suhu", "value": "32"}, headers=auth)
    assert r.status_code == 201
    rid = r.json()["id"]

    lst = client.get(f"/api/projects/{p['id']}/records", headers=auth)
    assert any(x["id"] == rid for x in lst.json())

    assert client.delete(f"/api/projects/{p['id']}/records/{rid}",
                         headers=auth).status_code == 204
    assert client.get(f"/api/projects/{p['id']}/records/{rid}",
                      headers=auth).status_code == 404


def test_other_user_cannot_read_project(client, auth):
    p = client.post("/api/projects", json={"name": "Rahasia"}, headers=auth).json()
    other = {"email": "other@nusadb.id", "password": "rahasia123", "full_name": "Other"}
    client.post("/api/auth/register", json=other)
    t = client.post("/api/auth/login",
                    json={"email": other["email"], "password": other["password"]}).json()
    h = {"Authorization": f"Bearer {t['access_token']}"}
    assert client.get(f"/api/projects/{p['id']}", headers=h).status_code == 404


def test_stats(client, auth):
    r = client.get("/api/stats", headers=auth)
    assert r.status_code == 200
    assert r.json()["projects"] >= 1
