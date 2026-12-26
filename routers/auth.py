import os
import uuid
import secrets
import hashlib
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from dependencies import get_user, required_roles

from database import get_db
from database_models import User, RefreshToken
from passwords import verify_password
from schemas.user_schema import LoginRequest, RefreshRequest


router = APIRouter(prefix="/auth", tags=["Authentication"])

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


@router.post("/login")
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == credentials.username).first()

    if user is None or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    now = datetime.now(timezone.utc)
    access_payload = {
        "sub": str(user.id),
        "role": user.role,
        "jti": str(uuid.uuid4()),
        "security_version": user.security_version,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }

    access_token = jwt.encode(
        access_payload, 
        SECRET_KEY, 
        algorithm=ALGORITHM
    )

    refresh_token = secrets.token_urlsafe(48)
    refresh_hash = hash_refresh_token(refresh_token)

    refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        expires_at=now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )

    try:
        db.add(refresh_record)
        db.commit()
        db.refresh(refresh_record)
    except Exception:
        db.rollback()
        raise


    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user_id": user.id,
        "username": user.username,
        "role": user.role,
    }

@router.post("/logout")
def logout(
    request: RefreshRequest,
    db: Session = Depends(get_db)
):
    refresh_hash = hash_refresh_token(request.refresh_token)

    record = db.query(RefreshToken).filter(
        RefreshToken.token_hash == refresh_hash
    ).first()

    if record is None:
        return {"message": "Logged out successfully"}

    record.revoked_at = datetime.now(timezone.utc)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {"message": "Logged out successfully"}


@router.post("/refresh")
def refresh_tokens(
    request: RefreshRequest,
    db: Session = Depends(get_db),
):
    refresh_hash = hash_refresh_token(request.refresh_token)

    record = db.query(RefreshToken).filter(
        RefreshToken.token_hash == refresh_hash
    ).first()

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    now = datetime.now(timezone.utc)

    if record.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked"
        )

    if record.expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired"
        )

    user = db.query(User).filter(
        User.id == record.user_id
    ).first()

    if user is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    record.revoked_at = now

    new_refresh_token = secrets.token_urlsafe(48)
    new_refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(new_refresh_token),
        expires_at=now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )

    access_payload = {
        "sub": str(user.id),
        "role": user.role,
        "jti": str(uuid.uuid4()),
        "security_version": user.security_version,
        "iat": now, 
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }

    access_token = jwt.encode(
        access_payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    db.add(new_refresh_record)
    try:
        db.commit()
        db.refresh(new_refresh_record)
    except Exception:
        db.rollback()
        raise

    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }

@router.delete("/maintenance/refresh-tokens")
def cleanup_refresh_tokens(
    db: Session = Depends(get_db),
    current_user: User = Depends(required_roles("admin")),
):
    cutoff = datetime.now(timezone.utc)

    deleted = (
        db.query(RefreshToken)
        .filter(RefreshToken.expires_at <= cutoff)
        .delete(synchronize_session=False)
    )

    revoked_deleted = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.revoked_at.isnot(None),
        )
        .delete(synchronize_session=False)
    )

    db.commit()
    return {"deleted": deleted + revoked_deleted}

@router.post("/logout-all")
def logout_all(
    current_user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc)

    db.query(RefreshToken).filter(
        RefreshToken.user_id == current_user.id,
        RefreshToken.revoked_at.is_(None)
    ).update(
        {"revoked_at": now},
        synchronize_session=False,
    )

    current_user.security_version += 1
    record = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == refresh_hash)
        .with_for_update()
        .first()
    )
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {"message": "All sessions logged out"}