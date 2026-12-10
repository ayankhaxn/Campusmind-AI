from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# DEPARTMENT SCHEMAS

class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    code: str = Field(min_length=1, max_length=20)
    description: str | None = None


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    code: str | None = Field(default=None, min_length=1, max_length=20)
    description: str | None = None


class DepartmentResponse(BaseModel):
    id: int
    name: str
    code: str
    description: str | None

    model_config = ConfigDict(from_attributes=True)


# FAQ SCHEMAS

class FAQCreate(BaseModel):
    question: str = Field(min_length=3)
    answer: str = Field(min_length=1)
    category: str | None = None


class FAQUpdate(BaseModel):
    question: str | None = Field(default=None, min_length=3)
    answer: str | None = Field(default=None, min_length=1)
    category: str | None = None


class FAQResponse(BaseModel):
    id: int
    question: str
    answer: str
    category: str | None

    model_config = ConfigDict(from_attributes=True)


# CHATBOT SCHEMAS

class ChatSource(BaseModel):
    id: int
    source_type: Literal["faq", "notice", "department", "document", "note", "deadline"] = "faq"
    question: str
    answer: str
    category: str | None = None
    file_name: str | None = None
    page_number: int | None = None


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)


class ChatResponse(BaseModel):
    answer: str
    session_id: str
    intent: str
    sources: list[ChatSource]


class ChatMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    intent: str | None
    sources: list[ChatSource] = []
    created_at: datetime


class ChatSessionResponse(BaseModel):
    session_id: str
    title: str
    user_id: int | None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ChatHistoryResponse(BaseModel):
    session_id: str
    title: str
    messages: list[ChatMessageResponse]


# AUTHENTICATION SCHEMAS

class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["student"] = "student"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdateMe(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)


class UserAdminUpdate(BaseModel):
    role: Literal["student", "faculty", "admin"] | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# STUDENT SCHEMAS

class StudentCreate(BaseModel):
    enrollment_number: str = Field(min_length=1, max_length=50)
    department_id: int | None = None
    semester: int | None = Field(default=None, ge=1, le=8)
    phone: str | None = Field(default=None, max_length=20)


class StudentUpdate(BaseModel):
    enrollment_number: str | None = Field(default=None, min_length=1, max_length=50)
    department_id: int | None = None
    semester: int | None = Field(default=None, ge=1, le=8)
    phone: str | None = Field(default=None, max_length=20)


class StudentResponse(BaseModel):
    id: int
    user_id: int
    enrollment_number: str
    department_id: int | None
    semester: int | None
    phone: str | None

    model_config = ConfigDict(from_attributes=True)


class StudentAdminResponse(StudentResponse):
    full_name: str
    email: EmailStr
    is_active: bool
    department_name: str | None = None


# NOTICE SCHEMAS

class NoticeCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=1)
    category: str = Field(default="General", max_length=50)
    is_published: bool = True


class NoticeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    content: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, max_length=50)
    is_published: bool | None = None


class NoticeResponse(BaseModel):
    id: int
    title: str
    content: str
    category: str
    is_published: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# COMPLAINT SCHEMAS

class ComplaintCreate(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10)
    category: str = Field(default="General", max_length=50)


class ComplaintUpdate(BaseModel):
    status: Literal[
        "Open",
        "In Progress",
        "Resolved",
        "Rejected"
    ] | None = None
    admin_response: str | None = None


class ComplaintResponse(BaseModel):
    id: int
    user_id: int
    subject: str
    description: str
    category: str
    status: str
    admin_response: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# TIMETABLE SCHEMAS

class TimetableCreate(BaseModel):
    department_id: int
    semester: int = Field(ge=1, le=8)
    day_of_week: Literal[
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday"
    ]
    subject: str = Field(min_length=2, max_length=150)
    faculty_name: str | None = None
    start_time: time
    end_time: time
    room: str | None = None


class TimetableUpdate(BaseModel):
    department_id: int | None = None
    semester: int | None = Field(default=None, ge=1, le=8)
    day_of_week: Literal[
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday"
    ] | None = None
    subject: str | None = Field(default=None, min_length=2, max_length=150)
    faculty_name: str | None = None
    start_time: time | None = None
    end_time: time | None = None
    room: str | None = None


class TimetableResponse(BaseModel):
    id: int
    department_id: int
    semester: int
    day_of_week: str
    subject: str
    faculty_name: str | None
    start_time: time
    end_time: time
    room: str | None

    model_config = ConfigDict(from_attributes=True)


# ATTENDANCE SCHEMAS

class AttendanceCreate(BaseModel):
    student_id: int
    timetable_id: int
    attendance_date: date
    status: Literal["Present", "Absent", "Late"]


class AttendanceBulkItem(BaseModel):
    student_id: int
    status: Literal["Present", "Absent", "Late"]


class AttendanceBulkCreate(BaseModel):
    timetable_id: int
    attendance_date: date
    records: list[AttendanceBulkItem] = Field(min_length=1)


class AttendanceUpdate(BaseModel):
    status: Literal["Present", "Absent", "Late"]


class AttendanceResponse(BaseModel):
    id: int
    student_id: int
    timetable_id: int
    attendance_date: date
    status: str
    marked_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubjectAttendanceSummary(BaseModel):
    subject: str
    total_classes: int
    present: int
    absent: int
    late: int
    attendance_percentage: float
    classes_needed_for_75: int = 0
    safe_bunks_available: int = 0


