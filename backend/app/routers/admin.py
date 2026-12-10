import csv
import io
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_db, require_roles

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"]
)


@router.get("/dashboard", response_model=schemas.AdminDashboardResponse)
def get_admin_dashboard(
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    return schemas.AdminDashboardResponse(
        total_users=db.query(models.User).count(),
        total_students=db.query(models.Student).count(),
        total_faculty=db.query(models.User).filter(models.User.role == "faculty").count(),
        total_departments=db.query(models.Department).count(),
        total_faqs=db.query(models.FAQ).count(),
        published_notices=db.query(models.Notice).filter(models.Notice.is_published == True).count(),
        draft_notices=db.query(models.Notice).filter(models.Notice.is_published == False).count(),
        open_complaints=db.query(models.Complaint).filter(models.Complaint.status == "Open").count(),
        total_complaints=db.query(models.Complaint).count(),
        total_timetable_entries=db.query(models.Timetable).count(),
        total_attendance_records=db.query(models.Attendance).count(),
        total_chat_sessions=db.query(models.ChatSession).count(),
        total_chat_queries=db.query(models.ChatMessage).filter(models.ChatMessage.role == "user").count(),
        total_documents=db.query(models.CampusDocument).count(),
        active_deadlines=db.query(models.Deadline).filter(models.Deadline.is_active == True).count(),
        total_assignments=db.query(models.Assignment).count(),
    )


@router.get("/analytics/overview")
def get_admin_analytics_overview(
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    user_msgs = db.query(models.ChatMessage).filter(models.ChatMessage.role == "user").all()
    intent_counts = Counter(m.intent or "general" for m in user_msgs)

    complaints = db.query(models.Complaint).all()
    complaint_status = Counter(c.status for c in complaints)
    complaint_category = Counter(c.category for c in complaints)

    attendance = db.query(models.Attendance).all()
    att_status = Counter(a.status for a in attendance)

    users = db.query(models.User).all()
    role_counts = Counter(u.role for u in users)

    return {
        "intent_breakdown": [
            {"label": k, "value": v} for k, v in intent_counts.most_common()
        ],
        "complaint_status_breakdown": [
            {"label": k, "value": v} for k, v in complaint_status.items()
        ],
        "complaint_category_breakdown": [
            {"label": k, "value": v} for k, v in complaint_category.most_common()
        ],
        "attendance_breakdown": [
            {"label": k, "value": v} for k, v in att_status.items()
        ],
        "role_breakdown": [
            {"label": k, "value": v} for k, v in role_counts.items()
        ],
    }


@router.get("/users", response_model=list[schemas.UserResponse])
def list_users(
    role: str | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    query = db.query(models.User)

    if role and role.strip():
        query = query.filter(models.User.role == role.strip().lower())

    if is_active is not None:
        query = query.filter(models.User.is_active == is_active)

    return query.order_by(models.User.id.desc()).all()


@router.patch("/users/{user_id}", response_model=schemas.UserResponse)
def update_user_admin(
    user_id: int,
    user_data: schemas.UserAdminUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = user_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")

    if user.id == admin.id:
        if update_data.get("is_active") is False:
            raise HTTPException(status_code=400, detail="You cannot deactivate your own admin account")
        if update_data.get("role") and update_data["role"] != "admin":
            raise HTTPException(status_code=400, detail="You cannot remove your own admin role")

    for field, value in update_data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


@router.get("/export/complaints")
def export_complaints_csv(
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    complaints = db.query(models.Complaint).order_by(models.Complaint.id.desc()).all()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["ID", "User ID", "Subject", "Category", "Status", "Admin Response", "Created At"])
    for c in complaints:
        writer.writerow([c.id, c.user_id, c.subject, c.category, c.status, c.admin_response or "", c.created_at])
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=complaints_report.csv"},
    )


@router.get("/export/attendance")
def export_attendance_csv(
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    records = db.query(models.Attendance).order_by(models.Attendance.attendance_date.desc()).all()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["ID", "Student ID", "Timetable ID", "Date", "Status", "Marked At"])
    for r in records:
        writer.writerow([r.id, r.student_id, r.timetable_id, r.attendance_date, r.status, r.marked_at])
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance_report.csv"},
    )
