import numpy as np
from datetime import datetime, timedelta, timezone
from sklearn.ensemble import IsolationForest
from database.db import db
from database.models import AnomalyAlert, SecurityAuditEvent

def utc_now():
    return datetime.now(timezone.utc)

class SecurityAnomalyDetector:
    """Detects security anomalies using statistical baselines and an Isolation Forest model.
    
    Monitors failed login bursts, automated bot-like assessment completions,
    and unauthorized endpoint scans.
    """

    def __init__(self):
        # Initialize an Isolation Forest trained on normal telemetry bounds
        # Feature vector: [failed_attempts_10m, requests_per_minute, avg_seconds_per_question, access_denied_count]
        # Normal bounds synthetic training matrix:
        normal_data = np.array([
            [0, 5, 45, 0],
            [1, 10, 30, 0],
            [0, 8, 60, 0],
            [1, 12, 40, 1],
            [0, 4, 55, 0],
            [2, 15, 35, 0],
            [0, 6, 50, 0],
            [1, 9, 25, 0],
        ])
        self.model = IsolationForest(contamination=0.1, random_state=42)
        self.model.fit(normal_data)

    def analyze_event_features(
        self,
        failed_attempts_10m: int,
        requests_per_minute: int,
        avg_seconds_per_question: float,
        access_denied_count: int,
        actor_pseudonym: str = None
    ) -> tuple[bool, float, str, str]:
        """Analyzes a feature vector and returns (is_anomaly, risk_score, alert_type, recommended_action)."""
        
        sample = np.array([[
            failed_attempts_10m,
            requests_per_minute,
            avg_seconds_per_question,
            access_denied_count
        ]])

        # Rule-based deterministic heuristics combined with ML score
        risk_score = 0.0
        reasons = []
        action = "Standard telemetry monitoring."

        # Rule 1: Brute Force burst
        if failed_attempts_10m >= 4:
            risk_score += 45.0
            reasons.append("High volume of failed login attempts in 10-minute window")
            action = "Temporarily throttle IP and require CAPTCHA verification."

        # Rule 2: Bot / Automated Assessment completion (e.g. answering questions in under 3 seconds)
        if 0 < avg_seconds_per_question < 3.0:
            risk_score += 55.0
            reasons.append("Anomalously fast assessment response times (potential bot script)")
            action = "Flag assessment attempt for educational advisor review."

        # Rule 3: Rapid scanning / high request rate
        if requests_per_minute > 60:
            risk_score += 30.0
            reasons.append("Request rate exceeds standard interactive user ceiling")
            action = "Apply API rate limiting."

        # Rule 4: Access Denied / IDOR probes
        if access_denied_count >= 2:
            risk_score += 35.0
            reasons.append("Multiple unauthorized endpoint access violations detected")
            action = "Investigate user session for unauthorized privilege escalation."

        # Isolation forest model decision
        prediction = self.model.predict(sample)[0]  # -1 for anomaly, 1 for normal
        decision_score = self.model.decision_function(sample)[0]
        
        # If model flags anomaly, incorporate into score
        if prediction == -1:
            anomaly_boost = max(15.0, (0.5 - decision_score) * 40.0)
            risk_score += anomaly_boost
            reasons.append("Unusual multidimensional feature pattern detected by Isolation Forest")

        risk_score = min(100.0, max(0.0, risk_score))
        is_anomaly = risk_score >= 50.0

        alert_type = "SUSPICIOUS_BEHAVIOR" if is_anomaly else "NORMAL"
        description = "; ".join(reasons) if reasons else "User behavior conforms to normal baseline."

        if is_anomaly:
            # Record alert in database
            alert = AnomalyAlert(
                alert_type=alert_type,
                risk_score=round(risk_score, 1),
                actor_pseudonym=actor_pseudonym or "anonymous",
                description=description,
                recommended_action=action,
                status="open"
            )
            db.session.add(alert)
            db.session.commit()

        return is_anomaly, round(risk_score, 1), alert_type, action

    def evaluate_assessment_submission(
        self,
        student_id: int,
        attempt_id: int,
        total_questions: int,
        total_time_seconds: int,
        actor_pseudonym: str
    ):
        """Specialized check for suspicious test submission patterns."""
        avg_time = (total_time_seconds / max(1, total_questions))
        
        # Count recent access violations
        recent_cutoff = utc_now() - timedelta(minutes=10)
        recent_denied = SecurityAuditEvent.query.filter(
            SecurityAuditEvent.actor_pseudonym == actor_pseudonym,
            SecurityAuditEvent.event_type.in_(["UNAUTHORIZED_ROLE_ACCESS", "IDOR_VIOLATION_ATTEMPT"]),
            SecurityAuditEvent.created_at >= recent_cutoff
        ).count()

        return self.analyze_event_features(
            failed_attempts_10m=0,
            requests_per_minute=10,
            avg_seconds_per_question=avg_time,
            access_denied_count=recent_denied,
            actor_pseudonym=actor_pseudonym
        )

# Global singleton
anomaly_detector = SecurityAnomalyDetector()
