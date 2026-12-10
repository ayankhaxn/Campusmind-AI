from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_db, require_roles

router = APIRouter(
    prefix="/api/students",
    tags=["Students"]
)


def _to_admin_response(
    student: models.Student,
    user: models.User,
    department: models.Department | None
) -> schemas.StudentAdminResponse:
    return schemas.StudentAdminResponse(
        id=student.id,
        user_id=student.user_id,
        enrollment_number=student.enrollment_number,
        department_id=student.department_id,
        semester=student.semester,
        phone=student.phone,
        full_name=user.full_name,
        email=user.email,
        is_active=user.is_active,
        department_name=department.name if department else None
    )


@router.post(
    "/me",
    response_model=schemas.StudentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_student_profile(
    student_data: schemas.StudentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("student"))
):
    existing_profile = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()

    if existing_profile:
        raise HTTPException(status_code=400, detail="Student profile already exists")

    enrollment = student_data.enrollment_number.strip().upper()
    existing_enrollment = db.query(models.Student).filter(
        models.Student.enrollment_number == enrollment
    ).first()

    if existing_enrollment:
        raise HTTPException(status_code=400, detail="Enrollment number already exists")

    if student_data.department_id is not None:
        department = db.query(models.Department).filter(
            models.Department.id == student_data.department_id
        ).first()
        if not department:
            raise HTTPException(status_code=404, detail="Department not found")

    payload = student_data.model_dump()
    payload["enrollment_number"] = enrollment
    if payload.get("phone"):
        payload["phone"] = payload["phone"].strip()

    new_student = models.Student(
        user_id=current_user.id,
        **payload
    )

    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return new_student


@router.get(
    "/me",
    response_model=schemas.StudentResponse
)
def get_student_profile(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("student"))
):
    student = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student profile not found. Create your profile first."
        )

    return student


@router.put(
    "/me",
    response_model=schemas.StudentResponse
)
def update_student_profile(
    student_data: schemas.StudentUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("student"))
):
    student = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")

    update_data = student_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")

    if "enrollment_number" in update_data:
        enrollment = update_data["enrollment_number"]
        if enrollment is None or not enrollment.strip():
            raise HTTPException(status_code=422, detail="Enrollment number cannot be empty")
        enrollment = enrollment.strip().upper()

        existing = db.query(models.Student).filter(
            models.Student.enrollment_number == enrollment,
            models.Student.id != student.id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Enrollment number already exists")
        update_data["enrollment_number"] = enrollment

    if update_data.get("department_id") is not None:
        department = db.query(models.Department).filter(
            models.Department.id == update_data["department_id"]
        ).first()
        if not department:
            raise HTTPException(status_code=404, detail="Department not found")

    if update_data.get("phone") is not None:
        update_data["phone"] = update_data["phone"].strip()

    for field, value in update_data.items():
        setattr(student, field, value)

    db.commit()
    db.refresh(student)

    return student


@router.get(
    "/admin/all",
    response_model=list[schemas.StudentAdminResponse]
)
def get_all_students(
    department_id: int | None = None,
    semester: int | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin", "faculty"))
):
    query = db.query(models.Student, models.User, models.Department).join(
        models.User, models.Student.user_id == models.User.id
    ).outerjoin(
        models.Department, models.Student.department_id == models.Department.id
    )

    if department_id is not None:
        query = query.filter(models.Student.department_id == department_id)

    if semester is not None:
        query = query.filter(models.Student.semester == semester)

    if q and q.strip():
        search = f"%{q.strip()}%"
        query = query.filter(
            models.User.full_name.ilike(search) |
            models.User.email.ilike(search) |
            models.Student.enrollment_number.ilike(search)
        )

    rows = query.order_by(models.Student.id.desc()).all()
    return [_to_admin_response(student, user, dept) for student, user, dept in rows]


@router.get(
    "/admin/{student_id}",
    response_model=schemas.StudentAdminResponse
)
def get_student_admin(
    student_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    row = db.query(models.Student, models.User, models.Department).join(
        models.User, models.Student.user_id == models.User.id
    ).outerjoin(
        models.Department, models.Student.department_id == models.Department.id
    ).filter(
        models.Student.id == student_id
    ).first()

    if not row:
        raise HTTPException(status_code=404, detail="Student profile not found")

    student, user, dept = row
    return _to_admin_response(student, user, dept)


@router.put(
    "/admin/{student_id}",
    response_model=schemas.StudentAdminResponse
)
def update_student_admin(
    student_id: int,
    student_data: schemas.StudentUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    row = db.query(models.Student, models.User).join(
        models.User, models.Student.user_id == models.User.id
    ).filter(
        models.Student.id == student_id
    ).first()

    if not row:
        raise HTTPException(status_code=404, detail="Student profile not found")

    student, user = row
    update_data = student_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")

    if "enrollment_number" in update_data:
        enrollment = update_data["enrollment_number"]
        if enrollment is None or not enrollment.strip():
            raise HTTPException(status_code=422, detail="Enrollment number cannot be empty")
        enrollment = enrollment.strip().upper()
        existing = db.query(models.Student).filter(
            models.Student.enrollment_number == enrollment,
            models.Student.id != student.id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Enrollment number already exists")
        update_data["enrollment_number"] = enrollment

    if update_data.get("department_id") is not None:
        department = db.query(models.Department).filter(
            models.Department.id == update_data["department_id"]
        ).first()
        if not department:
            raise HTTPException(status_code=404, detail="Department not found")

    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(student, field, value)

    db.commit()
    db.refresh(student)

    dept = None
    if student.department_id is not None:
        dept = db.query(models.Department).filter(
            models.Department.id == student.department_id
        ).first()

    return _to_admin_response(student, user, dept)
