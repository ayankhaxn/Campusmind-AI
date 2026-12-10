from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app import models, schemas
from app.services.pdf_service import (
    ASSIGNMENTS_DIR,
    SUBMISSIONS_DIR,
    read_limited_upload,
    save_uploaded_file,
)
from app.utils.access_control import student_can_access_assignment
from app.utils.dependencies import get_current_user, get_db, require_roles

router = APIRouter(
    prefix="/api/assignments",
    tags=["Assignments & Submissions"]
)


@router.get("/", response_model=list[schemas.AssignmentResponse])
def list_assignments(
    department_id: int | None = None,
    semester: int | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    query = db.query(models.Assignment)
    student = None
    if current_user.role == "student":
        student = db.query(models.Student).filter(
            models.Student.user_id == current_user.id
        ).first()

    if department_id is not None:
        query = query.filter(models.Assignment.department_id == department_id)
    if semester is not None:
        query = query.filter(models.Assignment.semester == semester)

    rows = query.order_by(models.Assignment.due_date.asc()).all()

    if current_user.role == "student" and student is None:
        rows = []
    elif student is not None:
        rows = [
            a for a in rows
            if student_can_access_assignment(student, a)
        ]

    submission_map: dict[int, models.AssignmentSubmission] = {}
    if student is not None:
        subs = db.query(models.AssignmentSubmission).filter(
            models.AssignmentSubmission.student_id == student.id
        ).all()
        submission_map = {s.assignment_id: s for s in subs}

    result = []
    for a in rows:
        sub = submission_map.get(a.id)
        result.append(
            schemas.AssignmentResponse(
                id=a.id,
                title=a.title,
                description=a.description,
                subject=a.subject,
                department_id=a.department_id,
                semester=a.semester,
                due_date=a.due_date,
                max_marks=a.max_marks,
                file_name=a.file_name,
                created_by=a.created_by,
                created_at=a.created_at,
                my_submission=(
                    {
                        "id": sub.id,
                        "file_name": sub.file_name,
                        "status": sub.status,
                        "marks": sub.marks,
                        "feedback": sub.feedback,
                        "submitted_at": sub.submitted_at,
                    }
                    if sub
                    else None
                ),
            )
        )
    return result


@router.post(
    "/",
    response_model=schemas.AssignmentResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_assignment(
    title: str = Form(..., min_length=2, max_length=200),
    description: str = Form(..., min_length=5),
    subject: str = Form(..., min_length=2, max_length=150),
    due_date: datetime = Form(...),
    max_marks: int = Form(100),
    department_id: int | None = Form(None),
    semester: int | None = Form(None),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("faculty", "admin")),
):
    saved_name = None
    saved_path = None
    if file is not None and file.filename:
        raw = await read_limited_upload(file)
        if raw:
            saved_name, saved_path = save_uploaded_file(raw, file.filename, ASSIGNMENTS_DIR)

    asg = models.Assignment(
        title=title.strip(),
        description=description.strip(),
        subject=subject.strip(),
        department_id=department_id,
        semester=semester,
        due_date=due_date,
        max_marks=max_marks,
        file_name=saved_name,
        file_path=saved_path,
        created_by=current_user.id,
    )
    db.add(asg)
    db.commit()
    db.refresh(asg)

    return schemas.AssignmentResponse(
        id=asg.id,
        title=asg.title,
        description=asg.description,
        subject=asg.subject,
        department_id=asg.department_id,
        semester=asg.semester,
        due_date=asg.due_date,
        max_marks=asg.max_marks,
        file_name=asg.file_name,
        created_by=asg.created_by,
        created_at=asg.created_at,
        my_submission=None,
    )


@router.get("/{assignment_id}/download")
def download_assignment_file(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    asg = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if asg is None or not asg.file_path or not Path(asg.file_path).exists():
        raise HTTPException(status_code=404, detail="Assignment attachment not found")
    if current_user.role == "student":
        student = db.query(models.Student).filter(
            models.Student.user_id == current_user.id
        ).first()
        if not student_can_access_assignment(student, asg):
            raise HTTPException(status_code=404, detail="Assignment attachment not found")

    return FileResponse(
        path=asg.file_path,
        filename=asg.file_name or "assignment.pdf",
        media_type="application/octet-stream",
    )


@router.post("/{assignment_id}/submit", response_model=schemas.AssignmentSubmissionResponse)
async def submit_assignment(
    assignment_id: int,
    remarks: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("student")),
):
    asg = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if asg is None:
        raise HTTPException(status_code=404, detail="Assignment not found")

    student = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()
    if student is None:
        raise HTTPException(status_code=400, detail="Create your student profile before submitting assignments.")
    if not student_can_access_assignment(student, asg):
        raise HTTPException(status_code=404, detail="Assignment not found")

    raw = await read_limited_upload(file)
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded submission file is empty.")

    saved_name, saved_path = save_uploaded_file(raw, file.filename or "submission.pdf", SUBMISSIONS_DIR)

    existing = db.query(models.AssignmentSubmission).filter(
        models.AssignmentSubmission.assignment_id == assignment_id,
        models.AssignmentSubmission.student_id == student.id,
    ).first()

    if existing:
        if existing.file_path and Path(existing.file_path).exists():
            Path(existing.file_path).unlink(missing_ok=True)
        existing.file_name = saved_name
        existing.file_path = saved_path
        existing.remarks = remarks.strip() if remarks else None
        existing.status = "Submitted"
        db.commit()
        db.refresh(existing)
        sub = existing
    else:
        sub = models.AssignmentSubmission(
            assignment_id=assignment_id,
            student_id=student.id,
            file_name=saved_name,
            file_path=saved_path,
            remarks=remarks.strip() if remarks else None,
            status="Submitted",
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)

    return schemas.AssignmentSubmissionResponse(
        id=sub.id,
        assignment_id=sub.assignment_id,
        student_id=sub.student_id,
        student_name=current_user.full_name,
        enrollment_number=student.enrollment_number,
        file_name=sub.file_name,
        remarks=sub.remarks,
        marks=sub.marks,
        feedback=sub.feedback,
        status=sub.status,
        submitted_at=sub.submitted_at,
    )


@router.get("/{assignment_id}/submissions", response_model=list[schemas.AssignmentSubmissionResponse])
def list_submissions(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("faculty", "admin")),
):
    assignment = db.query(models.Assignment).filter(
        models.Assignment.id == assignment_id
    ).first()
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if current_user.role == "faculty" and assignment.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="You can only view submissions for assignments you created")

    rows = (
        db.query(models.AssignmentSubmission, models.Student, models.User)
        .join(models.Student, models.AssignmentSubmission.student_id == models.Student.id)
        .join(models.User, models.Student.user_id == models.User.id)
        .filter(models.AssignmentSubmission.assignment_id == assignment_id)
        .order_by(models.AssignmentSubmission.submitted_at.desc())
        .all()
    )
    return [
        schemas.AssignmentSubmissionResponse(
            id=sub.id,
            assignment_id=sub.assignment_id,
            student_id=sub.student_id,
            student_name=user.full_name,
            enrollment_number=student.enrollment_number,
            file_name=sub.file_name,
            remarks=sub.remarks,
            marks=sub.marks,
            feedback=sub.feedback,
            status=sub.status,
            submitted_at=sub.submitted_at,
        )
        for sub, student, user in rows
    ]


