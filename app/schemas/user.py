"""User schemas for request/response validation."""

from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    github_username: str = Field(..., min_length=1, max_length=39)
    email: str = Field(..., max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    user_id: int
    github_username: str
    email: str
    avatar_url: Optional[str] = None
    created_at: datetime
    subscription_tier: str = "free"

    class Config:
        from_attributes = True
