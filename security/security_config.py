import re

class SecurityConfig:
    """Security policies and cryptographic parameter settings."""
    
    # Password complexity policy
    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128
    PASSWORD_REGEX = re.compile(
        r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&#^()_+=\-{}\[\]:;\"'<>,./~`|\\])[A-Za-z\d@$!%*?&#^()_+=\-{}\[\]:;\"'<>,./~`|\\]{8,}$"
    )
    PASSWORD_ERROR_MESSAGE = (
        "Password must be at least 8 characters long and contain at least one uppercase letter, "
        "one lowercase letter, one number, and one special character."
    )
    
    # Brute Force & Rate Limiting
    MAX_FAILED_LOGIN_ATTEMPTS = 5
    ACCOUNT_LOCKOUT_MINUTES = 15
    PASSWORD_RESET_TOKEN_EXPIRY_MINUTES = 15
    
    # Session Management
    SESSION_INACTIVITY_TIMEOUT_MINUTES = 60
    
    # Anomaly Detection Risk Thresholds
    ANOMALY_HIGH_RISK_SCORE = 75.0
    ANOMALY_MEDIUM_RISK_SCORE = 50.0
    
    # Audit Event Severity Levels
    SEVERITY_INFO = "INFO"
    SEVERITY_WARNING = "WARNING"
    SEVERITY_SUSPICIOUS = "SUSPICIOUS"
    SEVERITY_CRITICAL = "CRITICAL"
