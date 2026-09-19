"""Authentication: PBKDF2 password hashing + JWT tokens."""
import datetime
import hashlib
import os
import secrets

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

import models
from database import get_db

_DEV_SECRET = "dev-secret-change-in-production"


def get_secret_key() -> str:
    """Require SECRET_KEY outside local use; never silently ship the dev default."""
    key = (os.getenv("SECRET_KEY") or "").strip()
    env = (os.getenv("ENV") or os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
    app_url = (os.getenv("APP_URL") or "").strip().lower()
    production_like = env in ("prod", "production") or (
        bool(app_url) and "localhost" not in app_url and "127.0.0.1" not in app_url
    )
    if key:
        if key == _DEV_SECRET and production_like:
            raise RuntimeError(
                "SECRET_KEY is the insecure development default. "
                "Set a strong SECRET_KEY in the environment before running outside local development."
            )
        return key
    if production_like:
        raise RuntimeError(
            "SECRET_KEY is not set. Set SECRET_KEY in the environment before running outside local development."
        )
    return _DEV_SECRET


SECRET_KEY = get_secret_key()
TOKEN_HOURS = 12
_ITERATIONS = 200_000

bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITERATIONS).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$")
    except ValueError:
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITERATIONS).hex()
    return secrets.compare_digest(check, digest)


def create_token(user_id: int, email: str) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=TOKEN_HOURS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> models.User:
    if creds is None:
        raise HTTPException(401, "Not authenticated")
    try:
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Session expired — please log in again")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")
    user = db.get(models.User, int(payload["sub"]))
    if not user:
        raise HTTPException(401, "User no longer exists")
    return user
