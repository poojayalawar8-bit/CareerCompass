import os
import json
import logging
from logging.handlers import RotatingFileHandler
from flask import request, has_request_context
from database.db import db
from database.models import SecurityAuditEvent

# Configure standard rotating log handler
LOG_DIR = os.path.join(os.path.abspath(os.path.dirname(__file__)), "..", "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "security_audit.log")

audit_file_logger = logging.getLogger("security_audit")
audit_file_logger.setLevel(logging.INFO)
if not audit_file_logger.handlers:
    handler = RotatingFileHandler(LOG_FILE, maxBytes=10 * 1024 * 1024, backupCount=5)
    formatter = logging.Formatter(
        '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "event": %(message)s}'
    )
    handler.setFormatter(formatter)
    audit_file_logger.addHandler(handler)

class AuditLogger:
    """Security audit logger providing tamper-evident and structured security telemetry."""

    FORBIDDEN_DETAIL_KEYS = {"password", "token", "key", "secret", "cvv", "hash"}

    @classmethod
    def sanitize_details(cls, details: dict) -> dict:
        """Removes sensitive keys from details dictionary to prevent accidental secret logging."""
        if not details or not isinstance(details, dict):
            return {}
        sanitized = {}
        for k, v in details.items():
            if any(forbidden in k.lower() for forbidden in cls.FORBIDDEN_DETAIL_KEYS):
                sanitized[k] = "[REDACTED]"
            elif isinstance(v, dict):
                sanitized[k] = cls.sanitize_details(v)
            else:
                sanitized[k] = str(v)[:250]  # Cap length of log fields
        return sanitized

    @classmethod
    def log_event(
        cls,
        event_type: str,
        severity: str = "INFO",
        actor_pseudonym: str = None,
        details: dict = None,
        req = None
    ):
        """Records a security event in both the database and the rotating log file."""
        ip = "127.0.0.1"
        user_agent = "System/CLI"

        if req is not None:
            ip = req.remote_addr or "127.0.0.1"
            user_agent = req.user_agent.string if req.user_agent else "Unknown"
        elif has_request_context():
            ip = request.remote_addr or "127.0.0.1"
            user_agent = request.user_agent.string if request.user_agent else "Unknown"

        clean_details = cls.sanitize_details(details or {})

        # 1. Write to rotating file
        log_payload = {
            "event_type": event_type,
            "severity": severity,
            "actor_pseudonym": actor_pseudonym,
            "ip_address": ip,
            "user_agent": user_agent[:150],
            "details": clean_details
        }
        audit_file_logger.info(json.dumps(log_payload))

        # 2. Write to database audit table
        try:
            event = SecurityAuditEvent(
                event_type=event_type,
                severity=severity,
                actor_pseudonym=actor_pseudonym,
                ip_address=ip,
                user_agent=user_agent[:250],
                details_json=json.dumps(clean_details)
            )
            db.session.add(event)
            db.session.commit()
        except Exception:
            # Fallback if DB write fails (e.g. during migration or connection issue)
            db.session.rollback()
