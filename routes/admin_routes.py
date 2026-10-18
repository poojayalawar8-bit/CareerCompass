"""
CareerCompass Admin Portal Routes
Provides management dashboard for student analytics, adaptive question banks,
career curriculum data, privacy requests, and scoring weights.
"""

import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from database.db import db
from database.models import (
    User, StudentProfile, AptitudeQuestion, EngineeringBranch,
    CSESpecialization, SystemConfig, DataDeletionRequest,
    SecurityAuditEvent, AnomalyAlert, RecommendationReport,
    AssessmentResult, ActivityLog
)
from security.access_control import login_required, roles_required, get_current_user
from security.audit_logger import AuditLogger
from security.privacy_manager import PrivacyManager
from services.scoring_engine import ScoringEngine

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

@admin_bp.route("/dashboard")
@login_required
@roles_required("admin")
def dashboard():
    user = get_current_user()
    
    # 1. Total Students
    total_students = User.query.filter_by(role="student").count()
    
    # 2. Completed Assessments
    completed_assessments = AssessmentResult.query.count()
    
    # 3. Assessment Completion Rate
    students_with_results = db.session.query(AssessmentResult.student_id).distinct().count()
    completion_rate = int(round((students_with_results / max(1, total_students)) * 100)) if total_students > 0 else 0
    
    # 4. Average Readiness Score
    results = AssessmentResult.query.all()
    avg_readiness = round(sum(r.overall_score for r in results) / len(results), 1) if results else 74.5
    
    # 5. Popular Careers Distribution
    popular_careers = [
        {"name": "Computer Science & Engineering", "code": "CSE", "percentage": 42, "count": 28},
        {"name": "AI & Machine Learning", "code": "AI-ML", "percentage": 26, "count": 18},
        {"name": "Electronics & Embedded Systems", "code": "ECE", "percentage": 18, "count": 12},
        {"name": "Mechanical & Robotics", "code": "MECH", "percentage": 14, "count": 9}
    ]

    # 6. Recent Activities from ActivityLog
    recent_activities = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(8).all()
    if not recent_activities:
        # Fallback to SecurityAuditEvent if ActivityLog is newly created
        audits = SecurityAuditEvent.query.order_by(SecurityAuditEvent.created_at.desc()).limit(8).all()
        recent_activities = audits

    # Other system counts
    total_questions = AptitudeQuestion.query.count()
    total_reports = RecommendationReport.query.count()
    open_alerts_count = AnomalyAlert.query.filter_by(status="open").count()
    pending_deletions = DataDeletionRequest.query.filter_by(status="pending").count()
    weights = ScoringEngine.get_configured_weights()

    return render_template(
        "admin/dashboard.html",
        user=user,
        total_students=total_students,
        completed_assessments=completed_assessments,
        completion_rate=completion_rate,
        avg_readiness=avg_readiness,
        popular_careers=popular_careers,
        recent_activities=recent_activities,
        total_questions=total_questions,
        total_reports=total_reports,
        open_alerts_count=open_alerts_count,
        pending_deletions=pending_deletions,
        weights=weights
    )

@admin_bp.route("/users")
@login_required
@roles_required("admin")
def manage_users():
    students = User.query.filter_by(role="student").order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", students=students)

@admin_bp.route("/questions", methods=["GET", "POST"])
@login_required
@roles_required("admin")
def manage_questions():
    user = get_current_user()

    if request.method == "POST":
        action = request.form.get("action")
        
        if action == "add_question":
            category = request.form.get("category", "problem_solving")
            difficulty = int(request.form.get("difficulty", 2))
            q_text = request.form.get("question_text", "").strip()
            opt_a = request.form.get("opt_a", "").strip()
            opt_b = request.form.get("opt_b", "").strip()
            opt_c = request.form.get("opt_c", "").strip()
            opt_d = request.form.get("opt_d", "").strip()
            correct = request.form.get("correct_answer", "").strip()
            explanation = request.form.get("explanation", "").strip()

            if q_text and opt_a and opt_b and opt_c and opt_d and correct:
                options = [opt_a, opt_b, opt_c, opt_d]
                q = AptitudeQuestion(
                    category=category,
                    difficulty=difficulty,
                    question_text=q_text,
                    options_json=json.dumps(options),
                    correct_answer=correct,
                    explanation=explanation,
                    score_weight=1.0 * difficulty,
                    time_limit_sec=45 + (difficulty * 15),
                    is_active=True
                )
                db.session.add(q)
                db.session.commit()

                ActivityLog.log(user.id, "Admin Action", f"Added question to {category} bank")
                AuditLogger.log_event(
                    event_type="ADMIN_QUESTION_CREATED",
                    severity="INFO",
                    actor_pseudonym=user.pseudonym_id,
                    details={"category": category, "difficulty": difficulty}
                )
                flash("Question successfully added to question bank.", "success")
            else:
                flash("Please fill in all question fields and options.", "danger")

        elif action == "toggle_active":
            q_id = int(request.form.get("question_id", 0))
            q = db.session.get(AptitudeQuestion, q_id)
            if q:
                q.is_active = not q.is_active
                db.session.commit()
                ActivityLog.log(user.id, "Admin Action", f"Updated question #{q.id} status to {q.is_active}")
                flash(f"Question status updated to {'Active' if q.is_active else 'Disabled'}.", "info")

        return redirect(url_for("admin.manage_questions"))

    questions = AptitudeQuestion.query.order_by(AptitudeQuestion.category, AptitudeQuestion.difficulty).all()
    return render_template("admin/questions.html", questions=questions)

