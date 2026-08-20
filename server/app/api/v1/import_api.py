import json
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.importer_service import process_excel_masterlist
from app.schemas.schemas import ImportReportResponse

router = APIRouter()

@router.post("/masterlist", response_model=ImportReportResponse)
async def import_masterlist(
    file: UploadFile = File(...),
    subject_code: str = Form("CC 35"),
    section_name: str = Form("3A"),
    db: Session = Depends(get_db)
):
    """
    Uploads and processes a student masterlist Excel file (.xlsx / .xls).
    """
    if not file.filename.endswith((".xlsx", ".xls", ".csv")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Excel (.xlsx, .xls) and CSV files are supported."
        )

    file_bytes = await file.read()
    batch = process_excel_masterlist(
        db=db,
        file_bytes=file_bytes,
        filename=file.filename,
        subject_code=subject_code,
        section_name=section_name
    )

    warnings = json.loads(batch.warnings_json) if batch.warnings_json else []

    return ImportReportResponse(
        batch_id=batch.id,
        filename=batch.filename,
        records_processed=batch.records_processed,
        records_failed=batch.records_failed,
        warnings=warnings
    )
