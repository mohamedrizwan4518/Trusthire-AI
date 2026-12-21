from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from backend.api.deps import bearer_scheme, get_current_user, require_admin
from backend.config import get_settings
from backend.database.session import get_db
from backend.models.tables import AuditLog, User
from backend.schemas.auth import (
    RoleUpdateRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from backend.services.audit_service import record_audit_log
from backend.services.auth_service import (
    authenticate_user,
    create_access_token,
    get_user_by_email,
    hash_password,
    revoke_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    normalized_email = payload.email.lower().strip()
    if get_user_by_email(db, normalized_email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    requested_role = payload.role
    if requested_role == "admin":
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if existing_admin is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin self-registration is disabled once an administrator exists.",
            )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=requested_role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    record_audit_log(
        db,
        user_id=user.id,
        action="user.register",
        resource_type="User",
        resource_id=user.id,
        ip_address=request.client.host if request.client else None,
        metadata={"role": user.role},
    )
    return user


@router.post("/login", response_model=TokenResponse)
def login_user(
    payload: UserLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    user = authenticate_user(db, payload.email, payload.password)
    if not user:
        record_audit_log(
            db,
            user_id=None,
            action="user.login_failed",
            resource_type="User",
            ip_address=request.client.host if request.client else None,
            metadata={"email": payload.email.lower().strip()},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token, expires_in = create_access_token(user)
    record_audit_log(
        db,
        user_id=user.id,
        action="user.login",
        resource_type="User",
        resource_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post("/demo-session", response_model=TokenResponse)
def start_demo_session(
    request: Request,
    db: Session = Depends(get_db),
):
    """Create or reuse the demo recruiter account only when demo mode is enabled outside production."""
    settings = get_settings()
    if not settings.is_demo_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo session access is disabled in production.",
        )
    demo_email = "demo.recruiter@trusthire.ai"
    user = get_user_by_email(db, demo_email)
    if not user:
        user = User(
            email=demo_email,
            full_name="Demo Recruiter",
            password_hash=hash_password("DemoTrustHire2026!"),
            role="recruiter",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    token, expires_in = create_access_token(user)
    record_audit_log(
        db,
        user_id=user.id,
        action="user.demo_session",
        resource_type="User",
        resource_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout")
def logout_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if credentials and credentials.credentials:
        revoke_token(credentials.credentials, db=db)

    record_audit_log(
        db,
        user_id=current_user.id,
        action="user.logout",
        resource_type="User",
        resource_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    return {"status": "logged_out"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/users", response_model=List[UserResponse])
def list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(User).order_by(User.id.asc()).all()


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user_role(
    user_id: int,
    payload: RoleUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active
    db.commit()
    db.refresh(target)

    record_audit_log(
        db,
        user_id=admin.id,
        action="user.role_updated",
        resource_type="User",
        resource_id=target.id,
        ip_address=request.client.host if request.client else None,
        metadata={"new_role": target.role, "is_active": target.is_active},
    )
    return target


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 50,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .limit(min(limit, 200))
        .all()
    )
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "ip_address": log.ip_address,
            "metadata": log.metadata_json,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]
