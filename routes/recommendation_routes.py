"""
CareerCompass Career Match & Learning Plan Routes
Handles career match reports, skill gap evaluations, learning plans, and PDF exports.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_file
from database.db import db
from database.models import (
    User, RecommendationReport, LearningRoadmap, RoadmapProgress,
    EngineeringBranch, CSESpecialization, AcademicRecord, ActivityLog, SkillProgress
)
from security.access_control import login_required, roles_required, get_current_user, verify_student_ownership
from security.audit_logger import AuditLogger
from services.career_service import CareerService
from services.learning_plan_service import LearningPlanService
from services.career_match_service import CareerMatchService
from services.pdf_generator import PDFReportGenerator

rec_bp = Blueprint("recommendation", __name__, url_prefix="/recommendation")

@rec_bp.route("/generate", methods=["POST"])
@login_required
@roles_required("student", "admin")
def generate():
    user = get_current_user()
    try:
        report = CareerService.generate_recommendation(user.id)
        ActivityLog.log(
            user_id=user.id,
            action="Recommendation Generation",
            details="Generated Career Match Report and Career Readiness Analysis",
            ip_address=request.remote_addr
        )
        AuditLogger.log_event(
            event_type="CAREER_MATCH_GENERATED",
            severity="INFO",
            actor_pseudonym=user.pseudonym_id,
            details={"report_id": report.id, "model_version": report.model_version_used}
        )
        flash("Career Match Report successfully generated!", "success")
        return redirect(url_for("recommendation.view_report"))
    except Exception as e:
        flash(f"Error generating career match report: {str(e)}", "danger")
        return redirect(url_for("student.dashboard"))

@rec_bp.route("/report")
@login_required
@roles_required("student", "admin")
def view_report():
    user = get_current_user()
    report_data = CareerMatchService.get_career_match_report(user.id)
    if not report_data:
        flash("Please complete your assessments to receive career matches.", "info")
        return redirect(url_for("student.dashboard"))

    branch_dict = {b.code: b for b in EngineeringBranch.query.all()}

    return render_template(
        "recommendation/report.html",
        report=report_data.get("report"),
        best_match=report_data.get("best_match"),
        alternatives=report_data.get("alternatives"),
        readiness_score=report_data.get("readiness_score"),
        skill_gaps=report_data.get("skill_gaps"),
        strengths=report_data.get("strengths"),
        suggestions=report_data.get("suggestions"),
        reasoning=report_data.get("reasoning"),
        top_specs=report_data.get("top_specializations"),
        branch_dict=branch_dict
    )

@rec_bp.route("/skill-gap")
@login_required
@roles_required("student", "admin")
def skill_gap_view():
    user = get_current_user()
    report = RecommendationReport.query.filter_by(student_id=user.id).order_by(RecommendationReport.created_at.desc()).first()
    target_branch = "CSE"
    if report and report.get_top_branches():
        target_branch = report.get_top_branches()[0]["branch_code"]

    skill_data = CareerMatchService.get_skill_gap_analysis(user.id, target_branch)
    branch = EngineeringBranch.query.filter_by(code=target_branch).first()

    return render_template(
        "recommendation/skill_gap.html",
        user=user,
        target_branch=branch,
        skill_data=skill_data
    )

@rec_bp.route("/skill-gap/update", methods=["POST"])
@login_required
@roles_required("student", "admin")
def update_skill():
    user = get_current_user()
    skill_name = request.form.get("skill_name", "").strip()
    proficiency = int(request.form.get("proficiency", 50))
    target = int(request.form.get("target", 85))

    if skill_name:
        CareerMatchService.save_student_skill(user.id, skill_name, proficiency, target)
        flash(f"Updated skill mastery for {skill_name}.", "success")
    return redirect(url_for("recommendation.skill_gap_view"))

@rec_bp.route("/report/download")
@login_required
@roles_required("student", "admin")
def download_pdf():
    user = get_current_user()
    report = RecommendationReport.query.filter_by(student_id=user.id).order_by(RecommendationReport.created_at.desc()).first()
    if not report:
        flash("No career match report found to download.", "danger")
        return redirect(url_for("student.dashboard"))

    if not verify_student_ownership(report.student_id):
        return jsonify({"error": "Forbidden: You may only download your own reports."}), 403

    pdf_buffer = PDFReportGenerator.generate_report_pdf(report, user)

    ActivityLog.log(
        user_id=user.id,
        action="PDF Download",
        details=f"Downloaded Career Match PDF Report ({report.report_uuid[:8]})",
        ip_address=request.remote_addr
    )
    AuditLogger.log_event(
        event_type="REPORT_DOWNLOADED",
        severity="INFO",
        actor_pseudonym=user.pseudonym_id,
        details={"report_id": report.id}
    )

    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"CareerCompass_Career_Match_Report_{report.report_uuid[:8]}.pdf"
    )

@rec_bp.route("/compare")
@login_required
@roles_required("student", "admin")
def compare_branches():
    user = get_current_user()
    branches = EngineeringBranch.query.filter_by(is_active=True).all()
    specs = CSESpecialization.query.filter_by(is_active=True).all()

    b1_code = request.args.get("b1", "CSE")
    b2_code = request.args.get("b2", "ECE")
    b3_code = request.args.get("b3", "MECH")

    selected_codes = [b1_code, b2_code, b3_code]
    selected_branches = [b for b in branches if b.code in selected_codes]

    report = RecommendationReport.query.filter_by(student_id=user.id).order_by(RecommendationReport.created_at.desc()).first()
    scores = report.get_final_scores() if report else {}

    return render_template(
        "recommendation/compare.html",
        all_branches=branches,
        all_specs=specs,
        selected_branches=selected_branches,
        scores=scores,
        b1_code=b1_code,
        b2_code=b2_code,
        b3_code=b3_code
    )

@rec_bp.route("/roadmap")
@rec_bp.route("/learning-plan")
@login_required
@roles_required("student", "admin")
def view_roadmap():
    user = get_current_user()
    report = RecommendationReport.query.filter_by(student_id=user.id).order_by(RecommendationReport.created_at.desc()).first()
    if not report:
        flash("Complete your assessments to receive a customized learning plan.", "info")
        return redirect(url_for("student.dashboard"))

    roadmap = LearningRoadmap.query.filter_by(report_id=report.id).first()
    if not roadmap:
        top_branch = report.get_top_branches()[0]["branch_code"] if report.get_top_branches() else "CSE"
        roadmap = LearningPlanService.create_roadmap_for_student(report.id, user.id, top_branch)

    progress_map = {}
    for prog in roadmap.progress_items:
        progress_map[(prog.week_number, prog.milestone_index)] = prog.is_completed

    completed_count = sum(1 for p in roadmap.progress_items if p.is_completed)
    total_count = len(roadmap.progress_items)
    completion_pct = int((completed_count / max(1, total_count)) * 100)

    return render_template(
        "recommendation/roadmap.html",
        roadmap=roadmap,
        milestones=roadmap.get_milestones(),
        progress_map=progress_map,
        completed_count=completed_count,
        total_count=total_count,
        completion_pct=completion_pct
    )

@rec_bp.route("/roadmap/toggle", methods=["POST"])
@login_required
@roles_required("student", "admin")
def toggle_roadmap_milestone():
    user = get_current_user()
    data = request.get_json() or {}
    roadmap_id = data.get("roadmap_id")
    week = int(data.get("week_number", 1))
    milestone_idx = int(data.get("milestone_index", 0))

    roadmap = LearningRoadmap.query.get_or_404(roadmap_id)
    if roadmap.student_id != user.id and user.role != "admin":
        return jsonify({"error": "Unauthorized"}), 403

    is_completed = LearningPlanService.toggle_milestone(roadmap.id, user.id, week, milestone_idx)
    return jsonify({"success": True, "is_completed": is_completed})
