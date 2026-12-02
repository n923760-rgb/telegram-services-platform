"""Explicit registry of reviewed skills; no discovery from requests or external sources."""

from types import MappingProxyType

from app.skills.presentation import PresentationPlanningSkill

PRESENTATION_PLANNING = PresentationPlanningSkill()
SKILLS = MappingProxyType({PRESENTATION_PLANNING.skill_id: PRESENTATION_PLANNING})
