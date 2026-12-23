import os
from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from jwt import PyJWTError as JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv

from backend.database_manager import get_user_by_email

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY or len(SECRET_KEY) < 16:
    raise RuntimeError(
        "SECRET_KEY environment variable is missing or too short (min 16 chars). "
        "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
    )
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = get_user_by_email(username)
    if user is None:
        raise credentials_exception
    return user


# ------------------------------------------
# "Tell us more" context token: lets the retry skip the first AI pass
# ------------------------------------------
CLARIFY_TOKEN_MINUTES = 30
_CLARIFY_FIELDS = ("target_name", "target_degree", "target_role", "current_skills")


def create_clarify_token(context: dict, user_id: int) -> str:
    """Sign what the first AI pass extracted, so the retry does not have to pay for it again."""
    claims = {k: str(context.get(k, ""))[:300] for k in _CLARIFY_FIELDS}
    claims.update({"typ": "clarify", "uid": user_id})
    return create_access_token(claims, expires_delta=timedelta(minutes=CLARIFY_TOKEN_MINUTES))


def read_clarify_token(token: str | None, user_id: int) -> dict | None:
    """The extracted fields, or None if the token is missing, expired, forged or someone else's."""
    if not token:
        return None
    try:
        claims = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if claims.get("typ") != "clarify" or claims.get("uid") != user_id:
        return None
    return {k: claims.get(k, "") for k in _CLARIFY_FIELDS}
