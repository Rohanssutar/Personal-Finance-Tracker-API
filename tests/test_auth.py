def create_refresh_user(client):
    response = client.post("/users/", json={
        "username": "refresh-user",
        "email": "refresh@example.com",
        "password": "password123",
    })
    assert response.status_code == 200

def test_login_returns_refresh_token(client):
    response = client.post("/users", json={
        "username": "refresh-user",
        "email": "refresh@example.com",
        "password": "password123"
    })
    assert response.status_code == 200

    login = client.post("/auth/login", json={
        "username": "refresh-user",
        "password": "password123"
    })

    assert login.status_code == 200
    assert login.json()["access_token"]
    assert login.json()["refresh_token"]

def test_refresh_rotates_token(client):
    login = client.post("/auth/login", json={
        "username": "refresh-user",
        "password": "password123"
    })
    old_refresh = login.json()["refresh_token"]

    response = client.post("/auth/refresh", json={
        "refresh_token": old_refresh,
    })

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["refresh_token"] != old_refresh

def test_refresh_token_cannot_be_reused(client):
    login = client.post("/auth/login", json={
        "username": "refresh-user",
        "password": "password123"
    })
    old_refresh = login.json()["refresh_token"]
    
    first = client.post("/auth/refresh", json={
        "refresh_token": old_refresh,
    })
    assert first.status_code == 200

    reused = client.post("/auth/refresh", json={
        "refresh_token": old_refresh,
    })
    assert reused.status_code == 401

def test_logout_revokes_refresh_token(client):
    login = client.post("/auth/login", json={
        "username": "refresh-user",
        "password": "password123"
    })
    refresh_token = login.json()["refresh_token"]

    logout = client.post("/auth/logout", json={
        "refresh_token": refresh_token
    })
    assert logout.status_code == 200

    refresh = client.post("/auth/refresh", json={
        "refresh_token": refresh_token,
    })
    assert refresh.status_code == 401

def test_logout_all_revokes_sessions(client, admin_headers):
    response = client.post(
        "/auth/logout-all",
        headers=admin_headers,
    )
    assert response.status_code == 200
