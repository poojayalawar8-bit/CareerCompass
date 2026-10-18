# Comprehensive Cybersecurity & Data Privacy Guide

## 1. Cryptographic Protection & Encryption Standards

### A. Authenticated Field-Level Encryption at Rest (AES-256-GCM)
- **Module:** `security/encryption_service.py`
- **Algorithm:** Advanced Encryption Standard in Galois/Counter Mode (AES-256-GCM).
- **Nonce Generation:** Every individual encryption generates a unique cryptographically random 96-bit (12-byte) initialization vector (`os.urandom(12)`). Nonces are never reused.
- **Authentication Tag:** A 128-bit authentication tag is computed and verified on every decryption. Any modification or bit-flipping of the stored ciphertext immediately triggers a `ValueError("Decryption failed or payload tampered")`.
- **Key Derivation:** The 256-bit symmetric key is derived deterministically from the environment secret using SHA-256.

### B. Password Hashing & Verification
- **Module:** `security/auth_service.py`
- **Algorithm:** `bcrypt` with cost factor 12.
- **Complexity Enforcement:** Passwords must contain a minimum of 8 characters, at least 1 uppercase letter, 1 lowercase letter, 1 digit, and 1 special symbol.
- **Constant-Time Verification:** Hash comparisons use constant-time verification to prevent side-channel timing attacks.

---

## 2. Authentication, Rate Limiting & Account Protection

- **Brute-Force Safeguards:** Accounts track failed authentication attempts. If 5 consecutive failures occur within a 15-minute window, the account is temporarily locked (`locked_until`).
- **Generic Responses:** Login and password reset responses are uniform ("Invalid email or password" / "If an account matches, a link will be provided"), preventing attacker account enumeration.
- **Session Security:** Cookies configured with `HttpOnly=True`, `SameSite='Lax'`, and `Secure=True` in production deployments.
- **CSRF Protection:** State-changing requests are protected via `Flask-WTF` CSRF token validation.

---

## 3. Authorization & Insecure Direct Object Reference (IDOR) Defense

- **Module:** `security/access_control.py`
- **Ownership Verification:** Every endpoint accessing a private student record verifies:
  ```python
  if user.role != "admin" and user.id != target_student_id:
      AuditLogger.log_event("IDOR_VIOLATION_ATTEMPT", severity="CRITICAL", ...)
      abort(403)
  ```
- **Administrative Access:** Administrators can view authorized system aggregates, manage questions, and rebalance scoring weights, but cannot view private student answers or decrypt marks without an explicit, audited task.

---

## 4. AI-Based Cybersecurity Anomaly Detection

- **Module:** `security/anomaly_detector.py`
- **Model:** `sklearn.ensemble.IsolationForest` trained on normal interactive telemetry bounds.
- **Monitored Telemetry:**
  - Burst login failures within short sliding windows.
  - Bot-like test completion speeds (answering 10 complex questions in <3 seconds).
  - Rapid sequence of access-denied / IDOR probes.
- **Scoring & Alerting:** Generates risk scores (0 to 100), populates the `AnomalyAlert` database table, and provides actionable recommendations for administrative review.

---

## 5. GDPR & DPDP Student Data Rights

- **Module:** `security/privacy_manager.py`
- **Consent Tracking:** Separate, auditable consent records for core career guidance vs optional anonymized research.
- **Data Portability:** Students can download an authenticated JSON export of all their stored profile, marks, assessments, and recommendations at `/student/export-data`.
- **Assessment History Deletion:** Candidates can reset their test history and generated reports without deleting their account.
- **Right to be Forgotten:** Students can submit an account purge request, which completely and irreversibly deletes the user account, student profile, marks, attempts, answers, and roadmaps across all database tables.
