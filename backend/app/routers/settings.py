from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app import models, schemas
from app.services.pdf_service import LOGOS_DIR, read_limited_upload, save_uploaded_file
from app.utils.dependencies import get_db, require_roles

router = APIRouter(
    prefix="/api/settings",
    tags=["White-Label Branding"]
)


def _get_or_create_settings(db: Session) -> models.CampusSettings:
    settings = db.query(models.CampusSettings).first()
    if settings is None:
        settings = models.CampusSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("/", response_model=schemas.CampusSettingsResponse)
def get_campus_settings(db: Session = Depends(get_db)):
    return _get_or_create_settings(db)


@router.put("/", response_model=schemas.CampusSettingsResponse)
def update_campus_settings(
    payload: schemas.CampusSettingsUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin")),
):
    settings = _get_or_create_settings(db)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(settings, field, value)
    db.commit()
    db.refresh(settings)
    return settings


@router.post("/logo", response_model=schemas.CampusSettingsResponse)
async def upload_campus_logo(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin=Depends(require_roles("admin")),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".svg", ".webp"}:
        raise HTTPException(status_code=400, detail="Upload PNG, JPG, SVG, or WebP logo image.")

    raw = await read_limited_upload(file)
    if not raw:
        raise HTTPException(status_code=400, detail="Logo file is empty.")

    _, saved_path = save_uploaded_file(raw, file.filename or "logo.png", LOGOS_DIR)
    settings = _get_or_create_settings(db)
    settings.logo_url = f"/api/settings/logo/{Path(saved_path).name}"
    db.commit()
    db.refresh(settings)
    return settings


@router.get("/logo/{filename}")
def get_campus_logo(filename: str):
    path = LOGOS_DIR / Path(filename).name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Logo not found")
    return FileResponse(path=str(path))