class AttendanceSummaryResponse(BaseModel):
    total_classes: int
    present: int
    absent: int
    late: int
    attendance_percentage: float
    classes_needed_for_75: int = 0
    safe_bunks_available: int = 0
    subject_wise: list[SubjectAttendanceSummary] = []


# QR ATTENDANCE SCHEMAS

class QRSessionCreate(BaseModel):
    timetable_id: int
    attendance_date: date | None = None
    duration_minutes: int = Field(default=10, ge=1, le=120)
    rotation_seconds: int = Field(default=12, ge=5, le=60)


class QRSessionResponse(BaseModel):
    id: int
    timetable_id: int
    subject: str | None = None
    attendance_date: date
    rotation_seconds: int
    expires_at: datetime
    is_active: bool
    current_code: str
    seconds_until_rotation: int


class QRScanRequest(BaseModel):
    code: str = Field(min_length=4, max_length=200)


class QRScanResponse(BaseModel):
    message: str
    subject: str
    attendance_date: date
    status: str


# ADMIN ANALYTICS SCHEMAS

class AdminDashboardResponse(BaseModel):
    total_users: int
    total_students: int
    total_faculty: int = 0
    total_departments: int
    total_faqs: int
    published_notices: int
    draft_notices: int
    open_complaints: int
    total_complaints: int
    total_timetable_entries: int
    total_attendance_records: int
    total_chat_sessions: int
    total_chat_queries: int
    total_documents: int = 0
    active_deadlines: int = 0
    total_assignments: int = 0


# DOCUMENT KNOWLEDGE BASE & NOTES SCHEMAS

class CampusDocumentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category: str = Field(default="General", max_length=50)
    content: str = Field(min_length=10)
    doc_type: Literal["knowledge", "note"] = "knowledge"
    department_id: int | None = None
    semester: int | None = Field(default=None, ge=1, le=8)
    subject: str | None = None


class CampusDocumentResponse(BaseModel):
    id: int
    title: str
    category: str
    content: str
    doc_type: str = "knowledge"
    department_id: int | None = None
    semester: int | None = None
    subject: str | None = None
    file_name: str | None = None
    page_count: int = 1
    uploaded_by: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# DEADLINE SCHEMAS

class DeadlineCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    category: Literal["Fees", "Exam Form", "Scholarship", "Assignment", "General"] = "Fees"
    due_date: datetime
    late_fee_info: str | None = Field(default=None, max_length=255)
    department_id: int | None = None
    semester: int | None = Field(default=None, ge=1, le=8)
    is_active: bool = True


class DeadlineUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    category: Literal["Fees", "Exam Form", "Scholarship", "Assignment", "General"] | None = None
    due_date: datetime | None = None
    late_fee_info: str | None = None
    department_id: int | None = None
    semester: int | None = Field(default=None, ge=1, le=8)
    is_active: bool | None = None


class DeadlineResponse(BaseModel):
    id: int
    title: str
    description: str | None
    category: str
    due_date: datetime
    late_fee_info: str | None
    department_id: int | None
    semester: int | None
    is_active: bool
    created_at: datetime
    days_remaining: int = 0
    hours_remaining: int = 0
    alert_level: str = "normal"
    is_overdue: bool = False


# ASSIGNMENT SCHEMAS

class AssignmentResponse(BaseModel):
    id: int
    title: str
    description: str
    subject: str
    department_id: int | None
    semester: int | None
    due_date: datetime
    max_marks: int
    file_name: str | None
    created_by: int
    created_at: datetime
    my_submission: dict | None = None


class SubmissionGradeUpdate(BaseModel):
    marks: int = Field(ge=0, le=1000)
    feedback: str | None = None
    status: Literal["Submitted", "Graded", "Resubmit"] = "Graded"


class AssignmentSubmissionResponse(BaseModel):
    id: int
    assignment_id: int
    student_id: int
    student_name: str | None = None
    enrollment_number: str | None = None
    file_name: str
    remarks: str | None
    marks: int | None
    feedback: str | None
    status: str
    submitted_at: datetime


# AI STUDY BOOSTER & FACULTY QUIZ MAKER & RESUME MATCHER SCHEMAS

class AIToolsSummarizeRequest(BaseModel):
    document_id: int | None = None
    text: str | None = None


class AIToolsQuizRequest(BaseModel):
    document_id: int | None = None
    topic: str | None = None
    num_questions: int = Field(default=5, ge=1, le=15)
    mode: Literal["quiz", "assignment"] = "quiz"


class QuizQuestion(BaseModel):
    question: str
    options: list[str] = []
    correct_answer: str | None = None
    explanation: str | None = None


class AIToolsQuizResponse(BaseModel):
    title: str
    mode: str
    questions: list[QuizQuestion]


class ResumeMatchResponse(BaseModel):
    match_percentage: int
    summary: str
    matched_skills: list[str]
    missing_skills: list[str]
    recommendations: list[str]


# WHITE-LABEL SETTINGS SCHEMAS

class CampusSettingsUpdate(BaseModel):
    college_name: str | None = Field(default=None, min_length=2, max_length=200)
    short_name: str | None = Field(default=None, min_length=1, max_length=50)
    tagline: str | None = Field(default=None, max_length=255)
    logo_url: str | None = Field(default=None, max_length=500)
    primary_color: str | None = Field(default=None, max_length=20)
    accent_color: str | None = Field(default=None, max_length=20)
    support_email: str | None = Field(default=None, max_length=255)


class CampusSettingsResponse(BaseModel):
    id: int
    college_name: str
    short_name: str
    tagline: str
    logo_url: str | None
    primary_color: str
    accent_color: str
    support_email: str | None

    model_config = ConfigDict(from_attributes=True)
