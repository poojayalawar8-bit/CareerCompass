from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from database.db import db
from database.models import User, StudentProfile
from security.auth_service import AuthService
from security.input_validation import InputValidator
from security.audit_logger import AuditLogger
from security.privacy_manager import PrivacyManager

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("student.dashboard"))

    if request.method == "POST":
        display_name = InputValidator.sanitize_string(request.form.get("display_name", ""), max_length=80)
        email_raw = request.form.get("email", "")
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        school_board = request.form.get("school_board", "CBSE")
        consent_core = request.form.get("consent_core") == "on"
        consent_research = request.form.get("consent_research") == "on"

        # Validations
        valid_email, clean_email = InputValidator.validate_email(email_raw)
        if not valid_email:
            flash(clean_email, "danger")
            return render_template("auth/register.html", display_name=display_name, email=email_raw)

        if not display_name:
            flash("Please provide a preferred display name.", "danger")
            return render_template("auth/register.html", display_name=display_name, email=email_raw)

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html", display_name=display_name, email=email_raw)

        valid_pw, pw_msg = AuthService.validate_password_strength(password)
        if not valid_pw:
            flash(pw_msg, "danger")
            return render_template("auth/register.html", display_name=display_name, email=email_raw)

        if not consent_core:
            flash("You must agree to the data processing terms for assessment guidance.", "danger")
            return render_template("auth/register.html", display_name=display_name, email=email_raw)

        # Check existing user
        existing = User.query.filter_by(email=clean_email).first()
        if existing:
            # Generic response to prevent email enumeration
            flash("If this email is eligible, registration proceeds. Otherwise please check your details.", "info")
            return redirect(url_for("auth.login"))

        # Create user
        user = User(
            email=clean_email,
            password_hash=AuthService.hash_password(password),
            role="student",
            is_active=True
        )
        db.session.add(user)
        db.session.flush()

        # Create Profile
        profile = StudentProfile(
            user_id=user.id,
            display_name=display_name,
            school_board=school_board,
            completion_pct=15
        )
        db.session.add(profile)

        # Record Consents
        PrivacyManager.record_consent(user.id, "core_service", True, request.remote_addr)
        if consent_research:
            PrivacyManager.record_consent(user.id, "model_research", True, request.remote_addr)

        db.session.commit()

        AuditLogger.log_event(
            event_type="REGISTRATION_SUCCESS",
            severity="INFO",
            actor_pseudonym=user.pseudonym_id,
            details={"board": school_board, "optional_research": consent_research}
        )

        flash("Registration successful! You may now log in securely.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("student.dashboard"))

    if request.method == "POST":
        email_raw = request.form.get("email", "")
        password = request.form.get("password", "")

        valid_email, clean_email = InputValidator.validate_email(email_raw)
        if not valid_email:
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        user, err_msg = AuthService.authenticate_user(clean_email, password)
        if err_msg:
            AuditLogger.log_event(
                event_type="AUTH_LOGIN_FAILED",
                severity="WARNING",
                actor_pseudonym="unauthenticated",
                details={"email_domain": clean_email.split("@")[-1] if "@" in clean_email else "unknown"}
            )
            flash(err_msg, "danger")
            return render_template("auth/login.html")

        # Session setup
        session.clear()
        session["user_id"] = user.id
        session["user_role"] = user.role
        session["pseudonym_id"] = user.pseudonym_id
        session.permanent = True

        from database.models import ActivityLog
        ActivityLog.log(
            user_id=user.id,
            action="Login",
            details=f"User signed into CareerCompass as {user.role.title()}",
            ip_address=request.remote_addr
        )

        AuditLogger.log_event(
            event_type="AUTH_LOGIN_SUCCESS",
            severity="INFO",
            actor_pseudonym=user.pseudonym_id,
            details={"role": user.role}
        )

        flash(f"Welcome back! Logged in as {user.role.title()}.", "success")

        
        # Route to appropriate dashboard
        next_url = request.args.get("next")
        if next_url and next_url.startswith("/"):
            return redirect(next_url)

        if user.role == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("student.dashboard"))

    return render_template("auth/login.html")

@auth_bp.route("/logout")
def logout():
    user_id = session.get("user_id")
    pseudo = session.get("pseudonym_id")
    if user_id:
        AuditLogger.log_event(
            event_type="AUTH_LOGOUT",
            severity="INFO",
            actor_pseudonym=pseudo,
            details={"user_id": user_id}
        )
    session.clear()
    flash("You have been securely logged out.", "info")
    return redirect(url_for("public.index"))

@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "")
        raw_token, message = AuthService.generate_password_reset_token(email)
        
        # In local dev environment, display reset token for convenience
        if raw_token:
            reset_url = url_for("auth.reset_password", token=raw_token, _external=True)
            flash(f"Local Development Mode: Password reset link generated: {reset_url}", "info")
        else:
            flash(message, "info")

        return render_template("auth/forgot_password.html")

    return render_template("auth/forgot_password.html")

@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    if request.method == "POST":
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if new_password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/reset_password.html", token=token)

        success, msg = AuthService.reset_password_with_token(token, new_password)
        if success:
            flash(msg, "success")
            return redirect(url_for("auth.login"))
        else:
            flash(msg, "danger")
            return render_template("auth/reset_password.html", token=token)

    return render_template("auth/reset_password.html", token=token)
