import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Float, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.core.database import Base

class Program(Base):
    __tablename__ = "programs"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, index=True, nullable=False)  # e.g., 'BSCS'
    name = Column(String(100), nullable=False)

    students = relationship("Student", back_populates="program")

class AcademicTerm(Base):
    __tablename__ = "academic_terms"

    id = Column(Integer, primary_key=True, index=True)
    term_code = Column(String(50), unique=True, index=True, nullable=False)  # e.g., '2025-2026-1'
    academic_year = Column(String(20), nullable=False)                       # e.g., '2025-2026'
    semester = Column(String(20), nullable=False)                            # e.g., '1st Semester'
    is_current = Column(Boolean, default=True)

    class_sections = relationship("ClassSection", back_populates="academic_term")

class ClassSection(Base):
    __tablename__ = "class_sections"

    id = Column(Integer, primary_key=True, index=True)
    subject_code = Column(String(50), index=True, nullable=False)  # e.g., 'CC 35'
    section_name = Column(String(50), nullable=False)              # e.g., '3A'
    term_id = Column(Integer, ForeignKey("academic_terms.id"), nullable=True)

    academic_term = relationship("AcademicTerm", back_populates="class_sections")
    enrollments = relationship("Enrollment", back_populates="class_section")

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    student_id_number = Column(String(50), unique=True, index=True, nullable=False)  # Preserves hyphens & leading zeros
    full_name = Column(String(150), nullable=False)
    program_id = Column(Integer, ForeignKey("programs.id"), nullable=True)
    year_level = Column(Integer, nullable=False, default=1)
    birthdate = Column(Date, nullable=True)
    pin_hash = Column(String(255), nullable=True)  # Null until PIN initialized
    is_active = Column(Boolean, default=True)
    is_transfer_student = Column(Boolean, default=False)
    failed_pin_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    program = relationship("Program", back_populates="students")
    enrollments = relationship("Enrollment", back_populates="student")
    sessions = relationship("LabSession", back_populates="student")

class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    section_id = Column(Integer, ForeignKey("class_sections.id"), nullable=False)
    import_batch_id = Column(Integer, ForeignKey("import_batches.id"), nullable=True)
    enrolled_at = Column(DateTime, default=datetime.datetime.utcnow)

    student = relationship("Student", back_populates="enrollments")
    class_section = relationship("ClassSection", back_populates="enrollments")
    import_batch = relationship("ImportBatch", back_populates="enrollments")

class Laboratory(Base):
    __tablename__ = "laboratories"

    id = Column(Integer, primary_key=True, index=True)
    lab_code = Column(String(50), unique=True, index=True, nullable=False)  # e.g., 'LAB-01'
    lab_name = Column(String(100), nullable=False)
    location = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True)

    computers = relationship("Computer", back_populates="laboratory")

class Computer(Base):
    __tablename__ = "computers"

    id = Column(Integer, primary_key=True, index=True)
    lab_id = Column(Integer, ForeignKey("laboratories.id"), nullable=False)
    computer_code = Column(String(50), unique=True, index=True, nullable=False)  # e.g., 'LAB01-PC01'
    hostname = Column(String(100), nullable=True)
    ip_address = Column(String(45), nullable=True)
    mac_address = Column(String(17), unique=True, index=True, nullable=True)
    registration_token = Column(String(100), unique=True, nullable=False)
    status = Column(String(20), default="offline")  # 'online', 'offline', 'maintenance', 'in_session'
    last_seen_at = Column(DateTime, nullable=True)

    laboratory = relationship("Laboratory", back_populates="computers")
    sessions = relationship("LabSession", back_populates="computer")
    heartbeats = relationship("ComputerHeartbeat", back_populates="computer")

class LabSession(Base):
    __tablename__ = "lab_sessions"

    id = Column(Integer, primary_key=True, index=True)
    computer_id = Column(Integer, ForeignKey("computers.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    login_time = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    logout_time = Column(DateTime, nullable=True)
    status = Column(String(20), default="active")  # 'active', 'completed', 'timed_out', 'forced_logout'
    termination_reason = Column(String(255), nullable=True)
    session_token = Column(String(100), unique=True, index=True, nullable=False)

    computer = relationship("Computer", back_populates="sessions")
    student = relationship("Student", back_populates="sessions")

class ComputerHeartbeat(Base):
    __tablename__ = "computer_heartbeats"

    id = Column(Integer, primary_key=True, index=True)
    computer_id = Column(Integer, ForeignKey("computers.id"), nullable=False)
    cpu_usage = Column(Float, nullable=True)
    ram_usage = Column(Float, nullable=True)
    active_student_id = Column(Integer, ForeignKey("students.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    computer = relationship("Computer", back_populates="heartbeats")

class AdminAccount(Base):
    __tablename__ = "admin_accounts"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="technician")  # 'admin', 'technician'
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    import_batches = relationship("ImportBatch", back_populates="imported_by_admin")
    audit_logs = relationship("AuditLog", back_populates="admin")

class ImportBatch(Base):
    __tablename__ = "import_batches"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    imported_by_admin_id = Column(Integer, ForeignKey("admin_accounts.id"), nullable=True)
    records_processed = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    warnings_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    imported_by_admin = relationship("AdminAccount", back_populates="import_batches")
    enrollments = relationship("Enrollment", back_populates="import_batch")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("admin_accounts.id"), nullable=True)
    action = Column(String(100), nullable=False)
    target_entity = Column(String(50), nullable=True)
    target_id = Column(String(50), nullable=True)
    details_json = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    admin = relationship("AdminAccount", back_populates="audit_logs")
