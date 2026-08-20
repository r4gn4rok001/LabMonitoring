import sys
import getpass
import argparse
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.models import AdminAccount

def create_admin(username: str, email: str, role: str = "admin", password: str = None):
    if role not in ["admin", "lab_staff"]:
        print("Error: Role must be 'admin' or 'lab_staff'.")
        sys.exit(1)

    if not password:
        password = getpass.getpass("Enter password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Error: Passwords do not match.")
            sys.exit(1)

    if len(password) < 8:
        print("Error: Password must be at least 8 characters long.")
        sys.exit(1)

    db = SessionLocal()
    try:
        existing = db.query(AdminAccount).filter(
            (AdminAccount.username == username) | (AdminAccount.email == email)
        ).first()
        if existing:
            print(f"Error: Admin account with username '{username}' or email '{email}' already exists.")
            sys.exit(1)

        admin = AdminAccount(
            username=username,
            email=email,
            password_hash=get_password_hash(password),
            role=role,
            is_active=True
        )
        db.add(admin)
        db.commit()
        print(f"Successfully created admin account '{username}' with role '{role}'.")
    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LabMonitoring Administration CLI")
    subparsers = parser.add_subparsers(dest="command")

    create_parser = subparsers.add_parser("create-admin", help="Create a new administrator account")
    create_parser.add_argument("--username", required=True, help="Username")
    create_parser.add_argument("--email", required=True, help="Email address")
    create_parser.add_argument("--role", choices=["admin", "lab_staff"], default="admin", help="Role (admin or lab_staff)")

    args = parser.parse_args()

    if args.command == "create-admin":
        create_admin(username=args.username, email=args.email, role=args.role)
    else:
        parser.print_help()
