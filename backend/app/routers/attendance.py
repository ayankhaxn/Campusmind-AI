import hashlib
import hmac
import time as time_mod
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.utils.dependencies import get_db, require_roles

router = APIRouter(
    prefix="/api/attendance",
    tags=["Attendance & QR"]
)


def _compute_stats(records: list[models.Attendance]) -> tuple[int, int, int, int, float, int, int]:
    total = len(records)
    present = sum(1 for r in records if r.status == "Present")
    absent = sum(1 for r in records if r.status == "Absent")
    late = sum(1 for r in records if r.status == "Late")
    attended = present + late
    percentage = round(attended / total * 100, 2) if total else 0.0

    # Bunk Calculator (75% rule):
    # If < 75%: (attended + x) / (total + x) >= 0.75 => x >= 3*total - 4*attended
    # If >= 75%: attended / (total + b) >= 0.75 => b <= (4*attended - 3*total) / 3
    if total == 0:
        needed = 0
        bunks = 0
    elif percentage < 75.0:
        needed = max(0, 3 * total - 4 * attended)
        bunks = 0
    else:
        needed = 0
        bunks = max(0, (4 * attended - 3 * total) // 3)

    return total, present, absent, late, percentage, needed, bunks


def _qr_code_for_window(session: models.QRAttendanceSession, window_idx: int) -> str:
    msg = f"{session.id}:{window_idx}".encode()
    sig = hmac.new(session.secret_token.encode(), msg, hashlib.sha256).hexdigest()[:10].upper()
    return f"CMQR-{session.id}-{window_idx}-{sig}"


def _current_qr_payload(session: models.QRAttendanceSession) -> tuple[str, int]:
    now_ts = int(time_mod.time())
    rot = max(5, session.rotation_seconds)
    window_idx = now_ts // rot
    seconds_left = rot - (now_ts % rot)
    return _qr_code_for_window(session, window_idx), seconds_left


@router.get("/my", response_model=list[schemas.AttendanceResponse])
def get_my_attendance(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("student"))
):
    student = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student profile not found. Contact administration."
        )

    return (
        db.query(models.Attendance)
        .filter(models.Attendance.student_id == student.id)
        .order_by(models.Attendance.attendance_date.desc())
        .all()
    )


@router.get("/my/summary", response_model=schemas.AttendanceSummaryResponse)
def get_my_attendance_summary(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("student"))
):
    student = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student profile not found. Contact administration."
        )

    records = db.query(models.Attendance).filter(
        models.Attendance.student_id == student.id
    ).all()

    total, present, absent, late, percentage, needed, bunks = _compute_stats(records)

    timetable_ids = {r.timetable_id for r in records}
    subject_map: dict[int, str] = {}
    if timetable_ids:
        timetables = db.query(models.Timetable).filter(
            models.Timetable.id.in_(timetable_ids)
        ).all()
        subject_map = {t.id: t.subject for t in timetables}

    grouped: dict[str, list[models.Attendance]] = defaultdict(list)
    for r in records:
        subject_name = subject_map.get(r.timetable_id, "Unknown Subject")
        grouped[subject_name].append(r)

    subject_wise = []
    for subject_name, sub_records in sorted(grouped.items()):
        s_total, s_present, s_absent, s_late, s_pct, s_needed, s_bunks = _compute_stats(sub_records)
        subject_wise.append(
            schemas.SubjectAttendanceSummary(
                subject=subject_name,
                total_classes=s_total,
                present=s_present,
                absent=s_absent,
                late=s_late,
                attendance_percentage=s_pct,
                classes_needed_for_75=s_needed,
                safe_bunks_available=s_bunks,
            )
        )

    return schemas.AttendanceSummaryResponse(
        total_classes=total,
        present=present,
        absent=absent,
        late=late,
        attendance_percentage=percentage,
        classes_needed_for_75=needed,
        safe_bunks_available=bunks,
        subject_wise=subject_wise
    )


@router.post(
    "/",
    response_model=schemas.AttendanceResponse,
    status_code=status.HTTP_201_CREATED
)
def mark_attendance(
    attendance_data: schemas.AttendanceCreate,
    response: Response,
    db: Session = Depends(get_db),
    staff=Depends(require_roles("admin", "faculty"))
):
    student = db.query(models.Student).filter(
        models.Student.id == attendance_data.student_id
    ).first()

    if student is None:
        raise HTTPException(status_code=404, detail="Student profile not found")

    timetable = db.query(models.Timetable).filter(
        models.Timetable.id == attendance_data.timetable_id
    ).first()

    if timetable is None:
        raise HTTPException(status_code=404, detail="Timetable entry not found")

    if (
        student.department_id != timetable.department_id
        or student.semester != timetable.semester
    ):
        raise HTTPException(
            status_code=400,
            detail="Student does not belong to this department and semester"
        )

    existing = db.query(models.Attendance).filter(
        models.Attendance.student_id == attendance_data.student_id,
        models.Attendance.timetable_id == attendance_data.timetable_id,
        models.Attendance.attendance_date == attendance_data.attendance_date
    ).first()

    if existing is not None:
        if existing.status == attendance_data.status:
            response.status_code = status.HTTP_200_OK
            return existing
        raise HTTPException(
            status_code=409,
            detail=(
                "Attendance already has a different status for this class and date. "
                f"Current status: {existing.status}."
            )
        )

    new_record = models.Attendance(**attendance_data.model_dump())

    db.add(new_record)
    db.commit()
    db.refresh(new_record)

    return new_record


