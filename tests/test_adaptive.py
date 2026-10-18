from services.adaptive_test_engine import AdaptiveTestEngine
from database.models import AssessmentAttempt, AptitudeQuestion

def test_adaptive_initialization(app):
    with app.app_context():
        attempt = AdaptiveTestEngine.start_new_attempt(student_id=1, target_questions=5)
        assert attempt.current_difficulty == 2
        assert attempt.status == "in_progress"
        assert attempt.questions_answered == 0

def test_adaptive_difficulty_escalation_and_reduction(app):
    with app.app_context():
        attempt = AdaptiveTestEngine.start_new_attempt(student_id=1, target_questions=5)

        # Get first question
        q1 = AdaptiveTestEngine.get_next_question(attempt.id)
        assert q1 is not None

        # Submit correct answer -> difficulty should become 3
        res1 = AdaptiveTestEngine.submit_answer(
            attempt.id, q1.id, chosen_option=q1.correct_answer, time_spent_sec=25
        )
        assert res1["is_correct"] is True
        assert res1["new_difficulty"] == 3

        # Get next question at difficulty 3
        q2 = AdaptiveTestEngine.get_next_question(attempt.id)
        assert q2.id != q1.id  # No duplicate questions

        # Submit incorrect answer -> difficulty should drop to 2
        res2 = AdaptiveTestEngine.submit_answer(
            attempt.id, q2.id, chosen_option="WrongAnswerThatDoesNotExist", time_spent_sec=20
        )
        assert res2["is_correct"] is False
        assert res2["new_difficulty"] == 2

def test_adaptive_completion_and_result_calculation(app):
    with app.app_context():
        attempt = AdaptiveTestEngine.start_new_attempt(student_id=1, target_questions=2)

        q1 = AdaptiveTestEngine.get_next_question(attempt.id)
        AdaptiveTestEngine.submit_answer(attempt.id, q1.id, q1.correct_answer, 20)

        q2 = AdaptiveTestEngine.get_next_question(attempt.id)
        res = AdaptiveTestEngine.submit_answer(attempt.id, q2.id, q2.correct_answer, 20)

        assert res["completed"] is True
        assert attempt.status == "completed"
        assert attempt.result is not None
        assert attempt.result.overall_score == 100.0
