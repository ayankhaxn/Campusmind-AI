from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine, run_schema_migrations
from app.routers import (
    admin,
    ai_tools,
    assignments,
    attendance,
    auth,
    chat,
    complaints,
    deadlines,
    departments,
    documents,
    faqs,
    notices,
    settings,
    students,
    timetable,
)

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=True)

Base.metadata.create_all(bind=engine)
run_schema_migrations()

app = FastAPI(
    title="CampusMindAI API",
    description="CampusMindAI campus portal and AI assistant API",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(students.router)
app.include_router(departments.router)
app.include_router(faqs.router)
app.include_router(notices.router)
app.include_router(complaints.router)
app.include_router(timetable.router)
app.include_router(attendance.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(documents.router)
app.include_router(deadlines.router)
app.include_router(assignments.router)
app.include_router(ai_tools.router)
app.include_router(settings.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to CampusMindAI",
        "college": "CampusMindAI",
        "application": "CampusMindAI",
        "status": "Running",
        "version": "2.0.0"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "application": "CampusMindAI",
        "version": "2.0.0"
    }
