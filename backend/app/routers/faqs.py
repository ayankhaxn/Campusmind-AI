from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_db, require_roles

router = APIRouter(
    prefix="/api/faqs",
    tags=["FAQs"]
)


@router.get("/", response_model=list[schemas.FAQResponse])
def get_faqs(
    q: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.FAQ)

    if q and q.strip():
        search = f"%{q.strip()}%"
        query = query.filter(
            models.FAQ.question.ilike(search) |
            models.FAQ.answer.ilike(search) |
            models.FAQ.category.ilike(search)
        )

    if category and category.strip():
        query = query.filter(models.FAQ.category.ilike(category.strip()))

    return query.order_by(models.FAQ.id.desc()).all()


@router.get("/{faq_id}", response_model=schemas.FAQResponse)
def get_faq(
    faq_id: int,
    db: Session = Depends(get_db)
):
    faq = db.query(models.FAQ).filter(
        models.FAQ.id == faq_id
    ).first()

    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")

    return faq


@router.post(
    "/",
    response_model=schemas.FAQResponse,
    status_code=status.HTTP_201_CREATED
)
def create_faq(
    faq_data: schemas.FAQCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    new_faq = models.FAQ(
        question=faq_data.question.strip(),
        answer=faq_data.answer.strip(),
        category=faq_data.category.strip() if faq_data.category else None
    )

    db.add(new_faq)
    db.commit()
    db.refresh(new_faq)

    return new_faq


@router.put("/{faq_id}", response_model=schemas.FAQResponse)
def update_faq(
    faq_id: int,
    faq_data: schemas.FAQUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    faq = db.query(models.FAQ).filter(
        models.FAQ.id == faq_id
    ).first()

    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")

    update_data = faq_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")

    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(faq, field, value)

    db.commit()
    db.refresh(faq)

    return faq


@router.delete("/{faq_id}")
def delete_faq(
    faq_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    faq = db.query(models.FAQ).filter(
        models.FAQ.id == faq_id
    ).first()

    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")

    db.delete(faq)
    db.commit()

    return {"message": "FAQ deleted successfully"}
