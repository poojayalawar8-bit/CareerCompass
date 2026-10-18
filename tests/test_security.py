import pytest
from database.models import User, SecurityAuditEvent
from security.encryption_service import EncryptionService
from security.access_control import verify_student_ownership
from security.audit_logger import AuditLogger
from security.anomaly_detector import anomaly_detector

def test_aes_256_gcm_encryption_and_decryption():
    service = EncryptionService()
    secret_text = "Confidential Academic Scores: Math=98, Physics=95"

    encrypted = service.encrypt_text(secret_text)
    assert encrypted != secret_text
    assert len(encrypted) > 28

    decrypted = service.decrypt_text(encrypted)
    assert decrypted == secret_text

def test_aes_gcm_tamper_detection():
    service = EncryptionService()
    encrypted = service.encrypt_text("Original payload")
    
    # Tamper with the ciphertext by flipping bytes
    tampered = encrypted[:-4] + "AAAA"
    with pytest.raises(ValueError):
        service.decrypt_text(tampered)

def test_audit_logger_redacts_sensitive_keys(app):
    with app.app_context():
        AuditLogger.log_event(
            event_type="TEST_EVENT",
            severity="INFO",
            actor_pseudonym="test_user",
            details={
                "username": "candidate",
                "password": "SuperSecretPassword123",
                "auth_token": "token_abc123",
                "api_key": "key_xyz"
            }
        )

        event = SecurityAuditEvent.query.filter_by(event_type="TEST_EVENT").first()
        assert event is not None
        details = event.get_details()
        assert details["password"] == "[REDACTED]"
        assert details["auth_token"] == "[REDACTED]"
        assert details["api_key"] == "[REDACTED]"
        assert details["username"] == "candidate"

def test_idor_cross_student_access_denial(client, auth_client, app):
    with auth_client.session_transaction() as sess:
        user_id = sess["user_id"]
    with app.test_request_context():
        from flask import session
        session["user_id"] = user_id
        assert not verify_student_ownership(9999)

def test_anomaly_detection_flags_fast_bot_submission(app):
    with app.app_context():
        # Answering 10 questions in 5 seconds (0.5s per question) should trigger anomaly alert
        is_anomaly, risk_score, alert_type, action = anomaly_detector.analyze_event_features(
            failed_attempts_10m=0,
            requests_per_minute=15,
            avg_seconds_per_question=0.5,
            access_denied_count=0,
            actor_pseudonym="bot_probe"
        )
        assert is_anomaly
        assert risk_score >= 50.0
        assert alert_type == "SUSPICIOUS_BEHAVIOR"
        assert "bot" in action.lower() or "advisor" in action.lower() or "review" in action.lower()
