import json
import uuid
from datetime import datetime, timezone
from database.db import db

def utc_now():
    return datetime.now(timezone.utc)

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    pseudonym_id = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")  # 'student', 'admin', 'guest'
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    failed_login_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime, nullable=True)
    password_reset_token = db.Column(db.String(128), nullable=True)
    password_reset_expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    profile = db.relationship("StudentProfile", backref="user", uselist=False, cascade="all, delete-orphan")
    academic_record = db.relationship("AcademicRecord", backref="user", uselist=False, cascade="all, delete-orphan")
    consent_records = db.relationship("ConsentRecord", backref="user", cascade="all, delete-orphan")
    attempts = db.relationship("AssessmentAttempt", backref="user", cascade="all, delete-orphan")
    interest_profile = db.relationship("InterestProfile", backref="user", uselist=False, cascade="all, delete-orphan")
    domain_result = db.relationship("DomainAssessmentResult", backref="user", uselist=False, cascade="all, delete-orphan")
    recommendation_reports = db.relationship("RecommendationReport", backref="user", cascade="all, delete-orphan")
    deletion_requests = db.relationship("DataDeletionRequest", backref="user", cascade="all, delete-orphan")
    activity_logs = db.relationship("ActivityLog", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    learning_goals = db.relationship("LearningGoal", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    skill_progress_items = db.relationship("SkillProgress", backref="user", cascade="all, delete-orphan", lazy="dynamic")

    def __repr__(self):
        return f"<User id={self.id} role={self.role} pseudo={self.pseudonym_id[:8]}>"


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    display_name = db.Column(db.String(120), nullable=False)
    school_board = db.Column(db.String(50), default="CBSE")
    target_career = db.Column(db.String(120), default="AI Engineer", nullable=False)
    completion_pct = db.Column(db.Integer, default=10)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)



class AcademicRecord(db.Model):
    __tablename__ = "academic_records"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    board = db.Column(db.String(50), nullable=False, default="CBSE")
    class10_percentage = db.Column(db.Float, nullable=False, default=0.0)
    class12_math = db.Column(db.Float, nullable=False, default=0.0)
    class12_physics = db.Column(db.Float, nullable=False, default=0.0)
    class12_chemistry = db.Column(db.Float, nullable=False, default=0.0)
    class12_biology = db.Column(db.Float, nullable=True, default=0.0)
    class12_cs = db.Column(db.Float, nullable=True, default=0.0)
    class12_overall = db.Column(db.Float, nullable=False, default=0.0)
    encrypted_payload = db.Column(db.Text, nullable=True)  # AES-256-GCM encrypted raw scores
    is_valid = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)


class ConsentRecord(db.Model):
    __tablename__ = "consent_records"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    consent_type = db.Column(db.String(64), nullable=False)  # 'core_service', 'model_research', 'analytics'
    granted = db.Column(db.Boolean, nullable=False, default=False)
    ip_hash = db.Column(db.String(64), nullable=True)  # SHA256 hashed IP for audit without direct storage
    granted_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    revoked_at = db.Column(db.DateTime, nullable=True)


class AptitudeQuestion(db.Model):
    __tablename__ = "aptitude_questions"

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(64), nullable=False, index=True)
    # categories: 'numerical', 'logical', 'analytical', 'pattern', 'spatial', 'problem_solving'
    difficulty = db.Column(db.Integer, nullable=False, default=2, index=True)  # 1=Easy, 2=Medium, 3=Hard
    question_text = db.Column(db.Text, nullable=False)
    options_json = db.Column(db.Text, nullable=False)  # JSON array of 4 options
    correct_answer = db.Column(db.String(255), nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    score_weight = db.Column(db.Float, default=1.0)
    time_limit_sec = db.Column(db.Integer, default=60)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    def get_options(self):
        try:
            return json.loads(self.options_json)
        except Exception:
            return []


class AssessmentAttempt(db.Model):
    __tablename__ = "assessment_attempts"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    test_type = db.Column(db.String(50), nullable=False, default="adaptive_aptitude")
    current_difficulty = db.Column(db.Integer, default=2)
    questions_answered = db.Column(db.Integer, default=0)
    target_questions = db.Column(db.Integer, default=10)
    status = db.Column(db.String(20), default="in_progress")  # 'in_progress', 'completed'
    started_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)

    responses = db.relationship("StudentResponse", backref="attempt", cascade="all, delete-orphan")
    result = db.relationship("AssessmentResult", backref="attempt", uselist=False, cascade="all, delete-orphan")


