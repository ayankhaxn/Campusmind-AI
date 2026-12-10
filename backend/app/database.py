import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=False)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./campusmind.db")

connect_args = (
    {"check_same_thread": False}
    if DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args
)

if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def run_schema_migrations() -> None:
    """Safely upgrade existing schema and product defaults."""
    inspector = inspect(engine)
    if "campus_documents" in inspector.get_table_names():
        existing_cols = {col["name"] for col in inspector.get_columns("campus_documents")}
        migrations = {
            "doc_type": "ALTER TABLE campus_documents ADD COLUMN doc_type VARCHAR(30) NOT NULL DEFAULT 'knowledge'",
            "department_id": "ALTER TABLE campus_documents ADD COLUMN department_id INTEGER REFERENCES departments(id)",
            "semester": "ALTER TABLE campus_documents ADD COLUMN semester INTEGER",
            "subject": "ALTER TABLE campus_documents ADD COLUMN subject VARCHAR(150)",
            "file_name": "ALTER TABLE campus_documents ADD COLUMN file_name VARCHAR(255)",
            "file_path": "ALTER TABLE campus_documents ADD COLUMN file_path VARCHAR(500)",
            "page_count": "ALTER TABLE campus_documents ADD COLUMN page_count INTEGER NOT NULL DEFAULT 1",
        }
        with engine.begin() as conn:
            for col_name, ddl in migrations.items():
                if col_name not in existing_cols:
                    conn.execute(text(ddl))

    table_names = set(inspect(engine).get_table_names())
    with engine.begin() as conn:
        if "campus_settings" in table_names:
            conn.execute(text(
                "UPDATE campus_settings SET tagline = 'A smarter, simpler campus experience.' "
                "WHERE tagline IN ('All-in-One Smart Campus Website & AI Assistant SaaS', "
                "'AI-Powered Smart Campus SaaS')"
            ))
            conn.execute(text(
                "UPDATE campus_settings SET support_email = 'support@campusmind.ai' "
                "WHERE support_email = 'support@campusmind.edu.in'"
            ))
            conn.execute(text(
                "UPDATE campus_settings SET primary_color = '#635bff' "
                "WHERE primary_color = '#2563eb'"
            ))
            conn.execute(text(
                "UPDATE campus_settings SET accent_color = '#22c7a9' "
                "WHERE accent_color = '#4f46e5'"
            ))

        if "users" in table_names:
            for old_email, new_email in (
                ("admin@cdgi.edu.in", "admin@campusmind.ai"),
                ("faculty@cdgi.edu.in", "faculty@campusmind.ai"),
                ("student@cdgi.edu.in", "student@campusmind.ai"),
            ):
                conn.execute(
                    text(
                        "UPDATE users SET email = :new_email "
                        "WHERE email = :old_email "
                        "AND NOT EXISTS (SELECT 1 FROM users WHERE email = :new_email)"
                    ),
                    {"old_email": old_email, "new_email": new_email},
                )

        if "notices" in table_names:
            conn.execute(text(
                "UPDATE notices SET title = 'Sample Semester Examination Form Notice', "
                "content = 'Demo notice: confirm examination form dates with your institution.' "
                "WHERE title = 'RGPV End-Semester Examination Form Submission'"
            ))

        if "deadlines" in table_names:
            conn.execute(text(
                "UPDATE deadlines SET title = 'Sample Exam Form Deadline', "
                "description = 'Demo deadline only. Replace it with a verified institutional date.' "
                "WHERE title = 'RGPV Exam Form Last Date (Without Late Fee)'"
            ))

        if "campus_documents" in table_names:
            legacy_doc = conn.execute(text(
                "SELECT id FROM campus_documents "
                "WHERE title = 'CDGI Student Rulebook & Fee Structure 2026'"
            )).scalar()
            if legacy_doc is not None:
                conn.execute(
                    text(
                        "UPDATE campus_documents SET title = 'CampusMindAI Demo Student Handbook', "
                        "file_name = 'CampusMindAI_Demo_Handbook.pdf', "
                        "content = 'Illustrative demo campus fees and academic rules. "
                        "Replace all sample values with current, institution-approved information.' "
                        "WHERE id = :document_id"
                    ),
                    {"document_id": legacy_doc},
                )
                if "document_chunks" in table_names:
                    conn.execute(
                        text(
                            "UPDATE document_chunks SET content = "
                            "'Illustrative demo values only. Replace with current, institution-approved information.' "
                            "WHERE document_id = :document_id"
                        ),
                        {"document_id": legacy_doc},
                    )
