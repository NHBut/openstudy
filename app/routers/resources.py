import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user, get_current_user_optional
from app.database import get_db
from app.models import Resource, User, Vote
from app.rate_limit import rate_limit
from app.schemas import LinkCheckOut, ResourceCreate, ResourceListOut, ResourceOut, ResourceUpdate
from app.utils import normalize_vi

router = APIRouter(prefix="/api/resources", tags=["resources"])


def serialize_resource(
    resource: Resource,
    vote_count: int,
    user_voted: bool = False,
) -> ResourceOut:
    return ResourceOut(
        id=resource.id,
        title=resource.title,
        description=resource.description,
        subject=resource.subject,
        grade_level=resource.grade_level,
        resource_type=resource.resource_type,
        url=resource.url,
        status=resource.status,
        author_id=resource.author_id,
        author_name=resource.author.full_name,
        vote_count=vote_count,
        user_voted=user_voted,
        created_at=resource.created_at,
        updated_at=resource.updated_at,
    )


def _get_vote_counts(db: Session, resource_ids: list[int]) -> dict[int, int]:
    if not resource_ids:
        return {}
    rows = db.execute(
        select(Vote.resource_id, func.count(Vote.id))
        .where(Vote.resource_id.in_(resource_ids))
        .group_by(Vote.resource_id)
    ).all()
    return {resource_id: count for resource_id, count in rows}


def _get_user_voted_ids(db: Session, user_id: int | None, resource_ids: list[int]) -> set[int]:
    if user_id is None or not resource_ids:
        return set()
    rows = db.scalars(
        select(Vote.resource_id).where(Vote.user_id == user_id, Vote.resource_id.in_(resource_ids))
    ).all()
    return set(rows)


