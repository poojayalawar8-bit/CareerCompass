import secrets
import hashlib
from datetime import datetime, timedelta, timezone
import bcrypt
from database.db import db
from database.models import User
from security.security_config import SecurityConfig

def utc_now():
    return datetime.now(timezone.utc)

class AuthService:
    """Manages password hashing, credential verification, rate-limiting, and password recovery."""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hashes password using bcrypt with 12 work rounds."""
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Verifies password using constant-time verification."""
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except Exception:
            return False

    @classmethod
    def validate_password_strength(cls, password: str) -> tuple[bool, str]:
        """Validates password against security complexity policies."""
        if not password or len(password) < SecurityConfig.MIN_PASSWORD_LENGTH:
            return False, f"Password must be at least {SecurityConfig.MIN_PASSWORD_LENGTH} characters."
        if len(password) > SecurityConfig.MAX_PASSWORD_LENGTH:
            return False, f"Password must not exceed {SecurityConfig.MAX_PASSWORD_LENGTH} characters."
        if not SecurityConfig.PASSWORD_REGEX.match(password):
            return False, SecurityConfig.PASSWORD_ERROR_MESSAGE
        return True, ""

    @classmethod
    def authenticate_user(cls, email: str, password: str) -> tuple[User | None, str | None]:
        """Authenticates user with account-lockout protection and generic error responses.
        
        Returns:
            (User, None) if successful, or (None, generic_error_message).
        """
        user = User.query.filter_by(email=email.strip().lower()).first()
        now = utc_now()

        # Check account lockout if user exists
        if user and user.locked_until:
            # Handle timezone-aware or naive datetimes gracefully
            locked_until = user.locked_until
            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)
            if now < locked_until:
                # Account is locked
                remaining = int((locked_until - now).total_seconds() / 60) + 1
                return None, f"Account temporarily locked for security. Please try again in {remaining} minute(s)."
            else:
                # Lock expired, reset
                user.locked_until = None
                user.failed_login_attempts = 0
                db.session.commit()

        if not user or not cls.verify_password(password, user.password_hash):
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= SecurityConfig.MAX_FAILED_LOGIN_ATTEMPTS:
                    user.locked_until = now + timedelta(minutes=SecurityConfig.ACCOUNT_LOCKOUT_MINUTES)
                db.session.commit()
            # Uniform generic message to prevent account enumeration
            return None, "Invalid email or password."

        # Successful authentication: reset failed attempts counter
        user.failed_login_attempts = 0
        user.locked_until = None
        db.session.commit()
        return user, None

    @classmethod
    def generate_password_reset_token(cls, email: str) -> tuple[str | None, str]:
        """Generates a secure, single-use, time-limited reset token without leaking account existence."""
        user = User.query.filter_by(email=email.strip().lower()).first()
        generic_response = "If an account matches this email, a reset link will be provided."
        
        if not user or not user.is_active:
            return None, generic_response

        # Generate 32-byte cryptographically secure random token
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        
        user.password_reset_token = token_hash
        user.password_reset_expires_at = utc_now() + timedelta(
            minutes=SecurityConfig.PASSWORD_RESET_TOKEN_EXPIRY_MINUTES
        )
        db.session.commit()
        
        return raw_token, generic_response

    @classmethod
    def reset_password_with_token(cls, raw_token: str, new_password: str) -> tuple[bool, str]:
        """Verifies single-use token and updates password."""
        valid, msg = cls.validate_password_strength(new_password)
        if not valid:
            return False, msg

        token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
        now = utc_now()

        user = User.query.filter_by(password_reset_token=token_hash).first()
        if not user:
            return False, "Invalid or expired password reset link."

        expires_at = user.password_reset_expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if now > expires_at:
            # Token expired
            user.password_reset_token = None
            user.password_reset_expires_at = None
            db.session.commit()
            return False, "Password reset link has expired. Please request a new one."

        # Apply new password
        user.password_hash = cls.hash_password(new_password)
        # Invalidate single-use token
        user.password_reset_token = None
        user.password_reset_expires_at = None
        user.failed_login_attempts = 0
        user.locked_until = None
        db.session.commit()
        return True, "Password has been successfully updated. You may now log in."
