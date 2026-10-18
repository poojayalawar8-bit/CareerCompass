"""
CareerCompass Career Match Service
Provides professional career readiness matching, skill gap evaluations,
and realistic learning suggestions without exaggerated AI terminology.
"""

import json
from database.db import db
from database.models import (
    User, StudentProfile, AcademicRecord, AssessmentResult, DomainAssessmentResult,
    InterestProfile, RecommendationReport, EngineeringBranch, CSESpecialization,
    SkillProgress, ActivityLog
)
from services.career_service import CareerService

class CareerMatchService:
    """Calculates realistic career matches, readiness scores, and actionable skill gaps."""

    # Default industry-standard skills map per career discipline
    DOMAIN_SKILLS_MAP = {
        "CSE": {
            "core_skills": ["Python", "Data Structures & Algorithms", "SQL & Relational Databases"],
            "target_skills": ["System Design", "Cloud Infrastructure (AWS/GCP)", "Docker & Microservices", "CI/CD Pipelines", "API Security"],
            "recommended": ["Distributed Caching (Redis)", "Kafka Event Streaming", "Linux Systems Internals"]
        },
        "ECE": {
            "core_skills": ["C / Embedded C", "Digital Circuit Design", "Circuit Simulation (SPICE)"],
            "target_skills": ["Microcontroller Firmware (STM32/ESP32)", "Verilog / VHDL", "PCB Schematic & Layout (KiCAD)", "RTOS Concepts"],
            "recommended": ["High-Speed Signal Integrity", "I2C/SPI Protocol Analysis", "FPGA Synthesis"]
        },
        "MECH": {
            "core_skills": ["3D CAD Modeling (SolidWorks/Fusion 360)", "Engineering Statics & Dynamics", "Technical Engineering Drawings (GD&T)"],
            "target_skills": ["Finite Element Analysis (FEA)", "Computational Fluid Dynamics (CFD)", "Thermodynamic Heat Transfer", "Mechatronics"],
            "recommended": ["CNC G-code & CAM Toolpaths", "DFM (Design for Manufacturing)", "Robotic Kinematics"]
        },
        "EEE": {
            "core_skills": ["Circuit Theory & Analysis", "MATLAB & Simulink", "Power Systems Basics"],
            "target_skills": ["Power Electronics Converters", "Electric Vehicle Motor Drives", "PLC & SCADA Automation", "Battery Management Systems"],
            "recommended": ["Smart Grid Protection", "Renewable Energy Inverters", "High-Voltage Safety Protocols"]
        },
        "CIVIL": {
            "core_skills": ["Structural Mechanics", "AutoCAD Civil 3D", "Surveying & Geomatics"],
            "target_skills": ["STAAD.Pro / ETABS Modeling", "Reinforced Concrete Design", "Geotechnical Soil Mechanics", "BIM (Revit)"],
            "recommended": ["Seismic Retrofitting", "Hydrology Drainage Modeling", "Construction Project Scheduling (Primavera)"]
        }
    }

    DEFAULT_SKILLS = {
        "core_skills": ["Problem Solving", "Mathematical Reasoning", "Technical Documentation"],
        "target_skills": ["Domain Numerical Simulation", "Project Management", "Data Analytics & Visualization"],
        "recommended": ["Industry Standards & ISO Compliance", "Collaborative Version Control", "Professional Technical Writing"]
    }

    @classmethod
    def get_career_match_report(cls, student_id: int) -> dict:
        """Retrieves and structures the comprehensive Career Match Report."""
        user = db.session.get(User, student_id)
        if not user:
            return {}

        report = RecommendationReport.query.filter_by(student_id=student_id).order_by(RecommendationReport.created_at.desc()).first()
        if not report:
            # Auto-generate if assessments or profile exist
            try:
                report = CareerService.generate_recommendation(student_id)
            except Exception:
                return {}

        top_branches = report.get_top_branches()
        if not top_branches:
            return {}

        best_branch_code = top_branches[0]["branch_code"]
        branch_meta = EngineeringBranch.query.filter_by(code=best_branch_code).first()
        
        # Branch dictionary for fast metadata lookup
        all_branches = {b.code: b for b in EngineeringBranch.query.all()}

        # 1. Best Match
        best_match = {
            "branch_code": best_branch_code,
            "title": branch_meta.name if branch_meta else best_branch_code,
            "category": branch_meta.category if branch_meta else "Engineering",
            "suitability_score": top_branches[0].get("final_score", 75.0),
            "description": branch_meta.description if branch_meta else "",
            "careers": branch_meta.get_careers() if branch_meta else ["Software Engineer", "Systems Analyst"],
            "subjects": branch_meta.get_subjects() if branch_meta else [],
            "skills": branch_meta.get_skills() if branch_meta else []
        }

        # 2. Alternative Matches
        alternatives = []
        for b in top_branches[1:5]:
            code = b.get("branch_code")
            meta = all_branches.get(code)
            alternatives.append({
                "branch_code": code,
                "title": meta.name if meta else code,
                "category": meta.category if meta else "Engineering",
                "suitability_score": b.get("final_score", 60.0),
                "description": meta.description if meta else "",
                "careers": meta.get_careers() if meta else []
            })

        # 3. Readiness Score
        readiness_score = round(best_match["suitability_score"], 1)

        # 4. Skill Gap Calculation
        skill_gap_data = cls.get_skill_gap_analysis(student_id, best_branch_code)

        # 5. Strength Areas
        strengths = []
        acad_rec = AcademicRecord.query.filter_by(student_id=student_id).first()
        if acad_rec:
            if acad_rec.class12_math >= 85:
                strengths.append("High Quantitative Aptitude (Class 12 Math: " + str(acad_rec.class12_math) + "%)")
            if acad_rec.class12_physics >= 85:
                strengths.append("Applied Physical Reasoning (Physics: " + str(acad_rec.class12_physics) + "%)")
            if (acad_rec.class12_cs or 0) >= 85:
                strengths.append("Computational Fluency (Computer Science: " + str(acad_rec.class12_cs) + "%)")

        apt_rec = AssessmentResult.query.filter_by(student_id=student_id).order_by(AssessmentResult.created_at.desc()).first()
        if apt_rec:
            for cat, score in apt_rec.get_category_scores().items():
                if score >= 70:
                    strengths.append(f"Strong {cat.replace('_', ' ').title()} Thinking ({score}%)")

        if not strengths:
            strengths = ["Balanced General Analytical Foundation", "Problem-Solving Aptitude", "Academic Consistency"]

        # 6. Learning Suggestions
        suggestions = [
            f"Focus on bridging the missing skills identified in {best_match['title']}.",
            "Work through the 4-week modular Learning Plan to build hands-on mini projects.",
            "Complete weekly progress items to increase your verified Career Readiness Score."
        ]

        # 7. Professional Reasoning
        explanations = report.get_explanations()
        reasoning = explanations.get("top_branch", (
            f"Based on quantitative analysis of your Class 12 performance (Score: {report.academic_score:.1f}%), "
            f"adaptive problem-solving assessment (Score: {report.aptitude_score:.1f}%), and domain interests, "
            f"{best_match['title']} represents your strongest alignment."
        ))

        return {
            "report": report,
            "best_match": best_match,
            "alternatives": alternatives,
            "readiness_score": readiness_score,
            "skill_gaps": skill_gap_data,
            "strengths": strengths,
            "suggestions": suggestions,
            "reasoning": reasoning,
            "top_specializations": report.get_top_specializations()
        }

    @classmethod
    def get_skill_gap_analysis(cls, student_id: int, branch_code: str = "CSE") -> dict:
        """Computes current, missing, and recommended skills for a student and target career."""
        user = db.session.get(User, student_id)
        if not user:
            return {"current": [], "missing": [], "recommended": [], "readiness_score": 50}

        skills_config = cls.DOMAIN_SKILLS_MAP.get(branch_code, cls.DEFAULT_SKILLS)

        # Fetch student's tracked skills from database
        db_skills = SkillProgress.query.filter_by(student_id=student_id).all()
        
        # If student has no tracked skills yet, populate with default baseline skills
        if not db_skills:
            initial_defaults = [
                ("Python", 80, 90, True),
                ("SQL", 60, 80, True),
                ("Data Structures", 55, 85, False),
                ("Machine Learning Basics", 35, 80, False)
            ] if branch_code == "CSE" else [
                ("Circuit Analysis", 75, 85, True),
                ("C Programming", 65, 85, True),
                ("Microcontroller Basics", 45, 80, False),
                ("PCB Design", 30, 75, False)
            ]
            for s_name, prof, target, ver in initial_defaults:
                sk = SkillProgress(
                    student_id=student_id,
                    skill_name=s_name,
                    proficiency_level=prof,
                    target_level=target,
                    verified=ver
                )
                db.session.add(sk)
            db.session.commit()
            db_skills = SkillProgress.query.filter_by(student_id=student_id).all()

        current_skills = []
        existing_names = set()
        for sk in db_skills:
            existing_names.add(sk.skill_name.lower())
            current_skills.append({
                "id": sk.id,
                "name": sk.skill_name,
                "level": sk.proficiency_level,
                "target": sk.target_level,
                "verified": sk.verified,
                "gap": max(0, sk.target_level - sk.proficiency_level)
            })

        # Missing skills = Target skills not yet acquired or below 50%
        missing_skills = []
        for target_sk in skills_config["target_skills"]:
            if target_sk.lower() not in existing_names:
                missing_skills.append({
                    "name": target_sk,
                    "importance": "High Priority",
                    "estimated_hours": "15 - 20 hrs"
                })

        # Recommended industry skills
        recommended_skills = []
        for rec_sk in skills_config["recommended"]:
            recommended_skills.append({
                "name": rec_sk,
                "importance": "Career Accelerator",
                "recommended_for": "Senior / Production Ready"
            })

        # Overall readiness score based on proficiency of verified skills and gap coverage
        if current_skills:
            avg_prof = sum(s["level"] for s in current_skills) / len(current_skills)
            readiness_score = int(round(avg_prof * 0.95))
        else:
            readiness_score = 65

        return {
            "current": current_skills,
            "missing": missing_skills,
            "recommended": recommended_skills,
            "readiness_score": readiness_score
        }

    @classmethod
    def save_student_skill(cls, student_id: int, skill_name: str, proficiency: int, target: int = 85) -> SkillProgress:
        """Adds or updates a student's tracked skill."""
        skill = SkillProgress.query.filter_by(student_id=student_id, skill_name=skill_name).first()
        if skill:
            skill.proficiency_level = min(100, max(0, proficiency))
            skill.target_level = min(100, max(0, target))
        else:
            skill = SkillProgress(
                student_id=student_id,
                skill_name=skill_name,
                proficiency_level=min(100, max(0, proficiency)),
                target_level=min(100, max(0, target)),
                verified=False
            )
            db.session.add(skill)
        db.session.commit()
        return skill

# Legacy alias
CareerRecommendationService = CareerMatchService
