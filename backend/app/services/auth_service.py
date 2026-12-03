from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.logging_config import get_logger
from app.core.security import (
    ACCESS_TOKEN_TYPE,
    REFRESH_TOKEN_TYPE,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import AuthSession, LoginRequest, RegisterRequest, TokenPair
from app.schemas.user import UserPublic

logger = get_logger("auth")


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalars(select(User).where(User.email == email.lower())).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def register_user(db: Session, payload: RegisterRequest) -> User:
    if get_user_by_email(db, payload.email):
        raise ConflictError("An account with this email address already exists.")

    user = User(
        name=payload.name,
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("user registered | user_id=%s", user.id)
    return user


def issue_token_pair(db: Session, user: User) -> TokenPair:
    access_token = create_access_token(user.id)
    refresh_token, jti, expires_at = create_refresh_token(user.id)

    db.add(RefreshToken(user_id=user.id, jti=jti, expires_at=expires_at))
    db.commit()

    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


def login_user(db: Session, payload: LoginRequest) -> AuthSession:
    user = get_user_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("The email address or password is incorrect.")

    tokens = issue_token_pair(db, user)
    logger.info("user logged in | user_id=%s", user.id)
    return AuthSession(user=UserPublic.model_validate(user), tokens=tokens)


def resolve_access_token(db: Session, token: str) -> User:
    payload = decode_token(token, ACCESS_TOKEN_TYPE)
    user = get_user_by_id(db, int(payload["sub"]))
    if user is None:
        raise AuthenticationError("The authenticated user no longer exists.")
    return user


def rotate_refresh_token(db: Session, token: str) -> AuthSession:
    payload = decode_token(token, REFRESH_TOKEN_TYPE)
    stored = db.scalars(select(RefreshToken).where(RefreshToken.jti == payload["jti"])).first()

    if stored is None or stored.revoked_at is not None:
        raise AuthenticationError("The refresh token is no longer valid.")

    user = get_user_by_id(db, int(payload["sub"]))
    if user is None:
        raise AuthenticationError("The authenticated user no longer exists.")

    stored.revoked_at = datetime.now(timezone.utc)
    db.add(stored)
    db.commit()

    tokens = issue_token_pair(db, user)
    return AuthSession(user=UserPublic.model_validate(user), tokens=tokens)


def logout_user(db: Session, user: User, refresh_token: str | None = None) -> None:
    if refresh_token:
        try:
            payload = decode_token(refresh_token, REFRESH_TOKEN_TYPE)
        except AuthenticationError:
            payload = None
        if payload is not None:
            db.execute(
                update(RefreshToken)
                .where(
                    RefreshToken.jti == payload["jti"],
                    RefreshToken.user_id == user.id,
                    RefreshToken.revoked_at.is_(None),
                )
                .values(revoked_at=datetime.now(timezone.utc))
            )
            db.commit()
            logger.info("refresh token revoked | user_id=%s", user.id)
            return

    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    db.commit()
    logger.info("all refresh tokens revoked | user_id=%s", user.id)


def search_users(db: Session, term: str | None, limit: int = 20) -> list[User]:
    statement = select(User).order_by(User.name.asc()).limit(limit)
    if term:
        pattern = f"%{term.strip().lower()}%"
        statement = (
            select(User)
            .where((User.email.ilike(pattern)) | (User.name.ilike(pattern)))
            .order_by(User.name.asc())
            .limit(limit)
        )
    return list(db.scalars(statement).all())
