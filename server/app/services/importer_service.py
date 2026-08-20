import io
import json
from datetime import datetime, date
from typing import Tuple, List, Dict, Any
import openpyxl
from sqlalchemy.orm import Session

from app.models.models import Student, Program, ImportBatch, ClassSection, Enrollment
from app.core.security import normalize_student_id, get_password_hash

def process_excel_masterlist(
    db: Session,
    file_bytes: bytes,
    filename: str,
    admin_id: int = None,
    subject_code: str = "CC 35",
    section_name: str = "3A"
) -> ImportBatch:
    """
    Parses student masterlist Excel file (.xlsx / .xls) and creates or updates student records
    and enrollment mappings without overwriting existing PIN hashes.
    """
    wb = openpyxl.load_workbook(filename=io.BytesIO(file_bytes), data_only=True)
    sheet = wb.active

    headers = []
    first_row = True

    records_processed = 0
    records_failed = 0
    warnings: List[str] = []

    # Ensure ClassSection exists
    section = db.query(ClassSection).filter(
        ClassSection.subject_code == subject_code,
        ClassSection.section_name == section_name
    ).first()

    if not section:
        section = ClassSection(subject_code=subject_code, section_name=section_name)
        db.add(section)
        db.flush()

    # Create ImportBatch record first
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
            # Header detection
            headers = [str(cell).strip().lower() if cell is not None else "" for cell in row]
            first_row = False
            continue

        # Convert row into dictionary mapping header -> val
        row_dict = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}

        # Flexible column name matching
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

        # Year Level parsing
        try:
            year_level_int = int(raw_yr)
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

        # Transfer student check
        is_transfer = True if raw_transfer and str(raw_transfer).strip().lower() in ["true", "1", "yes", "y"] else False

        if raw_code:
            warnings.append(f"Student {student_id_str}: Unmapped code value '{raw_code}' stored in batch metadata.")

        # Check existing student record
        student = db.query(Student).filter(Student.student_id_number == student_id_str).first()
        if not student:
            # Set default initial PIN to '1234' (hashed) for new imports, requiring change on 1st login
            student = Student(
                student_id_number=student_id_str,
                full_name=full_name_str,
                program_id=program.id,
                year_level=year_level_int,
                birthdate=bday_date,
                pin_hash=get_password_hash("1234"),
                is_active=True,
                is_transfer_student=is_transfer
            )
            db.add(student)
            db.flush()
        else:
            # Update info without overwriting PIN hash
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
