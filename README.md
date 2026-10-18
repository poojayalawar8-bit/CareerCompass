# CareerCompass
### Career Readiness & Learning Platform

A full-stack, enterprise-grade career readiness and learning platform designed to help engineering students assess cognitive strengths, bridge technical skill gaps, and follow structured 4-week learning roadmaps to achieve high-impact career outcomes.

---

## 1. Project Overview

**CareerCompass** transforms traditional academic and aptitude evaluation into an actionable, commercial-grade career preparation experience inspired by platforms like Coursera, LinkedIn Learning, and Internshala.

### Core Capabilities
- **Career Match Engine**: Deterministic multi-criteria scoring synthesizing Academic Foundation (25%), Computerized Adaptive Testing (CAT) Aptitude (30%), Domain Exploratory Indicators (25%), and Workplace Interests (20%).
- **Interactive Skill Gap Analysis**: Side-by-side comparison of student current competencies versus target role requirements with interactive progress tracking.
- **4-Week Structured Learning Plans**: Curated weekly milestones, practical tasks, and direct progress tracking towards target career specializations.
- **Career Readiness Score**: Composite percentage score indicating student preparedness across foundational, technical, and cognitive competencies.
- **Enterprise Database Architecture**: Native MySQL support with PyMySQL & SQLAlchemy ORM, alongside automatic zero-configuration SQLite local fallback.
- **Audit & Activity Telemetry**: Granular logging of authentications, assessments, matches, roadmap generation, and PDF report downloads.
- **AI Career Assistant**: Optional Gemini-powered career mentorship module providing contextual guidance and resume tips.
- **Executive PDF Reporting**: Cryptographically identified, verified career match reports generated dynamically via ReportLab.

---

## 2. Platform Architecture

```mermaid
graph TD
    Client["Student & Admin Web Clients<br/>(Modern SaaS UI / Vanilla CSS)"] -->|HTTPS / CSRF-Protected| Router["Flask Application Factory<br/>(app.py)"]
    
    subgraph "Authentication & Security"
        Router --> Auth["Auth Service & RBAC<br/>(Bcrypt, Sessions, Rate-Limiting)"]
        Router --> Audit["Activity Audit Logger<br/>(ActivityLogs & SecurityAudit)"]
    end
    
    subgraph "Core Business Services"
        Router --> CareerMatch["Career Service & Matching<br/>(services/career_service.py)"]
        Router --> CAT["Assessment Engine (CAT)<br/>(services/assessment_service.py)"]
        Router --> Plan["Learning Plan Service<br/>(services/learning_plan_service.py)"]
        Router --> Gemini["Gemini Career Assistant<br/>(services/gemini_assistant.py)"]
        Router --> PDF["PDF Report Engine<br/>(services/pdf_generator.py)"]
    end
    
    subgraph "Data Tier (SQLAlchemy ORM)"
        CareerMatch --> DB[(Database Tier<br/>MySQL 8.0+ via PyMySQL<br/>or SQLite Dev Fallback)]
        CAT --> DB
        Plan --> DB
        Auth --> DB
        Audit --> DB
    end
```

---

## 3. Database Design & Models

CareerCompass uses **SQLAlchemy ORM** configured via environment variables.

### Primary Entities & Relationships
1. **Users & Credentials**:
   - `User`: Primary identifier, unique email, bcrypt hash, role (`Student` / `Admin`), lockout counter, pseudonymized ID.
   - `StudentProfile`: 1-to-1 relationship with `User`. Stores display name, board, and `target_career`.
2. **Academic & Assessments**:
   - `AcademicRecord`: Encrypted Class 10/12 subject marks (AES-256-GCM authenticated).
   - `AptitudeQuestion`: Bank of 30+ questions categorized into 6 cognitive dimensions with calibrated IRT difficulty parameters.
   - `AptitudeAssessment`: Summary scores, ability estimate ($\theta$), and total items completed.
   - `DomainAssessment`: 11 engineering discipline scenario scores.
   - `InterestProfile`: Workplace preferences and Likert ratings.
3. **Career Matching & Roadmaps**:
   - `EngineeringBranch`: 10 foundational engineering disciplines (CSE, ECE, ME, etc.).
   - `CSESpecialization`: 11 technical market tracks (AI/ML, Cloud, Cybersecurity, Data Science, etc.).
   - `RecommendationReport`: Historical snapshot of top matches, readiness scores, and feature attributions.
   - `LearningRoadmap`: 4-week structured curriculum.
   - `RoadmapProgress`: Completed week checklist states.
