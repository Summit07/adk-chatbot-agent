from typing import Optional, Dict, Any, List
from fastapi import HTTPException, status

from app.core.database import user_db
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
)
from app.schemas.auth import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenResponse,
    UserResponse,
    UserStatusResponse,
    MessageResponse,
)


class AuthService:
    """Business logic for user registration, authentication, and session handling."""

    @staticmethod
    def register(request: UserRegisterRequest) -> MessageResponse:
        existing = user_db.get_by_username(request.username)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Username '{request.username}' already exists. Please choose a different one."
            )

        password_hash = get_password_hash(request.password)
        user_db.create(
            username=request.username,
            password_hash=password_hash,
            role=request.role.value
        )
        return MessageResponse(
            message=f"User '{request.username}' successfully registered as '{request.role.value}'.",
            status="created"
        )

    @staticmethod
    def login(username: str, password: str) -> TokenResponse:
        user = user_db.get_by_username(username)
        if not user or not verify_password(password, user.get("password", "")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user_db.set_login_status(username, True)

        token = create_access_token({
            "sub": user["username"],
            "uid": user["id"],
            "role": user["role"]
        })

        return TokenResponse(
            access_token=token,
            token_type="bearer",
            username=user["username"],
            role=user["role"]
        )

    @staticmethod
    def logout(username: str) -> MessageResponse:
        user = user_db.get_by_username(username)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User '{username}' not found."
            )

        user_db.set_login_status(username, False)
        return MessageResponse(
            message=f"User '{username}' logged out successfully.",
            status="logged_out"
        )

    @staticmethod
    def get_status(username: str) -> UserStatusResponse:
        user = user_db.get_by_username(username)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User '{username}' not found."
            )
        return UserStatusResponse(
            username=user["username"],
            logged_in=user.get("logged_in", False),
            role=user.get("role", "unknown")
        )

    @staticmethod
    def list_users() -> List[UserResponse]:
        raw_users = user_db.list_all()
        return [UserResponse(**u) for u in raw_users]


auth_service = AuthService()
