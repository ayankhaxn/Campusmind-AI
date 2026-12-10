"""Idempotent seed script for CampusMindAI demo roles and sample campus data."""

from datetime import date, datetime, time, timedelta, timezone

from app import models
from app.database import Base, SessionLocal, engine, run_schema_migrations
from app.services.pdf_service import (
    SUBMISSIONS_DIR,
    index_document_pages,
    save_uploaded_file,
)
from app.utils.security import hash_password

DEPARTMENTS = [
    {
        "name": "Artificial Intelligence & Data Science",
        "code": "AIDS",
        "description": "CDGI lists B.Tech AI & Data Science. Timetable and academic records in this app are illustrative demo data.",
    },
    {
        "name": "Computer Science & Engineering",
        "code": "CSE",
        "description": "CDGI lists B.Tech Computer Science & Engineering. Timetable and academic records in this app are illustrative demo data.",
    },
    {
        "name": "Information Technology",
        "code": "IT",
        "description": "CDGI lists B.Tech Information Technology. Timetable and academic records in this app are illustrative demo data.",
    },
    {
        "name": "Artificial Intelligence & Machine Learning",
        "code": "AIML",
        "description": "CDGI lists B.Tech Artificial Intelligence & Machine Learning. Timetable and academic records in this app are illustrative demo data.",
    },
    {
        "name": "Mechanical Engineering",
        "code": "ME",
        "description": "CDGI lists B.Tech Mechanical Engineering. Timetable and academic records in this app are illustrative demo data.",
    },
    {
        "name": "Civil Engineering",
        "code": "CE",
        "description": "CDGI lists B.Tech Civil Engineering. Timetable and academic records in this app are illustrative demo data.",
    },
]

FAQS = [
    {
        "question": "What is the admission process at CDGI?",
        "answer": "DEMO ANSWER: Admission eligibility, counselling steps, and dates change. Check the latest CDGI prospectus and official admission notices before applying.",
        "category": "Admissions",
    },
    {
        "question": "Which programs are represented in this demo?",
        "answer": "The demo includes CDGI-listed B.Tech programs such as CSE, IT, AI & Data Science, AI & Machine Learning, Mechanical, and Civil Engineering. All schedules and academic records here are synthetic examples.",
        "category": "Admissions",
    },
    {
        "question": "How do I verify current RGPV affiliation?",
        "answer": "DEMO ANSWER: This prototype does not verify program-specific affiliation, approvals, or academic schemes. Confirm current details in the official CDGI prospectus and RGPV notices.",
        "category": "Admissions",
    },
    {
        "question": "Where can I find official academic dates?",
        "answer": "DEMO ANSWER: No live CDGI or RGPV calendar is connected. Use the current official CDGI/RGPV circular for exam, registration, and result dates.",
        "category": "Exams",
    },
    {
        "question": "Where can I find current campus timings?",
        "answer": "DEMO ANSWER: No verified campus opening or class timings are stored here. Check the latest college notice or confirm with campus administration.",
        "category": "Timings",
    },
    {
        "question": "What is the minimum attendance requirement?",
        "answer": "DEMO ANSWER: The attendance calculator uses an illustrative 75% threshold. Confirm the applicable rule in the current official academic regulations.",
        "category": "Attendance",
    },
    {
        "question": "How are semester exams and mid-semester tests conducted?",
        "answer": "DEMO ANSWER: This app contains no verified exam timetable. Check the latest official CDGI and RGPV examination notifications.",
        "category": "Exams",
    },
    {
        "question": "What scholarships are available for students?",
        "answer": "DEMO ANSWER: Scholarship names, eligibility, and deadlines shown in this prototype are examples only. Verify current details with the official scholarship portal and campus office.",
        "category": "Fees",
    },
    {
        "question": "How can I find transport information?",
        "answer": "DEMO ANSWER: Transport routes, availability, and charges are not live in this prototype. Contact the campus transport office for current information.",
        "category": "Facilities",
    },
    {
        "question": "What facilities are available in the campus library?",
        "answer": "CDGI's public website describes a central library with reference books, journals, digital databases, and periodicals. Check the campus for current services and hours.",
        "category": "Facilities",
    },
    {
        "question": "Where can I find placement support?",
        "answer": "CDGI's public website has placement information. Current events, eligibility, and placement statistics should be verified with the official Training & Placement Cell.",
        "category": "Placements",
    },
    {
        "question": "How can a student submit a campus complaint or grievance?",
        "answer": "DEMO GUIDE: Students can submit a complaint through the Complaints module and track status updates. The seeded complaint is an illustrative example, not a real student report.",
        "category": "Complaints",
    },
    {
        "question": "How do I submit an assignment in CampusMindAI?",
        "answer": "DEMO GUIDE: Sign in as a student, open Assignments, choose an available assignment, attach your file, and submit. The seeded assignment and sample submission are illustrative only.",
        "category": "Assignments",
    },
    {
        "question": "Can I rely on AI answers for official campus rules?",
        "answer": "No. AI answers use the sample knowledge content currently loaded in this prototype. Verify fees, policies, schedules, and eligibility using official CDGI/RGPV documents.",
        "category": "AI Assistant",
    },
]

