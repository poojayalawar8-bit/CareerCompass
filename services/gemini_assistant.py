"""
CareerCompass Gemini Career Assistant Service
Provides contextual career mentoring, skill bridging advice, and interview preparation.
Leverages Google Gemini API when configured, with a built-in expert career advisory fallback.
"""

import os
import json
import urllib.request
import urllib.error
from database.db import db
from database.models import User, StudentProfile, AcademicRecord, AssessmentResult, ActivityLog
from services.career_match_service import CareerMatchService

class GeminiAssistantService:
    """Intelligent Career Assistant powering personalized student guidance."""

    GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

    @classmethod
    def get_advice(cls, student_id: int, user_message: str) -> dict:
        """Generates contextual career advising based on student's profile and inquiry."""
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        user = db.session.get(User, student_id)
        if not user:
            return {"reply": "Unable to locate student profile.", "source": "system"}

        profile = StudentProfile.query.filter_by(user_id=student_id).first()
        student_name = profile.display_name if profile else "Student"
        target_career = profile.target_career if profile else "Software Engineer"

        # Fetch match and skill gap context
        match_data = CareerMatchService.get_career_match_report(student_id)
        readiness = match_data.get("readiness_score", 70)
        strengths = match_data.get("strengths", ["Analytical Problem Solving"])
        skill_gaps = match_data.get("skill_gaps", {})
        missing_skills = [s["name"] for s in skill_gaps.get("missing", [])]
        current_skills = [f"{s['name']} ({s['level']}%)" for s in skill_gaps.get("current", [])]

        system_context = (
            f"You are the CareerCompass Senior Career Advisor. You are speaking with {student_name}.\n"
            f"Student Profile:\n"
            f"- Target Career: {target_career}\n"
            f"- Current Career Readiness Score: {readiness}%\n"
            f"- Verified Strengths: {', '.join(strengths[:3])}\n"
            f"- Current Skills: {', '.join(current_skills[:4]) if current_skills else 'Fundamentals in progress'}\n"
            f"- High-Priority Skill Gaps: {', '.join(missing_skills[:3]) if missing_skills else 'None identified'}\n\n"
            "Guidelines:\n"
            "1. Give realistic, constructive, professional guidance similar to a senior engineering mentor.\n"
            "2. Keep advice practical, actionable, and encouraging.\n"
            "3. Recommend specific projects, weekly learning actions, or interview preparation steps.\n"
            "4. Avoid generic platitudes and avoid exaggerated AI hype.\n"
        )

        reply_text = None
        source = "gemini_api"

        if api_key:
            try:
                payload = {
                    "contents": [
                        {
                            "role": "user",
                            "parts": [
                                {"text": f"{system_context}\n\nStudent asks: {user_message}"}
                            ]
                        }
                    ],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 600
                    }
                }
                data_bytes = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(
                    f"{cls.GEMINI_ENDPOINT}?key={api_key}",
                    data=data_bytes,
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    resp_json = json.loads(resp.read().decode("utf-8"))
                    candidates = resp_json.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            reply_text = parts[0].get("text", "").strip()
            except Exception as e:
                # Log and fallback seamlessly
                reply_text = None

        if not reply_text:
            source = "advisory_engine"
            reply_text = cls._generate_expert_fallback(
                student_name, target_career, readiness, missing_skills, user_message
            )

        # Log assistant interaction
        ActivityLog.log(
            user_id=student_id,
            action="Assistant Consultation",
            details=f"Inquiry: {user_message[:80]}..."
        )

        return {
            "reply": reply_text,
            "source": source,
            "target_career": target_career,
            "readiness_score": readiness
        }

    @classmethod
    def _generate_expert_fallback(
        cls,
        name: str,
        target_career: str,
        readiness: int,
        missing_skills: list,
        query: str
    ) -> str:
        """Realistic contextual advisory responses when offline or without API key."""
        q_lower = query.lower()
        missing_str = ", ".join(missing_skills[:2]) if missing_skills else "advanced system design and testing"

        if "interview" in q_lower or "job" in q_lower or "hiring" in q_lower:
            return (
                f"Hi {name}, for {target_career} roles, technical interviewers evaluate three core dimensions:\n\n"
                "1. **Core Problem Solving:** Practicing standard algorithms (two-pointer, hash tables, breadth-first search) with focus on clean code and Big-O communication.\n"
                f"2. **Domain Competency:** Be prepared to explain technical trade-offs involving {missing_str}.\n"
                "3. **Project Deep-Dive:** Be ready to walk through one non-trivial project you built end-to-end in your 4-week learning plan, discussing architectural choices, bugs you fixed, and how you tested it.\n\n"
                f"With your current readiness score of {readiness}%, focusing on mock problem walkthroughs will give you a significant advantage."
            )
        elif "project" in q_lower or "build" in q_lower or "portfolio" in q_lower:
            return (
                f"Great question, {name}. The best portfolio projects for a future {target_career} are focused, functional tools rather than generic tutorial copies:\n\n"
                f"- **Phase 1 (Core Module):** Implement a well-structured backend or simulation tool that solves a clear problem.\n"
                f"- **Phase 2 (Skill Bridge):** Integrate {missing_str} to demonstrate that you can bridge industry requirements.\n"
                "- **Phase 3 (Production Readiness):** Include unit tests, Docker containerization, and a comprehensive README with architecture diagrams.\n\n"
                "This approach demonstrates immediate production value on your resume."
            )
        elif "skill" in q_lower or "gap" in q_lower or "learn" in q_lower:
            return (
                f"Looking at your profile, {name}, your readiness is currently at {readiness}%.\n\n"
                f"To accelerate your progress toward {target_career}, your highest ROI priority is closing the gap in **{missing_str}**.\n\n"
                "Recommended 2-week sprint:\n"
                "• **Days 1–5:** Complete the foundational tutorials and documentation exercises in Week 2 of your Learning Plan.\n"
                "• **Days 6–10:** Write sample implementations and test edge cases.\n"
                "• **Days 11–14:** Integrate this skill into your capstone project milestone."
            )
        else:
            return (
                f"Hello {name}! As you prepare for your journey toward becoming a **{target_career}**, "
                f"your current Career Readiness Score is **{readiness}%**.\n\n"
                f"Your analytical and quantitative baseline is solid. To build on this momentum, I recommend focusing on closing your skill gaps in **{missing_str}** "
                "and tracking each milestone through your 4-Week Learning Plan.\n\n"
                "Feel free to ask about specific projects to build, interview preparation steps, or guidance on any assessment topic!"
            )