@router.get("", response_model=ResourceListOut)
def list_resources(
    q: str | None = Query(default=None, max_length=120),
    subject: str | None = Query(default=None, max_length=80),
    grade_level: str | None = Query(default=None, max_length=60),
    resource_type: str | None = Query(default=None, max_length=40),
    mine: bool = Query(default=False),
    sort: str = Query(default="newest", pattern="^(newest|top)$"),
    limit: int = Query(default=12, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> ResourceListOut:
    """List approved study resources with keyword search, filters, sorting, and pagination."""
    filters = [Resource.status == "approved"]
    if q and q.strip():
        raw_pattern = f"%{q.strip()}%"
        norm_pattern = f"%{normalize_vi(q.strip())}%"
        filters.append(
            or_(
                Resource.title.ilike(raw_pattern),
                Resource.description.ilike(raw_pattern),
                Resource.search_text.ilike(norm_pattern),
            )
        )
    if subject and subject.strip():
        filters.append(Resource.subject == subject.strip())
    if grade_level and grade_level.strip():
        filters.append(Resource.grade_level == grade_level.strip())
    if resource_type and resource_type.strip():
        filters.append(Resource.resource_type == resource_type.strip())
    if mine:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Vui lòng đăng nhập để xem tài liệu của bạn",
            )
        filters.append(Resource.author_id == current_user.id)

    total = db.scalar(select(func.count(Resource.id)).where(*filters)) or 0

    vote_count_subq = (
        select(Vote.resource_id, func.count(Vote.id).label("votes"))
        .group_by(Vote.resource_id)
        .subquery()
    )

    stmt = (
        select(Resource)
        .options(joinedload(Resource.author))
        .outerjoin(vote_count_subq, Resource.id == vote_count_subq.c.resource_id)
        .where(*filters)
    )
    if sort == "top":
        stmt = stmt.order_by(func.coalesce(vote_count_subq.c.votes, 0).desc(), Resource.created_at.desc())
    else:
        stmt = stmt.order_by(Resource.created_at.desc())

    resources = db.scalars(stmt.offset(offset).limit(limit)).unique().all()
    resource_ids = [r.id for r in resources]
    vote_counts = _get_vote_counts(db, resource_ids)
    user_voted_ids = _get_user_voted_ids(db, current_user.id if current_user else None, resource_ids)

    items = [
        serialize_resource(r, vote_counts.get(r.id, 0), r.id in user_voted_ids)
        for r in resources
    ]
    return ResourceListOut(items=items, total=total, limit=limit, offset=offset)


@router.get("/meta", tags=["resources"])
def get_resource_filters(db: Session = Depends(get_db)) -> dict[str, list[str]]:
    """Return distinct subjects, grade levels, and resource types currently in the database."""
    subjects = db.scalars(
        select(Resource.subject).where(Resource.status == "approved").distinct().order_by(Resource.subject)
    ).all()
    grades = db.scalars(
        select(Resource.grade_level)
        .where(Resource.status == "approved")
        .distinct()
        .order_by(Resource.grade_level)
    ).all()
    types = db.scalars(
        select(Resource.resource_type)
        .where(Resource.status == "approved")
        .distinct()
        .order_by(Resource.resource_type)
    ).all()
    return {"subjects": list(subjects), "grade_levels": list(grades), "resource_types": list(types)}


@router.get("/{resource_id}", response_model=ResourceOut)
def get_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> ResourceOut:
    """Get a single study resource by ID."""
    resource = db.scalar(
        select(Resource).options(joinedload(Resource.author)).where(Resource.id == resource_id)
    )
    if resource is None or (
        resource.status != "approved"
        and (current_user is None or current_user.role != "moderator")
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài liệu")

    vote_count = db.scalar(select(func.count(Vote.id)).where(Vote.resource_id == resource_id)) or 0
    user_voted = False
    if current_user is not None:
        user_voted = (
            db.scalar(
                select(Vote.id).where(Vote.resource_id == resource_id, Vote.user_id == current_user.id)
            )
            is not None
        )
    return serialize_resource(resource, vote_count, user_voted)


def _build_search_text(title: str, description: str, subject: str) -> str:
    return normalize_vi(f"{title} {description} {subject}")


def _ensure_unique_url(db: Session, url: str, exclude_id: int | None = None) -> None:
    stmt = select(Resource.id).where(Resource.url == url)
    if exclude_id is not None:
        stmt = stmt.where(Resource.id != exclude_id)
    if db.scalar(stmt) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Đường dẫn tài liệu này đã tồn tại trên hệ thống",
        )


@router.post(
    "",
    response_model=ResourceOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("create_resource", max_requests=10, window_seconds=60))],
)
def create_resource(
    payload: ResourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ResourceOut:
    """Publish a new study resource."""
    cleaned_url = payload.url.strip()
    _ensure_unique_url(db, cleaned_url)
    title = payload.title.strip()
    description = payload.description.strip()
    subject = payload.subject.strip()
    resource = Resource(
        title=title,
        description=description,
        subject=subject,
        grade_level=payload.grade_level.strip(),
        resource_type=payload.resource_type.strip(),
        url=cleaned_url,
        search_text=_build_search_text(title, description, subject),
        author_id=current_user.id,
        status="approved",
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return serialize_resource(resource, vote_count=0, user_voted=False)


def _ensure_owner_or_moderator(resource: Resource, user: User) -> None:
    if resource.author_id != user.id and user.role != "moderator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền chỉnh sửa hoặc xóa tài liệu này",
        )


@router.patch("/{resource_id}", response_model=ResourceOut)
def update_resource(
    resource_id: int,
    payload: ResourceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ResourceOut:
    """Update an existing study resource (author or moderator only)."""
    resource = db.scalar(
        select(Resource).options(joinedload(Resource.author)).where(Resource.id == resource_id)
    )
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài liệu")
    _ensure_owner_or_moderator(resource, current_user)

    updates = payload.model_dump(exclude_unset=True)
    if "url" in updates and updates["url"] is not None:
        _ensure_unique_url(db, updates["url"].strip(), exclude_id=resource_id)
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(resource, field, value)
    resource.search_text = _build_search_text(resource.title, resource.description, resource.subject)

    db.commit()
    db.refresh(resource)
    vote_count = db.scalar(select(func.count(Vote.id)).where(Vote.resource_id == resource_id)) or 0
    user_voted = (
        db.scalar(select(Vote.id).where(Vote.resource_id == resource_id, Vote.user_id == current_user.id))
        is not None
    )
    return serialize_resource(resource, vote_count, user_voted)


@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a study resource (author or moderator only)."""
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài liệu")
    _ensure_owner_or_moderator(resource, current_user)
    db.delete(resource)
    db.commit()


@router.post("/{resource_id}/check-link", response_model=LinkCheckOut)
def check_resource_link(
    resource_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> LinkCheckOut:
    """Check whether a resource URL is currently reachable over HTTP."""
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài liệu")
    try:
        resp = httpx.head(resource.url, follow_redirects=True, timeout=5.0)
        if resp.status_code == 405:
            resp = httpx.get(resource.url, follow_redirects=True, timeout=5.0)
        return LinkCheckOut(
            resource_id=resource.id,
            url=resource.url,
            reachable=resp.status_code < 400,
            status_code=resp.status_code,
        )
    except httpx.HTTPError:
        return LinkCheckOut(resource_id=resource.id, url=resource.url, reachable=False, status_code=None)
