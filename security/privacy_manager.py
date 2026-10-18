import json
import hashlib
from datetime import datetime, timezone
from database.db import db
from database.models import (
    User, StudentProfile, AcademicRecord, ConsentRecord,
    AssessmentAttempt, StudentResponse, AssessmentResult,
    DomainAssessmentResult, InterestProfile, RecommendationReport,
    LearningRoadmap, RoadmapProgress, DataDeletionRequest
)
from security.audit_logger import AuditLogger

def utc_now():
    return datetime.now(timezone.utc)

class PrivacyManager:
    """Manages student consent, data minimization, pseudonymization, data export, and deletion workflows."""

    @staticmethod
    def generate_pseudonym(user_id: int, salt: str = "edupath_pseudonym_salt_2026") -> str:
        """Generates a pseudonymous identifier for ML modeling and analytics."""
        raw = f"{user_id}:{salt}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:24]

    @classmethod
    def record_consent(cls, user_id: int, consent_type: str, granted: bool, ip_address: str = None):
        """Records student consent with audit trail."""
        ip_hash = hashlib.sha256((ip_address or "127.0.0.1").encode("utf-8")).hexdigest()[:16]
        
        record = ConsentRecord.query.filter_by(user_id=user_id, consent_type=consent_type).first()
        if not record:
            record = ConsentRecord(
                user_id=user_id,
                consent_type=consent_type,
                granted=granted,
                ip_hash=ip_hash
            )
            db.session.add(record)
        else:
            record.granted = granted
            record.ip_hash = ip_hash
            if not granted:
                record.revoked_at = utc_now()
            else:
                record.revoked_at = None
                record.granted_at = utc_now()

        db.session.commit()

        user = db.session.get(User, user_id)
        AuditLogger.log_event(
            event_type="CONSENT_UPDATED",
            severity="INFO",
            actor_pseudonym=user.pseudonym_id if user else None,
            details={"consent_type": consent_type, "granted": granted}
        )

    @classmethod
    def export_student_data(cls, user_id: int) -> dict:
        """Exports all personal and academic records for a student in clean JSON format."""
        user = db.session.get(User, user_id)
        if not user:
            return {}

        profile = StudentProfile.query.filter_by(user_id=user_id).first()
        academic = AcademicRecord.query.filter_by(student_id=user_id).first()
        interests = InterestProfile.query.filter_by(student_id=user_id).first()
        domain_res = DomainAssessmentResult.query.filter_by(student_id=user_id).first()
        
        reports = RecommendationReport.query.filter_by(student_id=user_id).all()
        attempts = AssessmentAttempt.query.filter_by(student_id=user_id).all()

        export_data = {
            "metadata": {
                "export_date": utc_now().isoformat(),
                "user_pseudonym": user.pseudonym_id,
                "role": user.role
            },
            "profile": {
                "display_name": profile.display_name if profile else None,
                "school_board": profile.school_board if profile else None
            },
            "academic_record": {
                "board": academic.board if academic else None,
                "class10_percentage": academic.class10_percentage if academic else None,
                "class12_math": academic.class12_math if academic else None,
                "class12_physics": academic.class12_physics if academic else None,
                "class12_chemistry": academic.class12_chemistry if academic else None,
                "class12_biology": academic.class12_biology if academic else None,
                "class12_cs": academic.class12_cs if academic else None,
                "class12_overall": academic.class12_overall if academic else None
            } if academic else None,
            "interest_profile": interests.get_ratings() if interests else {},
            "domain_assessment": domain_res.get_domain_scores() if domain_res else {},
            "assessments_completed_count": len(attempts),
            "recommendations_count": len(reports)
        }

        AuditLogger.log_event(
            event_type="DATA_EXPORTED",
            severity="INFO",
            actor_pseudonym=user.pseudonym_id,
            details={"exported_sections": list(export_data.keys())}
        )
        return export_data

    @classmethod
    def delete_assessment_history(cls, user_id: int) -> bool:
        """Deletes only assessment history and recommendation reports while keeping profile active."""
        user = db.session.get(User, user_id)
        if not user:
            return False

        # Cascade delete attempts and reports
        AssessmentAttempt.query.filter_by(student_id=user_id).delete()
        DomainAssessmentResult.query.filter_by(student_id=user_id).delete()
        InterestProfile.query.filter_by(student_id=user_id).delete()
        RecommendationReport.query.filter_by(student_id=user_id).delete()
        LearningRoadmap.query.filter_by(student_id=user_id).delete()
        RoadmapProgress.query.filter_by(student_id=user_id).delete()

        db.session.commit()

        AuditLogger.log_event(
            event_type="ASSESSMENT_HISTORY_DELETED",
            severity="WARNING",
            actor_pseudonym=user.pseudonym_id,
            details={"action": "assessment_reset"}
        )
        return True

    @classmethod
    def request_account_deletion(cls, user_id: int, reason: str = "") -> DataDeletionRequest:
        """Creates a verified data deletion request."""
        user = db.session.get(User, user_id)
        if not user:
            return None

        req = DataDeletionRequest(
            student_id=user_id,
            reason=reason[:500],
            status="pending"
        )
        db.session.add(req)
        db.session.commit()

        AuditLogger.log_event(
            event_type="DATA_DELETION_REQUESTED",
            severity="WARNING",
            actor_pseudonym=user.pseudonym_id,
            details={"reason": reason[:100]}
        )
        return req

    @classmethod
    def purge_student_account(cls, user_id: int) -> bool:
        """Irreversibly deletes student account and all linked records."""
        user = db.session.get(User, user_id)
        if not user:
            return False

        pseudonym = user.pseudonym_id
        db.session.delete(user)
        db.session.commit()

        AuditLogger.log_event(
            event_type="ACCOUNT_PERMANENTLY_PURGED",
            severity="CRITICAL",
            actor_pseudonym=pseudonym,
            details={"action": "full_account_purged"}
        )
        return True
