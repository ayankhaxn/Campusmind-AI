from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_db, get_optional_current_user, require_roles

router = APIRouter(
    prefix="/api/deadlines",
    tags=["Deadlines & Alerts"]
)


def _compute_alert_meta(due_date: datetime) -> tuple[int, int, str, bool]:
    now = datetime.now(timezone.utc)
    due = due_date if due_date.tzinfo else due_date.replace(tzinfo=timezone.utc)
    delta = due - now
    hours_remaining = int(delta.total_seconds() // 3600)
    days_remaining = (due.date() - now.date()).days
    is_overdue = delta.total_seconds() < 0

    if is_overdue:
        level = "overdue"
    elif days_remaining <= 1:
        level = "critical"
    elif days_remaining <= 3:
        level = "urgent"
    elif days_remaining <= 7:
        level = "warning"
    else:
        level = "normal"

    return days_remaining, hours_remaining, level, is_overdue


def _to_deadline_response(dl: models.Deadline) -> schemas.DeadlineResponse:
    days_rem, hrs_rem, level, overdue = _compute_alert_meta(dl.due_date)
    return schemas.DeadlineResponse(
        id=dl.id,
        title=dl.title,
        description=dl.description,
        category=dl.category,
        due_date=dl.due_date,
        late_fee_info=dl.late_fee_info,
        department_id=dl.department_id,
        semester=dl.semester,
        is_active=dl.is_active,
        created_at=dl.created_at,
        days_remaining=days_rem,
        hours_remaining=hrs_rem,
        alert_level=level,
        is_overdue=overdue,
    )


def _filter_for_student(
    items: list,
    db: Session,
    current_user: models.User | None
) -> list:
    if current_user is None or current_user.role != "student":
        return items
    student = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()
    if student is None:
        return items
    return [
        item for item in items
        if (item.department_id is None or item.department_id == student.department_id)
        and (item.semester is None or item.semester == student.semester)
    ]


@router.get("/", response_model=list[schemas.DeadlineResponse])
def list_deadlines(
    category: str | None = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: models.User | None = Depends(get_optional_current_user),
):
    query = db.query(models.Deadline)
    if active_only:
        query = query.filter(models.Deadline.is_active == True)
    if category and category.strip():
        query = query.filter(models.Deadline.category.ilike(category.strip()))

    rows = query.order_by(models.Deadline.due_date.asc()).all()
    rows = _filter_for_student(rows, db, current_user)
    return [_to_deadline_response(row) for row in rows]


@router.get("/alerts")
def get_deadline_alerts(
    db: Session = Depends(get_db),
    current_user: models.User | None = Depends(get_optional_current_user),
):
    """Return 7-day, 3-day, 1-day, and overdue alerts across Deadlines and Assignments."""
    deadlines = (
        db.query(models.Deadline)
        .filter(models.Deadline.is_active == True)
        .order_by(models.Deadline.due_date.asc())
        .all()
    )
    deadlines = _filter_for_student(deadlines, db, current_user)

    alerts = []
    for dl in deadlines:
        resp = _to_deadline_response(dl)
        if resp.days_remaining <= 7:
            alerts.append({
                "id": f"dl-{dl.id}",
                "source": "deadline",
                "title": dl.title,
                "category": dl.category,
                "due_date": dl.due_date,
                "late_fee_info": dl.late_fee_info,
                "days_remaining": resp.days_remaining,
                "hours_remaining": resp.hours_remaining,
                "alert_level": resp.alert_level,
                "is_overdue": resp.is_overdue,
            })

    assignments = db.query(models.Assignment).order_by(models.Assignment.due_date.asc()).all()
    assignments = _filter_for_student(assignments, db, current_user)
    for asg in assignments:
        days_rem, hrs_rem, level, overdue = _compute_alert_meta(asg.due_date)
        if days_rem <= 7 and not overdue:
            alerts.append({
                "id": f"asg-{asg.id}",
                "source": "assignment",
                "title": f"Assignment: {asg.title} ({asg.subject})",
                "category": "Assignment",
                "due_date": asg.due_date,
                "late_fee_info": None,
                "days_remaining": days_rem,
                "hours_remaining": hrs_rem,
                "alert_level": level,
                "is_overdue": overdue,
            })

    alerts.sort(key=lambda a: a["days_remaining"])
    return {
        "total_alerts": len(alerts),
        "critical_count": sum(1 for a in alerts if a["alert_level"] in {"critical", "overdue"}),
        "alerts": alerts,
    }


@router.post(
    "/",
    response_model=schemas.DeadlineResponse,
    status_code=status.HTTP_201_CREATED
)
def create_deadline(
    data: schemas.DeadlineCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty"))
):
    dl = models.Deadline(
        title=data.title.strip(),
        description=data.description.strip() if data.description else None,
        category=data.category,
        due_date=data.due_date,
        late_fee_info=data.late_fee_info.strip() if data.late_fee_info else None,
        department_id=data.department_id,
        semester=data.semester,
        is_active=data.is_active,
        created_by=current_user.id,
    )
    db.add(dl)
    db.commit()
    db.refresh(dl)
    return _to_deadline_response(dl)


@router.put("/{deadline_id}", response_model=schemas.DeadlineResponse)
def update_deadline(
    deadline_id: int,
    data: schemas.DeadlineUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty"))
):
    dl = db.query(models.Deadline).filter(models.Deadline.id == deadline_id).first()
    if dl is None:
        raise HTTPException(status_code=404, detail="Deadline not found")

    update_data = data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")

    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(dl, field, value)

    db.commit()
    db.refresh(dl)
    return _to_deadline_response(dl)


@router.delete("/{deadline_id}")
def delete_deadline(
    deadline_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin", "faculty"))
):
    dl = db.query(models.Deadline).filter(models.Deadline.id == deadline_id).first()
    if dl is None:
        raise HTTPException(status_code=404, detail="Deadline not found")

    db.delete(dl)
    db.commit()
    return {"message": "Deadline deleted successfully"}
