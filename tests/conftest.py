import os
import sys
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database import Base, get_db
from database_models import User
from main import app
from passwords import hash_password

# Using in-memory SQLite database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_db.db"


engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def admin_user(db_session):
    hashed_password = hash_password("password123")
    user = User(
        username="admin",
        email="admin@test.com",
        password_hash=hashed_password,
        role="admin",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

@pytest.fixture(scope="function")
def admin_headers(client, admin_user):
    response = client.post("/auth/login", json={
        "username": "admin",
        "password": "password123",
    })

    assert response.status_code == 200
    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="function")
def viewer_user(db_session):
    user = User(
        username="viewer",
        email="viewer@test.com",
        password_hash=hash_password("password123"),
        role="viewer",
    )
    
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

@pytest.fixture(scope="function")
def viewer_headers(client, viewer_user):
    response = client.post("/auth/login", json={
        "username": "viewer",
        "password": "password123",
    })

    assert response.status_code == 200
    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="function")
def second_viewer_user(db_session):
    user = User(
        username="second-viewer",
        email="second-viewer@test.com",
        password_hash=hash_password("password123"),
        role="viewer",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

@pytest.fixture(scope="function")
def second_viewer_headers(client, second_viewer_user):
    response = client.post("/auth/login", json={
        "username": "second-viewer",
        "password": "password123",
    })

    assert response.status_code == 200
    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}