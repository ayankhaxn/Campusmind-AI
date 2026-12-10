from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_current_user, get_db, require_roles

router = APIRouter(
    prefix="/api/timetable",
    tags=["Timetable"]
)

DAY_ORDER = {
    "Monday": 1,
    "Tuesday": 2,
    "Wednesday": 3,
    "Thursday": 4,
    "Friday": 5,
    "Saturday": 6,
}


def _sort_entries(entries: list[models.Timetable]) -> list[models.Timetable]:
    return sorted(
        entries,
        key=lambda e: (DAY_ORDER.get(e.day_of_week, 99), e.start_time)
    )


@router.get("/", response_model=list[schemas.TimetableResponse])
def get_timetable(
    department_id: int | None = None,
    semester: int | None = None,
    day_of_week: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    query = db.query(models.Timetable)

    if department_id is not None:
        query = query.filter(models.Timetable.department_id == department_id)

    if semester is not None:
        query = query.filter(models.Timetable.semester == semester)

    if day_of_week is not None and day_of_week.strip():
        normalized_day = day_of_week.strip().capitalize()
        query = query.filter(models.Timetable.day_of_week == normalized_day)

    return _sort_entries(query.all())


@router.get("/my", response_model=list[schemas.TimetableResponse])
def get_my_timetable(
    day_of_week: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("student"))
):
    student = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student profile not found. Create your profile first."
        )

    if student.department_id is None or student.semester is None:
        raise HTTPException(
            status_code=400,
            detail="Complete your department and semester in your student profile first."
        )

    query = db.query(models.Timetable).filter(
        models.Timetable.department_id == student.department_id,
        models.Timetable.semester == student.semester
    )

    if day_of_week is not None and day_of_week.strip():
        normalized_day = day_of_week.strip().capitalize()
        query = query.filter(models.Timetable.day_of_week == normalized_day)

    return _sort_entries(query.all())


@router.post(
    "/",
    response_model=schemas.TimetableResponse,
    status_code=status.HTTP_201_CREATED
)
def create_timetable(
    timetable_data: schemas.TimetableCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin", "faculty"))
):
    department = db.query(models.Department).filter(
        models.Department.id == timetable_data.department_id
    ).first()

    if department is None:
        raise HTTPException(status_code=404, detail="Department not found")

    if timetable_data.start_time >= timetable_data.end_time:
        raise HTTPException(
            status_code=400,
            detail="End time must be later than start time"
        )

    new_entry = models.Timetable(**timetable_data.model_dump())

    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)

    return new_entry


@router.put(
    "/admin/{timetable_id}",
    response_model=schemas.TimetableResponse
)
def update_timetable(
    timetable_id: int,
    timetable_data: schemas.TimetableUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    entry = db.query(models.Timetable).filter(
        models.Timetable.id == timetable_id
    ).first()

    if entry is None:
        raise HTTPException(status_code=404, detail="Timetable entry not found")

    update_data = timetable_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")

    if "department_id" in update_data:
        department = db.query(models.Department).filter(
            models.Department.id == update_data["department_id"]
        ).first()
        if department is None:
            raise HTTPException(status_code=404, detail="Department not found")

    new_start = update_data.get("start_time", entry.start_time)
    new_end = update_data.get("end_time", entry.end_time)

    if new_start >= new_end:
        raise HTTPException(
            status_code=400,
            detail="End time must be later than start time"
        )

    for field, value in update_data.items():
        setattr(entry, field, value)

    db.commit()
    db.refresh(entry)

    return entry


@router.delete("/admin/{timetable_id}")
def delete_timetable(
    timetable_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    entry = db.query(models.Timetable).filter(
        models.Timetable.id == timetable_id
    ).first()

    if entry is None:
        raise HTTPException(status_code=404, detail="Timetable entry not found")

    linked_attendance = db.query(models.Attendance).filter(
        models.Attendance.timetable_id == timetable_id
    ).first()
    if linked_attendance:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete timetable entry with existing attendance records"
        )

    db.delete(entry)
    db.commit()

    return {"message": "Timetable entry deleted successfully"}