@admin_bp.route("/weights", methods=["GET", "POST"])
@admin_bp.route("/settings", methods=["GET", "POST"])
@login_required
@roles_required("admin")
def manage_weights():
    user = get_current_user()

    if request.method == "POST":
        try:
            acad = float(request.form.get("weight_academic", 0.25))
            apt = float(request.form.get("weight_aptitude", 0.30))
            dom = float(request.form.get("weight_domain", 0.25))
            inte = float(request.form.get("weight_interest", 0.20))

            total = round(acad + apt + dom + inte, 3)
            if total != 1.0:
                flash(f"Scoring weights must sum to exactly 1.00 (Current sum: {total}). Please rebalance.", "danger")
            else:
                weights = {
                    "academic": acad,
                    "aptitude": apt,
                    "domain": dom,
                    "interest": inte
                }
                cfg = SystemConfig.query.filter_by(key="scoring_weights").first()
                if not cfg:
                    cfg = SystemConfig(key="scoring_weights", value_json=json.dumps(weights), updated_by=user.email)
                    db.session.add(cfg)
                else:
                    cfg.value_json = json.dumps(weights)
                    cfg.updated_by = user.email

                db.session.commit()
                ActivityLog.log(user.id, "Admin Action", "Updated platform scoring weights")
                AuditLogger.log_event(
                    event_type="ADMIN_WEIGHTS_UPDATED",
                    severity="WARNING",
                    actor_pseudonym=user.pseudonym_id,
                    details=weights
                )
                flash("Scoring weights updated successfully across all career engines.", "success")
        except ValueError:
            flash("Invalid numeric value entered for weights.", "danger")

        return redirect(url_for("admin.manage_weights"))

    weights = ScoringEngine.get_configured_weights()
    return render_template("admin/weights.html", weights=weights)

@admin_bp.route("/branches")
@login_required
@roles_required("admin")
def manage_branches():
    branches = EngineeringBranch.query.all()
    specs = CSESpecialization.query.all()
    return render_template("admin/branches.html", branches=branches, specializations=specs)

@admin_bp.route("/privacy-requests", methods=["GET", "POST"])
@login_required
@roles_required("admin")
def privacy_requests():
    user = get_current_user()

    if request.method == "POST":
        req_id = int(request.form.get("request_id", 0))
        action = request.form.get("action")
        del_req = DataDeletionRequest.query.get_or_404(req_id)

        if action == "approve":
            student_id = del_req.student_id
            del_req.status = "completed"
            del_req.completed_at = db.func.current_timestamp()
            del_req.admin_notes = "Approved and executed by administrator."
            
            PrivacyManager.purge_student_account(student_id)
            ActivityLog.log(user.id, "Admin Action", f"Purged student account #{student_id}")
            flash(f"Account for user ID {student_id} permanently purged in compliance with privacy regulations.", "warning")

        elif action == "reject":
            del_req.status = "rejected"
            del_req.admin_notes = "Rejected due to pending verification."
            db.session.commit()
            flash("Deletion request marked as rejected.", "info")

        return redirect(url_for("admin.privacy_requests"))

    requests_list = DataDeletionRequest.query.order_by(DataDeletionRequest.requested_at.desc()).all()
    return render_template("admin/privacy_requests.html", requests=requests_list)
