import os
import sys
import tempfile
from pathlib import Path

# Use an isolated temporary SQLite database before importing app modules
_tmp_dir = tempfile.mkdtemp(prefix="campusmind_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir) / 'test_campusmind.db'}"
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-pytest-only-32chars")

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from fastapi.testclient import TestClient

from app import models
from app.database import SessionLocal
from app.main import app
from app.services import chat_service


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _register_and_login(client: TestClient, full_name: str, email: str, password: str, make_admin: bool = False) -> tuple[str, dict]:
    reg_res = client.post(
        "/api/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert reg_res.status_code == 201, reg_res.text

    if make_admin:
        db = SessionLocal()
        try:
            user = db.query(models.User).filter(models.User.email == email.lower()).first()
            user.role = "admin"
            db.commit()
        finally:
            db.close()

    login_res = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200, login_res.text
    data = login_res.json()
    return data["access_token"], data["user"]


def test_health_and_root(client: TestClient):
    r1 = client.get("/")
    assert r1.status_code == 200
    assert r1.json()["status"] == "Running"
    assert r1.json()["college"] == "CampusMindAI"
    assert r1.json()["application"] == "CampusMindAI"

    r2 = client.get("/api/health")
    assert r2.status_code == 200
    assert r2.json()["status"] == "healthy"
    assert r2.json()["application"] == "CampusMindAI"

    settings = client.get("/api/settings/")
    assert settings.status_code == 200
    assert settings.json()["college_name"] == "CampusMindAI"


def test_full_campusmind_backend_flow(client: TestClient, monkeypatch):
    # Mock Gemini so tests run deterministically offline
    def fake_gemini(prompt: str) -> str:
        assert "VERIFIED COLLEGE KNOWLEDGE" in prompt
        assert "Always answer in clear, natural English" in prompt
        return "Mocked Gemini Answer: Demo campus admissions follow the published prospectus."

    monkeypatch.setattr(chat_service, "_generate_with_gemini", fake_gemini)

    # 1. Auth: register admin & student
    admin_token, admin_user = _register_and_login(
        client, "Admin User", "admin@campusmind.ai", "AdminPass123!", make_admin=True
    )
    student_token, student_user = _register_and_login(
        client, "Ayan Khan", "ayan@campusmind.ai", "StudentPass123!", make_admin=False
    )
    assert admin_user["role"] == "admin"
    assert student_user["role"] == "student"

    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    student_headers = {"Authorization": f"Bearer {student_token}"}

    # Update profile name
    me_res = client.put("/api/auth/me", json={"full_name": "Mohd. Ayan Khan"}, headers=student_headers)
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Mohd. Ayan Khan"

    # 2. Departments CRUD + partial update
    dept_res = client.post(
        "/api/departments/",
        json={"name": "Artificial Intelligence & Data Science", "code": "aids", "description": "AI & DS dept"},
        headers=admin_headers,
    )
    assert dept_res.status_code == 201, dept_res.text
    dept = dept_res.json()
    assert dept["code"] == "AIDS"

    dept_upd = client.put(
        f"/api/departments/{dept['id']}",
        json={"description": "AI & Data Science demo department"},
        headers=admin_headers,
    )
    assert dept_upd.status_code == 200
    assert dept_upd.json()["description"] == "AI & Data Science demo department"

    # Student cannot create department
    forbidden = client.post(
        "/api/departments/",
        json={"name": "Test", "code": "TST"},
        headers=student_headers,
    )
    assert forbidden.status_code == 403

    # 3. Student profile + Admin student listing
    sp_res = client.post(
        "/api/students/me",
        json={
            "enrollment_number": "0832ad241038",
            "department_id": dept["id"],
            "semester": 5,
            "phone": "9876543210",
        },
        headers=student_headers,
    )
    assert sp_res.status_code == 201, sp_res.text
    student_profile = sp_res.json()
    assert student_profile["enrollment_number"] == "0832AD241038"

    admin_students = client.get("/api/students/admin/all?q=0832AD", headers=admin_headers)
    assert admin_students.status_code == 200
    assert len(admin_students.json()) == 1
    assert admin_students.json()[0]["email"] == "ayan@campusmind.ai"

    # Department delete protection when referenced by student
    del_dept = client.delete(f"/api/departments/{dept['id']}", headers=admin_headers)
    assert del_dept.status_code == 409

    # 4. FAQs CRUD + search + partial update
    faq_res = client.post(
        "/api/faqs/",
        json={
            "question": "What is the admission process at the demo campus?",
            "answer": "Admissions are handled by the demo campus admissions office. Refer to its official prospectus for current dates.",
            "category": "Admissions",
        },
        headers=admin_headers,
    )
    assert faq_res.status_code == 201
    faq = faq_res.json()

    faq_search = client.get("/api/faqs/?q=admissions%20office")
    assert faq_search.status_code == 200
    assert len(faq_search.json()) == 1

    faq_upd = client.put(
        f"/api/faqs/{faq['id']}",
        json={"category": "Admissions"},
        headers=admin_headers,
    )
    assert faq_upd.status_code == 200

    # 5. Notices (draft vs published)
    draft_res = client.post(
        "/api/notices/",
        json={"title": "Internal Draft Notice", "content": "Draft only", "category": "Exams", "is_published": False},
        headers=admin_headers,
    )
    assert draft_res.status_code == 201

    pub_res = client.post(
        "/api/notices/",
        json={"title": "Sample Exam Form Notice", "content": "Submit exam forms by the published deadline.", "category": "Exams", "is_published": True},
        headers=admin_headers,
    )
    assert pub_res.status_code == 201

    public_notices = client.get("/api/notices/")
    assert public_notices.status_code == 200
    assert len(public_notices.json()) == 1
    assert public_notices.json()[0]["title"] == "Sample Exam Form Notice"

    # 6. Timetable CRUD + /my
    tt_res = client.post(
        "/api/timetable/",
        json={
            "department_id": dept["id"],
            "semester": 5,
            "day_of_week": "Monday",
            "subject": "Natural Language Processing",
            "faculty_name": "Prof. Dheeraj Vishwakarma",
            "start_time": "09:30:00",
            "end_time": "10:30:00",
            "room": "AI-201",
        },
        headers=admin_headers,
    )
    assert tt_res.status_code == 201, tt_res.text
    timetable_entry = tt_res.json()

    my_tt = client.get("/api/timetable/my?day_of_week=monday", headers=student_headers)
    assert my_tt.status_code == 200
    assert len(my_tt.json()) == 1

    # 7. Attendance mark + date filter bugfix verification + summary
    att_res = client.post(
        "/api/attendance/",
        json={
            "student_id": student_profile["id"],
            "timetable_id": timetable_entry["id"],
            "attendance_date": "2026-12-06",
            "status": "Present",
        },
        headers=admin_headers,
    )
    assert att_res.status_code == 201, att_res.text

    # Previously failed due to str vs Date SQLAlchemy type mismatch
    att_filter = client.get(
        "/api/attendance/admin/all?attendance_date=2026-12-06",
        headers=admin_headers,
    )
    assert att_filter.status_code == 200, att_filter.text
    assert len(att_filter.json()) == 1

    att_summary = client.get("/api/attendance/my/summary", headers=student_headers)
    assert att_summary.status_code == 200
    summary_data = att_summary.json()
    assert summary_data["attendance_percentage"] == 100.0
    assert summary_data["subject_wise"][0]["subject"] == "Natural Language Processing"

    # 8. Complaints workflow
    comp_res = client.post(
        "/api/complaints/",
        json={
            "subject": "Lab Wi-Fi slow",
            "description": "Wi-Fi in AI lab disconnects frequently during practicals.",
            "category": "Facilities",
        },
        headers=student_headers,
    )
    assert comp_res.status_code == 201
    comp = comp_res.json()

    comp_upd = client.put(
        f"/api/complaints/admin/{comp['id']}",
        json={"status": "Resolved", "admin_response": "Router replaced."},
        headers=admin_headers,
    )
    assert comp_upd.status_code == 200
    assert comp_upd.json()["status"] == "Resolved"

    # 9. Chatbot + Multi-turn History + Retrieval + Analytics
    chat_res_1 = client.post(
        "/api/chat",
        json={"question": "Tell me about the demo campus admission process"},
    )
    assert chat_res_1.status_code == 200, chat_res_1.text
    chat_data_1 = chat_res_1.json()
    assert "Mocked Gemini Answer" in chat_data_1["answer"]
    assert chat_data_1["intent"] == "admissions"
    assert len(chat_data_1["sources"]) >= 1
    session_id = chat_data_1["session_id"]

    # Second turn in same session (authenticated student)
    chat_res_2 = client.post(
        "/api/chat",
        json={"question": "What about the sample exam form notice?", "session_id": session_id},
        headers=student_headers,
    )
    assert chat_res_2.status_code == 200
    assert chat_res_2.json()["intent"] in {"exams", "notices"}

    history_res = client.get(f"/api/chat/sessions/{session_id}", headers=student_headers)
    assert history_res.status_code == 200
    assert len(history_res.json()["messages"]) == 4  # 2 user + 2 assistant

    analytics_res = client.get("/api/chat/admin/analytics", headers=admin_headers)
    assert analytics_res.status_code == 200
    assert analytics_res.json()["total_queries"] == 2

    # 10. Admin dashboard & user management
    dash_res = client.get("/api/admin/dashboard", headers=admin_headers)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_students"] == 1
    assert dash["total_chat_queries"] == 2

    users_res = client.get("/api/admin/users", headers=admin_headers)
    assert users_res.status_code == 200
    assert len(users_res.json()) == 2

    # Admin cannot deactivate self
    self_deact = client.patch(
        f"/api/admin/users/{admin_user['id']}",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert self_deact.status_code == 400

    # Admin can deactivate & reactivate student
    deact = client.patch(
        f"/api/admin/users/{student_user['id']}",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    react = client.patch(
        f"/api/admin/users/{student_user['id']}",
        json={"is_active": True},
        headers=admin_headers,
    )
    assert react.status_code == 200
    assert react.json()["is_active"] is True


def test_bulk_attendance_and_chat_fallback(client: TestClient, monkeypatch):
    # Create a second student and test bulk attendance + delete
    admin_login = client.post(
        "/api/auth/login",
        json={"email": "admin@campusmind.ai", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    s2_token, _ = _register_and_login(
        client, "Nitish Tiwari", "nitish@campusmind.ai", "NitishPass123!"
    )
    s2_headers = {"Authorization": f"Bearer {s2_token}"}

    depts = client.get("/api/departments/").json()
    dept_id = depts[0]["id"]

    s2_profile = client.post(
        "/api/students/me",
        json={"enrollment_number": "0832AD241042", "department_id": dept_id, "semester": 5},
        headers=s2_headers,
    ).json()

    timetables = client.get("/api/timetable/", headers=admin_headers).json()
    tt_id = timetables[0]["id"]

    bulk_res = client.post(
        "/api/attendance/bulk",
        json={
            "timetable_id": tt_id,
            "attendance_date": "2026-12-07",
            "records": [{"student_id": s2_profile["id"], "status": "Late"}],
        },
        headers=admin_headers,
    )
    assert bulk_res.status_code == 201, bulk_res.text
    att_id = bulk_res.json()[0]["id"]

    del_att = client.delete(f"/api/attendance/admin/{att_id}", headers=admin_headers)
    assert del_att.status_code == 200

    manual_attendance = {
        "student_id": s2_profile["id"],
        "timetable_id": tt_id,
        "attendance_date": "2026-12-07",
        "status": "Late",
    }
    first_mark = client.post(
        "/api/attendance/",
        json=manual_attendance,
        headers=admin_headers,
    )
    assert first_mark.status_code == 201, first_mark.text
    duplicate_mark = client.post(
        "/api/attendance/",
        json=manual_attendance,
        headers=admin_headers,
    )
    assert duplicate_mark.status_code == 200
    assert duplicate_mark.json()["id"] == first_mark.json()["id"]
    conflicting_mark = client.post(
        "/api/attendance/",
        json={**manual_attendance, "status": "Present"},
        headers=admin_headers,
    )
    assert conflicting_mark.status_code == 409
    cleanup_mark = client.delete(
        f"/api/attendance/admin/{first_mark.json()['id']}",
        headers=admin_headers,
    )
    assert cleanup_mark.status_code == 200

    # Test grounded fallback when Gemini fails
    def failing_gemini(prompt: str) -> str:
        raise RuntimeError("Simulated Gemini outage")

    monkeypatch.setattr(chat_service, "_generate_with_gemini", failing_gemini)

    fallback_chat = client.post(
        "/api/chat",
        json={"question": "What is the admission process at the demo campus?"},
        headers=s2_headers,
    )
    assert fallback_chat.status_code == 200
    assert "admissions office" in fallback_chat.json()["answer"]
    sid = fallback_chat.json()["session_id"]

    sessions_res = client.get("/api/chat/sessions", headers=s2_headers)
    assert sessions_res.status_code == 200
    assert any(s["session_id"] == sid for s in sessions_res.json())

    del_sess = client.delete(f"/api/chat/sessions/{sid}", headers=s2_headers)
    assert del_sess.status_code == 200



def test_v2_faculty_pdf_rag_qr_deadlines_assignments_ai_tools(client: TestClient, monkeypatch):
    from datetime import date, datetime, timedelta, timezone

    def fake_gemini(prompt: str) -> str:
        if "multiple-choice quiz" in prompt.lower():
            return '[{"question":"What is tokenization?","options":["Splitting text","Sorting","Hashing","None"],"correct_answer":"Splitting text","explanation":"Splits text into tokens."}]'
        if "match_percentage" in prompt:
            return '{"match_percentage":84,"summary":"Strong Python & ML match.","matched_skills":["Python","FastAPI"],"missing_skills":["Docker"],"recommendations":["Add Docker project"]}'
        return "Mocked Gemini Response: Tokenization splits text into tokens [Source: nlp_notes.txt, Page 1]."

    monkeypatch.setattr(chat_service, "_generate_with_gemini", fake_gemini)

    admin_login = client.post(
        "/api/auth/login",
        json={"email": "admin@campusmind.ai", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # Faculty accounts start as students and require an admin role assignment.
    fac_reg = client.post(
        "/api/auth/register",
        json={"full_name": "Prof. Sharma", "email": "sharma@campusmind.ai", "password": "FacultyPass123!"},
    )
    assert fac_reg.status_code == 201, fac_reg.text
    assert fac_reg.json()["role"] == "student"
    unapproved_login = client.post(
        "/api/auth/login",
        json={"email": "sharma@campusmind.ai", "password": "FacultyPass123!"},
    )
    unapproved_headers = {
        "Authorization": f"Bearer {unapproved_login.json()['access_token']}"
    }
    assert client.get("/api/assignments/", headers=unapproved_headers).json() == []
    rejected_faculty_role = client.post(
        "/api/auth/register",
        json={"full_name": "Unapproved Faculty", "email": "unapproved@campusmind.ai", "password": "FacultyPass123!", "role": "faculty"},
    )
    assert rejected_faculty_role.status_code == 422
    promoted_faculty = client.patch(
        f"/api/admin/users/{fac_reg.json()['id']}",
        json={"role": "faculty"},
        headers=admin_headers,
    )
    assert promoted_faculty.status_code == 200
    assert promoted_faculty.json()["role"] == "faculty"

    fac_login = client.post(
        "/api/auth/login",
        json={"email": "sharma@campusmind.ai", "password": "FacultyPass123!"},
    )
    fac_headers = {"Authorization": f"Bearer {fac_login.json()['access_token']}"}

    student_login = client.post(
        "/api/auth/login",
        json={"email": "ayan@campusmind.ai", "password": "StudentPass123!"},
    )
    student_headers = {"Authorization": f"Bearer {student_login.json()['access_token']}"}

    depts = client.get("/api/departments/").json()
    dept_id = depts[0]["id"]
    other_dept = client.post(
        "/api/departments/",
        json={
            "name": "Restricted Research Department",
            "code": "RRD",
            "description": "Department used for cross-scope access tests.",
        },
        headers=admin_headers,
    )
    assert other_dept.status_code == 201
    other_dept_id = other_dept.json()["id"]
    timetables = client.get("/api/timetable/", headers=admin_headers).json()
    tt_id = timetables[0]["id"]

    # 2. Faculty uploads notes file -> auto-indexed for AI Chatbot with page citation
    upload_res = client.post(
        "/api/documents/upload",
        data={"title": "NLP Tokenization Guide", "category": "Notes", "doc_type": "note", "subject": "NLP", "department_id": str(dept_id), "semester": "5"},
        files={"file": ("nlp_notes.txt", b"Tokenization splits text into tokens and removes stopwords.", "text/plain")},
        headers=fac_headers,
    )
    assert upload_res.status_code == 201, upload_res.text
    doc = upload_res.json()
    assert doc["file_name"] == "nlp_notes.txt"
    assert doc["page_count"] == 1
    oversized_upload = client.post(
        "/api/documents/upload",
        data={
            "title": "Oversized notes",
            "category": "Notes",
            "doc_type": "note",
            "subject": "NLP",
        },
        files={
            "file": (
                "oversized.txt",
                b"x" * (10 * 1024 * 1024 + 1),
                "text/plain",
            )
        },
        headers=fac_headers,
    )
    assert oversized_upload.status_code == 413
    assert client.get("/api/documents/").status_code == 401
    assert client.get(f"/api/documents/{doc['id']}/download").status_code == 401
    student_docs = client.get("/api/documents/", headers=student_headers)
    assert student_docs.status_code == 200
    assert any(item["id"] == doc["id"] for item in student_docs.json())

    restricted_doc = client.post(
        "/api/documents/",
        json={
            "title": "Restricted Department Research",
            "category": "Notes",
            "doc_type": "note",
            "department_id": other_dept_id,
            "semester": 5,
            "subject": "Restricted Research",
            "content": "Quasarlattice sentinel contains a private department-only term.",
        },
        headers=fac_headers,
    )
    assert restricted_doc.status_code == 201
    restricted_doc_id = restricted_doc.json()["id"]
    refreshed_student_docs = client.get("/api/documents/", headers=student_headers)
    assert refreshed_student_docs.status_code == 200
    assert all(item["id"] != restricted_doc_id for item in refreshed_student_docs.json())
    assert client.get(
        f"/api/documents/{restricted_doc_id}/download",
        headers=student_headers,
    ).status_code == 404
    assert client.post(
        "/api/ai-tools/summarize",
        json={"document_id": restricted_doc_id},
        headers=student_headers,
    ).status_code == 404

    rag_chat = client.post(
        "/api/chat",
        json={"question": "What does tokenization do in NLP?"},
        headers=student_headers,
    )
    assert rag_chat.status_code == 200, rag_chat.text
    sources = rag_chat.json()["sources"]
    assert any(s.get("file_name") == "nlp_notes.txt" and s.get("page_number") == 1 for s in sources)
    private_chat = client.post(
        "/api/chat",
        json={"question": "Explain quasarlattice sentinel"},
        headers=student_headers,
    )
    assert private_chat.status_code == 200
    assert all(source["id"] != restricted_doc_id for source in private_chat.json()["sources"])

    # 3. Deadlines & 7/3/1-day alerts
    due = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    dl_res = client.post(
        "/api/deadlines/",
        json={"title": "Semester Fee Deadline", "category": "Fees", "due_date": due, "late_fee_info": "INR 500 late fee"},
        headers=admin_headers,
    )
    assert dl_res.status_code == 201, dl_res.text
    assert dl_res.json()["alert_level"] in {"urgent", "critical"}

    alerts_res = client.get("/api/deadlines/alerts", headers=student_headers)
    assert alerts_res.status_code == 200
    assert alerts_res.json()["total_alerts"] >= 1

    # 4. Rotating QR Attendance Start & Student Scan + Bunk Calculator
    qr_start = client.post(
        "/api/attendance/qr/start",
        json={"timetable_id": tt_id, "attendance_date": str(date.today()), "duration_minutes": 10, "rotation_seconds": 15},
        headers=fac_headers,
    )
    assert qr_start.status_code == 201, qr_start.text
    qr_code = qr_start.json()["current_code"]

    qr_scan = client.post(
        "/api/attendance/qr/scan",
        json={"code": qr_code},
        headers=student_headers,
    )
    assert qr_scan.status_code == 200, qr_scan.text
    assert qr_scan.json()["status"] == "Present"

    summary = client.get("/api/attendance/my/summary", headers=student_headers)
    assert summary.status_code == 200
    assert "safe_bunks_available" in summary.json()
    assert "classes_needed_for_75" in summary.json()

    # 5. Assignments create -> submit -> grade
    asg_res = client.post(
        "/api/assignments/",
        data={"title": "NLP Lab 1", "description": "Build a simple tokenizer", "subject": "NLP", "due_date": due, "max_marks": "20", "department_id": str(dept_id), "semester": "5"},
        headers=fac_headers,
    )
    assert asg_res.status_code == 201, asg_res.text
    asg_id = asg_res.json()["id"]
    other_assignment = client.post(
        "/api/assignments/",
        data={
            "title": "Restricted Department Assignment",
            "description": "Assignment only for another department",
            "subject": "Restricted Research",
            "due_date": due,
            "max_marks": "20",
            "department_id": str(other_dept_id),
            "semester": "5",
        },
        headers=fac_headers,
    )
    assert other_assignment.status_code == 201
    student_assignments = client.get("/api/assignments/", headers=student_headers)
    assert student_assignments.status_code == 200
    assert all(
        item["id"] != other_assignment.json()["id"]
        for item in student_assignments.json()
    )
    assert client.get(
        f"/api/assignments/{other_assignment.json()['id']}/download",
        headers=student_headers,
    ).status_code == 404

    sub_res = client.post(
        f"/api/assignments/{asg_id}/submit",
        data={"remarks": "Completed"},
        files={"file": ("lab1.txt", b"print('tokenizer')", "text/plain")},
        headers=student_headers,
    )
    assert sub_res.status_code == 200, sub_res.text
    sub_id = sub_res.json()["id"]

    second_faculty = client.post(
        "/api/auth/register",
        json={
            "full_name": "Another Faculty",
            "email": "another-faculty@campusmind.ai",
            "password": "FacultyPass123!",
        },
    )
    assert second_faculty.status_code == 201
    promotion = client.patch(
        f"/api/admin/users/{second_faculty.json()['id']}",
        json={"role": "faculty"},
        headers=admin_headers,
    )
    assert promotion.status_code == 200
    second_faculty_login = client.post(
        "/api/auth/login",
        json={
            "email": "another-faculty@campusmind.ai",
            "password": "FacultyPass123!",
        },
    )
    second_faculty_headers = {
        "Authorization": f"Bearer {second_faculty_login.json()['access_token']}"
    }
    assert client.get(
        f"/api/assignments/{asg_id}/submissions",
        headers=second_faculty_headers,
    ).status_code == 403
    assert client.get(
        f"/api/assignments/submissions/{sub_id}/download",
        headers=second_faculty_headers,
    ).status_code == 403
    assert client.put(
        f"/api/assignments/submissions/{sub_id}/grade",
        json={"marks": 10, "feedback": "Not your assignment", "status": "Graded"},
        headers=second_faculty_headers,
    ).status_code == 403

    grade_res = client.put(
        f"/api/assignments/submissions/{sub_id}/grade",
        json={"marks": 18, "feedback": "Well done", "status": "Graded"},
        headers=fac_headers,
    )
    assert grade_res.status_code == 200
    assert grade_res.json()["marks"] == 18

    # 6. AI Tools: Summarize, Quiz Maker, Resume Matcher, Doubt Heatmap
    sum_res = client.post("/api/ai-tools/summarize", json={"document_id": doc["id"]}, headers=student_headers)
    assert sum_res.status_code == 200

    quiz_res = client.post("/api/ai-tools/generate-quiz", json={"document_id": doc["id"], "num_questions": 1, "mode": "quiz"}, headers=fac_headers)
    assert quiz_res.status_code == 200
    assert len(quiz_res.json()["questions"]) >= 1

    resume_res = client.post(
        "/api/ai-tools/resume-match",
        data={"job_description": "Looking for Python FastAPI ML engineer", "resume_text": "Experienced in Python and FastAPI"},
        headers=student_headers,
    )
    assert resume_res.status_code == 200
    assert resume_res.json()["match_percentage"] == 84

    heatmap_res = client.get("/api/ai-tools/doubt-heatmap", headers=fac_headers)
    assert heatmap_res.status_code == 200
    assert heatmap_res.json()["total_student_questions"] >= 1

    # 7. White-label SaaS settings & Admin analytics overview
    set_upd = client.put(
        "/api/settings/",
        json={"college_name": "CampusMind Demo University", "short_name": "CDU", "primary_color": "#0ea5e9"},
        headers=admin_headers,
    )
    assert set_upd.status_code == 200
    assert set_upd.json()["short_name"] == "CDU"

    ov_res = client.get("/api/admin/analytics/overview", headers=admin_headers)
    assert ov_res.status_code == 200
    assert "intent_breakdown" in ov_res.json()


def test_chat_answers_general_questions_without_campus_sources(client: TestClient, monkeypatch):
    prompt_values = []

    def fake_gemini(prompt: str) -> str:
        prompt_values.append(prompt)
        return "Machine learning is a field of AI where systems learn patterns from data."

    monkeypatch.setattr(chat_service, "retrieve_relevant_sources", lambda *args, **kwargs: [])
    monkeypatch.setattr(chat_service, "_build_student_context", lambda *args, **kwargs: "")
    monkeypatch.setattr(chat_service, "_generate_with_gemini", fake_gemini)

    response = client.post("/api/chat", json={"question": "What is machine learning?"})

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["intent"] == "general"
    assert data["sources"] == []
    assert "Machine learning is a field of AI" in data["answer"]
    assert "Answer the user's general question directly" in prompt_values[0]
    assert "Do not turn a general question into a question about" in prompt_values[0]
    assert "Always answer in clear, natural English" in prompt_values[0]
    assert "VERIFIED COLLEGE KNOWLEDGE" not in prompt_values[0]

    token, _ = _register_and_login(
        client,
        "General Chat Student",
        "general-chat-student@campusmind.ai",
        "GeneralChatPass123!",
    )
    authenticated_response = client.post(
        "/api/chat",
        json={"question": "Machine learning kya hota hai?"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert authenticated_response.status_code == 200, authenticated_response.text
    assert "Machine learning is a field of AI" in authenticated_response.json()["answer"]
    assert "Always answer in clear, natural English" in prompt_values[1]

    class TemporaryGeminiError(RuntimeError):
        code = 503

    def busy_gemini(prompt: str) -> str:
        raise TemporaryGeminiError("temporary overload")

    monkeypatch.setattr(chat_service, "_generate_with_gemini", busy_gemini)
    busy_response = client.post("/api/chat", json={"question": "What is Python?"})
    assert busy_response.status_code == 503
    assert "temporarily busy" in busy_response.json()["detail"]
