import os
from flask import Flask, render_template, session
from flask_wtf.csrf import CSRFProtect, CSRFError
from config import config_by_name
from database.db import db
from database.models import User
from database.seed_data import seed_database
from routes import (
    auth_bp, student_bp, assessment_bp,
    rec_bp, admin_bp, security_bp, public_bp
)

csrf = CSRFProtect()

def create_app(config_name: str = None) -> Flask:
    """Application factory configuring security extensions, database, and route blueprints."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["default"]))

    # Initialize extensions
    db.init_app(app)
    csrf.init_app(app)

    # Register Blueprints
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(assessment_bp)
    app.register_blueprint(rec_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(security_bp)

    # Inject authenticated user object into all Jinja2 template contexts
    @app.context_processor
    def inject_current_user():
        user_id = session.get("user_id")
        user = db.session.get(User, user_id) if user_id else None
        return {"current_user": user}

    # Strict Security Headers
    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Robust Content-Security-Policy supporting Chart.js and FontAwesome/GoogleFonts
        csp = (
            "default-src 'self' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https:; "
            "connect-src 'self'"
        )
        response.headers["Content-Security-Policy"] = csp
        return response

    # Global Error Handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        return render_template("errors/csrf_error.html", reason=e.description), 400

    # Auto-initialize database tables and seed catalog on launch
    with app.app_context():
        db.create_all()
        try:
            seed_database()
        except Exception as e:
            app.logger.warning(f"Database seed check: {e}")

    return app

if __name__ == "__main__":
    app = create_app("development")
    port = int(os.getenv("APP_PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