class StudentResponse(db.Model):
    __tablename__ = "student_responses"

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("assessment_attempts.id", ondelete="CASCADE"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("aptitude_questions.id"), nullable=False)
    chosen_option = db.Column(db.String(255), nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False)
    difficulty_at_moment = db.Column(db.Integer, default=2)
    time_spent_sec = db.Column(db.Integer, default=0)
    answered_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    question = db.relationship("AptitudeQuestion")


class AssessmentResult(db.Model):
    __tablename__ = "assessment_results"

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("assessment_attempts.id", ondelete="CASCADE"), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    overall_score = db.Column(db.Float, nullable=False)  # 0 to 100
    category_scores_json = db.Column(db.Text, nullable=False)  # JSON dict of category: score
    summary_text = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    def get_category_scores(self):
        try:
            return json.loads(self.category_scores_json)
        except Exception:
            return {}


class DomainAssessmentResult(db.Model):
    __tablename__ = "domain_assessment_results"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    domain_scores_json = db.Column(db.Text, nullable=False)  # JSON dict of domain: score
    primary_domain_interest = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    def get_domain_scores(self):
        try:
            return json.loads(self.domain_scores_json)
        except Exception:
            return {}


class InterestProfile(db.Model):
    __tablename__ = "interest_profiles"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    ratings_json = db.Column(db.Text, nullable=False)  # JSON dict of interest_key: rating (1-5)
    preferences_json = db.Column(db.Text, nullable=True)  # work preferences (software vs hardware etc.)
    summary_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    def get_ratings(self):
        try:
            return json.loads(self.ratings_json)
        except Exception:
            return {}

    def get_preferences(self):
        try:
            return json.loads(self.preferences_json) if self.preferences_json else {}
        except Exception:
            return {}


class EngineeringBranch(db.Model):
    __tablename__ = "engineering_branches"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(50), default="core")
    description = db.Column(db.Text, nullable=False)
    core_subjects_json = db.Column(db.Text, nullable=False)
    skills_json = db.Column(db.Text, nullable=False)
    project_ideas_json = db.Column(db.Text, nullable=False)
    career_roles_json = db.Column(db.Text, nullable=False)
    resources_json = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    def get_subjects(self):
        return json.loads(self.core_subjects_json) if self.core_subjects_json else []

    def get_skills(self):
        return json.loads(self.skills_json) if self.skills_json else []

    def get_projects(self):
        return json.loads(self.project_ideas_json) if self.project_ideas_json else []

    def get_careers(self):
        return json.loads(self.career_roles_json) if self.career_roles_json else []

    def get_resources(self):
        return json.loads(self.resources_json) if self.resources_json else []


class CSESpecialization(db.Model):
    __tablename__ = "cse_specializations"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    parent_branch_code = db.Column(db.String(20), default="CSE", nullable=False)
    degree_type = db.Column(db.String(64), default="Specialization")  # 'Specialization', 'Concentration', 'Elective'
    description = db.Column(db.Text, nullable=False)
    core_subjects_json = db.Column(db.Text, nullable=False)
    skills_json = db.Column(db.Text, nullable=False)
    project_ideas_json = db.Column(db.Text, nullable=False)
    career_roles_json = db.Column(db.Text, nullable=False)
    resources_json = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)


    def get_subjects(self):
        return json.loads(self.core_subjects_json) if self.core_subjects_json else []

    def get_skills(self):
        return json.loads(self.skills_json) if self.skills_json else []

    def get_projects(self):
        return json.loads(self.project_ideas_json) if self.project_ideas_json else []

    def get_careers(self):
        return json.loads(self.career_roles_json) if self.career_roles_json else []

    def get_resources(self):
        return json.loads(self.resources_json) if self.resources_json else []


class RecommendationReport(db.Model):
    __tablename__ = "recommendation_reports"

    id = db.Column(db.Integer, primary_key=True)
    report_uuid = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    top_branches_json = db.Column(db.Text, nullable=False)
    top_specializations_json = db.Column(db.Text, nullable=False)
    academic_score = db.Column(db.Float, nullable=False, default=0.0)
    aptitude_score = db.Column(db.Float, nullable=False, default=0.0)
    domain_score = db.Column(db.Float, nullable=False, default=0.0)
    interest_score = db.Column(db.Float, nullable=False, default=0.0)
    final_scores_json = db.Column(db.Text, nullable=False)
    explanations_json = db.Column(db.Text, nullable=False)
    model_version_used = db.Column(db.String(50), default="transparent_baseline_v1")
    is_fallback = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    roadmaps = db.relationship("LearningRoadmap", backref="report", cascade="all, delete-orphan")

    def get_top_branches(self):
        try:
            return json.loads(self.top_branches_json)
        except Exception:
            return []

    def get_top_specializations(self):
        try:
            return json.loads(self.top_specializations_json)
        except Exception:
            return []

    def get_final_scores(self):
        try:
            return json.loads(self.final_scores_json)
        except Exception:
            return {}

    def get_explanations(self):
        try:
            return json.loads(self.explanations_json)
        except Exception:
            return {}


