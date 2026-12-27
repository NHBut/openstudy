from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PasswordChange(BaseModel):
    old_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class LinkCheckOut(BaseModel):
    resource_id: int
    url: str
    reachable: bool
    status_code: int | None = None


def _validate_http_url(value: str) -> str:
    cleaned = value.strip()
    if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
        raise ValueError("URL phải bắt đầu bằng http:// hoặc https://")
    return cleaned


class ResourceCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=2000)
    subject: str = Field(min_length=2, max_length=80)
    grade_level: str = Field(min_length=2, max_length=60)
    resource_type: str = Field(min_length=2, max_length=40)
    url: str = Field(min_length=10, max_length=500)

    @field_validator("url")
    @classmethod
    def check_url(cls, value: str) -> str:
        return _validate_http_url(value)


class ResourceUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=2000)
    subject: str | None = Field(default=None, min_length=2, max_length=80)
    grade_level: str | None = Field(default=None, min_length=2, max_length=60)
    resource_type: str | None = Field(default=None, min_length=2, max_length=40)
    url: str | None = Field(default=None, min_length=10, max_length=500)

    @field_validator("url")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        return _validate_http_url(value) if value is not None else None


class ResourceOut(BaseModel):
    id: int
    title: str
    description: str
    subject: str
    grade_level: str
    resource_type: str
    url: str
    status: str
    author_id: int
    author_name: str
    vote_count: int
    user_voted: bool = False
    created_at: datetime
    updated_at: datetime


class ResourceListOut(BaseModel):
    items: list[ResourceOut]
    total: int
    limit: int
    offset: int


class VoteToggleOut(BaseModel):
    resource_id: int
    voted: bool
    vote_count: int


class ReportCreate(BaseModel):
    reason: str = Field(min_length=5, max_length=300)


class ReportOut(BaseModel):
    id: int
    resource_id: int
    resource_title: str
    resource_url: str
    resource_status: str
    reporter_id: int
    reporter_name: str
    reason: str
    status: str
    created_at: datetime


class ModerationAction(BaseModel):
    action: Literal["hide", "approve", "dismiss_report"]


class CommentCreate(BaseModel):
    content: str = Field(min_length=2, max_length=1000)


class CommentOut(BaseModel):
    id: int
    resource_id: int
    author_id: int
    author_name: str
    content: str
    created_at: datetime


class StatsOut(BaseModel):
    total_resources: int
    total_votes: int
    total_users: int
    total_comments: int