NOTICES = [
    {
        "title": "DEMO: Semester Examination Form Reminder",
        "content": "ILLUSTRATIVE DEMO NOTICE — No real exam-form deadline is provided. Check the current official CDGI/RGPV examination circular before taking action.",
        "category": "Exams",
        "is_published": True,
    },
    {
        "title": "DEMO: Mid-Semester Assessment Schedule",
        "content": "ILLUSTRATIVE DEMO NOTICE — The sample timetable is not an official examination schedule. Confirm dates, rooms, and instructions through the college.",
        "category": "Exams",
        "is_published": True,
    },
    {
        "title": "DEMO: Coding and Aptitude Practice Session",
        "content": "ILLUSTRATIVE DEMO NOTICE — Example student-development activity only; no real event or registration is scheduled.",
        "category": "Placements",
        "is_published": True,
    },
    {
        "title": "DEMO: Library Digital Resources Orientation",
        "content": "ILLUSTRATIVE DEMO NOTICE — Example orientation announcement. Ask the library for current opening hours and access instructions.",
        "category": "Facilities",
        "is_published": True,
    },
    {
        "title": "DEMO: Project Review Preparation",
        "content": "ILLUSTRATIVE DEMO NOTICE — This sample shows how project announcements appear in CampusMindAI. It is not an official college notice.",
        "category": "Academics",
        "is_published": True,
    },
]

