"""
CareerCompass Career Service
Core service evaluating student academic profiles, adaptive aptitude test scores,
domain preferences, and interest indicators to produce realistic, transparent career matches.
"""

import os
import json
import joblib
import numpy as np
from datetime import datetime, timezone
from database.db import db
from database.models import (
    User, AcademicRecord, AssessmentResult, DomainAssessmentResult,
    InterestProfile, RecommendationReport, ModelMetadata, ActivityLog
)
from services.academic_analyzer import AcademicAnalyzer
from services.scoring_engine import ScoringEngine
from services.explainability import ExplainabilityService
from services.learning_plan_service import LearningPlanService

def utc_now():
    return datetime.now(timezone.utc)

class CareerService:
    """Core service for career readiness matching, transparent scoring, and ML validation."""

    MODEL_DIR = os.path.join(os.path.abspath(os.path.dirname(__file__)), "..", "ml", "saved_models")
    BRANCH_CODES = ["CSE", "ECE", "EEE", "MECH", "CIVIL", "CHEM", "AERO", "BME", "BIOTECH", "IT"]

    @classmethod
    def generate_recommendation(cls, student_id: int) -> RecommendationReport:
        """Generates comprehensive branch, specialization, and career readiness recommendations."""
        user = db.session.get(User, student_id)
        if not user:
            raise ValueError(f"Student ID {student_id} not found.")

        # 1. Fetch Student Records
        academic_rec = AcademicRecord.query.filter_by(student_id=student_id).first()
        academic_data = AcademicAnalyzer.analyze_record(academic_rec)

        # Aptitude Result (from latest completed adaptive attempt)
        aptitude_rec = AssessmentResult.query.filter_by(student_id=student_id).order_by(AssessmentResult.created_at.desc()).first()
        aptitude_categories = aptitude_rec.get_category_scores() if aptitude_rec else {}
        aptitude_overall = aptitude_rec.overall_score if aptitude_rec else 50.0

        # Domain Result
        domain_rec = DomainAssessmentResult.query.filter_by(student_id=student_id).first()
        domain_scores = domain_rec.get_domain_scores() if domain_rec else {}
        domain_overall = float(np.mean(list(domain_scores.values()))) if domain_scores else 50.0

        # Interest Profile
        interest_rec = InterestProfile.query.filter_by(student_id=student_id).first()
        from services.interest_profiler import InterestProfiler
        branch_interest_scores = InterestProfiler.compute_branch_interest_scores(interest_rec)
        interest_ratings = interest_rec.get_ratings() if interest_rec else {}
        interest_overall = float(np.mean(list(branch_interest_scores.values()))) if branch_interest_scores else 50.0

        # 2. Compute Transparent Scoring Baseline
        transparent_ranked = ScoringEngine.score_all_branches(
            academic_affinities=academic_data.get("branch_affinities", {}),
            category_aptitude_scores=aptitude_categories,
            domain_scores=domain_scores,
            interest_scores=branch_interest_scores
        )

        # 3. Model validation with Graceful Fallback
        model_version_used = "transparent_baseline_v1"
        is_fallback = True
        final_ranked = transparent_ranked

        ml_model_path = os.path.join(cls.MODEL_DIR, "dnn_model.joblib")
        scaler_path = os.path.join(cls.MODEL_DIR, "scaler.joblib")

        if os.path.exists(ml_model_path) and os.path.exists(scaler_path):
            try:
                features = cls._build_feature_vector(
                    academic_data, aptitude_categories, domain_scores, branch_interest_scores
                )
                scaler = joblib.load(scaler_path)
                model = joblib.load(ml_model_path)
                
                features_scaled = scaler.transform([features])
                probs = model.predict_proba(features_scaled)[0]
                classes = model.classes_

                blended = []
                for item in transparent_ranked:
                    code = item["branch_code"]
                    base_score = item["final_score"]
                    ml_prob = 0.1
                    if code in classes:
                        ml_prob = probs[list(classes).index(code)]
                    
                    ml_score = ml_prob * 100.0
                    combined_score = round((0.70 * base_score) + (0.30 * ml_score), 1)
                    
                    item_copy = dict(item)
                    item_copy["final_score"] = combined_score
                    item_copy["ml_influence"] = round(ml_score, 1)
                    blended.append(item_copy)

                blended.sort(key=lambda x: x["final_score"], reverse=True)
                final_ranked = blended
                model_version_used = "hybrid_dnn_v1"
                is_fallback = False
            except Exception:
                is_fallback = True
                model_version_used = "transparent_baseline_fallback"
                final_ranked = transparent_ranked

        # 4. CSE Specializations
        cse_item = next((b for b in final_ranked if b["branch_code"] == "CSE"), final_ranked[0])
        cse_specializations = ScoringEngine.score_cse_specializations(
            cse_base_score=cse_item["final_score"],
            academic_indices=academic_data.get("indices", {}),
            aptitude_categories=aptitude_categories,
            domain_scores=domain_scores,
            interest_ratings=interest_ratings
        )

        # 5. Explanations for Top Career Branches
        top_branch = final_ranked[0]
        explanations = {
            "top_branch": ExplainabilityService.generate_branch_explanation(
                top_branch["branch_code"], top_branch, academic_data, aptitude_categories
            ),
            "academic_strengths": academic_data.get("strengths", []),
            "disclaimer": (
                "Career matches are educational guidance indicators synthesized from academic evaluation, "
                "adaptive problem-solving assessments, and verified interests."
            )
        }

        # 6. Save Recommendation Report
        report = RecommendationReport(
            student_id=student_id,
            top_branches_json=json.dumps(final_ranked[:5]),
            top_specializations_json=json.dumps(cse_specializations[:5]),
            academic_score=academic_data.get("overall_academic_score", 0.0),
            aptitude_score=aptitude_overall,
            domain_score=domain_overall,
            interest_score=interest_overall,
            final_scores_json=json.dumps({b["branch_code"]: b["final_score"] for b in final_ranked}),
            explanations_json=json.dumps(explanations),
            model_version_used=model_version_used,
            is_fallback=is_fallback
        )
        db.session.add(report)
        db.session.flush()

        # 7. Initialize 4-Week Structured Learning Plan for #1 Career Path
        LearningPlanService.create_roadmap_for_student(
            report_id=report.id,
            student_id=student_id,
            branch_code=top_branch["branch_code"]
        )

        # 8. Activity Log Entry
        ActivityLog.log(
            user_id=student_id,
            action="Recommendation Created",
            details=f"Generated Career Match Report for {top_branch['branch_code']} (Readiness: {top_branch['final_score']}%)"
        )

        db.session.commit()
        return report

    @classmethod
    def _build_feature_vector(
        cls,
        academic_data: dict,
        aptitude_categories: dict,
        domain_scores: dict,
        interest_scores: dict
    ) -> list:
        """Constructs a numeric feature vector for model validation without PII."""
        indices = academic_data.get("indices", {})
        feat_acad = [
            indices.get("quantitative_index", 50.0),
            indices.get("computational_index", 50.0),
            indices.get("physical_science_index", 50.0),
            indices.get("life_science_index", 50.0)
        ]

        cats = ["numerical", "logical", "analytical", "pattern", "spatial", "problem_solving"]
        feat_apt = [aptitude_categories.get(c, 50.0) for c in cats]
        feat_dom = [domain_scores.get(b, 50.0) for b in cls.BRANCH_CODES]
        feat_int = [interest_scores.get(b, 50.0) for b in cls.BRANCH_CODES]

        return feat_acad + feat_apt + feat_dom + feat_int

# Legacy alias
RecommendationEngine = CareerService
