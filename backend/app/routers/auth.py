from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import AuthSession, LoginRequest, RefreshRequest, RegisterRequest
from app.schemas.common import ApiResponse, MessageData
from app.schemas.user import UserPublic, UserRead
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiResponse[UserRead],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> ApiResponse[UserRead]:
    user = auth_service.register_user(db, payload)
    return ApiResponse[UserRead](
        message="Registration completed successfully.", data=UserRead.model_validate(user)
    )


@router.post("/login", response_model=ApiResponse[AuthSession], summary="Log in and receive tokens")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> ApiResponse[AuthSession]:
    session = auth_service.login_user(db, payload)
    return ApiResponse[AuthSession](message="Login successful.", data=session)


@router.post(
    "/refresh",
    response_model=ApiResponse[AuthSession],
    summary="Exchange a refresh token for a new token pair",
)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> ApiResponse[AuthSession]:
    session = auth_service.rotate_refresh_token(db, payload.refresh_token)
    return ApiResponse[AuthSession](message="Token refreshed successfully.", data=session)


@router.post("/logout", response_model=ApiResponse[MessageData], summary="Log out the current user")
def logout(
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[MessageData]:
    auth_service.logout_user(db, current_user, payload.refresh_token if payload else None)
    return ApiResponse[MessageData](
        message="Logout successful.",
        data=MessageData(detail="Refresh tokens for this session have been revoked."),
    )


@router.get("/me", response_model=ApiResponse[UserRead], summary="Get the authenticated user")
def me(current_user: User = Depends(get_current_user)) -> ApiResponse[UserRead]:
    return ApiResponse[UserRead](
        message="Current user retrieved successfully.", data=UserRead.model_validate(current_user)
    )


@router.get(
    "/users",
    response_model=ApiResponse[list[UserPublic]],
    summary="Search registered users to add as project members",
)
def list_users(
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[list[UserPublic]]:
    users = auth_service.search_users(db, search)
    return ApiResponse[list[UserPublic]](
        message="Users retrieved successfully.",
        data=[UserPublic.model_validate(user) for user in users],
    )