class LearningRoadmap(db.Model):
    __tablename__ = "learning_roadmaps"

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey("recommendation_reports.id", ondelete="CASCADE"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    branch_code = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    weekly_milestones_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    progress_items = db.relationship("RoadmapProgress", backref="roadmap", cascade="all, delete-orphan")

    def get_milestones(self):
        try:
            return json.loads(self.weekly_milestones_json)
        except Exception:
            return []


class RoadmapProgress(db.Model):
    __tablename__ = "roadmap_progress"

    id = db.Column(db.Integer, primary_key=True)
    roadmap_id = db.Column(db.Integer, db.ForeignKey("learning_roadmaps.id", ondelete="CASCADE"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    week_number = db.Column(db.Integer, nullable=False)
    milestone_index = db.Column(db.Integer, nullable=False)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)



class ModelMetadata(db.Model):
    __tablename__ = "model_metadata"

    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(100), nullable=False)
    version = db.Column(db.String(50), nullable=False)
    algorithm = db.Column(db.String(100), nullable=False)
    accuracy = db.Column(db.Float, nullable=True)
    macro_f1 = db.Column(db.Float, nullable=True)
    training_records_count = db.Column(db.Integer, default=0)
    metrics_json = db.Column(db.Text, nullable=True)
    is_active_production = db.Column(db.Boolean, default=False)
    trained_at = db.Column(db.DateTime, default=utc_now, nullable=False)


class SystemConfig(db.Model):
    __tablename__ = "system_configs"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value_json = db.Column(db.Text, nullable=False)
    updated_by = db.Column(db.String(100), nullable=True)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    def get_value(self):
        try:
            return json.loads(self.value_json)
        except Exception:
            return None


class SecurityAuditEvent(db.Model):
    __tablename__ = "security_audit_events"

    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(100), nullable=False, index=True)
    severity = db.Column(db.String(20), default="INFO", index=True)  # INFO, WARNING, SUSPICIOUS, CRITICAL
    actor_pseudonym = db.Column(db.String(64), nullable=True, index=True)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    details_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)

    def get_details(self):
        try:
            return json.loads(self.details_json) if self.details_json else {}
        except Exception:
            return {}


class AnomalyAlert(db.Model):
    __tablename__ = "anomaly_alerts"

    id = db.Column(db.Integer, primary_key=True)
    alert_type = db.Column(db.String(100), nullable=False, index=True)
    risk_score = db.Column(db.Float, nullable=False)  # 0.0 to 1.0 or 0 to 100
    actor_pseudonym = db.Column(db.String(64), nullable=True)
    description = db.Column(db.Text, nullable=False)
    recommended_action = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="open")  # 'open', 'reviewed', 'dismissed'
    detected_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)


class DataDeletionRequest(db.Model):
    __tablename__ = "data_deletion_requests"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reason = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default="pending")  # 'pending', 'processing', 'completed', 'rejected'
    requested_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)
    admin_notes = db.Column(db.Text, nullable=True)


class ActivityLog(db.Model):
    """User and system activity log for telemetry and audit."""
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    action = db.Column(db.String(100), nullable=False, index=True)
    # actions: 'Login', 'Assessment Submission', 'Recommendation Generation', 'Roadmap Creation', 'PDF Download'
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)

    @classmethod
    def log(cls, user_id: int | None, action: str, details: str | None = None, ip_address: str | None = None):
        """Records an activity log entry safely."""
        try:
            entry = cls(
                user_id=user_id,
                action=action,
                details=details,
                ip_address=ip_address
            )
            db.session.add(entry)
            db.session.commit()
            return entry
        except Exception:
            db.session.rollback()
            return None


class LearningGoal(db.Model):
    """Student defined or recommended milestones."""
    __tablename__ = "learning_goals"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    target_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(50), default="in_progress", nullable=False)  # 'in_progress', 'completed', 'paused'
    progress_pct = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)


class SkillProgress(db.Model):
    """Verified and in-progress technical and cognitive skills for readiness calculation."""
    __tablename__ = "skill_progress"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = db.Column(db.String(100), nullable=False, index=True)
    proficiency_level = db.Column(db.Integer, default=50, nullable=False)  # 0 to 100 percentage
    target_level = db.Column(db.Integer, default=85, nullable=False)
    verified = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("student_id", "skill_name", name="uq_student_skill"),
    )


# Model Aliases for flexible import
ActivityLogs = ActivityLog
LearningGoals = LearningGoal

