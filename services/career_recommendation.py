"""
Backwards-compatible wrapper.
Core logic refactored to services.career_match_service.
"""
from services.career_match_service import CareerMatchService, CareerRecommendationService

__all__ = ["CareerMatchService", "CareerRecommendationService"]
