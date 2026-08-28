from database import SessionLocal
from models import SubscriptionPlan


db = SessionLocal()

plans = [
    {
        "name": "Basic",
        "price": 0,
        "max_posts": 1,
        "max_images_per_post": 1,
        "max_likes": 10,
        "max_comments": 5
    },
    {
        "name": "Premium",
        "price": 499,
        "max_posts": 2,
        "max_images_per_post": 2,
        "max_likes": 50,
        "max_comments": 25
    },
    {
        "name": "Pro",
        "price": 999,
        "max_posts": None,
        "max_images_per_post": None,
        "max_likes": None,
        "max_comments": None
    }
]

for plan_data in plans:

    existing = db.query(
        SubscriptionPlan
    ).filter(
        SubscriptionPlan.name == plan_data["name"]
    ).first()

    if not existing:
        plan = SubscriptionPlan(**plan_data)
        db.add(plan)

db.commit()
db.close()

print("Subscription plans created successfully.")