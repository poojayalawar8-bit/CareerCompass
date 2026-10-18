from database.models import User
from security.auth_service import AuthService

def test_password_hashing():
    raw = "StrongPass#2026"
    hashed = AuthService.hash_password(raw)
    assert hashed != raw
    assert AuthService.verify_password(raw, hashed)
    assert not AuthService.verify_password("WrongPassword#1", hashed)

def test_password_strength_policy():
    valid, _ = AuthService.validate_password_strength("ValidPass#123")
    assert valid

    short, _ = AuthService.validate_password_strength("Sh#1")
    assert not short

    no_special, _ = AuthService.validate_password_strength("NoSpecialPass123")
    assert not no_special

    no_upper, _ = AuthService.validate_password_strength("nouppercase#123")
    assert not no_upper

def test_registration_flow(client, app):
    res = client.post("/auth/register", data={
        "display_name": "Priya Nair",
        "email": "priya.nair@test.edu",
        "password": "SecurePassword#2026",
        "confirm_password": "SecurePassword#2026",
        "school_board": "ICSE",
        "consent_core": "on"
    }, follow_redirects=True)
    assert res.status_code == 200

    with app.app_context():
        user = User.query.filter_by(email="priya.nair@test.edu").first()
        assert user is not None
        assert user.role == "student"
        assert user.profile.display_name == "Priya Nair"

def test_login_success(client):
    res = client.post("/auth/login", data={
        "email": "student.cs@edupath.local",
        "password": "StudentPass#2026"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Welcome back" in res.data

def test_login_invalid_credentials_generic_response(client):
    res = client.post("/auth/login", data={
        "email": "student.cs@edupath.local",
        "password": "IncorrectPassword#999"
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Invalid email or password" in res.data

def test_login_lockout_after_multiple_failures(client, app):
    with app.app_context():
        user = User.query.filter_by(email="student.cs@edupath.local").first()
        user.failed_login_attempts = 0
        user.locked_until = None
        from database.db import db
        db.session.commit()

    # Fail 5 times
    for _ in range(5):
        client.post("/auth/login", data={
            "email": "student.cs@edupath.local",
            "password": "WrongPassword#1"
        })

    # 6th attempt should return lockout message
    res = client.post("/auth/login", data={
        "email": "student.cs@edupath.local",
        "password": "StudentPass#2026"
    }, follow_redirects=True)
    assert b"Account temporarily locked for security" in res.data

def test_password_reset_token_workflow(app):
    with app.app_context():
        raw_token, _ = AuthService.generate_password_reset_token("student.cs@edupath.local")
        assert raw_token is not None

        # Reset password with token
        success, msg = AuthService.reset_password_with_token(raw_token, "NewPassword#2026")
        assert success

        # Token should now be single-use and consumed
        consumed_success, _ = AuthService.reset_password_with_token(raw_token, "AnotherPass#2026")
        assert not consumed_success
