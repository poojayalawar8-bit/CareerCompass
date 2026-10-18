import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from database.db import db
from database.models import (
    AssessmentAttempt, AptitudeQuestion, AssessmentResult,
    DomainAssessmentResult, InterestProfile
)
from security.access_control import login_required, roles_required, get_current_user
from security.anomaly_detector import anomaly_detector
from services.adaptive_test_engine import AdaptiveTestEngine
from services.domain_assessment import DomainAssessmentService
from services.interest_profiler import InterestProfiler

assessment_bp = Blueprint("assessment", __name__, url_prefix="/assessment")

# ==========================================
# 1. ADAPTIVE GENERAL APTITUDE ASSESSMENT
# ==========================================

@assessment_bp.route("/aptitude")
@login_required
@roles_required("student", "admin")
def aptitude_view():
    user = get_current_user()
    active_attempt = AssessmentAttempt.query.filter_by(
        student_id=user.id,
        test_type="adaptive_aptitude",
        status="in_progress"
    ).order_by(AssessmentAttempt.started_at.desc()).first()

    latest_result = AssessmentResult.query.filter_by(student_id=user.id).order_by(AssessmentResult.created_at.desc()).first()

    return render_template(
        "assessment/aptitude_adaptive.html",
        active_attempt=active_attempt,
        latest_result=latest_result
    )

@assessment_bp.route("/aptitude/start", methods=["POST"])
@login_required
@roles_required("student", "admin")
def aptitude_start():
    user = get_current_user()
    # Check if there is already an in-progress attempt
    active_attempt = AssessmentAttempt.query.filter_by(
        student_id=user.id,
        test_type="adaptive_aptitude",
        status="in_progress"
    ).first()

    if not active_attempt:
        active_attempt = AdaptiveTestEngine.start_new_attempt(user.id, target_questions=10)

    if request.is_json:
        return jsonify({"attempt_id": active_attempt.id, "status": "started"})
    return redirect(url_for("assessment.aptitude_view"))

@assessment_bp.route("/aptitude/question/<int:attempt_id>", methods=["GET"])
@login_required
@roles_required("student", "admin")
def aptitude_get_question(attempt_id):
    user = get_current_user()
    attempt = AssessmentAttempt.query.get_or_404(attempt_id)
    if attempt.student_id != user.id and user.role != "admin":
        return jsonify({"error": "Unauthorized"}), 403

    question = AdaptiveTestEngine.get_next_question(attempt.id)
    if not question:
        return jsonify({
            "completed": True,
            "redirect_url": url_for("assessment.results")
        })

    return jsonify({
        "completed": False,
        "question_id": question.id,
        "category": question.category.replace("_", " ").title(),
        "difficulty": question.difficulty,
        "question_text": question.question_text,
        "options": question.get_options(),
        "time_limit": question.time_limit_sec,
        "questions_answered": attempt.questions_answered,
        "target_questions": attempt.target_questions
    })

@assessment_bp.route("/aptitude/submit", methods=["POST"])
@login_required
@roles_required("student", "admin")
def aptitude_submit_answer():
    user = get_current_user()
    data = request.get_json() or {}
    attempt_id = data.get("attempt_id")
    question_id = data.get("question_id")
    chosen_option = data.get("chosen_option", "")
    time_spent = int(data.get("time_spent_sec", 30))

    attempt = AssessmentAttempt.query.get_or_404(attempt_id)
    if attempt.student_id != user.id and user.role != "admin":
        return jsonify({"error": "Unauthorized"}), 403

    result = AdaptiveTestEngine.submit_answer(
        attempt_id=attempt.id,
        question_id=question_id,
        chosen_option=chosen_option,
        time_spent_sec=time_spent
    )

    if result.get("completed"):
        # Run security anomaly detection on submission patterns
        total_time = sum(r.time_spent_sec for r in attempt.responses)
        anomaly_detector.evaluate_assessment_submission(
            student_id=user.id,
            attempt_id=attempt.id,
            total_questions=attempt.questions_answered,
            total_time_seconds=total_time,
            actor_pseudonym=user.pseudonym_id
        )
        result["redirect_url"] = url_for("assessment.results")

    return jsonify(result)

# ==========================================
# 2. DOMAIN-SPECIFIC ENGINEERING ASSESSMENT
# ==========================================

@assessment_bp.route("/domain", methods=["GET", "POST"])
@login_required
@roles_required("student", "admin")
def domain_view():
    user = get_current_user()
    questions = DomainAssessmentService.get_assessment_payload()
    existing_result = DomainAssessmentResult.query.filter_by(student_id=user.id).first()

    if request.method == "POST":
        answers = {}
        for idx in range(len(questions)):
            answers[str(idx)] = request.form.get(f"q_{idx}", "")
        
        DomainAssessmentService.grade_assessment(user.id, answers)
        from database.models import ActivityLog
        ActivityLog.log(
            user_id=user.id,
            action="Assessment Submission",
            details="Submitted Domain Engineering Indicators Assessment",
            ip_address=request.remote_addr
        )
        flash("Engineering domain assessment submitted successfully!", "success")
        return redirect(url_for("assessment.results"))

    return render_template(
        "assessment/domain.html",
        questions=questions,
        existing_result=existing_result
    )

# ==========================================
# 3. INTEREST & PREFERENCE PROFILING
# ==========================================

@assessment_bp.route("/interest", methods=["GET", "POST"])
@login_required
@roles_required("student", "admin")
def interest_view():
    user = get_current_user()
    schema = InterestProfiler.get_questionnaire_schema()
    existing_profile = InterestProfile.query.filter_by(student_id=user.id).first()

    if request.method == "POST":
        ratings = {}
        for cat in schema["categories"]:
            cid = cat["id"]
            ratings[cid] = request.form.get(f"rating_{cid}", 3)

        preferences = {}
        for pref in schema["work_preferences"]:
            pid = pref["id"]
            preferences[pid] = request.form.get(f"pref_{pid}", "Balanced")

        InterestProfiler.process_and_save_profile(user.id, ratings, preferences)
        from database.models import ActivityLog
        ActivityLog.log(
            user_id=user.id,
            action="Assessment Submission",
            details="Updated Career Interests and Work Preferences",
            ip_address=request.remote_addr
        )
        flash("Interest and preferences profile saved successfully!", "success")
        return redirect(url_for("assessment.results"))


    return render_template(
        "assessment/interest.html",
        categories=schema["categories"],
        work_preferences=schema["work_preferences"],
        existing_profile=existing_profile
    )

# ==========================================
# 4. COMPOSITE ASSESSMENT RESULTS
# ==========================================

@assessment_bp.route("/results")
@login_required
@roles_required("student", "admin")
def results():
    user = get_current_user()
    aptitude_res = AssessmentResult.query.filter_by(student_id=user.id).order_by(AssessmentResult.created_at.desc()).first()
    domain_res = DomainAssessmentResult.query.filter_by(student_id=user.id).first()
    interest_prof = InterestProfile.query.filter_by(student_id=user.id).first()

    return render_template(
        "assessment/results.html",
        aptitude=aptitude_res,
        domain=domain_res,
        interest=interest_prof
    )
