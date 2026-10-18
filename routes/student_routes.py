"""
CareerCompass Student Portal Routes
Provides student dashboard, career readiness tracking, profile management,
academic performance recording, privacy management, and career assistance.
"""

import json
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, Response, current_app
from database.db import db
from database.models import (
    User, StudentProfile, AcademicRecord, AssessmentAttempt,
    AssessmentResult, DomainAssessmentResult, InterestProfile,
    RecommendationReport, LearningRoadmap, RoadmapProgress, ConsentRecord,
    ActivityLog, SkillProgress, EngineeringBranch
)
from security.access_control import login_required, roles_required, get_current_user, verify_student_ownership
from security.input_validation import InputValidator
from security.encryption_service import EncryptionService
from security.privacy_manager import PrivacyManager
from services.career_match_service import CareerMatchService
from services.gemini_assistant import GeminiAssistantService

student_bp = Blueprint("student", __name__, url_prefix="/student")

def get_time_greeting() -> str:
    """Returns contextual time-of-day greeting (Good Morning / Afternoon / Evening)."""
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "Good Morning"
    elif 12 <= hour < 17:
        return "Good Afternoon"
    else:
        return "Good Evening"

@student_bp.route("/dashboard")
@login_required
@roles_required("student", "admin")
def dashboard():
    user = get_current_user()
    profile = StudentProfile.query.filter_by(user_id=user.id).first()
    academic = AcademicRecord.query.filter_by(student_id=user.id).first()
    
    # Assessment completion statuses
    latest_aptitude = AssessmentResult.query.filter_by(student_id=user.id).order_by(AssessmentResult.created_at.desc()).first()
    domain_res = DomainAssessmentResult.query.filter_by(student_id=user.id).first()
    interest_prof = InterestProfile.query.filter_by(student_id=user.id).first()
    
    assessment_status = {
        "aptitude": "Completed" if latest_aptitude else "Pending",
        "domain": "Completed" if domain_res else "Pending",
        "interest": "Completed" if interest_prof else "Pending",
        "all_completed": bool(latest_aptitude and domain_res and interest_prof)
    }

    # Fetch career match data
    match_data = CareerMatchService.get_career_match_report(user.id)
    latest_report = match_data.get("report") if match_data else None
    best_match = match_data.get("best_match") if match_data else None

    # Readiness score calculation
    readiness_score = 78
    if match_data and match_data.get("readiness_score"):
        readiness_score = int(round(match_data["readiness_score"]))
    elif latest_aptitude:
        readiness_score = int(round(latest_aptitude.overall_score * 0.85))

    # Target Career
    target_career = profile.target_career if (profile and profile.target_career) else "AI Engineer"

    # Skill Progress (Python 80%, SQL 60%, ML 35%)
    skills = SkillProgress.query.filter_by(student_id=user.id).all()
    if not skills:
        # Populate initial default skill tracking
        default_skills = [
            ("Python", 80, 90, True),
            ("SQL", 60, 80, True),
            ("Machine Learning", 35, 75, False)
        ]
        for name, prof, target, ver in default_skills:
            sk = SkillProgress(
                student_id=user.id,
                skill_name=name,
                proficiency_level=prof,
                target_level=target,
                verified=ver
            )
            db.session.add(sk)
        db.session.commit()
        skills = SkillProgress.query.filter_by(student_id=user.id).all()

    # Recent Activity (ActivityLogs)
    recent_activities = ActivityLog.query.filter_by(user_id=user.id).order_by(ActivityLog.created_at.desc()).limit(6).all()
    if not recent_activities:
        # Seed initial display activities
        sample_activities = [
            ("Login", "Signed in from Chrome on Windows"),
            ("Assessment Completed", "Completed Adaptive General Aptitude Test"),
            ("Recommendation Created", "Generated Career Match Report for AI & Software Track"),
            ("Roadmap Generated", "Activated 4-Week Technical Readiness Plan")
        ]
        for act, det in sample_activities:
            ActivityLog.log(user_id=user.id, action=act, details=det)
        recent_activities = ActivityLog.query.filter_by(user_id=user.id).order_by(ActivityLog.created_at.desc()).limit(6).all()

    # Learning Plan & Roadmap Progress
    roadmap = None
    roadmap_stats = {"completed": 0, "total": 0, "pct": 0}
    if latest_report:
        roadmap = LearningRoadmap.query.filter_by(report_id=latest_report.id).first()
        if roadmap:
            progs = roadmap.progress_items
            total = len(progs)
            completed = sum(1 for p in progs if p.is_completed)
            pct = int((completed / max(1, total)) * 100)
            roadmap_stats = {"completed": completed, "total": total, "pct": pct}

    # Profile completion %
    pct = 20
    if academic and academic.class12_overall > 0:
        pct += 25
    if latest_aptitude:
        pct += 20
    if domain_res:
        pct += 15
    if interest_prof:
        pct += 20
    if profile:
        profile.completion_pct = pct
        db.session.commit()

    return render_template(
        "student/dashboard.html",
        user=user,
        profile=profile,
        greeting=get_time_greeting(),
        target_career=target_career,
        readiness_score=readiness_score,
        skill_progress=skills,
        assessment_status=assessment_status,
        recent_activities=recent_activities,
        best_match=best_match,
        academic=academic,
        latest_aptitude=latest_aptitude,
        domain_res=domain_res,
        interest_prof=interest_prof,
        latest_report=latest_report,
        roadmap=roadmap,
        roadmap_stats=roadmap_stats
    )