@router.post(
    "/bulk",
    response_model=list[schemas.AttendanceResponse],
    status_code=status.HTTP_201_CREATED
)
def mark_attendance_bulk(
    bulk_data: schemas.AttendanceBulkCreate,
    db: Session = Depends(get_db),
    staff=Depends(require_roles("admin", "faculty"))
):
    timetable = db.query(models.Timetable).filter(
        models.Timetable.id == bulk_data.timetable_id
    ).first()

    if timetable is None:
        raise HTTPException(status_code=404, detail="Timetable entry not found")

    seen_ids: set[int] = set()
    created_records: list[models.Attendance] = []

    for item in bulk_data.records:
        if item.student_id in seen_ids:
            raise HTTPException(
                status_code=400,
                detail=f"Duplicate student_id {item.student_id} in bulk request"
            )
        seen_ids.add(item.student_id)

        student = db.query(models.Student).filter(
            models.Student.id == item.student_id
        ).first()
        if student is None:
            raise HTTPException(
                status_code=404,
                detail=f"Student profile {item.student_id} not found"
            )

        if (
            student.department_id != timetable.department_id
            or student.semester != timetable.semester
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Student {item.student_id} does not belong to this department and semester"
            )

        existing = db.query(models.Attendance).filter(
            models.Attendance.student_id == item.student_id,
            models.Attendance.timetable_id == bulk_data.timetable_id,
            models.Attendance.attendance_date == bulk_data.attendance_date
        ).first()
        if existing is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Attendance already marked for student {item.student_id} on {bulk_data.attendance_date}"
            )

        record = models.Attendance(
            student_id=item.student_id,
            timetable_id=bulk_data.timetable_id,
            attendance_date=bulk_data.attendance_date,
            status=item.status
        )
        db.add(record)
        created_records.append(record)

    db.commit()
    for record in created_records:
        db.refresh(record)

    return created_records


# ROTATING QR ATTENDANCE ENDPOINTS

