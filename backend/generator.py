import os
import json
import logging
from google.genai import Client, types
from dotenv import load_dotenv
from pydantic_core import ValidationError
from pydantic import BaseModel
from .schemas import CareerRoadmap, CareerContext
from . import model_health
from .models_config import build_model_chain
from .prompts import SYSTEM_INSTRUCTION, EXTRACTION_INSTRUCTION

logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv()
gemini_api_key = os.getenv('GEMINI_API_KEY')

# Quota/limit errors: the model's free allowance is used up.
_QUOTA_MARKERS = ("429", "resource_exhausted", "quota")

# Errors that mean "this model can't serve the request right now": move on to the next model.
_SWITCH_MODEL_MARKERS = (
    "429", "resource_exhausted", "quota", "404", "not found", "503", "overloaded", "unavailable",
    "timed out", "timeout", "deadline",  # a call that hangs counts as "can't serve now"
)

# Per-call time limits in seconds. Measured normal times are 1-5 s (pass 1) and 6-11 s (pass 2); the
# 3.1-flash-lite spikes were 44-192 s. Override with env vars if Gemini is slower for you.
EXTRACT_TIMEOUT_S = float(os.getenv("GEMINI_EXTRACT_TIMEOUT_S", "25"))
ROADMAP_TIMEOUT_S = float(os.getenv("GEMINI_ROADMAP_TIMEOUT_S", "50"))


class ModelSession:
    """Tracks which model serves one user request across both AI passes.

    The user's pick is tried first.
      * If that model is already out of quota when the request *starts*, nothing is switched: the user
        picked a model that cannot serve them, so the API asks them to choose another one
        (`requested_limit_reached`).
      * If the limit is hit *during* the request (after the model has already answered once), the
        session moves on to the next model and stays there, so the remaining pass continues on a model
        that works. `switched` / `exhausted` let the API tell the user at the very end.
    """

    def __init__(self, requested: str | None = None):
        self.chain = build_model_chain(requested)
        self.requested = self.chain[0]
        self.index = 0
        self.exhausted = False
        self.has_responded = False          # the current request has already been answered by a model
        self.requested_limit_reached = False  # the picked model was out of quota before anything started

    @property
    def current(self) -> str:
        return self.chain[self.index]

    @property
    def switched(self) -> bool:
        return self.index > 0

    def advance(self) -> bool:
        """Move to the next model. Returns False when there is none left."""
        following = range(self.index + 1, len(self.chain))
        if not following:
            self.exhausted = True
            return False
        # Prefer the next model that has not just failed; if they all have, still try the next one.
        self.index = next((i for i in following if model_health.is_available(self.chain[i])), following[0])
        return True


def _gemini_generate_with_retry(system_instruction: str, prompt_contents: str, response_schema: type[BaseModel], retries: int = 3, session: ModelSession | None = None, timeout_s: float = ROADMAP_TIMEOUT_S):
    """Unified handler for Gemini AI generation with retries, a per-call time limit and automatic model fallback."""
    session = session or ModelSession()
    if not gemini_api_key:
        logger.error("Environment configuration error: Missing GEMINI_API_KEY.")
        return None

    attempt = 0
    while attempt < retries:
        if not session.has_responded and not session.switched:
            # Learned from an earlier request: the picked model failed a moment ago.
            reason = model_health.cooldown_reason(session.current)
            if reason == "quota":
                session.requested_limit_reached = True
                logger.info(f"Picked model {session.current} is known to be at its limit; not calling it.")
                return None
            if reason == "unavailable" and session.advance():
                logger.info(f"Picked model {session.requested} is unavailable; starting on {session.current}.")
        try:
            # timeout is per HTTP call (milliseconds); the SDK's own 5x retry is off so that one slow
            # call cannot multiply the wait. Our loop below handles retry and model switching.
            http_options = types.HttpOptions(
                timeout=int(timeout_s * 1000),
                retry_options=types.HttpRetryOptions(attempts=1),
            )
            with Client(api_key=gemini_api_key, http_options=http_options) as client:
                response = client.models.generate_content(
                    model=session.current,
                    config={
                        "system_instruction": system_instruction,
                        "response_mime_type": "application/json",
                        "response_schema": response_schema,
                    },
                    contents=prompt_contents
                )
                session.has_responded = True
                return response_schema.model_validate_json(response.text)

        except (ValidationError, json.JSONDecodeError) as e:
            attempt += 1
            logger.warning(f"AI Schema/JSON Error. Retrying... (Attempt {attempt}/{retries}). Exception: {e}")
            if attempt >= retries:
                logger.error("Max retries reached. The AI is struggling with this specific input structure.")
                return None

        except Exception as e:
            error_str = str(e).lower()
            if any(k in error_str for k in _QUOTA_MARKERS):
                model_health.mark_quota_exhausted(session.current)
            elif any(k in error_str for k in _SWITCH_MODEL_MARKERS):
                model_health.mark_unavailable(session.current)
            if (
                any(k in error_str for k in _QUOTA_MARKERS)
                and not session.has_responded
                and not session.switched
            ):
                # The picked model is already at its limit before we started: don't silently use another.
                session.requested_limit_reached = True
                logger.warning(f"Picked model {session.current} is at its limit before the request started.")
                return None
            if any(k in error_str for k in _SWITCH_MODEL_MARKERS):
                previous = session.current
                if session.advance():
                    logger.warning(f"Model {previous} unavailable ({str(e)[:80]}). Switching to {session.current}.")
                    continue
                logger.error(f"All Gemini models are out of quota or unavailable: {e}")
                return None
            if "400" in error_str or "api key not valid" in error_str:
                attempt += 1
                logger.warning(f"API Key Error (400). Retrying... (Attempt {attempt}/{retries})")
            else:
                logger.error(f"Unexpected AI Client Error: {e}")
                return None

    logger.error("Max retries reached. Please try again later.")
    return None


def weave_from_prompt(user_prompt: str, session: ModelSession | None = None) -> CareerContext | None:
    """Extracts structured identity, skills, and goals from free-form user text."""
    return _gemini_generate_with_retry(
        system_instruction=EXTRACTION_INSTRUCTION,
        prompt_contents=user_prompt,
        response_schema=CareerContext,
        session=session,
        timeout_s=EXTRACT_TIMEOUT_S,
    )


def generate_roadmap(brief: CareerContext, session: ModelSession | None = None) -> CareerRoadmap | None:
    """Calculates a skills gap mapping based on a CareerContext briefing."""
    prompt = f"""
    You are designing a professional path for the following subject:

        - **Subject Name**: {brief.target_name}
        - **Educational Foundation**: {brief.target_degree}
        - **Current Technical Competencies**: {brief.current_skills}
        - **Aspirational Target Role**: {brief.target_role}

    TASK:
        Perform a Delta Analysis comparing the {brief.current_skills} against the {brief.target_role} industry requirements. Construct a week-by-week technical curriculum that bridges this gap with 100% focus on project-based deliverables.
    """
    return _gemini_generate_with_retry(
        system_instruction=SYSTEM_INSTRUCTION,
        prompt_contents=prompt,
        response_schema=CareerRoadmap,
        session=session,
    )