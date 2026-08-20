import json
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.api.v1.deps import require_role
from app.models.models import AdminAccount, AuditLog
from app.services.importer_service import process_excel_masterlist
from app.schemas.schemas import ImportReportResponse

router = APIRouter()

@router.post("/masterlist", response_model=ImportReportResponse)
async def import_masterlist(
    file: UploadFile = File(...),
    subject_code: str = Form("CC 35"),
    section_name: str = Form("3A"),
    current_admin: AdminAccount = Depends(require_role(["admin"])),
    db: Session = Depends(get_db)
):
    """
    Uploads and processes a student masterlist Excel file (.xlsx ONLY).
    Protected: Admin role required.
    """
    if not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Excel 2007+ (.xlsx) files are supported. Legacy .xls and CSV formats are rejected."
        )

    file_bytes = await file.read()
    if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Uploaded file exceeds maximum allowed limit of {settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB."
        )

    batch = process_excel_masterlist(
        db=db,
        file_bytes=file_bytes,
        filename=file.filename,
        admin_id=current_admin.id,
        subject_code=subject_code,
        section_name=section_name
    )

    warnings = json.loads(batch.warnings_json) if batch.warnings_json else []

    # Audit log entry
    audit = AuditLog(
        admin_id=current_admin.id,
        action="IMPORT_MASTERLIST",
        target_entity="IMPORT_BATCH",
        target_id=str(batch.id),
        details_json=f"Processed masterlist '{file.filename}': {batch.records_processed} processed, {batch.records_failed} failed."
    )
    db.add(audit)
    db.commit()

    return ImportReportResponse(
        batch_id=batch.id,
        filename=batch.filename,
        records_processed=batch.records_processed,
        records_failed=batch.records_failed,
        warnings=warnings
    )
