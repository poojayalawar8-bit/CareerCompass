import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from app import create_app
from database.db import db
from database.seed_data import seed_database
from database.models import User, StudentProfile, AcademicRecord

@pytest.fixture(scope="session")
def app():
    """Initializes Flask application configured for test execution."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        seed_database()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    """Provides a test client for simulating HTTP requests."""
    return app.test_client()

@pytest.fixture
def db_session(app):
    """Provides an isolated database session per test."""
    with app.app_context():
        yield db.session
        db.session.rollback()

@pytest.fixture
def auth_client(client, app):
    """Client authenticated as regular demo student."""
    with app.app_context():
        user = User.query.filter_by(email="student.cs@edupath.local").first()
        user_id = user.id
        role = user.role
        pseudo = user.pseudonym_id

    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["user_role"] = role
        sess["pseudonym_id"] = pseudo

    return client

@pytest.fixture
def admin_client(client, app):
    """Client authenticated as administrator."""
    with app.app_context():
        admin = User.query.filter_by(email="admin@edupath.local").first()
        user_id = admin.id
        role = admin.role
        pseudo = admin.pseudonym_id

    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["user_role"] = role
        sess["pseudonym_id"] = pseudo

    return client
