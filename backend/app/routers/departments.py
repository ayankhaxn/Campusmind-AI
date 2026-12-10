from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_db, require_roles

router = APIRouter(
    prefix="/api/departments",
    tags=["Departments"]
)


@router.get("/", response_model=list[schemas.DepartmentResponse])
def get_departments(db: Session = Depends(get_db)):
    return db.query(models.Department).order_by(models.Department.name).all()


@router.get("/{department_id}", response_model=schemas.DepartmentResponse)
def get_department(
    department_id: int,
    db: Session = Depends(get_db)
):
    department = db.query(models.Department).filter(
        models.Department.id == department_id
    ).first()

    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

    return department


@router.post(
    "/",
    response_model=schemas.DepartmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_department(
    department_data: schemas.DepartmentCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    code = department_data.code.strip().upper()
    name = department_data.name.strip()

    existing = db.query(models.Department).filter(
        models.Department.code == code
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="Department code already exists")

    department = models.Department(
        name=name,
        code=code,
        description=department_data.description.strip() if department_data.description else None
    )

    db.add(department)
    db.commit()
    db.refresh(department)

    return department


@router.put("/{department_id}", response_model=schemas.DepartmentResponse)
def update_department(
    department_id: int,
    department_data: schemas.DepartmentUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    department = db.query(models.Department).filter(
        models.Department.id == department_id
    ).first()

    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

    update_data = department_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")

    if "code" in update_data:
        new_code = update_data["code"].strip().upper()
        if new_code != department.code:
            existing = db.query(models.Department).filter(
                models.Department.code == new_code,
                models.Department.id != department.id
            ).first()
            if existing:
                raise HTTPException(status_code=400, detail="Department code already exists")
        update_data["code"] = new_code

    if "name" in update_data:
        update_data["name"] = update_data["name"].strip()

    if "description" in update_data and update_data["description"] is not None:
        update_data["description"] = update_data["description"].strip()

    for field, value in update_data.items():
        setattr(department, field, value)

    db.commit()
    db.refresh(department)

    return department


@router.delete("/{department_id}")
def delete_department(
    department_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    department = db.query(models.Department).filter(
        models.Department.id == department_id
    ).first()

    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

    linked_student = db.query(models.Student).filter(
        models.Student.department_id == department_id
    ).first()
    linked_timetable = db.query(models.Timetable).filter(
        models.Timetable.department_id == department_id
    ).first()

    if linked_student or linked_timetable:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete department while students or timetables reference it"
        )

    db.delete(department)
    db.commit()

    return {"message": "Department deleted successfully"}
