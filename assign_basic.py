from database import SessionLocal
from models import User, SubscriptionPlan, BillingHistory

from datetime import datetime, timedelta
import uuid


db = SessionLocal()

basic = db.query(SubscriptionPlan).filter(
    SubscriptionPlan.name == "Basic"
).first()

if not basic:
    print("Basic plan not found.")
    db.close()
    exit()

users = db.query(User).all()

for user in users:

    existing = db.query(BillingHistory).filter(
        BillingHistory.user_id == user.id
    ).first()

    if existing:
        continue

    start_date = datetime.utcnow()
    end_date = start_date + timedelta(days=30)

    billing = BillingHistory(
        user_id=user.id,
        plan_id=basic.id,
        price=0,
        start_date=start_date,
        end_date=end_date,
        transaction_id=f"FREE-{uuid.uuid4().hex[:12].upper()}",
        invoice_path=None
    )

    db.add(billing)

db.commit()
db.close()

print("Basic subscription assigned to existing users.")