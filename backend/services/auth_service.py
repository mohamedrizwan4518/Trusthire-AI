from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

import bcrypt
import jwt
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.models.tables import RevokedToken, User

# L1 in-memory cache paired with persistent DB RevokedTokens table
_REVOKED_JTIS: set[str] = set()


def mask_email(email: Optional[str]) -> Optional[str]:
    """Redact local-part characters of an email address for non-detail views and exports."""
    if not email or "@" not in email:
        return email
    local, domain = email.split("@", 1)
    if len(local) <= 1:
        masked_local = "*"
    elif len(local) == 2:
        masked_local = local[0] + "*"
    else:
        masked_local = local[:2] + "*" * min(4, len(local) - 2)
    return f"{masked_local}@{domain}"


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except ValueError:
        return False


def create_access_token(user: User) -> tuple[str, int]:
    settings = get_settings()
    expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(minutes=expire_minutes),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return token, expire_minutes


def is_token_revoked(jti: str, db: Optional[Session] = None) -> bool:
    if jti in _REVOKED_JTIS:
        return True
    if db is not None:
        exists = db.query(RevokedToken.id).filter(RevokedToken.jti == jti).first()
        if exists is not None:
            _REVOKED_JTIS.add(jti)
            return True
    return False


def decode_access_token(token: str, db: Optional[Session] = None) -> Optional[dict]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        jti = payload.get("jti")
        if jti and is_token_revoked(jti, db=db):
            return None
        return payload
    except jwt.PyJWTError:
        return None


def revoke_token(token: str, db: Optional[Session] = None) -> None:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"verify_exp": False},
        )
        jti = payload.get("jti")
        if jti:
            _REVOKED_JTIS.add(jti)
            if db is not None:
                existing = db.query(RevokedToken).filter(RevokedToken.jti == jti).first()
                if not existing:
                    exp_ts = payload.get("exp")
                    expires_at = (
                        datetime.fromtimestamp(exp_ts, tz=timezone.utc)
                        if isinstance(exp_ts, (int, float))
                        else None
                    )
                    db.add(RevokedToken(jti=jti, expires_at=expires_at))
                    db.commit()
    except jwt.PyJWTError:
        pass


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email.lower().strip()).first()


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    user = get_user_by_email(db, email)
    if not user or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
