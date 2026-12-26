def test_create_user(client):
    response = client.post("/users/", json={
        "username": "rohan",
        "email": "rohan@example.com",
        "password": "password1234",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "rohan"
    assert data["email"] == "rohan@example.com"
    assert "id" in data


def test_get_user(client):
    create_response = client.post("/users/", json={
        "username": "john",
        "email": "john@example.com",
        "password": "password123",
    })
    assert create_response.status_code == 200
    user_id = create_response.json()["id"]

    login_response = client.post("/auth/login", json={
        "username": "john",
        "password": "password123",
    })
    assert login_response.status_code == 200

    headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    response = client.get(f"/users/{user_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["username"] == "john"


def test_update_user(client):
    create_response = client.post("/users/", json={
        "username": "john",
        "email": "john@example.com",
        "password": "password123",
    })
    assert create_response.status_code == 200
    user_id = create_response.json()["id"]

    login_response = client.post("/auth/login", json={
        "username": "john",
        "password": "password123"
    })

    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}

    response = client.put(
        f"/users/{user_id}", 
        headers=headers,
        json={
            "username": "charlie",
            "email": "charlie@example.com",
            "password": "charlie123",
        }
    )
    assert response.status_code == 200
    assert response.json()["username"] == "charlie"
    assert response.json()["role"] == "viewer"


def test_delete_user(client, admin_headers):
    create_response = client.post("/users/", json={
        "username": "john",
        "email": "john@example.com",
        "password": "password123",
    })
    assert create_response.status_code == 200
    user_id = create_response.json()["id"]

    response = client.delete(f"/users/{user_id}", headers=admin_headers)
    assert response.status_code == 200

    get_response = client.get(f"/users/{user_id}", headers=admin_headers)
    assert get_response.status_code == 404


def test_password_is_hashed_and_not_returned(client, db_session):
    response = client.post("/users/", json={
        "username": "secureuser",
        "email": "secure@example.com",
        "password": "strong-password",
    })

    assert response.status_code == 200
    assert "password" not in response.json()
    assert "password_hash" not in response.json()

    from database_models import User

    user = db_session.query(User).filter(User.username == "secureuser").first()
    assert user.password_hash.startswith("$argon2")
    assert user.password_hash != "strong-password"


def test_login_accepts_correct_password_and_rejects_wrong_password(client):
    client.post("/users/", json={
        "username": "loginuser",
        "email": "login@example.com",
        "password": "correct-password",
    })

    valid_response = client.post("/auth/login", json={
        "username": "loginuser",
        "password": "correct-password",
    })
    assert valid_response.status_code == 200
    assert valid_response.json()["username"] == "loginuser"

    invalid_response = client.post("/auth/login", json={
        "username": "loginuser",
        "password": "wrong-password",
    })
    assert invalid_response.status_code == 401


def test_missing_token_returns_401(client):
    response = client.get("/users/")
    assert response.status_code == 401


def test_invalid_token_returns_401(client):
    response = client.get(
        "/users/",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401


def test_viewer_cannot_access_another_user(client, viewer_headers, db_session):
    from database_models import User
    from passwords import hash_password

    another = User(
        username="another",
        email="another@example.com",
        password_hash=hash_password("password123"),
        role="viewer",
    )
    db_session.add(another)
    db_session.commit()
    db_session.refresh(another)

    response = client.get(
        f"/users/{another.id}",
        headers=viewer_headers,
    )

    assert response.status_code == 403


def test_viewer_can_access_their_own_profile(
        client, 
        viewer_headers,
        viewer_user,
):
    response = client.get(
        f"/users/{viewer_user.id}",
        headers=viewer_headers,
    )
    assert response.status_code == 200


def test_viewer_cannot_change_role(
        client,
        viewer_headers,
        viewer_user
):
    response = client.patch(
        f"/users/{viewer_user.id}/role",
        headers=viewer_headers,
        json={"role": "admin"},
    )
    assert response.status_code == 403


def test_admin_can_change_role(
    client,
    admin_headers,
    viewer_user,
):
    response = client.patch(
        f"/users/{viewer_user.id}/role",
        headers=admin_headers,
        json={"role": "analyst"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "analyst"


def test_public_registration_cannot_choose_role(client):
    response = client.post("/users/", json={
        "username": "intruder",
        "email": "intruder@example.com",
        "password": "password1234",
        "role": "admin",
    })

    assert response.status_code == 422