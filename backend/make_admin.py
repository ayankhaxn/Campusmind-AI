
from app.database import SessionLocal
from app import models

db = SessionLocal()

try:
    email = input("Enter your registered account email: ").strip().lower()

    user = db.query(models.User).filter(
        models.User.email == email
    ).first()

    if user is None:
        print("Account not found. Please check the email.")
    else:
        user.role = "admin"
        db.commit()

        print("\nSUCCESS: Admin access granted!")
        print("Name:", user.full_name)
        print("Email:", user.email)
        print("Role:", user.role)

finally:
    db.close()
