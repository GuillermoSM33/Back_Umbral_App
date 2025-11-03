import pytest
from fastapi.testclient import TestClient

import db.db as db_mod
from main import app
from sqlalchemy.orm import sessionmaker


@pytest.fixture(scope="function")
def db_transaction():
    """Create a DB connection and open a transaction. Rebind SessionLocal so all sessions
    created during the test use the same connection. Rollback at teardown to leave DB clean.
    """
    # connect and begin a SAVEPOINT-able transaction
    connection = db_mod.engine.connect()
    transaction = connection.begin()

    # bind a sessionmaker to the connection so SessionLocal() uses this connection
    TestingSessionLocal = sessionmaker(bind=connection, autocommit=False, autoflush=False)

    # swap out SessionLocal in the db module (restored at teardown)
    old_session_local = db_mod.SessionLocal
    db_mod.SessionLocal = TestingSessionLocal

    try:
        yield TestingSessionLocal
    finally:
        # restore SessionLocal and rollback
        db_mod.SessionLocal = old_session_local
        try:
            transaction.rollback()
        finally:
            connection.close()


def _override_get_db():
    db = db_mod.SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def client(db_transaction):
    """TestClient that overrides the get_db dependency to use the transactional session."""
    app.dependency_overrides[db_mod.get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.pop(db_mod.get_db, None)
