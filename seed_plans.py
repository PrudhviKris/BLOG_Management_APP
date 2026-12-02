"""Create or update the Basic / Premium / Pro plans to match plans.DEFAULT_PLANS.

Run with: python seed_plans.py
"""

from database import Base, SessionLocal, engine
from plans import seed_plans


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_plans(db, update_existing=True)
    finally:
        db.close()
    print("Subscription plans created/updated successfully.")
