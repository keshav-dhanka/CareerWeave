import logging
import os

from fastapi import FastAPI, Depends, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

# Local imports
from backend import database_manager as db
from backend import schemas
from backend import generator
from backend import validator
from backend import model_health
from backend.models_config import MODEL_CATALOG, MODELS, is_allowed_model
from backend import rate_budget
from backend.schemas import CareerContext
from backend.security import create_access_token, create_clarify_token, get_current_user, read_clarify_token

logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Career Weave API")

# ------------------------------------------
# CORS: only the configured frontend origins may call this API.
# Set ALLOWED_ORIGINS to a comma-separated list, e.g. "https://careerweave.vercel.app".
# ------------------------------------------
DEFAULT_DEV_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
ALLOWED_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv("ALLOWED_ORIGINS", DEFAULT_DEV_ORIGINS).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,  # auth uses a Bearer header, not cookies
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Model-Requested", "X-Model-Used", "X-Error-Code"],  # lets the frontend tell users about a model switch
)

# ------------------------------------------
# Rate limiting (per client IP, in memory; run uvicorn with --proxy-headers behind Render)
# ------------------------------------------
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Return the standard `detail` field so the frontend can show a readable message."""
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": f"Too many requests ({exc.detail}). Please wait a little while and try again."},
        headers={"Retry-After": "60"},
    )


app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

def _set_model_headers(response: Response, session: generator.ModelSession) -> None:
    response.headers["X-Model-Requested"] = session.requested
    response.headers["X-Model-Used"] = session.current


def _ai_failure(session: generator.ModelSession, default_detail: str) -> HTTPException:
    if session.requested_limit_reached:
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="The selected model is at its limit. Try another model.",
            headers={"X-Error-Code": "model_limit_reached"},
        )
    if session.exhausted:
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Every AI model has reached its free limit for now. Please try again in a little while.",
        )
    return HTTPException(status_code=500, detail=default_detail)


def _extract_context(payload: schemas.ChatRequest, session: generator.ModelSession, user: dict):
    """Passes 1+2: get the briefing (AI extraction, or the signed copy from the dialog round-trip),
    merge the dialog's answers, and ask the user for what is still missing."""
    extracted = read_clarify_token(payload.context_token, user["id"])
    if extracted is not None:
        raw_context = CareerContext(**extracted)  # the first AI pass was already paid for
    else:
        raw_context = generator.weave_from_prompt(payload.user_prompt, session=session)
        if not raw_context:
            raise _ai_failure(session, "AI Extraction Failed. Please try again.")
    validator.apply_user_details(raw_context, payload.details)
    try:
        return validator.validate_and_structure_context(raw_context, user, allow_fallbacks=payload.details is not None)
    except validator.NeedsMoreInfo as info:
        ctx = info.context
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "needs_more_info",
                "message": "Tell us a little more so we can tailor your roadmap.",
                "missing": info.missing,
                "target_role": None if "role" in info.missing else ctx.target_role,
                "suggested_skills": ctx.suggested_skills,
                "context_token": create_clarify_token(ctx.model_dump(), user["id"]),
            },
        )


def _require_allowed_model(model: str | None) -> None:
    if not is_allowed_model(model):
        raise HTTPException(status_code=422, detail="Unsupported AI model selected.")


MAX_CURRICULUM_WEEKS = 60
MAX_RESOURCES_PER_WEEK = 25


@app.get("/", include_in_schema=False)
def root():
    return {"status": "Online", "message": "Career Weave API is ready."}

@app.get("/api/health")
def health():
    return {
        "status": "Online",
        "message": "Career Weave API is ready."
    }


# ==========================================
# AUTHENTICATION ROUTES
# ==========================================

@app.post("/signup", response_model=dict)
@limiter.limit("5/minute")
def signup(request: Request, user_data: schemas.UserSignup):
    """Register a new user and return an auto-login JWT token."""
    user_id = db.create_user(user_data.full_name, user_data.email, user_data.password)
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered or invalid data."
        )
    
    # Auto-login the user after signup by returning a valid token
    access_token = create_access_token(data={"sub": user_data.email})
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/login", response_model=dict)
@limiter.limit("10/minute")
def login_for_access_token(request: Request, form_data: OAuth2PasswordRequestForm = Depends()):
    """OAuth2 compatible login endpoint. Returns JWT token."""
    user = db.get_user_by_email(form_data.username) # form_data.username acts as the email
    
    # One generic message for both cases so attackers can't discover which emails are registered.
    if not user or not db.verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    db.update_user_last_visit(user["id"])
    
    # NEW: Cleanup unfeasible roadmaps older than 72 hours on login
    deleted_expired = db.cleanup_expired_unfeasible_roadmaps(user["id"])
    
    access_token = create_access_token(data={"sub": user["email"]})
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "deleted_expired": deleted_expired
    }


# ==========================================
# ROADMAP GENERATION & HISTORY
# ==========================================

