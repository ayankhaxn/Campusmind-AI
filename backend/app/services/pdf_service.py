import io
import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app import models

UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads"
DOCS_DIR = UPLOAD_ROOT / "documents"
ASSIGNMENTS_DIR = UPLOAD_ROOT / "assignments"
SUBMISSIONS_DIR = UPLOAD_ROOT / "submissions"
LOGOS_DIR = UPLOAD_ROOT / "logos"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

for directory in (DOCS_DIR, ASSIGNMENTS_DIR, SUBMISSIONS_DIR, LOGOS_DIR):
    directory.mkdir(parents=True, exist_ok=True)


async def read_limited_upload(file: UploadFile) -> bytes:
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File is too large. Maximum size is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )
    return raw


def extract_pages_from_bytes(file_bytes: bytes, file_name: str) -> list[tuple[int, str]]:
    """Extract (page_number, text) pairs from PDF or plain-text bytes."""
    ext = Path(file_name).suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        pages: list[tuple[int, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append((idx, text))
        return pages or [(1, f"Uploaded PDF: {file_name}")]

    decoded = file_bytes.decode("utf-8", errors="ignore").strip()
    return [(1, decoded or f"Uploaded file: {file_name}")]


def chunk_text(text: str, max_chars: int = 900, overlap: int = 150) -> list[str]:
    """Split text into overlapping chunks without breaking words unnecessarily."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        if end < len(cleaned):
            space_idx = cleaned.rfind(" ", start + max_chars // 2, end)
            if space_idx > start:
                end = space_idx
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks


def index_document_pages(
    db: Session,
    document: models.CampusDocument,
    pages: list[tuple[int, str]]
) -> None:
    """Replace existing chunks and store page-numbered chunks for RAG citations."""
    db.query(models.DocumentChunk).filter(
        models.DocumentChunk.document_id == document.id
    ).delete()

    chunk_counter = 0
    for page_num, page_text in pages:
        for part in chunk_text(page_text):
            db.add(
                models.DocumentChunk(
                    document_id=document.id,
                    page_number=page_num,
                    chunk_index=chunk_counter,
                    content=part,
                )
            )
            chunk_counter += 1


def save_uploaded_file(file_bytes: bytes, original_name: str, target_dir: Path) -> tuple[str, str]:
    """Persist an uploaded file safely and return (safe_original_name, relative_path)."""
    safe_name = Path(original_name).name or "file.pdf"
    ext = Path(safe_name).suffix.lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest = target_dir / unique_name
    dest.write_bytes(file_bytes)
    return safe_name, str(dest)


def save_and_index_document(
    db: Session,
    *,
    title: str,
    category: str,
    doc_type: str,
    uploaded_by: int | None,
    content: str | None = None,
    file_bytes: bytes | None = None,
    file_name: str | None = None,
    department_id: int | None = None,
    semester: int | None = None,
    subject: str | None = None,
) -> models.CampusDocument:
    """Create a CampusDocument from text or PDF/TXT upload and auto-index page chunks."""
    saved_name = None
    saved_path = None

    if file_bytes is not None and file_name:
        saved_name, saved_path = save_uploaded_file(file_bytes, file_name, DOCS_DIR)
        pages = extract_pages_from_bytes(file_bytes, saved_name)
        combined_text = "\n\n".join(f"[Page {p}] {t}" for p, t in pages)
        page_count = max(p for p, _ in pages)
    else:
        raw_text = (content or "").strip()
        pages = [(1, raw_text)]
        combined_text = raw_text
        page_count = 1

    doc = models.CampusDocument(
        title=title.strip(),
        category=category.strip() or "General",
        content=combined_text,
        doc_type=doc_type,
        department_id=department_id,
        semester=semester,
        subject=subject.strip() if subject else None,
        file_name=saved_name,
        file_path=saved_path,
        page_count=page_count,
        uploaded_by=uploaded_by,
    )
    db.add(doc)
    db.flush()
    index_document_pages(db, doc, pages)
    db.commit()
    db.refresh(doc)
    return doc
