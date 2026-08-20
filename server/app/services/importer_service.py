import io
import json
from datetime import datetime, date
from typing import Tuple, List, Dict, Any
import openpyxl
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.models import Student, Program, ImportBatch, ClassSection, Enrollment
from app.core.security import normalize_student_id

def process_excel_masterlist(
    db: Session,
    file_bytes: bytes,
    filename: str,
    admin_id: int = None,
    subject_code: str = "CC 35",
    section_name: str = "3A"
) -> ImportBatch:
    """
    Parses student masterlist Excel file (.xlsx ONLY) and creates or updates student records
    and enrollment mappings. Imported students start with pin_hash = None (pending activation).
    """
    if not filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Only Excel 2007+ (.xlsx) files are supported."
        )

    try:
        wb = openpyxl.load_workbook(filename=io.BytesIO(file_bytes), data_only=True, read_only=True)
        sheet = wb.active
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Corrupted or invalid Excel file format: {str(e)}"
        )

    headers = []
    first_row = True

    records_processed = 0
    records_failed = 0
    warnings: List[str] = []
    seen_file_student_ids = set()

    try:
        # Ensure ClassSection exists
        section = db.query(ClassSection).filter(
            ClassSection.subject_code == subject_code,
            ClassSection.section_name == section_name
        ).first()

        if not section:
            section = ClassSection(subject_code=subject_code, section_name=section_name)
            db.add(section)
            db.flush()

        # Create ImportBatch record
        batch = ImportBatch(
            filename=filename,
            imported_by_admin_id=admin_id,
            records_processed=0,
            records_failed=0,
            warnings_json="[]",
            created_at=datetime.utcnow()
        )
        db.add(batch)
        db.flush()

        for row in sheet.iter_rows(values_only=True):
            if not row or all(v is None for v in row):
                continue

            if first_row:
                headers = [str(cell).strip().lower() if cell is not None else "" for cell in row]
                first_row = False
                continue

            row_dict = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}

            raw_id = row_dict.get("id no") or row_dict.get("id_no") or row_dict.get("id") or row_dict.get("student_id")
            raw_name = row_dict.get("name") or row_dict.get("full_name") or row_dict.get("student_name")
            raw_course = row_dict.get("course") or row_dict.get("program") or row_dict.get("program_code") or "BSCS"
            raw_yr = row_dict.get("yr") or row_dict.get("year") or row_dict.get("year_level") or 1
            raw_bday = row_dict.get("birthdate") or row_dict.get("bday")
            raw_code = row_dict.get("code")
            raw_transfer = row_dict.get("transfer")

            if not raw_id or not raw_name:
                records_failed += 1
                warnings.append(f"Row skipped due to missing ID No or Name: {row_dict}")
                continue

            student_id_str = normalize_student_id(str(raw_id))
            full_name_str = " ".join(str(raw_name).strip().split())

            if student_id_str in seen_file_student_ids:
                warnings.append(f"Duplicate Student ID '{student_id_str}' found within the same workbook. Skipping duplicate row.")
                continue
            seen_file_student_ids.add(student_id_str)

            # Year Level parsing & validation
            try:
                year_level_int = int(raw_yr)
                if year_level_int < 1 or year_level_int > 6:
                    year_level_int = 1
            except (ValueError, TypeError):
                year_level_int = 1

            # Program matching
            course_str = str(raw_course).strip().upper()
            program = db.query(Program).filter(Program.code == course_str).first()
            if not program:
                program = Program(code=course_str, name=f"Bachelor of Science in {course_str}")
                db.add(program)
                db.flush()

            # Birthdate parsing
            bday_date = None
            if isinstance(raw_bday, datetime):
                bday_date = raw_bday.date()
            elif isinstance(raw_bday, date):
                bday_date = raw_bday
            elif isinstance(raw_bday, str) and raw_bday.strip():
                try:
                    bday_date = datetime.strptime(raw_bday.strip(), "%Y-%m-%d").date()
                except ValueError:
                    try:
                        bday_date = datetime.strptime(raw_bday.strip(), "%m/%d/%Y").date()
                    except ValueError:
                        warnings.append(f"Could not parse birthdate '{raw_bday}' for student {student_id_str}")

            is_transfer = True if raw_transfer and str(raw_transfer).strip().lower() in ["true", "1", "yes", "y"] else False

            if raw_code:
                warnings.append(f"Student {student_id_str}: Unmapped code value '{raw_code}' stored in batch metadata.")

            # Check existing student record
            student = db.query(Student).filter(Student.student_id_number == student_id_str).first()
            if not student:
                # New imported student has pin_hash = None (pending activation)
                student = Student(
                    student_id_number=student_id_str,
                    full_name=full_name_str,
                    program_id=program.id,
                    year_level=year_level_int,
                    birthdate=bday_date,
                    pin_hash=None,  # NO DEFAULT PIN 1234
                    is_active=True,
                    is_transfer_student=is_transfer
                )
                db.add(student)
                db.flush()
            else:
                # Update info without touching existing PIN hash
                student.full_name = full_name_str
                student.program_id = program.id
                student.year_level = year_level_int
                student.is_transfer_student = is_transfer
                if bday_date:
                    student.birthdate = bday_date

            # Check section enrollment
            existing_enrollment = db.query(Enrollment).filter(
                Enrollment.student_id == student.id,
                Enrollment.section_id == section.id
            ).first()

            if not existing_enrollment:
                enrollment = Enrollment(
                    student_id=student.id,
                    section_id=section.id,
                    import_batch_id=batch.id
                )
                db.add(enrollment)

            records_processed += 1

        batch.records_processed = records_processed
        batch.records_failed = records_failed
        batch.warnings_json = json.dumps(warnings)

        db.commit()
        db.refresh(batch)
        return batch

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Fatal error during masterlist import transaction: {str(e)}"
        )