@router.post("/qr/start", response_model=schemas.QRSessionResponse, status_code=status.HTTP_201_CREATED)
def start_qr_session(
    payload: schemas.QRSessionCreate,
    db: Session = Depends(get_db),
    faculty=Depends(require_roles("faculty", "admin")),
):
    timetable = db.query(models.Timetable).filter(
        models.Timetable.id == payload.timetable_id
    ).first()
    if timetable is None:
        raise HTTPException(status_code=404, detail="Timetable entry not found")

    att_date = payload.attendance_date or date.today()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=payload.duration_minutes)

    session = models.QRAttendanceSession(
        timetable_id=timetable.id,
        faculty_id=faculty.id,
        attendance_date=att_date,
        secret_token=uuid.uuid4().hex + uuid.uuid4().hex[:16],
        rotation_seconds=payload.rotation_seconds,
        expires_at=expires_at,
        is_active=True,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    code, secs = _current_qr_payload(session)
    return schemas.QRSessionResponse(
        id=session.id,
        timetable_id=session.timetable_id,
        subject=timetable.subject,
        attendance_date=session.attendance_date,
        rotation_seconds=session.rotation_seconds,
        expires_at=session.expires_at,
        is_active=session.is_active,
        current_code=code,
        seconds_until_rotation=secs,
    )


@router.get("/qr/{session_id}/current", response_model=schemas.QRSessionResponse)
def get_current_qr_code(
    session_id: int,
    db: Session = Depends(get_db),
    faculty=Depends(require_roles("faculty", "admin")),
):
    session = db.query(models.QRAttendanceSession).filter(
        models.QRAttendanceSession.id == session_id
    ).first()
    if session is None:
        raise HTTPException(status_code=404, detail="QR session not found")

    now = datetime.now(timezone.utc)
    exp = session.expires_at if session.expires_at.tzinfo else session.expires_at.replace(tzinfo=timezone.utc)
    if not session.is_active or now > exp:
        session.is_active = False
        db.commit()
        raise HTTPException(status_code=410, detail="QR session has expired or stopped")

    timetable = db.query(models.Timetable).filter(models.Timetable.id == session.timetable_id).first()
    code, secs = _current_qr_payload(session)
    return schemas.QRSessionResponse(
        id=session.id,
        timetable_id=session.timetable_id,
        subject=timetable.subject if timetable else None,
        attendance_date=session.attendance_date,
        rotation_seconds=session.rotation_seconds,
        expires_at=session.expires_at,
        is_active=session.is_active,
        current_code=code,
        seconds_until_rotation=secs,
    )


@router.post("/qr/{session_id}/stop")
def stop_qr_session(
    session_id: int,
    db: Session = Depends(get_db),
    faculty=Depends(require_roles("faculty", "admin")),
):
    session = db.query(models.QRAttendanceSession).filter(
        models.QRAttendanceSession.id == session_id
    ).first()
    if session is None:
        raise HTTPException(status_code=404, detail="QR session not found")

    session.is_active = False
    db.commit()
    return {"message": "QR attendance session stopped"}


@router.post("/qr/scan", response_model=schemas.QRScanResponse)
def scan_qr_attendance(
    payload: schemas.QRScanRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("student")),
):
    student = db.query(models.Student).filter(
        models.Student.user_id == current_user.id
    ).first()
    if student is None:
        raise HTTPException(status_code=404, detail="Create your student profile before scanning attendance QR.")

    parts = payload.code.strip().split("-")
    if len(parts) != 4 or parts[0] != "CMQR":
        raise HTTPException(status_code=400, detail="Invalid QR code format")

    try:
        session_id = int(parts[1])
        window_idx = int(parts[2])
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid QR code payload")

    session = db.query(models.QRAttendanceSession).filter(
        models.QRAttendanceSession.id == session_id
    ).first()
    if session is None or not session.is_active:
        raise HTTPException(status_code=410, detail="QR attendance session is inactive or not found")

    now = datetime.now(timezone.utc)
    exp = session.expires_at if session.expires_at.tzinfo else session.expires_at.replace(tzinfo=timezone.utc)
    if now > exp:
        session.is_active = False
        db.commit()
        raise HTTPException(status_code=410, detail="QR attendance session has expired")

    rot = max(5, session.rotation_seconds)
    current_window = int(time_mod.time()) // rot
    # Allow current window or immediate previous window (grace period for scan latency)
    if window_idx not in {current_window, current_window - 1}:
        raise HTTPException(status_code=400, detail="QR code expired! Please scan the latest rotating QR on screen.")

    expected_code = _qr_code_for_window(session, window_idx)
    if not hmac.compare_digest(payload.code.strip().upper(), expected_code):
        raise HTTPException(status_code=400, detail="QR verification failed (invalid signature)")

    timetable = db.query(models.Timetable).filter(models.Timetable.id == session.timetable_id).first()
    if timetable is None:
        raise HTTPException(status_code=404, detail="Timetable entry not found")

    if (
        student.department_id != timetable.department_id
        or student.semester != timetable.semester
    ):
        raise HTTPException(
            status_code=403,
            detail="You are not enrolled in this class's department and semester"
        )

    existing = db.query(models.Attendance).filter(
        models.Attendance.student_id == student.id,
        models.Attendance.timetable_id == timetable.id,
        models.Attendance.attendance_date == session.attendance_date,
    ).first()
    if existing:
        return schemas.QRScanResponse(
            message="Attendance already recorded for today's class",
            subject=timetable.subject,
            attendance_date=session.attendance_date,
            status=existing.status,
        )

    record = models.Attendance(
        student_id=student.id,
        timetable_id=timetable.id,
        attendance_date=session.attendance_date,
        status="Present",
    )
    db.add(record)
    db.commit()

    return schemas.QRScanResponse(
        message="Attendance marked Present via QR!",
        subject=timetable.subject,
        attendance_date=session.attendance_date,
        status="Present",
    )


@router.get(
    "/admin/all",
    response_model=list[schemas.AttendanceResponse]
)
def get_all_attendance(
    student_id: int | None = None,
    timetable_id: int | None = None,
    attendance_date: date | None = None,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    staff=Depends(require_roles("admin", "faculty"))
):
    query = db.query(models.Attendance)

    if student_id is not None:
        query = query.filter(models.Attendance.student_id == student_id)

    if timetable_id is not None:
        query = query.filter(models.Attendance.timetable_id == timetable_id)

    if attendance_date is not None:
        query = query.filter(models.Attendance.attendance_date == attendance_date)

    if status_filter and status_filter.strip():
        query = query.filter(models.Attendance.status == status_filter.strip())

    return query.order_by(models.Attendance.attendance_date.desc()).all()


@router.put(
    "/admin/{attendance_id}",
    response_model=schemas.AttendanceResponse
)
def update_attendance(
    attendance_id: int,
    attendance_data: schemas.AttendanceUpdate,
    db: Session = Depends(get_db),
    staff=Depends(require_roles("admin", "faculty"))
):
    record = db.query(models.Attendance).filter(
        models.Attendance.id == attendance_id
    ).first()

    if record is None:
        raise HTTPException(status_code=404, detail="Attendance record not found")

    record.status = attendance_data.status

    db.commit()
    db.refresh(record)

    return record


@router.delete("/admin/{attendance_id}")
def delete_attendance(
    attendance_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin"))
):
    record = db.query(models.Attendance).filter(
        models.Attendance.id == attendance_id
    ).first()

    if record is None:
        raise HTTPException(status_code=404, detail="Attendance record not found")

    db.delete(record)
    db.commit()

    return {"message": "Attendance record deleted successfully"}
