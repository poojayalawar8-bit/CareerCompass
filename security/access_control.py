from functools import wraps
from flask import session, redirect, url_for, request, abort, jsonify, has_request_context
from database.db import db
from database.models import User

def get_current_user() -> User | None:
    """Retrieves the currently authenticated user from session."""
    if not has_request_context():
        return None
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)

def login_required(f):
    """Enforces that the user is logged in with an active account."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user or not user.is_active:
            # Clear invalid session
            session.clear()
            if request.is_json or request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required", "status": 401}), 401
            return redirect(url_for("auth.login", next=request.path))
        return f(*args, **kwargs)
    return decorated_function

def roles_required(*allowed_roles):
    """Enforces role-based access control (RBAC)."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user = get_current_user()
            if not user or not user.is_active:
                if request.is_json or request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required", "status": 401}), 401
                return redirect(url_for("auth.login", next=request.path))
            
            if user.role not in allowed_roles:
                # Log unauthorized access attempt via audit logger if available
                from security.audit_logger import AuditLogger
                AuditLogger.log_event(
                    event_type="UNAUTHORIZED_ROLE_ACCESS",
                    severity="WARNING",
                    actor_pseudonym=user.pseudonym_id,
                    details={
                        "attempted_role": user.role,
                        "required_roles": list(allowed_roles),
                        "endpoint": request.endpoint,
                        "path": request.path
                    }
                )
                if request.is_json or request.path.startswith("/api/"):
                    return jsonify({"error": "Forbidden: Insufficient privileges", "status": 403}), 403
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def verify_student_ownership(target_student_id: int) -> bool:
    """Prevents Insecure Direct Object Reference (IDOR) vulnerabilities.
    
    Admins are authorized for administrative operations; students may ONLY access their own records.
    """
    user = get_current_user()
    if not user:
        return False
    if user.role == "admin":
        return True
    
    is_owner = (user.id == target_student_id)
    if not is_owner:
        from security.audit_logger import AuditLogger
        AuditLogger.log_event(
            event_type="IDOR_VIOLATION_ATTEMPT",
            severity="CRITICAL",
            actor_pseudonym=user.pseudonym_id,
            details={
                "actor_user_id": user.id,
                "target_student_id": target_student_id,
                "endpoint": request.endpoint,
                "path": request.path
            }
        )
    return is_owner
