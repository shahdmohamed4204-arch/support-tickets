
import os

# Test-only secret. Never use this value in production.
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-only-secret-key-for-support-tickets-tests-2026",
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.database import Base, get_db
from app.main import app
from app.models import UserModel
from app.security import create_access_token, decode_access_token
from app.sessions import InMemorySessionStore, get_session_store


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False)()

    yield session

    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session_store():
    return InMemorySessionStore()


@pytest.fixture
def make_token(session_store):
    def _make_token(user_id: int) -> str:
        token = create_access_token(subject=str(user_id))
        payload = decode_access_token(token)

        session_store.create(
            session_id=payload["jti"],
            user_id=str(user_id),
            ttl=1800,
        )

        return token

    return _make_token


@pytest.fixture
def anonymous_client(db, session_store):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_store] = lambda: session_store

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def client(db, session_store, make_token):
    test_user = UserModel(
        email="test-admin@example.com",
        full_name="Test Admin",
        password_hash="test-password-hash",
        role="admin",
        is_active=True,
    )
    db.add(test_user)
    db.commit()
    db.refresh(test_user)

    token = make_token(test_user.id)

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_store] = lambda: session_store

    with TestClient(
        app,
        headers={"Authorization": f"Bearer {token}"},
    ) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _isolate_external_services(monkeypatch):
    from app.cache import get_cache
    from app.events import get_publisher
    from app.rate_limit import get_rate_limiter
    from app.routers.tickets import get_classifier

    for name in ("CLASSIFIER_ADDR", "RABBITMQ_URL", "REDIS_URL"):
        monkeypatch.delenv(name, raising=False)

    get_classifier.cache_clear()
    get_publisher.cache_clear()
    get_cache.cache_clear()
    get_rate_limiter.cache_clear()
