import json
from database.models import User, ConsentRecord, DataDeletionRequest
from security.privacy_manager import PrivacyManager

def test_consent_record_and_revocation(app):
    with app.app_context():
        user = User.query.filter_by(email="student.cs@edupath.local").first()
        PrivacyManager.record_consent(user.id, "model_research", True)
        
        rec = ConsentRecord.query.filter_by(user_id=user.id, consent_type="model_research").first()
        assert rec is not None
        assert rec.granted is True

        # Revoke consent
        PrivacyManager.record_consent(user.id, "model_research", False)
        rec_revoked = ConsentRecord.query.filter_by(user_id=user.id, consent_type="model_research").first()
        assert rec_revoked.granted is False
        assert rec_revoked.revoked_at is not None

def test_student_data_export(app):
    with app.app_context():
        user = User.query.filter_by(email="student.cs@edupath.local").first()
        data = PrivacyManager.export_student_data(user.id)
        
        assert "metadata" in data
        assert "profile" in data
        assert "academic_record" in data
        assert "password" not in json.dumps(data).lower()
        assert data["profile"]["display_name"] == "Aarav Sharma"

def test_request_account_deletion(app):
    with app.app_context():
        user = User.query.filter_by(email="student.cs@edupath.local").first()
        del_req = PrivacyManager.request_account_deletion(user.id, reason="Moving to abroad college")
        assert del_req is not None
        assert del_req.status == "pending"
        assert del_req.student_id == user.id
