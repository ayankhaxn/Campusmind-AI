from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.orm import Session

from app import models, schemas
from app.services.pdf_service import read_limited_upload, save_and_index_document
from app.utils.access_control import can_access_document, filter_documents_for_user
from app.utils.dependencies import get_current_user, get_db, require_roles

router = APIRouter(
    prefix="/api/documents",
    tags=["Knowledge Documents & Notes"]
)


@router.get("/", response_model=list[schemas.CampusDocumentResponse])
def list_documents(
    category: str | None = None,
    doc_type: str | None = None,
    department_id: int | None = None,
    semester: int | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    query = db.query(models.CampusDocument)

    if category and category.strip():
        query = query.filter(models.CampusDocument.category.ilike(category.strip()))

    if doc_type and doc_type.strip():
        query = query.filter(models.CampusDocument.doc_type == doc_type.strip().lower())

    if department_id is not None:
        query = query.filter(models.CampusDocument.department_id == department_id)

    if semester is not None:
        query = query.filter(models.CampusDocument.semester == semester)

    if q and q.strip():
        search = f"%{q.strip()}%"
        query = query.filter(
            models.CampusDocument.title.ilike(search)
            | models.CampusDocument.content.ilike(search)
            | models.CampusDocument.subject.ilike(search)
        )

    query = filter_documents_for_user(query, db, current_user)
    return query.order_by(models.CampusDocument.created_at.desc()).all()


@router.post(
    "/",
    response_model=schemas.CampusDocumentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_document(
    doc_data: schemas.CampusDocumentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty"))
):
    return save_and_index_document(
        db=db,
        title=doc_data.title,
        category=doc_data.category,
        doc_type=doc_data.doc_type,
        content=doc_data.content,
        department_id=doc_data.department_id,
        semester=doc_data.semester,
        subject=doc_data.subject,
        uploaded_by=current_user.id,
    )


@router.post(
    "/upload",
    response_model=schemas.CampusDocumentResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_document_file(
    title: str = Form(..., min_length=2, max_length=200),
    category: str = Form("General"),
    doc_type: str = Form("note"),
    department_id: int | None = Form(None),
    semester: int | None = Form(None),
    subject: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty"))
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".pdf", ".txt", ".md"}:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, TXT, or Markdown files are supported."
        )

    file_bytes = await read_limited_upload(file)
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    normalized_type = "note" if doc_type == "note" else "knowledge"
    return save_and_index_document(
        db=db,
        title=title,
        category=category,
        doc_type=normalized_type,
        file_bytes=file_bytes,
        file_name=file.filename or "document.pdf",
        department_id=department_id,
        semester=semester,
        subject=subject,
        uploaded_by=current_user.id,
    )


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    doc = db.query(models.CampusDocument).filter(
        models.CampusDocument.id == doc_id
    ).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not can_access_document(db, doc, current_user):
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.file_path and Path(doc.file_path).exists():
        return FileResponse(
            path=doc.file_path,
            filename=doc.file_name or f"{doc.title}.pdf",
            media_type="application/octet-stream",
        )

    safe_title = "".join(ch if ch.isalnum() or ch in "-_ " else "_" for ch in doc.title).strip() or "document"
    return PlainTextResponse(
        content=doc.content,
        headers={"Content-Disposition": f'attachment; filename="{safe_title}.txt"'},
    )


@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty"))
):
    doc = db.query(models.CampusDocument).filter(
        models.CampusDocument.id == doc_id
    ).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    if current_user.role == "faculty" and doc.uploaded_by != current_user.id:
        raise HTTPException(status_code=403, detail="You can only delete documents you uploaded")

    if doc.file_path:
        path = Path(doc.file_path)
        if path.exists():
            path.unlink(missing_ok=True)

    db.delete(doc)
    db.commit()
    return {"message": "Document deleted successfully"}
