from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_current_user, get_db, require_roles

router = APIRouter(
    prefix="/api/complaints",
    tags=["Complaints"]
)


@router.post(
    "/",
    response_model=schemas.ComplaintResponse,
    status_code=status.HTTP_201_CREATED
)
def create_complaint(
    complaint_data: schemas.ComplaintCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("student"))
):
    new_complaint = models.Complaint(
        user_id=current_user.id,
        subject=complaint_data.subject.strip(),
        description=complaint_data.description.strip(),
        category=complaint_data.category.strip()
    )

    db.add(new_complaint)
    db.commit()
    db.refresh(new_complaint)

    return new_complaint


@router.get(
    "/my",
    response_model=list[schemas.ComplaintResponse]
)
def get_my_complaints(
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("student"))
):
    query = db.query(models.Complaint).filter(
        models.Complaint.user_id == current_user.id
    )

    if status_filter and status_filter.strip():
        query = query.filter(models.Complaint.status == status_filter.strip())

    return query.order_by(models.Complaint.created_at.desc()).all()


@router.get(
    "/admin/all",
    response_model=list[schemas.ComplaintResponse]
)
def get_all_complaints(
    status_filter: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    query = db.query(models.Complaint)

    if status_filter and status_filter.strip():
        query = query.filter(models.Complaint.status == status_filter.strip())

    if category and category.strip():
        query = query.filter(models.Complaint.category.ilike(category.strip()))

    return query.order_by(models.Complaint.created_at.desc()).all()


@router.get(
    "/admin/{complaint_id}",
    response_model=schemas.ComplaintResponse
)
def get_complaint_admin(
    complaint_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    complaint = db.query(models.Complaint).filter(
        models.Complaint.id == complaint_id
    ).first()

    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")

    return complaint


@router.get(
    "/{complaint_id}",
    response_model=schemas.ComplaintResponse
)
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    complaint = db.query(models.Complaint).filter(
        models.Complaint.id == complaint_id
    ).first()

    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")

    if current_user.role != "admin" and complaint.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access this complaint"
        )

    return complaint


@router.put(
    "/admin/{complaint_id}",
    response_model=schemas.ComplaintResponse
)
def update_complaint(
    complaint_id: int,
    complaint_data: schemas.ComplaintUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    complaint = db.query(models.Complaint).filter(
        models.Complaint.id == complaint_id
    ).first()

    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")

    update_data = complaint_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update"
        )

    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(complaint, field, value)

    db.commit()
    db.refresh(complaint)

    return complaint


@router.delete("/{complaint_id}")
def delete_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    complaint = db.query(models.Complaint).filter(
        models.Complaint.id == complaint_id
    ).first()

    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")

    db.delete(complaint)
    db.commit()

    return {"message": "Complaint deleted successfully"}
