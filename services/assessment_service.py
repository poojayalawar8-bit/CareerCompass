"""
CareerCompass Assessment Service
Computerized Adaptive Testing (CAT) and evaluation engine for cognitive aptitude,
dynamic difficulty scaling, and balanced category coverage.
"""

import json
from datetime import datetime, timezone
from database.db import db
from database.models import (
    AssessmentAttempt, AptitudeQuestion, StudentResponse, AssessmentResult, ActivityLog
)

def utc_now():
    return datetime.now(timezone.utc)

class AssessmentService:
    """Service administering adaptive aptitude assessments with dynamic difficulty adjustment."""

    CATEGORIES = [
        "numerical", "logical", "analytical", "pattern", "spatial", "problem_solving"
    ]

    DIFFICULTY_WEIGHTS = {
        1: 1.0,   # Easy
        2: 1.5,   # Medium
        3: 2.0    # Hard
    }

    @classmethod
    def start_new_attempt(cls, student_id: int, target_questions: int = 10) -> AssessmentAttempt:
        """Initializes a new adaptive assessment attempt starting at Medium difficulty (Level 2)."""
        attempt = AssessmentAttempt(
            student_id=student_id,
            test_type="adaptive_aptitude",
            current_difficulty=2,
            questions_answered=0,
            target_questions=target_questions,
            status="in_progress",
            started_at=utc_now()
        )
        db.session.add(attempt)
        db.session.commit()
        return attempt

    @classmethod
    def get_next_question(cls, attempt_id: int) -> AptitudeQuestion | None:
        """Selects the next adaptive question matching current difficulty and least-tested category."""
        attempt = db.session.get(AssessmentAttempt, attempt_id)
        if not attempt or attempt.status == "completed":
            return None

        if attempt.questions_answered >= attempt.target_questions:
            cls.finalize_attempt(attempt_id)
            return None

        # Collect questions already answered in this attempt
        answered_ids = [r.question_id for r in attempt.responses]

        # Count questions answered per category to ensure balanced coverage
        category_counts = {cat: 0 for cat in cls.CATEGORIES}
        for resp in attempt.responses:
            if resp.question and resp.question.category in category_counts:
                category_counts[resp.question.category] += 1

        # Sort categories by least tested
        sorted_cats = sorted(category_counts.keys(), key=lambda c: category_counts[c])

        # Find questions matching current difficulty in underrepresented categories
        for target_cat in sorted_cats:
            q = AptitudeQuestion.query.filter(
                AptitudeQuestion.is_active == True,
                AptitudeQuestion.category == target_cat,
                AptitudeQuestion.difficulty == attempt.current_difficulty,
                ~AptitudeQuestion.id.in_(answered_ids) if answered_ids else True
            ).first()
            if q:
                return q

        # Fallback 1: Any question matching current difficulty not yet answered
        q = AptitudeQuestion.query.filter(
            AptitudeQuestion.is_active == True,
            AptitudeQuestion.difficulty == attempt.current_difficulty,
            ~AptitudeQuestion.id.in_(answered_ids) if answered_ids else True
        ).first()
        if q:
            return q

        # Fallback 2: Any question not yet answered regardless of difficulty
        q = AptitudeQuestion.query.filter(
            AptitudeQuestion.is_active == True,
            ~AptitudeQuestion.id.in_(answered_ids) if answered_ids else True
        ).first()
        
        # If no questions remain, end test
        if not q:
            cls.finalize_attempt(attempt_id)
            return None
        return q

    @classmethod
    def submit_answer(
        cls,
        attempt_id: int,
        question_id: int,
        chosen_option: str,
        time_spent_sec: int = 30
    ) -> dict:
        """Evaluates student's answer, updates difficulty, and returns feedback."""
        attempt = db.session.get(AssessmentAttempt, attempt_id)
        question = db.session.get(AptitudeQuestion, question_id)
        if not attempt or not question or attempt.status == "completed":
            return {"error": "Invalid attempt or question", "completed": True}

        is_correct = (chosen_option.strip() == question.correct_answer.strip())

        # Record student response
        response = StudentResponse(
            attempt_id=attempt.id,
            question_id=question.id,
            chosen_option=chosen_option,
            is_correct=is_correct,
            difficulty_at_moment=attempt.current_difficulty,
            time_spent_sec=max(1, time_spent_sec)
        )
        db.session.add(response)

        # Update difficulty adaptively:
        if is_correct:
            attempt.current_difficulty = min(3, attempt.current_difficulty + 1)
        else:
            attempt.current_difficulty = max(1, attempt.current_difficulty - 1)

        attempt.questions_answered += 1

        is_completed = attempt.questions_answered >= attempt.target_questions

        if is_completed:
            db.session.commit()
            result = cls.finalize_attempt(attempt.id)
            return {
                "is_correct": is_correct,
                "correct_answer": question.correct_answer,
                "explanation": question.explanation,
                "new_difficulty": attempt.current_difficulty,
                "questions_answered": attempt.questions_answered,
                "target_questions": attempt.target_questions,
                "completed": True,
                "result_id": result.id if result else None
            }

        db.session.commit()
        return {
            "is_correct": is_correct,
            "correct_answer": question.correct_answer,
            "explanation": question.explanation,
            "new_difficulty": attempt.current_difficulty,
            "questions_answered": attempt.questions_answered,
            "target_questions": attempt.target_questions,
            "completed": False
        }

    @classmethod
    def finalize_attempt(cls, attempt_id: int) -> AssessmentResult:
        """Calculates final difficulty-weighted scores per category and overall."""
        attempt = db.session.get(AssessmentAttempt, attempt_id)
        if not attempt:
            return None

        attempt.status = "completed"
        attempt.completed_at = utc_now()

        responses = attempt.responses
        if not responses:
            res = AssessmentResult(
                attempt_id=attempt.id,
                student_id=attempt.student_id,
                overall_score=0.0,
                category_scores_json=json.dumps({}),
                summary_text="No questions answered."
            )
            db.session.add(res)
            db.session.commit()
            return res

        # Category calculation
        cat_stats = {cat: {"weighted_correct": 0.0, "weighted_total": 0.0} for cat in cls.CATEGORIES}
        total_weighted_correct = 0.0
        total_weighted_possible = 0.0

        for r in responses:
            cat = r.question.category if r.question else "general"
            weight = cls.DIFFICULTY_WEIGHTS.get(r.difficulty_at_moment, 1.5)
            
            if cat not in cat_stats:
                cat_stats[cat] = {"weighted_correct": 0.0, "weighted_total": 0.0}
                
            cat_stats[cat]["weighted_total"] += weight
            total_weighted_possible += weight

            if r.is_correct:
                cat_stats[cat]["weighted_correct"] += weight
                total_weighted_correct += weight

        category_scores = {}
        for cat, stats in cat_stats.items():
            if stats["weighted_total"] > 0:
                category_scores[cat] = round((stats["weighted_correct"] / stats["weighted_total"]) * 100, 1)
            else:
                category_scores[cat] = 50.0

        overall_score = round(
            (total_weighted_correct / max(0.1, total_weighted_possible)) * 100, 1
        )

        summary_text = (
            f"Adaptive assessment completed: {len(responses)} questions evaluated. "
            f"Overall problem-solving rating: {overall_score}/100. "
            "Verified benchmark across core cognitive dimensions."
        )

        existing_res = AssessmentResult.query.filter_by(attempt_id=attempt.id).first()
        if existing_res:
            existing_res.overall_score = overall_score
            existing_res.category_scores_json = json.dumps(category_scores)
            existing_res.summary_text = summary_text
            res = existing_res
        else:
            res = AssessmentResult(
                attempt_id=attempt.id,
                student_id=attempt.student_id,
                overall_score=overall_score,
                category_scores_json=json.dumps(category_scores),
                summary_text=summary_text
            )
            db.session.add(res)

        ActivityLog.log(
            user_id=attempt.student_id,
            action="Assessment Completed",
            details=f"Completed Adaptive Aptitude Test with score {overall_score}% ({len(responses)} questions)"
        )

        db.session.commit()
        return res

# Legacy alias
AdaptiveTestEngine = AssessmentService
AptitudeEngine = AssessmentService
