from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_db, require_roles

router = APIRouter(
    prefix="/api/notices",
    tags=["Notices"]
)


@router.get("/", response_model=list[schemas.NoticeResponse])
def get_notices(
    category: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Notice).filter(models.Notice.is_published == True)

    if category and category.strip():
        query = query.filter(models.Notice.category.ilike(category.strip()))

    if q and q.strip():
        search = f"%{q.strip()}%"
        query = query.filter(
            models.Notice.title.ilike(search) |
            models.Notice.content.ilike(search)
        )

    return query.order_by(models.Notice.created_at.desc()).all()


@router.get("/admin/all", response_model=list[schemas.NoticeResponse])
def get_all_notices(
    category: str | None = None,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin", "faculty"))
):
    query = db.query(models.Notice)

    if category and category.strip():
        query = query.filter(models.Notice.category.ilike(category.strip()))

    return query.order_by(models.Notice.created_at.desc()).all()


@router.get("/admin/{notice_id}", response_model=schemas.NoticeResponse)
def get_notice_admin(
    notice_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    notice = db.query(models.Notice).filter(
        models.Notice.id == notice_id
    ).first()

    if not notice:
        raise HTTPException(status_code=404, detail="Notice not found")

    return notice


@router.get("/{notice_id}", response_model=schemas.NoticeResponse)
def get_notice(
    notice_id: int,
    db: Session = Depends(get_db)
):
    notice = db.query(models.Notice).filter(
        models.Notice.id == notice_id,
        models.Notice.is_published == True
    ).first()

    if not notice:
        raise HTTPException(status_code=404, detail="Published notice not found")

    return notice


@router.post(
    "/",
    response_model=schemas.NoticeResponse,
    status_code=status.HTTP_201_CREATED
)
def create_notice(
    notice_data: schemas.NoticeCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin", "faculty"))
):
    new_notice = models.Notice(
        title=notice_data.title.strip(),
        content=notice_data.content.strip(),
        category=notice_data.category.strip(),
        is_published=notice_data.is_published
    )

    db.add(new_notice)
    db.commit()
    db.refresh(new_notice)

    return new_notice


@router.put("/{notice_id}", response_model=schemas.NoticeResponse)
def update_notice(
    notice_id: int,
    notice_data: schemas.NoticeUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin", "faculty"))
):
    notice = db.query(models.Notice).filter(
        models.Notice.id == notice_id
    ).first()

    if not notice:
        raise HTTPException(status_code=404, detail="Notice not found")

    update_data = notice_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")

    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(notice, field, value)

    db.commit()
    db.refresh(notice)

    return notice


@router.delete("/{notice_id}")
def delete_notice(
    notice_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    notice = db.query(models.Notice).filter(
        models.Notice.id == notice_id
    ).first()

    if not notice:
        raise HTTPException(status_code=404, detail="Notice not found")

    db.delete(notice)
    db.commit()

    return {"message": "Notice deleted successfully"}
