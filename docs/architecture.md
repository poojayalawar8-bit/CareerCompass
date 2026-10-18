# System Architecture & Technical Specifications

## 1. High-Level System Architecture

The **AI-Based Engineering Branch Recommendation System** is built on a modular, decoupled full-stack architecture adhering to the principle of least privilege, strict separation of concerns, and explainable artificial intelligence.

```mermaid
graph TD
    Client[Web Browser / Responsive Client] -->|HTTPS / TLS 1.3| WAF[Security Layer & CSP Headers]
    WAF --> Flask[Flask Web Application]
    
    subgraph Security Architecture
        Auth[Auth Service & Bcrypt]
        RBAC[Access Control & IDOR Guard]
        Audit[Tamper-Evident Audit Logger]
        Anomaly[Isolation Forest Anomaly Detector]
        Enc[AES-256-GCM Field Encryption]
        Privacy[GDPR / DPDP Privacy Manager]
    end
    
    Flask --> Auth
    Flask --> RBAC
    Flask --> Audit
    Flask --> Anomaly
    Flask --> Enc
    Flask --> Privacy
    
    subgraph Assessment & Recommendation Engines
        Academic[Academic Analyzer: Class 10/12 Normalization]
        CAT[Adaptive CAT Aptitude Engine: 6 Cognitive Dimensions]
        Domain[Domain-Specific Assessment: 11 Fields]
        Interest[Interest Profiler: 1-5 Likert Preferences]
        Baseline[Transparent Baseline Engine: Weighted Sum = 1.0]
        DNN[Deep Neural Network: MLP 128-64-32]
        Fallback[Zero-Downtime Fallback Handler]
    end
    
    Flask --> Academic
    Flask --> CAT
    Flask --> Domain
    Flask --> Interest
    Academic --> Baseline
    CAT --> Baseline
    Domain --> Baseline
    Interest --> Baseline
    Baseline --> DNN
    DNN -.->|If Model Fails / Missing| Fallback
    
    subgraph Database Layer
        DB[(SQLite / PostgreSQL via SQLAlchemy)]
    end
    
    Flask --> DB
```

---

## 2. Decoupled AI & Algorithmic Subsystems

The application strictly separates its three computational engines:

| Subsystem | Location | Architecture / Algorithm | Purpose |
| :--- | :--- | :--- | :--- |
| **Transparent Scoring Baseline** | `services/scoring_engine.py` | Configurable Weighted Contribution (Sum = 1.0) | Computes explainable, deterministic suitability scores based on Academic (25%), Aptitude (30%), Domain (25%), and Interest (20%). |
| **Deep Neural Network (DNN)** | `ml/train_dnn.py` | 3-Layer Multi-Layer Perceptron (30 -> 128 -> 64 -> 32 -> 10) with Adam & L2 Regularization | Learns non-linear interaction patterns across 30 standardized features using synthetic training records. |
| **Cybersecurity Anomaly Detector** | `security/anomaly_detector.py` | Scikit-Learn `IsolationForest` + Deterministic Heuristics | Detects brute-force bursts, bot-like assessment speed (<3s/question), and IDOR probes. Does NOT recommend branches. |

---

## 3. Entity-Relationship (ER) Schema

```mermaid
erDiagram
    User ||--o| StudentProfile : has
    User ||--o| AcademicRecord : owns
    User ||--o{ ConsentRecord : grants
    User ||--o{ AssessmentAttempt : starts
    User ||--o| DomainAssessmentResult : achieves
    User ||--o| InterestProfile : defines
    User ||--o{ RecommendationReport : receives
    User ||--o{ DataDeletionRequest : submits
    
    AssessmentAttempt ||--o{ StudentResponse : records
    AssessmentAttempt ||--o| AssessmentResult : concludes
    AptitudeQuestion ||--o{ StudentResponse : references
    
    RecommendationReport ||--o{ LearningRoadmap : generates
    LearningRoadmap ||--o{ RoadmapProgress : tracks
```

---

## 4. End-to-End Recommendation Dataflow

1. **Student Registration & Consent**: Student creates an account, hashes password via bcrypt (work factor 12), and grants explicit consent for core career guidance.
2. **Academic Analysis**: Student inputs Class 10 & 12 marks. Raw confidential values are encrypted at rest with AES-256-GCM and normalized into quantitative, computational, and natural science indices.
3. **Adaptive Aptitude Assessment (CAT)**: Student takes a 10-question adaptive assessment. Questions dynamically scale difficulty (Level 1 Foundational, Level 2 Moderate, Level 3 Advanced) based on immediate accuracy.
4. **Domain & Interest Profiling**: Candidate evaluates introductory primers across 11 fields and rates workplace preferences (software vs hardware, practical vs research).
5. **Hybrid AI Inference**: The transparent baseline computes composite scores. If active, the Deep Neural Network blends pattern probabilities with the baseline. If missing, the system gracefully falls back to transparent scoring.
6. **Report Generation & Roadmap**: Top 3 engineering branches and Top 3 CSE specializations are presented with narrative explanations, an authorized downloadable PDF report, and a personalized 30-day week-by-week exploration roadmap.