@app.exception_handler(db.DatabaseUnavailable)
async def database_unavailable_handler(request: Request, exc: db.DatabaseUnavailable):
    """A database outage is a 503, not a login problem."""
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "The database is temporarily unavailable. Please try again in a moment."},
        headers={"Retry-After": "10"},
    )


@app.get("/models")
def list_models():
    """The selectable AI models in priority order, and which ones recently hit their free limit."""
    cooling = model_health.unavailable_models()
    return [
        {"id": m, **MODEL_CATALOG[m], "default": i == 0, "available": m not in cooling}
        for i, m in enumerate(MODELS)
    ]


@app.post("/generate", response_model=schemas.CareerRoadmap)
@limiter.limit("90/hour")  # loose anti-spam cap on requests; the real per-roadmap budget is rate_budget
def generate_roadmap_endpoint(
    request: Request,
    response: Response,
    payload: schemas.ChatRequest, 
    current_user: dict = Depends(get_current_user)
):
    """
    Takes the user conversational prompt, extracts context, checks feasibility, and builds the roadmap.
    Persists data accurately strictly for the logged-in user.
    """
    _require_allowed_model(payload.model)
    session = generator.ModelSession(payload.model)
    logger.info(f"User {current_user['id']} requested roadmap generation.")
    
    # STEPS 1-2: Context weave (AI extraction) + validation, or ask the user for missing details
    context = _extract_context(payload, session, current_user)
    rate_budget.consume(request, "roadmap-user", "30/hour", key=f"user:{current_user['id']}")
         
    # STEP 3: Roadmap generate (with feasibility check)
    raw_roadmap = generator.generate_roadmap(context, session=session)
    if not raw_roadmap:
        raise _ai_failure(session, "AI Generation Failed. Please try again.")
    _set_model_headers(response, session)
        
    # STEP 4: JSON Formatter & Final Validation
    roadmap = validator.format_roadmap_for_db(raw_roadmap)
        
    # STEP 5: Store in DB
    roadmap_id = db.save_complete_roadmap(current_user["id"], roadmap)
    if not roadmap_id:
         raise HTTPException(status_code=500, detail="Failed to save generated roadmap to database.")

    # STEP 6: Logic for unfeasible roadmaps
    # (No longer scheduling deletion here; handled by cleanup on login)
    if not roadmap.is_feasible:
         logger.info(f"Unfeasible roadmap generated for user {current_user['id']}. Will persist for 72h.")

    # STEP 7: Return the full roadmap with the new ID
    roadmap.id = roadmap_id
    return roadmap


@app.post("/generate/preview", response_model=schemas.CareerRoadmap)
@limiter.limit("60/hour")  # loose anti-spam cap on requests; the real per-roadmap budget is rate_budget
def generate_roadmap_preview_endpoint(request: Request, response: Response, payload: schemas.ChatRequest):
    """
    Generate a roadmap for unauthenticated users (preview).
    Does not store anything in the database.
    """
    _require_allowed_model(payload.model)
    session = generator.ModelSession(payload.model)
    logger.info("Unauthenticated user requested roadmap generation (preview).")
    
    # Use a dummy user for the validation step
    dummy_user = {"id": 0, "full_name": "Guest", "email": "guest@careerweave.com"}
    context = _extract_context(payload, session, dummy_user)
    rate_budget.consume(request, "roadmap-guest", "15/hour")
         
    raw_roadmap = generator.generate_roadmap(context, session=session)
    if not raw_roadmap:
        raise _ai_failure(session, "AI Generation Failed. Please try again.")
    _set_model_headers(response, session)
        
    roadmap = validator.format_roadmap_for_db(raw_roadmap)
    
    # We do NOT save it to DB, just return the JSON.
    return roadmap

@app.post("/roadmap/save-preview", response_model=schemas.CareerRoadmap)
@limiter.limit("20/hour")
def save_preview_roadmap_endpoint(
    request: Request,
    roadmap_data: schemas.CareerRoadmap,
    current_user: dict = Depends(get_current_user)
):
    """
    Takes a previously generated preview roadmap JSON and saves it to the user's account.
    """
    logger.info(f"User {current_user['id']} is saving a preview roadmap.")

    # The body comes from the client, so bound its size and run the same cleaning as AI output.
    if len(roadmap_data.curriculum) > MAX_CURRICULUM_WEEKS or any(
        len(node.resources) > MAX_RESOURCES_PER_WEEK for node in roadmap_data.curriculum
    ):
        raise HTTPException(status_code=422, detail="Roadmap is too large to save.")
    roadmap_data = validator.sanitize_client_roadmap(roadmap_data)

    roadmap_id = db.save_complete_roadmap(current_user["id"], roadmap_data)
    if not roadmap_id:
        raise HTTPException(status_code=500, detail="Failed to save preview roadmap to database.")

    if not roadmap_data.is_feasible:
         logger.info(f"Unfeasible roadmap saved for user {current_user['id']}. Will persist for 72h.")

    roadmap_data.id = roadmap_id
    return roadmap_data