@student_bp.route("/target-career", methods=["POST"])
@login_required
@roles_required("student", "admin")
def update_target_career():
    user = get_current_user()
    prof = StudentProfile.query.filter_by(user_id=user.id).first()
    new_target = request.form.get("target_career", "").strip()
    if new_target and prof:
        prof.target_career = InputValidator.sanitize_string(new_target, max_length=120)
        db.session.commit()
        ActivityLog.log(
            user_id=user.id,
            action="Profile Update",
            details=f"Updated target career to: {prof.target_career}"
        )
        flash(f"Target career set to: {prof.target_career}", "success")
    return redirect(url_for("student.dashboard"))

@student_bp.route("/assistant", methods=["POST"])
@login_required
@roles_required("student", "admin")
def career_assistant():
    user = get_current_user()
    data = request.get_json() or {}
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"reply": "Please enter a question or topic to receive career guidance."}), 400

    result = GeminiAssistantService.get_advice(user.id, message)
    return jsonify(result)

@student_bp.route("/profile", methods=["GET", "POST"])
@login_required
@roles_required("student", "admin")
def profile():
    user = get_current_user()
    prof = StudentProfile.query.filter_by(user_id=user.id).first()

    if request.method == "POST":
        display_name = InputValidator.sanitize_string(request.form.get("display_name", ""), max_length=80)
        school_board = request.form.get("school_board", "CBSE")
        target_career = InputValidator.sanitize_string(request.form.get("target_career", "AI Engineer"), max_length=120)

        if not display_name:
            flash("Display name cannot be empty.", "danger")
        else:
            prof.display_name = display_name
            prof.school_board = school_board
            prof.target_career = target_career
            db.session.commit()
            ActivityLog.log(user.id, "Profile Update", "Updated student profile details")
            flash("Profile updated successfully.", "success")
            return redirect(url_for("student.dashboard"))

    return render_template("student/profile.html", user=user, profile=prof)

