import os
import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from database.db import db
from database.models import SecurityAuditEvent, AnomalyAlert
from security.access_control import login_required, roles_required, get_current_user

security_bp = Blueprint("security", __name__, url_prefix="/security")

@security_bp.route("/dashboard")
@login_required
@roles_required("admin")
def dashboard():
    user = get_current_user()

    # Telemetry statistics
    total_audits = SecurityAuditEvent.query.count()
    failed_logins = SecurityAuditEvent.query.filter_by(event_type="AUTH_LOGIN_FAILED").count()
    idor_attempts = SecurityAuditEvent.query.filter_by(event_type="IDOR_VIOLATION_ATTEMPT").count()
    open_anomalies = AnomalyAlert.query.filter_by(status="open").count()

    # Alerts list
    alerts = AnomalyAlert.query.order_by(AnomalyAlert.detected_at.desc()).limit(15).all()

    # Audit events
    audits = SecurityAuditEvent.query.order_by(SecurityAuditEvent.created_at.desc()).limit(20).all()

    # Model evaluation metadata status
    dnn_meta_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), "..", "ml", "saved_models", "dnn_metadata.json")
    dnn_metadata = {}
    if os.path.exists(dnn_meta_path):
        try:
            with open(dnn_meta_path, "r") as f:
                dnn_metadata = json.load(f)
        except Exception:
            pass

    return render_template(
        "admin/security_dashboard.html",
        user=user,
        total_audits=total_audits,
        failed_logins=failed_logins,
        idor_attempts=idor_attempts,
        open_anomalies=open_anomalies,
        alerts=alerts,
        audits=audits,
        dnn_metadata=dnn_metadata
    )

@security_bp.route("/alerts/<int:alert_id>/resolve", methods=["POST"])
@login_required
@roles_required("admin")
def resolve_alert(alert_id):
    alert = AnomalyAlert.query.get_or_404(alert_id)
    action = request.form.get("status", "reviewed")
    alert.status = action
    db.session.commit()
    flash(f"Anomaly alert #{alert.id} marked as {action.title()}.", "info")
    return redirect(url_for("security.dashboard"))
