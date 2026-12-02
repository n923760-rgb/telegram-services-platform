"""Explicit registry of reviewed skills; no discovery from requests or external sources."""

from types import MappingProxyType

from app.skills.presentation import PresentationPlanningSkill
from app.skills.presentation_design import PresentationDesignSkill

PRESENTATION_PLANNING = PresentationPlanningSkill()
PRESENTATION_DESIGN = PresentationDesignSkill()
SKILLS = MappingProxyType(
    {
        PRESENTATION_PLANNING.skill_id: PRESENTATION_PLANNING,
        PRESENTATION_DESIGN.skill_id: PRESENTATION_DESIGN,
    }
)
