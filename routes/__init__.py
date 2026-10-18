from routes.auth_routes import auth_bp
from routes.student_routes import student_bp
from routes.assessment_routes import assessment_bp
from routes.recommendation_routes import rec_bp
from routes.admin_routes import admin_bp
from routes.security_routes import security_bp
from routes.public_routes import public_bp

__all__ = [
    "auth_bp",
    "student_bp",
    "assessment_bp",
    "rec_bp",
    "admin_bp",
    "security_bp",
    "public_bp"
]
