"""
Backwards-compatible wrapper.
Core logic refactored to services.learning_plan_service.
"""
from services.learning_plan_service import LearningPlanService, RoadmapGenerator

__all__ = ["LearningPlanService", "RoadmapGenerator"]
