from enum import Enum
from datetime import datetime
from typing import Optional, Union
from pydantic import BaseModel, Field


class RoleEnum(str, Enum):
    ENGINEERING = "engineering"
    MARKETING = "marketing"
    FINANCE = "finance"
    HR = "hr"
    EMPLOYEE = "employee"
    C_SUITE = "c-suite"


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, example="finance_analyst", description="Unique username")
    password: str = Field(..., min_length=4, max_length=100, example="SecurePass123", description="Password")
    role: RoleEnum = Field(..., example=RoleEnum.FINANCE, description="Assigned department role")


class UserLoginRequest(BaseModel):
    username: str = Field(..., example="finance_analyst", description="Registered username")
    password: str = Field(..., example="SecurePass123", description="User password")


class TokenResponse(BaseModel):
    access_token: str = Field(..., description="JWT Bearer access token")
    token_type: str = Field(default="bearer", description="Token type")
    username: str = Field(..., description="Username")
    role: str = Field(..., description="Assigned user role")


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    uid: Optional[str] = None
    role: Optional[str] = None
    exp: Optional[int] = None


class UserResponse(BaseModel):
    id: str = Field(..., description="Unique User UUID")
    username: str = Field(..., description="Username")
    role: str = Field(..., description="Department Role")
    logged_in: bool = Field(..., description="Whether user is currently logged in")
    created_at: Optional[Union[str, datetime]] = Field(None, description="Account creation timestamp")


class UserStatusResponse(BaseModel):
    username: str = Field(..., description="Username")
    logged_in: bool = Field(..., description="Current login status")
    role: str = Field(..., description="User role")


class LogoutRequest(BaseModel):
    username: Optional[str] = Field(None, description="Username to log out (defaults to authenticated user)")


class MessageResponse(BaseModel):
    message: str = Field(..., description="Response message")
    status: str = Field(default="success", description="Status code string")