@student_bp.route("/academic", methods=["GET", "POST"])
@login_required
@roles_required("student", "admin")
def academic():
    user = get_current_user()
    rec = AcademicRecord.query.filter_by(student_id=user.id).first()

    if request.method == "POST":
        board = request.form.get("board", "CBSE")
        c10 = request.form.get("class10_percentage", 0.0)
        math = request.form.get("class12_math", 0.0)
        phys = request.form.get("class12_physics", 0.0)
        chem = request.form.get("class12_chemistry", 0.0)
        bio = request.form.get("class12_biology", 0.0)
        cs = request.form.get("class12_cs", 0.0)
        overall = request.form.get("class12_overall", 0.0)

        # Validate marks
        v_c10, c10_val, err = InputValidator.validate_mark(c10, "Class 10 Percentage")
        if not v_c10:
            flash(err, "danger")
            return render_template("student/academic.html", record=rec)

        v_m, m_val, err = InputValidator.validate_mark(math, "Class 12 Mathematics")
        if not v_m:
            flash(err, "danger")
            return render_template("student/academic.html", record=rec)

        v_p, p_val, err = InputValidator.validate_mark(phys, "Class 12 Physics")
        if not v_p:
            flash(err, "danger")
            return render_template("student/academic.html", record=rec)

        v_c, c_val, err = InputValidator.validate_mark(chem, "Class 12 Chemistry")
        if not v_c:
            flash(err, "danger")
            return render_template("student/academic.html", record=rec)

        _, b_val, _ = InputValidator.validate_mark(bio or 0.0, "Class 12 Biology")
        _, cs_val, _ = InputValidator.validate_mark(cs or 0.0, "Class 12 Computer Science")
        v_ov, ov_val, err = InputValidator.validate_mark(overall, "Class 12 Overall")
        if not v_ov:
            flash(err, "danger")
            return render_template("student/academic.html", record=rec)

        enc_service = EncryptionService()
        raw_payload = {
            "c10": c10_val, "math": m_val, "phys": p_val, "chem": c_val,
            "bio": b_val, "cs": cs_val, "overall": ov_val, "board": board
        }
        encrypted_raw = enc_service.encrypt_dict(raw_payload)

        if not rec:
            rec = AcademicRecord(
                student_id=user.id,
                board=board,
                class10_percentage=c10_val,
                class12_math=m_val,
                class12_physics=p_val,
                class12_chemistry=c_val,
                class12_biology=b_val,
                class12_cs=cs_val,
                class12_overall=ov_val,
                encrypted_payload=encrypted_raw,
                is_valid=True
            )
            db.session.add(rec)
        else:
            rec.board = board
            rec.class10_percentage = c10_val
            rec.class12_math = m_val
            rec.class12_physics = p_val
            rec.class12_chemistry = c_val
            rec.class12_biology = b_val
            rec.class12_cs = cs_val
            rec.class12_overall = ov_val
            rec.encrypted_payload = encrypted_raw

        db.session.commit()
        ActivityLog.log(user.id, "Academic Update", f"Updated Class 12 marks (Overall: {ov_val}%)")
        flash("Academic record saved successfully.", "success")
        return redirect(url_for("student.dashboard"))

    return render_template("student/academic.html", record=rec)

@student_bp.route("/privacy", methods=["GET", "POST"])
@login_required
@roles_required("student", "admin")
def privacy():
    user = get_current_user()
    consents = {c.consent_type: c.granted for c in user.consent_records}

    if request.method == "POST":
        action = request.form.get("action")
        
        if action == "update_consent":
            research_opt = request.form.get("consent_research") == "on"
            analytics_opt = request.form.get("consent_analytics") == "on"
            PrivacyManager.record_consent(user.id, "model_research", research_opt, request.remote_addr)
            PrivacyManager.record_consent(user.id, "analytics", analytics_opt, request.remote_addr)
            flash("Privacy preferences successfully updated.", "success")
            return redirect(url_for("student.privacy"))

        elif action == "delete_assessments":
            PrivacyManager.delete_assessment_history(user.id)
            ActivityLog.log(user.id, "Data Reset", "Reset assessment history and recommendations")
            flash("Your previous assessment history and recommendations have been reset.", "info")
            return redirect(url_for("student.dashboard"))

        elif action == "request_account_deletion":
            reason = InputValidator.sanitize_string(request.form.get("reason", ""), max_length=300)
            PrivacyManager.request_account_deletion(user.id, reason)
            ActivityLog.log(user.id, "Account Deletion Request", f"Reason: {reason[:60]}")
            flash("Account deletion request submitted for administrative verification.", "warning")
            return redirect(url_for("student.privacy"))

    return render_template("student/privacy.html", user=user, consents=consents)

@student_bp.route("/export-data")
@login_required
@roles_required("student", "admin")
def export_data():
    user = get_current_user()
    data = PrivacyManager.export_student_data(user.id)
    json_bytes = json.dumps(data, indent=2).encode("utf-8")
    ActivityLog.log(user.id, "Data Export", "Exported student data archive")
    
    return Response(
        json_bytes,
        mimetype="application/json",
        headers={"Content-Disposition": f"attachment;filename=careercompass_data_export_{user.pseudonym_id[:8]}.json"}
    )
