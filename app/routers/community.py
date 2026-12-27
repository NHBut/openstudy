from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user, require_moderator
from app.database import get_db
from app.models import Comment, Report, Resource, User, Vote
from app.rate_limit import rate_limit
from app.schemas import (
    CommentCreate,
    CommentOut,
    ModerationAction,
    ReportCreate,
    ReportOut,
    StatsOut,
    VoteToggleOut,
)

router = APIRouter(prefix="/api", tags=["community"])


@router.post("/resources/{resource_id}/vote", response_model=VoteToggleOut)
def toggle_vote(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> VoteToggleOut:
    """Toggle an upvote on an approved resource."""
    resource = db.get(Resource, resource_id)
    if resource is None or resource.status != "approved":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài liệu")

    existing = db.scalar(
        select(Vote).where(Vote.resource_id == resource_id, Vote.user_id == current_user.id)
    )
    if existing is not None:
        db.delete(existing)
        voted = False
    else:
        db.add(Vote(user_id=current_user.id, resource_id=resource_id))
        voted = True

    db.commit()
    vote_count = db.scalar(select(func.count(Vote.id)).where(Vote.resource_id == resource_id)) or 0
    return VoteToggleOut(resource_id=resource_id, voted=voted, vote_count=vote_count)


@router.post(
    "/resources/{resource_id}/report",
    response_model=ReportOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("report", max_requests=5, window_seconds=60))],
)
def report_resource(
    resource_id: int,
    payload: ReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportOut:
    """Report a resource for broken links, wrong subject, or inappropriate content."""
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài liệu")

    report = Report(
        user_id=current_user.id,
        resource_id=resource_id,
        reason=payload.reason.strip(),
        status="open",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return ReportOut(
        id=report.id,
        resource_id=resource.id,
        resource_title=resource.title,
        resource_url=resource.url,
        resource_status=resource.status,
        reporter_id=current_user.id,
        reporter_name=current_user.full_name,
        reason=report.reason,
        status=report.status,
        created_at=report.created_at,
    )


@router.get("/moderation/reports", response_model=list[ReportOut])
def list_open_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_moderator),
) -> list[ReportOut]:
    """List open community reports for moderator review."""
    reports = (
        db.scalars(
            select(Report)
            .options(joinedload(Report.resource), joinedload(Report.reporter))
            .where(Report.status == "open")
            .order_by(Report.created_at.desc())
        )
        .unique()
        .all()
    )
    return [
        ReportOut(
            id=r.id,
            resource_id=r.resource_id,
            resource_title=r.resource.title,
            resource_url=r.resource.url,
            resource_status=r.resource.status,
            reporter_id=r.user_id,
            reporter_name=r.reporter.full_name,
            reason=r.reason,
            status=r.status,
            created_at=r.created_at,
        )
        for r in reports
    ]


@router.post("/moderation/reports/{report_id}/resolve")
def resolve_report(
    report_id: int,
    payload: ModerationAction,
    db: Session = Depends(get_db),
    _: User = Depends(require_moderator),
) -> dict[str, str]:
    """Resolve a report by hiding/approving the resource or dismissing the report."""
    report = db.scalar(select(Report).options(joinedload(Report.resource)).where(Report.id == report_id))
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy báo cáo")

    if payload.action == "hide":
        report.resource.status = "hidden"
        report.status = "resolved"
    elif payload.action == "approve":
        report.resource.status = "approved"
        report.status = "resolved"
    else:
        report.status = "dismissed"

    db.commit()
    return {"status": "ok", "report_status": report.status, "resource_status": report.resource.status}


@router.get("/resources/{resource_id}/comments", response_model=list[CommentOut])
def list_comments(resource_id: int, db: Session = Depends(get_db)) -> list[CommentOut]:
    """List comments on an approved resource."""
    resource = db.get(Resource, resource_id)
    if resource is None or resource.status != "approved":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài liệu")

    comments = (
        db.scalars(
            select(Comment)
            .options(joinedload(Comment.author))
            .where(Comment.resource_id == resource_id)
            .order_by(Comment.created_at.desc())
        )
        .unique()
        .all()
    )
    return [
        CommentOut(
            id=c.id,
            resource_id=c.resource_id,
            author_id=c.user_id,
            author_name=c.author.full_name,
            content=c.content,
            created_at=c.created_at,
        )
        for c in comments
    ]


@router.post(
    "/resources/{resource_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("comment", max_requests=15, window_seconds=60))],
)
def create_comment(
    resource_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommentOut:
    """Add a comment on an approved resource."""
    resource = db.get(Resource, resource_id)
    if resource is None or resource.status != "approved":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài liệu")

    comment = Comment(
        user_id=current_user.id,
        resource_id=resource_id,
        content=payload.content.strip(),
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentOut(
        id=comment.id,
        resource_id=comment.resource_id,
        author_id=current_user.id,
        author_name=current_user.full_name,
        content=comment.content,
        created_at=comment.created_at,
    )


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a comment (author or moderator only)."""
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bình luận")
    if comment.user_id != current_user.id and current_user.role != "moderator":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Không có quyền xóa bình luận này")
    db.delete(comment)
    db.commit()


@router.get("/stats", response_model=StatsOut)
def get_community_stats(db: Session = Depends(get_db)) -> StatsOut:
    """Return high-level community contribution statistics."""
    return StatsOut(
        total_resources=db.scalar(select(func.count(Resource.id)).where(Resource.status == "approved")) or 0,
        total_votes=db.scalar(select(func.count(Vote.id))) or 0,
        total_users=db.scalar(select(func.count(User.id))) or 0,
        total_comments=db.scalar(select(func.count(Comment.id))) or 0,
    )
