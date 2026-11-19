from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Request

from app.schemas.auth import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenResponse,
    UserResponse,
    UserStatusResponse,
    MessageResponse,
    LogoutRequest,
    RoleEnum,
)
from app.services.auth_service import auth_service
from app.api.deps import get_current_user, require_role

router = APIRouter(prefix="", tags=["Authentication & RBAC"])


@router.post(
    "/register",
    summary="Register a new user",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    description="Registers a new user with a specified username, password, and department role.",
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": UserRegisterRequest.model_json_schema()
                },
                "application/x-www-form-urlencoded": {
                    "schema": UserRegisterRequest.model_json_schema()
                }
            },
            "required": True
        }
    }
)
async def register(request: Request):
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            data = await request.json()
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON body: {e}")
    else:
        form = await request.form()
        data = dict(form)

    username = data.get("username")
    password = data.get("password")
    role = data.get("role")

    if not username or not password or not role:
        raise HTTPException(
            status_code=400,
            detail="Missing required fields: 'username', 'password', and 'role' are all required."
        )

    try:
        req_obj = UserRegisterRequest(
            username=str(username).strip(),
            password=str(password),
            role=RoleEnum(str(role).lower().strip())
        )
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid role '{role}'. Valid roles are: {[r.value for r in RoleEnum]}"
        )

    return auth_service.register(req_obj)


@router.post(
    "/login",
    summary="Login user and obtain JWT token",
    response_model=TokenResponse,
    description="""
Authenticates credentials and returns a JWT access token containing identity and role.
Supports both **OAuth2 password form** (used by the Swagger UI **Authorize 🔓** button)
and standard **JSON body**.
""",
    openapi_extra={
        "requestBody": {
            "content": {
                "application/x-www-form-urlencoded": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "username": {
                                "type": "string",
                                "example": "admin",
                                "description": "Username (demo accounts: admin, finance_user, hr_user, eng_user, mkt_user, emp_user)"
                            },
                            "password": {
                                "type": "string",
                                "example": "password123",
                                "description": "Password (demo password: password123)"
                            }
                        },
                        "required": ["username", "password"]
                    }
                },
                "application/json": {
                    "schema": UserLoginRequest.model_json_schema()
                }
            },
            "required": True
        }
    }
)
async def login(request: Request):
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            data = await request.json()
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON payload: {e}")
    else:
        form = await request.form()
        data = dict(form)

    uname = data.get("username")
    pword = data.get("password")

    if not uname or not pword:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both 'username' and 'password' are required for authentication."
        )

    return auth_service.login(username=str(uname).strip(), password=str(pword))


@router.post(
    "/logout",
    summary="Logout user",
    response_model=MessageResponse,
    description="Marks the user session as inactive in the database.",
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": LogoutRequest.model_json_schema()
                },
                "application/x-www-form-urlencoded": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "username": {"type": "string", "example": "admin"}
                        },
                        "required": ["username"]
                    }
                }
            },
            "required": False
        }
    }
)
async def logout(request: Request):
    content_type = request.headers.get("content-type", "")
    uname = None
    if "application/json" in content_type:
        try:
            data = await request.json()
            uname = data.get("username")
        except Exception:
            pass
    else:
        try:
            form = await request.form()
            uname = form.get("username")
        except Exception:
            pass

    if not uname:
        uname = request.query_params.get("username")

    if not uname:
        raise HTTPException(
            status_code=400,
            detail="Username must be provided via body or query parameter to log out."
        )

    return auth_service.logout(username=str(uname).strip())


@router.get(
    "/get_user_status",
    summary="Get user status",
    response_model=UserStatusResponse,
    description="Queries whether a user is currently logged in and their assigned role."
)
def get_user_status(username: str):
    return auth_service.get_status(username=username)


@router.get(
    "/me",
    summary="Get current logged in user profile",
    response_model=UserResponse,
    description="Returns profile of the user authenticated by the Bearer token."
)
def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"],
        username=current_user["username"],
        role=current_user["role"],
        logged_in=current_user.get("logged_in", True),
        created_at=current_user.get("created_at")
    )


@router.get(
    "/protected",
    summary="Protected test route",
    description="Validates Bearer token authentication and returns user identity and role."
)
def protected_route(current_user: Dict[str, Any] = Depends(get_current_user)):
    return {
        "message": f"Hello {current_user['username']}! You are logged in as {current_user['role']}.",
        "framework": "Google Agent Development Kit (ADK)",
        "user": {
            "id": current_user["id"],
            "username": current_user["username"],
            "role": current_user["role"],
        }
    }


@router.get(
    "/users",
    summary="List all registered accounts",
    response_model=List[UserResponse],
    description="Lists all users in the system (accessible by C-Suite or authenticated users)."
)
def list_users(current_user: Dict[str, Any] = Depends(require_role(["c-suite"]))):
    return auth_service.list_users()
