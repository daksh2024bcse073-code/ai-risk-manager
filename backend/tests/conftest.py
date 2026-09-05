"""Shared pytest fixtures for backend tests.

Uses a *separate* Postgres database (`ai_risk_manager_test`) so running
the test suite never touches local dev/seed data. Tables are created
fresh before each test and dropped after, so tests are isolated and can
run in any order.
"""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.customer import Customer

settings = get_settings()

# Same server/credentials as the dev DB, different database name.
TEST_DATABASE_URL = settings.database_url.rsplit("/", 1)[0] + "/ai_risk_manager_test"

test_engine = create_engine(TEST_DATABASE_URL, future=True)
TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=test_engine)
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def client(db_session):
    def _get_test_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _get_test_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_customer(db_session):
    customer = Customer(
        customer_ref="CUST_00001",
        signup_date=date(2024, 1, 1),
        country="IN",
    )
    db_session.add(customer)
    db_session.commit()
    db_session.refresh(customer)
    return customer