@router.get("/submissions/{submission_id}/download")
def download_submission(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    sub = db.query(models.AssignmentSubmission).filter(
        models.AssignmentSubmission.id == submission_id
    ).first()
    if sub is None or not Path(sub.file_path).exists():
        raise HTTPException(status_code=404, detail="Submission file not found")

    if current_user.role == "student":
        student = db.query(models.Student).filter(models.Student.user_id == current_user.id).first()
        if not student or student.id != sub.student_id:
            raise HTTPException(status_code=403, detail="Access denied")
    elif current_user.role == "faculty":
        assignment = db.query(models.Assignment).filter(
            models.Assignment.id == sub.assignment_id
        ).first()
        if assignment is None or assignment.created_by != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")

    return FileResponse(
        path=sub.file_path,
        filename=sub.file_name,
        media_type="application/octet-stream",
    )


@router.put("/submissions/{submission_id}/grade", response_model=schemas.AssignmentSubmissionResponse)
def grade_submission(
    submission_id: int,
    grade: schemas.SubmissionGradeUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("faculty", "admin")),
):
    sub = db.query(models.AssignmentSubmission).filter(
        models.AssignmentSubmission.id == submission_id
    ).first()
    if sub is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    if current_user.role == "faculty":
        assignment = db.query(models.Assignment).filter(
            models.Assignment.id == sub.assignment_id
        ).first()
        if assignment is None or assignment.created_by != current_user.id:
            raise HTTPException(status_code=403, detail="You can only grade submissions for assignments you created")

    sub.marks = grade.marks
    sub.feedback = grade.feedback.strip() if grade.feedback else None
    sub.status = grade.status
    db.commit()
    db.refresh(sub)

    student = db.query(models.Student).filter(models.Student.id == sub.student_id).first()
    user = db.query(models.User).filter(models.User.id == student.user_id).first() if student else None

    return schemas.AssignmentSubmissionResponse(
        id=sub.id,
        assignment_id=sub.assignment_id,
        student_id=sub.student_id,
        student_name=user.full_name if user else None,
        enrollment_number=student.enrollment_number if student else None,
        file_name=sub.file_name,
        remarks=sub.remarks,
        marks=sub.marks,
        feedback=sub.feedback,
        status=sub.status,
        submitted_at=sub.submitted_at,
    )


@router.delete("/{assignment_id}")
def delete_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("faculty", "admin")),
):
    asg = db.query(models.Assignment).filter(models.Assignment.id == assignment_id).first()
    if asg is None:
        raise HTTPException(status_code=404, detail="Assignment not found")

    if current_user.role == "faculty" and asg.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="You can only delete assignments you created")

    db.delete(asg)
    db.commit()
    return {"message": "Assignment deleted successfully"}