4. **Skill Management & Auditing (New)**:
   - `SkillProgress`: Tracks proficiency (0-100%) in specific technical skills (e.g., Python, SQL, Machine Learning).
   - `LearningGoal`: User-defined career objectives with target completion dates.
   - `ActivityLog`: Real-time audit trail tracking user events (`Login`, `Assessment Submission`, `Recommendation Generation`, `Roadmap Creation`, `PDF Download`).

---

## 4. Environment Configuration

Configuration is loaded from `.env` using `python-dotenv`.

### `.env` Specification
```ini
# Application Secret Key for Session Signing & CSRF
SECRET_KEY=dev-secret-key-change-in-production-2026-secure

# Database Connection URL
# For MySQL (Production):
# DATABASE_URL=mysql+pymysql://root:password@localhost:3306/careercompass
# For SQLite (Local Development Fallback):
DATABASE_URL=sqlite:///careercompass.db

# Optional: Google Gemini API Key for Career Assistant
GEMINI_API_KEY=your-gemini-api-key-here
```

---

## 5. MySQL Installation & Database Setup

CareerCompass natively supports MySQL 8.0+. To connect a local or cloud MySQL instance:

### Step 1: Create the MySQL Database
Log in to MySQL and run:
```sql
CREATE DATABASE careercompass CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### Step 2: Configure `.env`
Update your `.env` file with your credentials:
```ini
DATABASE_URL=mysql+pymysql://your_username:your_password@localhost:3306/careercompass
```

### Step 3: Run the Database Initializer
Execute the initialization utility to verify connection, construct tables, and seed initial records:
```powershell
python database/init_db.py
```
*Expected Output:*
```text
[OK] Database connection successful.
[OK] Verified 23 core tables in database schema.
[SUCCESS] Database initialization completed successfully!
```

> **Note on SQLite**: If `DATABASE_URL` is omitted or points to SQLite, the application automatically uses an isolated SQLite file in `instance/careercompass.db`.

---

## 6. Installation & Execution Guide

Follow these commands in Windows PowerShell or Linux terminal:

### Step 1: Clone Repository & Create Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Step 2: Install Dependencies
```powershell
pip install -r requirements.txt
```

### Step 3: Initialize Database
```powershell
python database/init_db.py
```

### Step 4: Run Automated Tests
```powershell
python -m pytest
```
*Verifies all 26 unit and integration tests across authentication, encryption, scoring formulas, and recommendation engines.*

### Step 5: Start the Development Server
```powershell
python app.py
```
Access the application at: **`http://127.0.0.1:5000`**

---

## 7. Demo Accounts

Ready-to-use accounts seeded automatically:

| Role | Email Address | Password | Key Permissions |
| :--- | :--- | :--- | :--- |
| **Student** | `student.cs@edupath.local` | `StudentPass#2026` | Full candidate dashboard, assessments, career matches, skill gaps, 4-week roadmap, PDF downloads. |
| **Administrator** | `admin@edupath.local` | `AdminSecure#2026` | Admin metrics dashboard, question bank management, user directory, scoring weight controls, security audit telemetry. |

---

## 8. API & Route Documentation

### Authentication Routes (`/auth`)
- `GET /auth/login` - Displays sign-in interface.
- `POST /auth/login` - Authenticates credentials with rate-limiting protection.
- `GET /auth/register` - Student registration page.
- `POST /auth/register` - Registers new user with password complexity enforcement.
- `GET /auth/logout` - Terminates session and logs activity.

### Student Dashboard Routes (`/student`)
- `GET /student/dashboard` - Main commercial dashboard with readiness score, target career, and skill progress.
- `POST /student/target-career` - Updates user's desired target engineering role.
- `POST /student/assistant` - Queries the Gemini Career Assistant for guidance and advice.
- `GET /student/profile` - Displays display name, board, and account pseudonym.
- `GET /student/academic` - Class 10/12 encrypted marks entry.

### Assessment Routes (`/assessment`)
- `GET /assessment/aptitude` - Computerized Adaptive Testing (CAT) interface with timer and auto-save.
- `POST /assessment/aptitude/start` - Initializes adaptive testing session.
- `POST /assessment/aptitude/answer` - Submits answer and receives dynamically calibrated next question.
- `GET /assessment/domain` - 11 engineering disciplines exploratory primers.
- `GET /assessment/interest` - Workplace preferences and Likert ratings.

