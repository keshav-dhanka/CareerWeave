import re
import logging
from fastapi import HTTPException, status
from backend.schemas import CareerContext, CareerRoadmap

logger = logging.getLogger(__name__)

def clean_text(text: str) -> str:
    """Clean up text from potential LLM artifacts like markdown or extra quotes."""
    if not text:
        return ""
    # Remove markdown code blocks if any
    text = re.sub(r'```[a-zA-Z]*\n', '', text)
    text = re.sub(r'```', '', text)
    # Remove leading/trailing quotes and spaces
    return text.strip(' "\'')

def apply_user_details(context: CareerContext, details) -> CareerContext:
    """Merge what the user typed into the "tell us more" dialog into the extracted context.

    Dialog answers never go through the AI again: they are plain data that fills the gaps. A role the
    user typed only replaces a missing one, and picked skills are added to any the AI already found.
    """
    if details is None:
        return context
    if details.target_role and context.target_role.strip().lower() in INVALID_ROLES:
        context.target_role = details.target_role
    if details.skills:
        existing = [s.strip() for s in context.current_skills.split(",") if s.strip() and s.strip().lower() not in EMPTY_SKILLS]
        known = {s.lower() for s in existing}
        context.current_skills = ", ".join(existing + [s for s in details.skills if s.lower() not in known])
    if details.education:
        context.target_degree = details.education
    return context


class NeedsMoreInfo(Exception):
    """Raised when the user's prompt lacks details we need; the API turns it into a dialog request."""

    def __init__(self, missing: list[str], context: CareerContext):
        super().__init__(f"Missing: {', '.join(missing)}")
        self.missing = missing
        self.context = context


INVALID_ROLES = ("not provided", "unknown", "n/a", "none", "")
EMPTY_SKILLS = ("none", "not provided", "unknown", "n/a", "")


def _clean_suggestions(context: CareerContext) -> list[str]:
    known = {s.strip().lower() for s in context.current_skills.split(",")}
    seen, result = set(), []
    for raw in context.suggested_skills:
        skill = clean_text(raw)[:60]
        key = skill.lower()
        if skill and key not in seen and key not in known:
            seen.add(key)
            result.append(skill)
    return result[:14]


def validate_and_structure_context(context: CareerContext, current_user: dict, allow_fallbacks: bool = False) -> CareerContext:
    """
    Validates and structures the extracted context before passing it to the Roadmap Generator.
    Ensures that the LLM output is structurally sound, logically correct, and sanitized.

    When important details are missing (no target role, or no skills) and `allow_fallbacks` is False,
    raises NeedsMoreInfo so the UI can ask the user. After the user has answered (or skipped) the
    dialog, callers pass allow_fallbacks=True and gaps are filled with sensible defaults instead.
    """
    logger.info("Running Data Validation + Structuring Layer on extracted context.")

    # 1. Clean up strings
    context.target_name = clean_text(context.target_name)
    context.target_degree = clean_text(context.target_degree)
    context.target_role = clean_text(context.target_role)
    context.current_skills = clean_text(context.current_skills)

    # 2. Inject real user identity if AI defaulted to "Explorer" or left it blank
    if context.target_name.lower() in ["explorer", "unknown", "n/a", "not provided", ""]:
        logger.info(f"Using DB Fallback Name: {current_user['full_name']}")
        context.target_name = current_user['full_name']

    # 3. Work out what is missing
    empty_backgrounds = ["open background", "not provided", "unknown", "n/a", "none", ""]

    role_missing = context.target_role.lower() in INVALID_ROLES
    skills_missing = context.current_skills.lower() in EMPTY_SKILLS
    education_missing = context.target_degree.lower() in empty_backgrounds

    if not allow_fallbacks:
        missing = []
        if role_missing:
            missing.append("role")
        if skills_missing:
            missing.append("skills")
        if missing and education_missing:
            missing.append("education")  # only asked while the dialog is open anyway; it can be skipped
        if missing:
            context.suggested_skills = _clean_suggestions(context)
            raise NeedsMoreInfo(missing, context)
    elif role_missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="What's your dream role? Please specify a clear job title (e.g., Frontend Developer)!"
        )

    # Helpful fallbacks so the Roadmap AI still gets context when something was skipped
    if education_missing:
        context.target_degree = "Self-Taught / No formal background specified"

    if skills_missing:
        context.current_skills = "Beginner / No prior technical skills mentioned"

    # 5. Structure skills into a more uniform comma-separated list
    skills_list = [s.strip() for s in context.current_skills.split(',') if s.strip()]
    if skills_list:
        context.current_skills = ", ".join(skills_list)

    # 6. Normalize roles and degrees to title case for better prompting later
    context.target_role = context.target_role.title()
    
    return context

def format_roadmap_for_db(roadmap: CareerRoadmap) -> CareerRoadmap:
    """
    JSON Formatter & Final Validation Layer before persisting to the Database.
    Ensures that all roadmap nodes have correct structures, safe strings, and 
    logical week sequences.
    """
    logger.info("Running JSON Formatter & Final Validation on Roadmap.")
    
    roadmap.target_name = clean_text(roadmap.target_name)
    roadmap.career_goal = clean_text(roadmap.career_goal)
    roadmap.skill_gap_summary = clean_text(roadmap.skill_gap_summary)
    roadmap.feasibility_reasoning = clean_text(roadmap.feasibility_reasoning)
    
    # Fix week numbers sequentially just in case LLM skipped or duplicated weeks
    expected_week = 1
    for node in roadmap.curriculum:
        node.week_number = expected_week
        node.topic = clean_text(node.topic)
        node.key_objective = clean_text(node.key_objective)
        node.task = clean_text(node.task)
        
        # Ensure default values for UI safety
        if node.difficulty not in ["Beginner", "Intermediate", "Advanced"]:
            node.difficulty = "Intermediate"  # Safe default
            
        if node.estimated_hours <= 0:
            node.estimated_hours = 10  # Safe default assumption

        # Clean resources
        for res in node.resources:
            res.type = clean_text(res.type)
            res.title = clean_text(res.title)
            res.url_or_query = clean_text(res.url_or_query)

        expected_week += 1
    
    # Ensure total_weeks matches actual length
    roadmap.total_weeks = len(roadmap.curriculum)
    
    return roadmap


MAX_FIELD_LEN = 2000

def sanitize_client_roadmap(roadmap: CareerRoadmap) -> CareerRoadmap:
    """Clean and bound a roadmap that arrived from the client (e.g. saving a guest preview)."""
    roadmap.is_example = False
    roadmap.id = None
    for node in roadmap.curriculum:
        node.is_completed = False
        node.is_locked = False
        node.topic = node.topic[:255]
        node.key_objective = node.key_objective[:MAX_FIELD_LEN]
        node.task = node.task[:MAX_FIELD_LEN]
        node.tags = [t[:50] for t in node.tags[:20]]
        for res in node.resources:
            res.type = res.type[:100]
            res.title = res.title[:MAX_FIELD_LEN]
            res.url_or_query = res.url_or_query[:MAX_FIELD_LEN]
    roadmap.target_name = roadmap.target_name[:100]
    roadmap.target_degree = roadmap.target_degree[:150]
    roadmap.career_goal = roadmap.career_goal[:255]
    roadmap.current_skill_level = roadmap.current_skill_level[:100]
    roadmap.skill_gap_summary = roadmap.skill_gap_summary[:5000]
    roadmap.feasibility_reasoning = roadmap.feasibility_reasoning[:5000]
    return format_roadmap_for_db(roadmap)
