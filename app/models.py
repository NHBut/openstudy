from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Registered user with a role ('learner' or 'moderator')."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="learner", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    resources: Mapped[list["Resource"]] = relationship(back_populates="author")


class Resource(Base):
    """Open educational resource shared by the community."""

    __tablename__ = "resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    subject: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    grade_level: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    url: Mapped[str] = mapped_column(String(500), unique=True, index=True, nullable=False)
    search_text: Mapped[str] = mapped_column(Text, default="", index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="approved", index=True, nullable=False)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    author: Mapped[User] = relationship(back_populates="resources")
    votes: Mapped[list["Vote"]] = relationship(back_populates="resource", cascade="all, delete-orphan")
    reports: Mapped[list["Report"]] = relationship(back_populates="resource", cascade="all, delete-orphan")
    comments: Mapped[list["Comment"]] = relationship(back_populates="resource", cascade="all, delete-orphan")


class Vote(Base):
    """Upvote on a resource (at most one per user per resource)."""

    __tablename__ = "votes"
    __table_args__ = (UniqueConstraint("user_id", "resource_id", name="uq_vote_user_resource"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    resource: Mapped[Resource] = relationship(back_populates="votes")


class Report(Base):
    """Community report flagging broken links or inaccurate/inappropriate resources."""

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id"), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    resource: Mapped[Resource] = relationship(back_populates="reports")
    reporter: Mapped[User] = relationship()


class Comment(Base):
    """Community discussion or review comment on a study resource."""

    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id"), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    resource: Mapped[Resource] = relationship(back_populates="comments")
    author: Mapped[User] = relationship()
