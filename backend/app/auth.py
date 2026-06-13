# backend/app/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import jwt, JWTError
import httpx
import logging
import os
import datetime

from app.database import get_db
from app.models import User

logger = logging.getLogger(__name__)

router = APIRouter()
security = HTTPBearer()

GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")
JWT_SECRET = os.getenv("JWT_SECRET")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
ALGORITHM = "HS256"
TOKEN_EXPIRE_DAYS = 7


def create_jwt(github_id: str) -> str:
    expire = datetime.datetime.utcnow() + datetime.timedelta(days=TOKEN_EXPIRE_DAYS)
    return jwt.encode(
        {"sub": github_id, "exp": expire},
        JWT_SECRET,
        algorithm=ALGORITHM
    )


def decode_jwt(token: str) -> str:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    github_id = decode_jwt(credentials.credentials)
    if not github_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).filter_by(github_id=github_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


@router.get("/auth/login")
def github_login():
    """Redirect user to GitHub OAuth"""
    if not GITHUB_CLIENT_ID:
        logger.error("GITHUB_CLIENT_ID is not set in the environment")
        raise HTTPException(status_code=500, detail="OAuth client_id is not configured")
    return RedirectResponse(
        f"https://github.com/login/oauth/authorize"
        f"?client_id={GITHUB_CLIENT_ID}&scope=repo,read:user"
    )


@router.get("/auth/callback")
async def github_callback(code: str, db: Session = Depends(get_db)):
    """Exchange OAuth code for GitHub token, upsert user, return JWT"""
    if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET:
        logger.error(
            "GitHub OAuth env vars missing: client_id_set=%s client_secret_set=%s",
            bool(GITHUB_CLIENT_ID), bool(GITHUB_CLIENT_SECRET),
        )
        raise HTTPException(status_code=500, detail="OAuth credentials not configured")

    # Step 1: Exchange code for access token
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            token_res = await client.post(
                "https://github.com/login/oauth/access_token",
                json={
                    "client_id": GITHUB_CLIENT_ID,
                    "client_secret": GITHUB_CLIENT_SECRET,
                    "code": code,
                },
                headers={"Accept": "application/json"},
            )
    except httpx.HTTPError as exc:
        logger.exception("HTTP error while calling GitHub token endpoint")
        raise HTTPException(status_code=502, detail=f"Cannot reach GitHub: {exc}")

    logger.info(
        "GitHub token exchange responded status=%s content-type=%s",
        token_res.status_code,
        token_res.headers.get("content-type"),
    )

    try:
        token_data = token_res.json()
    except ValueError:
        logger.error(
            "GitHub token endpoint returned non-JSON. status=%s body=%r",
            token_res.status_code, token_res.text[:500],
        )
        raise HTTPException(status_code=502, detail="GitHub returned a non-JSON response")

    access_token = token_data.get("access_token")
    if not access_token:
        # GitHub returns 200 with an error payload, e.g.:
        #   {"error": "bad_verification_code", "error_description": "...", ...}
        logger.error(
            "GitHub OAuth token exchange failed. status=%s payload=%s "
            "client_id_len=%s secret_len=%s",
            token_res.status_code,
            token_data,
            len(GITHUB_CLIENT_ID or ""),
            len(GITHUB_CLIENT_SECRET or ""),
        )
        raise HTTPException(
            status_code=400,
            detail={
                "message": "GitHub OAuth failed",
                "github_error": token_data.get("error"),
                "github_error_description": token_data.get("error_description"),
            },
        )

    # Step 2: Fetch GitHub user profile
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            user_res = await client.get(
                "https://api.github.com/user",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json",
                },
            )
    except httpx.HTTPError as exc:
        logger.exception("HTTP error while calling GitHub user endpoint")
        raise HTTPException(status_code=502, detail=f"Cannot reach GitHub: {exc}")

    if user_res.status_code != 200:
        logger.error(
            "GitHub /user returned %s: %r",
            user_res.status_code, user_res.text[:500],
        )
        raise HTTPException(status_code=502, detail="Failed to fetch GitHub user")

    gh_user = user_res.json()

    # Step 3: Upsert user in DB
    user = db.query(User).filter_by(github_id=str(gh_user["id"])).first()
    if not user:
        user = User(
            github_id=str(gh_user["id"]),
            username=gh_user["login"],
            avatar_url=gh_user.get("avatar_url"),
            access_token=access_token
        )
        db.add(user)
    else:
        user.access_token = access_token
        user.avatar_url = gh_user.get("avatar_url")
    db.commit()

    # Step 4: Issue JWT and redirect to frontend
    token = create_jwt(user.github_id)
    logger.info(
        "OAuth login successful for github_id=%s, redirecting to %s",
        user.github_id, FRONTEND_URL,
    )
    return RedirectResponse(f"{FRONTEND_URL}?token={token}")


@router.get("/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    """Return current user profile"""
    return {
        "github_id": current_user.github_id,
        "username": current_user.username,
        "avatar_url": current_user.avatar_url
    }
