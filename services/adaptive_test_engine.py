"""
Backwards-compatible wrapper.
Core logic refactored to services.assessment_service.
"""
from services.assessment_service import AssessmentService, AdaptiveTestEngine

__all__ = ["AssessmentService", "AdaptiveTestEngine"]