SAMPLE_TIMETABLE = [
    {
        "dept_code": "AIDS",
        "semester": 5,
        "day_of_week": "Monday",
        "subject": "Natural Language Processing",
        "faculty_name": "Demo Faculty A",
        "start_time": time(9, 30),
        "end_time": time(10, 30),
        "room": "AI-201",
    },
    {
        "dept_code": "AIDS",
        "semester": 5,
        "day_of_week": "Monday",
        "subject": "Machine Learning",
        "faculty_name": "Demo Faculty B",
        "start_time": time(10, 30),
        "end_time": time(11, 30),
        "room": "AI-202",
    },
    {
        "dept_code": "AIDS",
        "semester": 5,
        "day_of_week": "Tuesday",
        "subject": "Database Management Systems",
        "faculty_name": "Demo Faculty C",
        "start_time": time(9, 30),
        "end_time": time(10, 30),
        "room": "AI-201",
    },
    {
        "dept_code": "AIDS",
        "semester": 5,
        "day_of_week": "Wednesday",
        "subject": "Data Mining",
        "faculty_name": "Demo Faculty A",
        "start_time": time(9, 30),
        "end_time": time(10, 30),
        "room": "AI-203",
    },
    {
        "dept_code": "AIDS",
        "semester": 5,
        "day_of_week": "Thursday",
        "subject": "Probability and Statistics",
        "faculty_name": "Demo Faculty B",
        "start_time": time(11, 0),
        "end_time": time(12, 0),
        "room": "AI-202",
    },
    {
        "dept_code": "AIDS",
        "semester": 5,
        "day_of_week": "Friday",
        "subject": "DEMO: Data Science Foundations",
        "faculty_name": "Demo Faculty D",
        "start_time": time(10, 0),
        "end_time": time(11, 0),
        "room": "AI-204",
    },
    {
        "dept_code": "AIDS",
        "semester": 5,
        "day_of_week": "Friday",
        "subject": "AI & Data Science Laboratory",
        "faculty_name": "Demo Faculty C",
        "start_time": time(13, 0),
        "end_time": time(15, 0),
        "room": "AI-Lab",
    },
    {
        "dept_code": "CSE",
        "semester": 5,
        "day_of_week": "Monday",
        "subject": "Design and Analysis of Algorithms",
        "faculty_name": "Demo Faculty D",
        "start_time": time(9, 30),
        "end_time": time(10, 30),
        "room": "CSE-201",
    },
    {
        "dept_code": "CSE",
        "semester": 5,
        "day_of_week": "Wednesday",
        "subject": "Operating Systems",
        "faculty_name": "Demo Faculty E",
        "start_time": time(11, 0),
        "end_time": time(12, 0),
        "room": "CSE-202",
    },
    {
        "dept_code": "IT",
        "semester": 5,
        "day_of_week": "Tuesday",
        "subject": "Computer Networks",
        "faculty_name": "Demo Faculty F",
        "start_time": time(10, 30),
        "end_time": time(11, 30),
        "room": "IT-201",
    },
    {
        "dept_code": "IT",
        "semester": 5,
        "day_of_week": "Thursday",
        "subject": "Web Application Development",
        "faculty_name": "Demo Faculty G",
        "start_time": time(9, 30),
        "end_time": time(10, 30),
        "room": "IT-Lab",
    },
]


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    run_schema_migrations()
    db = SessionLocal()
    try:
        # 1. Product branding and the real institution name are separate.
        campus_settings = db.query(models.CampusSettings).first()
        if campus_settings is None:
            db.add(
                models.CampusSettings(
                    college_name="Chameli Devi Group of Institutions",
                    short_name="CDGI",
                    tagline="Campus information and student support, in one place.",
                    support_email="campusmind.demo@example.com",
                )
            )
        elif (
            campus_settings.college_name == "CampusMindAI"
            and campus_settings.short_name == "CampusMindAI"
        ):
            campus_settings.college_name = "Chameli Devi Group of Institutions"
            campus_settings.short_name = "CDGI"

        # 2. Departments
        dept_by_code: dict[str, models.Department] = {
            d.code.upper(): d for d in db.query(models.Department).all()
        }
        added_depts = 0
        for item in DEPARTMENTS:
            if item["code"] not in dept_by_code:
                dept = models.Department(**item)
                db.add(dept)
                db.flush()
                dept_by_code[item["code"]] = dept
                added_depts += 1
            else:
                dept = dept_by_code[item["code"]]
                dept.name = item["name"]
                dept.description = item["description"]

        legacy_ece = dept_by_code.get("ECE")
        if legacy_ece is not None and legacy_ece.description == (
            "Department of Electronics and Communication Engineering covering embedded systems, VLSI, and IoT."
        ):
            has_ece_records = any(
                (
                    db.query(models.Student.id).filter(
                        models.Student.department_id == legacy_ece.id
                    ).first(),
                    db.query(models.Timetable.id).filter(
                        models.Timetable.department_id == legacy_ece.id
                    ).first(),
                    db.query(models.Assignment.id).filter(
                        models.Assignment.department_id == legacy_ece.id
                    ).first(),
                    db.query(models.CampusDocument.id).filter(
                        models.CampusDocument.department_id == legacy_ece.id
                    ).first(),
                    db.query(models.Deadline.id).filter(
                        models.Deadline.department_id == legacy_ece.id
                    ).first(),
                )
            )
            if has_ece_records:
                legacy_ece.name = "Electronics & Communication Engineering (Legacy demo)"
                legacy_ece.description = (
                    "Legacy illustrative entry retained because records reference it. "
                    "Verify current program availability with CDGI."
                )
            else:
                db.delete(legacy_ece)
                dept_by_code.pop("ECE")
                db.flush()

        # 3. Demo Users (Admin, Faculty, Student)
        demo_users = [
            ("Campus Admin", "admin@campusmind.ai", "Admin@123", "admin"),
            ("Demo Faculty", "faculty@campusmind.ai", "Faculty@123", "faculty"),
            ("Demo Student", "student@campusmind.ai", "Student@123", "student"),
        ]
        user_by_email: dict[str, models.User] = {
            u.email: u for u in db.query(models.User).all()
        }
        for full_name, email, password, role in demo_users:
            if email not in user_by_email:
                u = models.User(
                    full_name=full_name,
                    email=email,
                    hashed_password=hash_password(password),
                    role=role,
                    is_active=True,
                )
                db.add(u)
                db.flush()
                user_by_email[email] = u
            else:
                u = user_by_email[email]
                u.full_name = full_name
                u.role = role
                u.is_active = True

        # Student profile for demo student
        aids_dept = dept_by_code.get("AIDS")
        demo_student_user = user_by_email["student@campusmind.ai"]
        demo_student = db.query(models.Student).filter(
            models.Student.user_id == demo_student_user.id
        ).first()
        if demo_student is None and aids_dept is not None:
            demo_student = models.Student(
                user_id=demo_student_user.id,
                enrollment_number="DEMO-AIDS-001",
                department_id=aids_dept.id,
                semester=5,
            )
            db.add(demo_student)
            db.flush()
        elif demo_student is not None:
            if aids_dept is not None:
                demo_student.department_id = aids_dept.id
            demo_student.semester = 5
            if demo_student.enrollment_number == "0832AD241001":
                demo_student.enrollment_number = "DEMO-AIDS-001"
            if demo_student.phone == "9876543210":
                demo_student.phone = None

        # 4. FAQs
        faq_by_question = {
            faq.question.strip().lower(): faq
            for faq in db.query(models.FAQ).all()
        }
        legacy_faq_questions = {
            "what is the admission process at the demo campus?":
                "What is the admission process at CDGI?",
            "what is the admission process for b.tech at demo campus indore?":
                "What is the admission process at CDGI?",
            "which courses are available at demo campus?":
                "Which programs are represented in this demo?",
            "which university is demo campus affiliated with?":
                "How do I verify current RGPV affiliation?",
            "how can i verify the campus affiliation?":
                "How do I verify current RGPV affiliation?",
            "what are the college timings at demo campus?":
                "Where can I find current campus timings?",
            "what is the minimum attendance requirement for rgpv exams?":
                "What is the minimum attendance requirement?",
            "what scholarships are available for demo campus students?":
                "What scholarships are available for students?",
            "does demo campus provide bus and transport facilities?":
                "How can I find transport information?",
            "what facilities are available in the demo campus central library?":
                "What facilities are available in the campus library?",
            "does demo campus have a training & placement cell?":
                "Where can I find placement support?",
        }
        for old_question, new_question in legacy_faq_questions.items():
            old_faq = faq_by_question.get(old_question)
            new_key = new_question.strip().lower()
            new_faq = faq_by_question.get(new_key)
            if old_faq is not None and new_faq is not None:
                db.delete(old_faq)
                faq_by_question.pop(old_question)
            elif old_faq is not None:
                old_faq.question = new_question
                faq_by_question.pop(old_question)
                faq_by_question[new_key] = old_faq
        added_faqs = 0
        for item in FAQS:
            key = item["question"].strip().lower()
            existing = faq_by_question.get(key)
            if existing is None:
                existing = models.FAQ(**item)
                db.add(existing)
                added_faqs += 1
            else:
                existing.answer = item["answer"]
                existing.category = item["category"]
            faq_by_question[key] = existing

        # 5. Notices
        legacy_notice_titles = {
            "Sample Semester Examination Form Notice": "DEMO: Semester Examination Form Reminder",
            "Mid-Semester Test (MST-2) Schedule Released": "DEMO: Mid-Semester Assessment Schedule",
            "Campus Placement & Coding Bootcamp Registration": "DEMO: Coding and Aptitude Practice Session",
        }
        notice_by_title = {
            notice.title.strip().lower(): notice
            for notice in db.query(models.Notice).all()
        }
        for old_title, new_title in legacy_notice_titles.items():
            old_notice = notice_by_title.get(old_title.lower())
            sample = next(item for item in NOTICES if item["title"] == new_title)
            if old_notice is not None:
                notice_by_title.pop(old_title.lower(), None)
                old_notice.title = new_title
                old_notice.content = sample["content"]
                old_notice.category = sample["category"]
                old_notice.is_published = sample["is_published"]
                notice_by_title[new_title.lower()] = old_notice

        existing_notice_titles = {
            n.title.strip().lower() for n in notice_by_title.values()
        }
        added_notices = 0
        for item in NOTICES:
            if item["title"].strip().lower() not in existing_notice_titles:
                db.add(models.Notice(**item))
                added_notices += 1
            else:
                existing = notice_by_title.get(item["title"].strip().lower())
                if existing is not None:
                    existing.content = item["content"]
                    existing.category = item["category"]
                    existing.is_published = item["is_published"]

        # 6. Timetable
        legacy_timetable_rows = db.query(models.Timetable).filter(
            models.Timetable.subject == "Data Science",
            models.Timetable.faculty_name == "Faculty Name",
            models.Timetable.room == "Room 201",
        ).all()
        for legacy_row in legacy_timetable_rows:
            legacy_row.subject = "DEMO: Data Science Foundations"
            legacy_row.faculty_name = "Demo Faculty D"
            legacy_row.day_of_week = "Friday"
            legacy_row.start_time = time(10, 0)
            legacy_row.end_time = time(11, 0)
            legacy_row.room = "AI-204"
        db.flush()

        added_timetable = 0
        tt_entries: list[models.Timetable] = []
        for item in SAMPLE_TIMETABLE:
            dept = dept_by_code.get(item["dept_code"])
            if dept is None:
                continue
            exists = db.query(models.Timetable).filter(
                models.Timetable.department_id == dept.id,
                models.Timetable.semester == item["semester"],
                models.Timetable.day_of_week == item["day_of_week"],
                models.Timetable.subject == item["subject"],
            ).first()
            if not exists:
                exists = models.Timetable(
                    department_id=dept.id,
                    semester=item["semester"],
                    day_of_week=item["day_of_week"],
                    subject=item["subject"],
                    faculty_name=item["faculty_name"],
                    start_time=item["start_time"],
                    end_time=item["end_time"],
                    room=item["room"],
                )
                db.add(exists)
                db.flush()
                added_timetable += 1
            else:
                exists.faculty_name = item["faculty_name"]
                exists.start_time = item["start_time"]
                exists.end_time = item["end_time"]
                exists.room = item["room"]
            tt_entries.append(exists)

        # 7. Sample Attendance for Demo Student (shows Bunk Calculator!)
        if demo_student and tt_entries:
            base_date = date.today() - timedelta(days=10)
            sample_statuses = [
                (tt_entries[0].id, 0, "Present"),
                (tt_entries[0].id, 1, "Present"),
                (tt_entries[0].id, 2, "Present"),
                (tt_entries[0].id, 3, "Present"),
                (tt_entries[0].id, 4, "Absent"),
                (tt_entries[1].id, 0, "Present"),
                (tt_entries[1].id, 1, "Absent"),
                (tt_entries[1].id, 2, "Absent"),
                (tt_entries[1].id, 3, "Present"),
            ]
            for tt_id, offset, st in sample_statuses:
                attendance_date = base_date + timedelta(days=offset)
                exists = db.query(models.Attendance).filter(
                    models.Attendance.student_id == demo_student.id,
                    models.Attendance.timetable_id == tt_id,
                    models.Attendance.attendance_date == attendance_date,
                ).first()
                if exists is None:
                    db.add(
                        models.Attendance(
                            student_id=demo_student.id,
                            timetable_id=tt_id,
                            attendance_date=attendance_date,
                            status=st,
                        )
                    )

        # 8. Sample Knowledge Docs & Faculty Notes with Page Citations
        admin_user = user_by_email["admin@campusmind.ai"]
        faculty_user = user_by_email["faculty@campusmind.ai"]
        sample_documents = [
            {
                "title": "CampusMindAI Demo Student Guide",
                "category": "Campus Guide",
                "doc_type": "knowledge",
                "department_id": None,
                "semester": None,
                "subject": "CampusMindAI",
                "file_name": "CampusMindAI_Demo_Guide.txt",
                "uploaded_by": admin_user.id,
                "pages": [
                    (
                        1,
                        "DEMO KNOWLEDGE GUIDE — CampusMindAI is a student-support prototype. "
                        "This database contains sample notices, schedules, and deadlines, not official academic records. "
                        "For current admissions, policies, fees, exams, and results, consult https://www.cdgi.edu.in/ "
                        "and https://www.rgpv.ac.in/. No official fee amount or examination date is represented here.",
                    )
                ],
            },
            {
                "title": "CDGI Public Library Information (Sample Summary)",
                "category": "Facilities",
                "doc_type": "knowledge",
                "department_id": None,
                "semester": None,
                "subject": "Library",
                "file_name": "CDGI_Library_Sample_Summary.txt",
                "uploaded_by": admin_user.id,
                "pages": [
                    (
                        1,
                        "PUBLIC-SOURCE SUMMARY: CDGI's public website describes a central library with "
                        "reference and core textbooks, national and international journals, digital databases, "
                        "and periodicals. This summary does not establish current hours, access rules, or availability. "
                        "Source: https://www.cdgi.edu.in/ — verify details with the campus library.",
                    )
                ],
            },
            {
                "title": "DEMO Notes: Natural Language Processing",
                "category": "Notes",
                "doc_type": "note",
                "department_id": aids_dept.id if aids_dept else None,
                "semester": 5,
                "subject": "Natural Language Processing",
                "file_name": "DEMO_NLP_Notes.txt",
                "uploaded_by": faculty_user.id,
                "pages": [
                    (
                        1,
                        "DEMO COURSE NOTES — Text preprocessing includes tokenization, stop-word handling, "
                        "stemming, and lemmatization. Tokenization splits text into units; stemming applies "
                        "heuristic affix removal; lemmatization maps a word to a dictionary base form.",
                    ),
                    (
                        2,
                        "DEMO COURSE NOTES — Text representations include Bag of Words and TF-IDF. "
                        "Word embeddings represent words as vectors; transformer self-attention relates "
                        "tokens within a sequence. These are study examples, not official CDGI/RGPV course material.",
                    ),
                ],
            },
            {
                "title": "DEMO Notes: Data Structures and Algorithms",
                "category": "Notes",
                "doc_type": "note",
                "department_id": dept_by_code.get("CSE").id if dept_by_code.get("CSE") else None,
                "semester": 5,
                "subject": "Data Structures and Algorithms",
                "file_name": "DEMO_DSA_Notes.txt",
                "uploaded_by": faculty_user.id,
                "pages": [
                    (
                        1,
                        "DEMO COURSE NOTES — Big-O notation describes how an algorithm's resource use "
                        "grows with input size. Arrays support indexed access; linked lists connect nodes; "
                        "stacks use last-in-first-out order; queues use first-in-first-out order.",
                    ),
                    (
                        2,
                        "DEMO COURSE NOTES — Binary search requires sorted input and repeatedly halves "
                        "the search interval. Graph traversal commonly uses breadth-first search or "
                        "depth-first search. These are study examples, not official CDGI/RGPV course material.",
                    ),
                ],
            },
            {
                "title": "DEMO Notes: Web Application Development",
                "category": "Notes",
                "doc_type": "note",
                "department_id": dept_by_code.get("IT").id if dept_by_code.get("IT") else None,
                "semester": 5,
                "subject": "Web Application Development",
                "file_name": "DEMO_Web_Development_Notes.txt",
                "uploaded_by": faculty_user.id,
                "pages": [
                    (
                        1,
                        "DEMO COURSE NOTES — A web application commonly separates the user interface, "
                        "application/API layer, and data store. HTTP methods communicate intent; "
                        "input validation and authorization belong on the server as well as in the UI.",
                    ),
                    (
                        2,
                        "DEMO COURSE NOTES — Responsive layouts adapt content to screen sizes. "
                        "Accessible forms use labels and clear error messages. These are general study "
                        "examples, not official CDGI/RGPV course material.",
                    ),
                ],
            },
        ]
        legacy_document_titles = {
            "CampusMindAI Demo Student Handbook": "CampusMindAI Demo Student Guide",
            "Unit 1 & 2: Natural Language Processing Notes": "DEMO Notes: Natural Language Processing",
        }
        for old_title, new_title in legacy_document_titles.items():
            old_document = db.query(models.CampusDocument).filter(
                models.CampusDocument.title == old_title
            ).first()
            existing_new_document = db.query(models.CampusDocument).filter(
                models.CampusDocument.title == new_title
            ).first()
            if old_document is not None and existing_new_document is None:
                old_document.title = new_title
        db.flush()
        added_documents = 0
        for item in sample_documents:
            pages = item["pages"]
            document = db.query(models.CampusDocument).filter(
                models.CampusDocument.title == item["title"]
            ).first()
            if document is None:
                document = models.CampusDocument(
                    title=item["title"],
                    category=item["category"],
                    doc_type=item["doc_type"],
                    department_id=item["department_id"],
                    semester=item["semester"],
                    subject=item["subject"],
                    file_name=item["file_name"],
                    page_count=len(pages),
                    uploaded_by=item["uploaded_by"],
                    content="\n\n".join(f"[Page {page}] {text}" for page, text in pages),
                )
                db.add(document)
                db.flush()
                added_documents += 1
            else:
                document.category = item["category"]
                document.doc_type = item["doc_type"]
                document.department_id = item["department_id"]
                document.semester = item["semester"]
                document.subject = item["subject"]
                document.file_name = item["file_name"]
                document.page_count = len(pages)
                document.uploaded_by = item["uploaded_by"]
                document.content = "\n\n".join(
                    f"[Page {page}] {text}" for page, text in pages
                )
            index_document_pages(db, document, pages)

        # 9. Sample Deadlines (1 day, 3 days, 6 days out so 7/3/1 day alerts show immediately!)
        now = datetime.now(timezone.utc)
        sample_deadlines = [
            ("DEMO: Examination Form Reminder", "Exam Form", 1),
            ("DEMO: Project Proposal Upload", "Academic", 3),
            ("DEMO: Scholarship Document Check", "Scholarship", 6),
        ]
        legacy_deadline_titles = {
            "Sample Exam Form Deadline": "DEMO: Examination Form Reminder",
            "Even Semester Tuition Fee Installment": "DEMO: Project Proposal Upload",
            "MP Post-Matric & MMVY Scholarship Renewal": "DEMO: Scholarship Document Check",
        }
        for old_title, new_title in legacy_deadline_titles.items():
            old_deadline = db.query(models.Deadline).filter(
                models.Deadline.title == old_title
            ).first()
            existing_new_deadline = db.query(models.Deadline).filter(
                models.Deadline.title == new_title
            ).first()
            if old_deadline is not None and existing_new_deadline is None:
                old_deadline.title = new_title
        db.flush()
        for title, category, days_out in sample_deadlines:
            deadline = db.query(models.Deadline).filter(
                models.Deadline.title == title
            ).first()
            if deadline is None:
                deadline = models.Deadline(
                    title=title,
                    category=category,
                    created_by=admin_user.id,
                )
                db.add(deadline)
            deadline.description = (
                "ILLUSTRATIVE DEMO DEADLINE — The date is generated for the local demo. "
                "It is not an official CDGI/RGPV deadline."
            )
            deadline.due_date = now + timedelta(days=days_out)
            deadline.late_fee_info = "Demo only — no real fee or penalty applies."
            deadline.department_id = None
            deadline.semester = None
            deadline.is_active = True

        # 10. Sample Assignment
        sample_assignments = [
            (
                "DEMO: NLP Tokenization and TF-IDF",
                "Natural Language Processing",
                aids_dept,
                "Implement a simple tokenizer and calculate TF-IDF scores for a small synthetic text set. "
                "Submit a short report. Illustrative coursework only.",
            ),
            (
                "DEMO: Algorithm Complexity Review",
                "Data Structures and Algorithms",
                dept_by_code.get("CSE"),
                "Compare the time complexity of two search approaches using a synthetic input. "
                "Illustrative coursework only.",
            ),
            (
                "DEMO: Responsive Web Page",
                "Web Application Development",
                dept_by_code.get("IT"),
                "Build a small responsive information page and document its layout decisions. "
                "Illustrative coursework only.",
            ),
        ]
        legacy_assignment = db.query(models.Assignment).filter(
            models.Assignment.title == "NLP Tokenizer & TF-IDF Implementation"
        ).first()
        if legacy_assignment is not None and db.query(models.Assignment).filter(
            models.Assignment.title == "DEMO: NLP Tokenization and TF-IDF"
        ).first() is None:
            legacy_assignment.title = "DEMO: NLP Tokenization and TF-IDF"
        db.flush()

        demo_assignment = None
        for title, subject, department, description in sample_assignments:
            if department is None:
                continue
            assignment = db.query(models.Assignment).filter(
                models.Assignment.title == title
            ).first()
            if assignment is None:
                assignment = models.Assignment(
                    title=title,
                    created_by=faculty_user.id,
                )
                db.add(assignment)
            assignment.description = description
            assignment.subject = subject
            assignment.department_id = department.id
            assignment.semester = 5
            assignment.due_date = datetime.now(timezone.utc) + timedelta(days=4)
            assignment.max_marks = 20
            if department.code == "AIDS":
                demo_assignment = assignment
        db.flush()

        # 11. Populate the student and faculty complaint/submission workflows.
        complaint = db.query(models.Complaint).filter(
            models.Complaint.user_id == demo_student_user.id,
            models.Complaint.subject == "DEMO: Campus Wi-Fi support request",
        ).first()
        if complaint is None:
            complaint = models.Complaint(
                user_id=demo_student_user.id,
                subject="DEMO: Campus Wi-Fi support request",
                description=(
                    "Illustrative student support ticket for the interface preview. "
                    "This is not a real student's complaint."
                ),
                category="Facilities",
                status="In Progress",
                admin_response="DEMO RESPONSE: The sample ticket is being reviewed.",
            )
            db.add(complaint)

        if demo_student is not None and demo_assignment is not None:
            submission = db.query(models.AssignmentSubmission).filter(
                models.AssignmentSubmission.assignment_id == demo_assignment.id,
                models.AssignmentSubmission.student_id == demo_student.id,
            ).first()
            if submission is None:
                sample_bytes = (
                    b"CampusMindAI illustrative sample submission.\n"
                    b"This file is generated demo content, not a student's coursework.\n"
                )
                file_name, file_path = save_uploaded_file(
                    sample_bytes,
                    "DEMO_sample_submission.txt",
                    SUBMISSIONS_DIR,
                )
                submission = models.AssignmentSubmission(
                    assignment_id=demo_assignment.id,
                    student_id=demo_student.id,
                    file_name=file_name,
                    file_path=file_path,
                    remarks="DEMO submission for preview only.",
                    status="Submitted",
                )
                db.add(submission)

        demo_chat = db.query(models.ChatSession).filter(
            models.ChatSession.user_id == demo_student_user.id,
            models.ChatSession.title == "DEMO: Library information",
        ).first()
        if demo_chat is None:
            demo_chat = models.ChatSession(
                session_key="campusmindai-demo-library-chat",
                user_id=demo_student_user.id,
                title="DEMO: Library information",
            )
            db.add(demo_chat)
            db.flush()
            db.add_all(
                [
                    models.ChatMessage(
                        session_id=demo_chat.id,
                        role="user",
                        content="DEMO: What library resources are described on the CDGI website?",
                        intent="facilities",
                    ),
                    models.ChatMessage(
                        session_id=demo_chat.id,
                        role="assistant",
                        content=(
                            "DEMO ANSWER: CDGI's public website describes reference books, "
                            "journals, digital databases, and periodicals. Confirm current access "
                            "and opening hours with the campus library."
                        ),
                        intent="facilities",
                    ),
                ]
            )

        db.commit()
        print(
            f"Seed complete: +{added_depts} departments, +{added_faqs} FAQs, "
            f"+{added_notices} notices, +{added_timetable} timetable entries, "
            f"+{added_documents} indexed documents, plus demo accounts, deadlines, and assignments."
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