@app.get("/history")
def get_user_history(current_user: dict = Depends(get_current_user)):
    """Fetch all past generated roadmaps for the current user."""
    roadmaps = db.get_all_user_roadmaps(current_user["id"])
    return roadmaps


@app.get("/history/summary")
def get_history_summary(current_user: dict = Depends(get_current_user)):
    """Lightweight roadmap summary for dashboard Recent Weaves cards. Includes pre-calculated completion percentage."""
    roadmaps = db.get_roadmap_history_summary(current_user["id"])
    return roadmaps


@app.get("/me")
def get_current_user_profile(current_user: dict = Depends(get_current_user)):
    """Returns the authenticated user's public profile for dashboard personalization."""
    return {
        "id": current_user["id"],
        "full_name": current_user["full_name"],
        "email": current_user["email"],
    }

@app.patch("/me/profile")
def update_profile(request: schemas.ProfileUpdateRequest, current_user: dict = Depends(get_current_user)):
    """Update user's full name and email."""
    success = db.update_user_profile(current_user["id"], request.full_name, request.email)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to update profile. Email might already be in use.")
    
    # Generate new token with updated email (subject)
    access_token = create_access_token(data={"sub": request.email})
    return {"message": "Profile updated successfully.", "access_token": access_token}

@app.patch("/me/password")
def update_password(request: schemas.PasswordUpdateRequest, current_user: dict = Depends(get_current_user)):
    """Update user's password after verifying the current one."""
    if not db.verify_password(request.current_password, current_user["password_hash"]):
        raise HTTPException(status_code=400, detail="Incorrect current password.")
        
    success = db.update_user_password(current_user["id"], request.new_password)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update password.")
    return {"message": "Password updated successfully."}

@app.delete("/me")
def delete_account(request: schemas.DeleteAccountRequest, current_user: dict = Depends(get_current_user)):
    """Delete the user account."""
    if not db.verify_password(request.password, current_user["password_hash"]):
        raise HTTPException(status_code=400, detail="Incorrect password.")
        
    success = db.delete_user(current_user["id"])
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete account.")
    return {"message": "Account deleted successfully."}


@app.get("/roadmap/{roadmap_id}")
def get_specific_roadmap(roadmap_id: int, current_user: dict = Depends(get_current_user)):
    """Fetch a specific roadmap. Computes realtime locked/unlocked progress states."""
    roadmap = db.get_roadmap_with_progress(user_id=current_user["id"], roadmap_id=roadmap_id)
    if not roadmap:
        raise HTTPException(status_code=404, detail="Roadmap not found or you don't have access.")
    db.touch_roadmap_activity(roadmap_id, user_id=current_user["id"])
    roadmap["curriculum"] = roadmap.pop("milestones", [])
    return roadmap


@app.delete("/roadmap/{roadmap_id}")
def delete_roadmap_endpoint(roadmap_id: int, current_user: dict = Depends(get_current_user)):
    """Delete a roadmap from your history."""
    success = db.delete_roadmap(roadmap_id, user_id=current_user["id"])
    if not success:
        raise HTTPException(status_code=400, detail="Failed to delete roadmap.")
    return {"message": "Roadmap deleted successfully."}


@app.patch("/roadmap/{roadmap_id}/pin")
def pin_roadmap_endpoint(
    roadmap_id: int, 
    request: schemas.RoadmapPinRequest, 
    current_user: dict = Depends(get_current_user)
):
    """Pin or unpin a roadmap in the sidebar."""
    success = db.update_roadmap_pin(roadmap_id, current_user["id"], request.is_pinned)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to update roadmap pin status.")
    return {"message": "Roadmap pin status updated."}


@app.patch("/roadmap/{roadmap_id}/rename")
def rename_roadmap_endpoint(
    roadmap_id: int, 
    request: schemas.RoadmapRenameRequest, 
    current_user: dict = Depends(get_current_user)
):
    """Rename a roadmap's career goal."""
    success = db.rename_roadmap(roadmap_id, current_user["id"], request.new_name)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to rename roadmap.")
    return {"message": "Roadmap renamed successfully."}


# ==========================================
# PROGRESS SCORING
# ==========================================

@app.patch("/milestone/{milestone_id}")
def update_progress(
    milestone_id: int, 
    progress: schemas.MilestoneProgressRequest, 
    current_user: dict = Depends(get_current_user)
):
    """Mark a week as completed or uncompleted. Ensures user ownership to prevent tampering."""
    # We use the safe function we modified earlier to prevent IDOR!
    success = db.update_milestone_progress(
        milestone_id=milestone_id, 
        is_completed=progress.is_completed, 
        user_id=current_user["id"]
    )
    if not success:
        raise HTTPException(status_code=400, detail="Failed to update milestone. Check ownership.")
    return {"message": "Progress updated successfully."}


# Behind Render's proxy the real client IP arrives in X-Forwarded-For. Without this every visitor shares
# the proxy's IP and therefore one rate-limit bucket. Added last so it wraps everything else.
app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
