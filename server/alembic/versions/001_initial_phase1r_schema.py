"""001_initial_phase1r_schema

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-08-20 08:45:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # 1. Programs
    op.create_table(
        'programs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code')
    )
    op.create_index(op.f('ix_programs_code'), 'programs', ['code'], unique=True)
    op.create_index(op.f('ix_programs_id'), 'programs', ['id'], unique=False)

    # 2. Academic Terms
    op.create_table(
        'academic_terms',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('term_code', sa.String(length=50), nullable=False),
        sa.Column('academic_year', sa.String(length=20), nullable=False),
        sa.Column('semester', sa.String(length=20), nullable=False),
        sa.Column('is_current', sa.Boolean(), nullable=True, default=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('term_code')
    )
    op.create_index(op.f('ix_academic_terms_term_code'), 'academic_terms', ['term_code'], unique=True)

    # 3. Class Sections
    op.create_table(
        'class_sections',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('subject_code', sa.String(length=50), nullable=False),
        sa.Column('section_name', sa.String(length=50), nullable=False),
        sa.Column('term_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['term_id'], ['academic_terms.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # 4. Students
    op.create_table(
        'students',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('student_id_number', sa.String(length=50), nullable=False),
        sa.Column('full_name', sa.String(length=150), nullable=False),
        sa.Column('program_id', sa.Integer(), nullable=True),
        sa.Column('year_level', sa.Integer(), nullable=False, default=1),
        sa.Column('birthdate', sa.Date(), nullable=True),
        sa.Column('pin_hash', sa.String(length=255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('is_transfer_student', sa.Boolean(), nullable=True, default=False),
        sa.Column('failed_pin_attempts', sa.Integer(), nullable=True, default=0),
        sa.Column('locked_until', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.CheckConstraint('year_level >= 1 AND year_level <= 6', name='ck_student_year_level'),
        sa.ForeignKeyConstraint(['program_id'], ['programs.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('student_id_number')
    )
    op.create_index(op.f('ix_students_student_id_number'), 'students', ['student_id_number'], unique=True)

    # 5. Laboratories
    op.create_table(
        'laboratories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('lab_code', sa.String(length=50), nullable=False),
        sa.Column('lab_name', sa.String(length=100), nullable=False),
        sa.Column('location', sa.String(length=150), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('lab_code')
    )

    # 6. Admin Accounts
    op.create_table(
        'admin_accounts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=100), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=True, default='lab_staff'),
        sa.Column('is_active', sa.Boolean(), nullable=True, default=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.CheckConstraint("role IN ('admin', 'lab_staff')", name='ck_admin_role'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('username')
    )

    # 7. Import Batches
    op.create_table(
        'import_batches',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('imported_by_admin_id', sa.Integer(), nullable=True),
        sa.Column('records_processed', sa.Integer(), nullable=True, default=0),
        sa.Column('records_failed', sa.Integer(), nullable=True, default=0),
        sa.Column('warnings_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['imported_by_admin_id'], ['admin_accounts.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # 8. Enrollments
    op.create_table(
        'enrollments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('student_id', sa.Integer(), nullable=False),
        sa.Column('section_id', sa.Integer(), nullable=False),
        sa.Column('import_batch_id', sa.Integer(), nullable=True),
        sa.Column('enrolled_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['import_batch_id'], ['import_batches.id'], ),
        sa.ForeignKeyConstraint(['section_id'], ['class_sections.id'], ),
        sa.ForeignKeyConstraint(['student_id'], ['students.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('uq_student_section_enrollment', 'enrollments', ['student_id', 'section_id'], unique=True)

    # 9. Computers
    op.create_table(
        'computers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('lab_id', sa.Integer(), nullable=False),
        sa.Column('computer_code', sa.String(length=50), nullable=False),
        sa.Column('hostname', sa.String(length=100), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('mac_address', sa.String(length=17), nullable=True),
        sa.Column('activation_code_hash', sa.String(length=64), nullable=True),
        sa.Column('activation_code_expires_at', sa.DateTime(), nullable=True),
        sa.Column('device_secret_hash', sa.String(length=64), nullable=True),
        sa.Column('is_activated', sa.Boolean(), nullable=True, default=False),
        sa.Column('status', sa.String(length=20), nullable=True, default='offline'),
        sa.Column('cpu_usage', sa.Float(), nullable=True),
        sa.Column('ram_usage', sa.Float(), nullable=True),
        sa.Column('last_seen_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['lab_id'], ['laboratories.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('computer_code')
    )

    # 10. Lab Sessions
    op.create_table(
        'lab_sessions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('computer_id', sa.Integer(), nullable=False),
        sa.Column('student_id', sa.Integer(), nullable=False),
        sa.Column('login_time', sa.DateTime(), nullable=False),
        sa.Column('logout_time', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=True, default='active'),
        sa.Column('termination_reason', sa.String(length=255), nullable=True),
        sa.Column('session_token', sa.String(length=100), nullable=False),
        sa.CheckConstraint("status IN ('active', 'completed', 'timed_out', 'forced', 'stale_closed')", name='ck_session_status'),
        sa.ForeignKeyConstraint(['computer_id'], ['computers.id'], ),
        sa.ForeignKeyConstraint(['student_id'], ['students.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('session_token')
    )

    # 11. Audit Logs
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('admin_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.String(length=100), nullable=False),
        sa.Column('target_entity', sa.String(length=50), nullable=True),
        sa.Column('target_id', sa.String(length=50), nullable=True),
        sa.Column('details_json', sa.Text(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['admin_id'], ['admin_accounts.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_table('lab_sessions')
    op.drop_table('computers')
    op.drop_table('enrollments')
    op.drop_table('import_batches')
    op.drop_table('admin_accounts')
    op.drop_table('laboratories')
    op.drop_table('students')
    op.drop_table('class_sections')
    op.drop_table('academic_terms')
    op.drop_table('programs')
