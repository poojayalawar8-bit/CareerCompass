import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables if .env exists
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Base application configuration with security defaults."""
    
    # Core Flask secret key (minimum 32 bytes random)
    SECRET_KEY = os.getenv("SECRET_KEY")
    if not SECRET_KEY:
        # Generate an ephemeral secure random key for local development
        SECRET_KEY = secrets.token_hex(32)
        
    # Database Configuration
    INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
    os.makedirs(INSTANCE_DIR, exist_ok=True)
    raw_db_url = os.getenv("DATABASE_URL")
    if raw_db_url:
        if raw_db_url.startswith("sqlite:///") and not raw_db_url.startswith("sqlite:////") and not ":" in raw_db_url[10:13]:
            rel_path = raw_db_url.replace("sqlite:///", "")
            if not os.path.isabs(rel_path):
                abs_path = os.path.join(BASE_DIR, rel_path).replace("\\", "/")
                SQLALCHEMY_DATABASE_URI = f"sqlite:///{abs_path}"
            else:
                SQLALCHEMY_DATABASE_URI = raw_db_url
        else:
            SQLALCHEMY_DATABASE_URI = raw_db_url
    else:
        abs_default = os.path.join(INSTANCE_DIR, "careercompass.db").replace("\\", "/")
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{abs_default}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    
    # Field-Level Encryption Key (AES-256-GCM)
    # Must be 32 bytes url-safe base64 encoded or hex
    FIELD_ENCRYPTION_KEY = os.getenv("FIELD_ENCRYPTION_KEY")
    if not FIELD_ENCRYPTION_KEY:
        # Default fallback key for development test runs
        FIELD_ENCRYPTION_KEY = "dGhpcy1pcy1hLXNlY3VyZS0zMi1ieXRlLWtleS0xMjM0NTY="
        
    # Session Security & Cookie Hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("FLASK_ENV") == "production"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=int(os.getenv("SESSION_LIFETIME_MINUTES", "60")))
    
    # CSRF Protection
    WTF_CSRF_ENABLED = os.getenv("WTF_CSRF_ENABLED", "True").lower() in ("true", "1")
    WTF_CSRF_TIME_LIMIT = 3600  # 1 hour
    
    # Rate Limiting & Account Protection
    MAX_LOGIN_ATTEMPTS = int(os.getenv("MAX_LOGIN_ATTEMPTS", "5"))
    LOCKOUT_DURATION_MINUTES = int(os.getenv("LOCKOUT_DURATION_MINUTES", "15"))
    
    # Privacy & Data Retention
    DATA_RETENTION_DAYS = int(os.getenv("DATA_RETENTION_DAYS", "365"))
    
    # Recommendation Engine Default Weights (Sum = 1.0)
    DEFAULT_WEIGHTS = {
        "academic": 0.25,
        "aptitude": 0.30,
        "domain": 0.25,
        "interest": 0.20
    }
    
    # Adaptive Assessment Engine Settings
    ADAPTIVE_TEST_QUESTION_COUNT = 10
    ADAPTIVE_INITIAL_DIFFICULTY = 2  # 1=Easy, 2=Medium, 3=Hard
    
    # Model Artifacts Directory
    MODEL_DIR = os.path.join(BASE_DIR, "ml", "saved_models")
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    # Logs Directory
    LOG_DIR = os.path.join(BASE_DIR, "logs")
    os.makedirs(LOG_DIR, exist_ok=True)

class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False

class TestingConfig(Config):
    DEBUG = False
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    FIELD_ENCRYPTION_KEY = "dGhpcy1pcy1hLXNlY3VyZS0zMi1ieXRlLWtleS0xMjM0NTY="

class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True

config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig
}
