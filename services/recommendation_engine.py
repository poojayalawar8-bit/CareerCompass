"""
Backwards-compatible wrapper.
Core logic refactored to services.career_service.
"""
from services.career_service import CareerService, RecommendationEngine

__all__ = ["CareerService", "RecommendationEngine"]
