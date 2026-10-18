# Security Threat Model & Risk Mitigation Matrix

## 1. Overview & Threat Modeling Methodology

This document outlines the threat modeling assessment conducted for the **AI-Based Engineering Branch Recommendation System**, evaluating potential security threats across authentication, database storage, machine learning pipelines, and network endpoints using the **STRIDE** methodology.

---

## 2. STRIDE Threat & Mitigation Analysis

| Threat Category | Potential Attack Vector | Impact Level | Implemented Security Control | Verification Test |
| :--- | :--- | :--- | :--- | :--- |
| **Spoofing** | Credential brute-forcing, password guessing, credential stuffing | High | Bcrypt hashing (cost 12), login rate limiting (5 attempts), 15-minute account lockouts, constant-time validation. | `test_login_lockout_after_multiple_failures` |
| **Tampering** | Intercepting or altering confidential Class 12 marks stored in the database | High | Authenticated field-level encryption using **AES-256-GCM** with unique 96-bit nonces. Tampered ciphertexts trigger an immediate authentication tag failure. | `test_aes_gcm_tamper_detection` |
| **Repudiation** | Denying an administrative configuration change or student consent grant | Medium | Structured audit logging (`SecurityAuditEvent` and rotating log file) recording event type, severity, actor pseudonym, IP address, and sanitized metadata. | `test_audit_logger_redacts_sensitive_keys` |
| **Information Disclosure** | Insecure Direct Object Reference (IDOR): Student A accessing Student B's academic marks, assessment responses, or reports | Critical | Server-side resource ownership checks (`verify_student_ownership`). Access violations are blocked with 403 Forbidden and flagged as `IDOR_VIOLATION_ATTEMPT`. | `test_idor_cross_student_access_denial` |
| **Information Disclosure** | Exposing student PII (names, emails, phone numbers) through ML models or logs | High | Complete stripping of direct identifiers. Feature preprocessing rejects datasets containing PII columns. Logs automatically redact keys matching `password`, `token`, `secret`. | `test_data_preprocessor_validation` |
| **Denial of Service** | Automated bot scripts rapidly exhausting test attempts or scanning endpoints | Medium | Request frequency tracking, session timeouts, and **Isolation Forest anomaly detection** flagging abnormally fast test completion (<3 seconds per question). | `test_anomaly_detection_flags_fast_bot_submission` |
| **Elevation of Privilege** | Student attempting to access `/admin/*` or `/security/*` consoles | Critical | Role-Based Access Control (`@roles_required('admin')`) verified server-side on every protected endpoint. Hiding UI buttons alone is never relied upon. | `test_idor_cross_student_access_denial` |

---

## 3. Machine Learning & AI Specific Threats

1. **Training Data Poisoning**:
   - *Risk*: Malicious injection of unverified student records to distort branch recommendation weights.
   - *Mitigation*: The training pipeline (`ml/data_preprocessing.py`) validates column schemas, missing value percentages, and numeric feature boundaries [0.0, 100.0]. Models are trained exclusively on validated, pseudonymous synthetic data. Real student records are never incorporated into model training without explicit, verifiable consent.
2. **Model Inversion & Membership Inference**:
   - *Risk*: Inferring personal student marks by querying the Deep Neural Network.
   - *Mitigation*: The Deep Neural Network outputs aggregate branch probability distributions over 10 categories, rather than reproducing individual feature inputs. L2 weight decay regularization (`alpha=0.001`) prevents memorization of training instances.
3. **Model Artifact Corruption**:
   - *Risk*: A missing or corrupted `.joblib` model artifact halting application execution.
   - *Mitigation*: `RecommendationEngine` implements a zero-downtime try-except fallback. If the Deep Neural Network fails validation, the application automatically switches to the transparent scoring baseline (`is_fallback=True`).

---

## 4. Cryptographic Key Management

- **Master Application Key**: AES-256-GCM 32-byte key derived from `FIELD_ENCRYPTION_KEY` using SHA-256.
- **Key Separation**: Encryption keys are loaded from environment variables (`.env`) and are **never committed to version control** or hardcoded in Python source files.
- **Key Rotation**: When rotating keys, existing records can be decrypted using the retired key and re-encrypted under the active key using the documented `EncryptionService` migration utility.