### Career Match & Learning Plan Routes (`/recommendation`)
- `GET /recommendation/report` - Full **Career Match Report** displaying best match, alternatives, readiness score, strengths, and gap reasoning.
- `GET /recommendation/skill-gap` - Interactive **Skill Gap Analysis** comparing existing vs missing competencies.
- `POST /recommendation/skill-gap/update` - Updates proficiency percentages for specific technical skills.
- `GET /recommendation/roadmap` or `/recommendation/learning-plan` - **4-Week Structured Learning Plan** with progress tracking.
- `POST /recommendation/roadmap/toggle-week` - Toggles week completion state.
- `GET /recommendation/report/download` - Downloads official PDF Career Match Report.

### Administrative Console (`/admin`)
- `GET /admin/dashboard` - High-level metrics: Total Students, Completed Assessments, Completion Rate, Average Readiness, Recent Activities.
- `GET /admin/users` - Directory of registered students and profiles.
- `GET /admin/questions` - Question bank management.
- `GET /admin/weights` - Scoring contribution weight configuration.

---

## 9. Folder Structure

```
miniproject-2/
├── app.py                         # Application factory & error handlers
├── config.py                      # Environment configurations (SQLite & MySQL)
├── requirements.txt               # Production dependencies (including PyMySQL)
├── .env.example                   # Environment configuration template
├── .env                           # Local environment secrets
├── README.md                      # Comprehensive documentation
│
├── database/                      # Data tier & schema
│   ├── db.py                      # SQLAlchemy singleton
│   ├── models.py                  # Models: User, ActivityLogs, SkillProgress, etc.
│   ├── seed_data.py               # Question bank, disciplines, and demo users
│   └── init_db.py                 # CLI database initializer & connection test
│
├── services/                      # Modular business logic
│   ├── career_service.py          # Career match engine (Academic, CAT, Domain, Interest)
│   ├── learning_plan_service.py   # 4-week structured curriculum generator
│   ├── assessment_service.py      # Computerized Adaptive Testing algorithm
│   ├── career_match_service.py    # Career match report & skill gap analysis
│   ├── gemini_assistant.py        # Gemini AI career mentorship service
│   ├── pdf_generator.py           # ReportLab branded PDF generation
│   ├── academic_analyzer.py       # Subject score normalization
│   └── scoring_engine.py          # Weight calculation formulas
│
├── security/                      # Enterprise cybersecurity controls
│   ├── auth_service.py            # Bcrypt hashing & token validation
│   ├── access_control.py          # RBAC decorators & IDOR guards
│   ├── encryption_service.py      # AES-256-GCM field encryption
│   └── audit_logger.py            # Structured audit logging
│
├── routes/                        # Flask route blueprints
│   ├── auth_routes.py             # Login, register, logout
│   ├── student_routes.py          # Dashboard, target career, assistant
│   ├── assessment_routes.py       # CAT test, domain primers, interests
│   ├── recommendation_routes.py   # Matches, skill gap, learning plan, PDF
│   ├── admin_routes.py            # Admin metrics, user list, questions
│   └── public_routes.py           # Landing, branches directory, about
│
├── templates/                     # Modern SaaS Jinja2 templates
│   ├── base.html                  # Base layout with navbar and brand tokens
│   ├── index.html                 # Rebranded landing page
│   ├── student/                   # Dashboard (sidebar + 8 sections), Profile
│   ├── recommendation/            # Report, Skill Gap, 4-Week Learning Plan
│   ├── assessment/                # CAT test (progress, timer, auto-save)
│   └── admin/                     # Modern admin dashboard & users table
│
├── static/                        # Frontend assets
│   ├── css/main.css               # Clean SaaS design system (#2563eb palette)
│   └── js/adaptive_test.js        # CAT test controller with auto-drafting
│
└── tests/                         # Pytest test suite (26 passing tests)
    ├── conftest.py                # Test client & db fixtures
    ├── test_auth.py               # Authentication & lockout tests
    ├── test_scoring.py            # Formula & matching tests
    └── test_adaptive.py           # Adaptive test engine tests
```

---

## 10. Future Improvements
- **Direct LMS Integrations**: Deep links to relevant Coursera, edX, or NPTEL courses inside weekly learning plans.
- **Resume Scanner**: Automatic PDF resume parsing to extract demonstrated technical skills into the skill gap tracker.
- **Mock Technical Interviews**: AI-driven mock technical screening tailored to the student's target career.
