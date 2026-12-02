"""Subscription plans: default plan data, the user's active plan and limit checks."""

from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models import BillingHistory, Comment, Like, Post, SubscriptionPlan, User


# Source of truth for plan limits (None = unlimited).
DEFAULT_PLANS = [
    {
        "name": "Basic",
        "price": 0,
        "max_posts": 2,
        "max_images_per_post": 1,
        "max_likes": 10,
        "max_comments": 5,
    },
    {
        "name": "Premium",
        "price": 499,
        "max_posts": 5,
        "max_images_per_post": 2,
        "max_likes": 50,
        "max_comments": 25,
    },
    {
        "name": "Pro",
        "price": 999,
        "max_posts": None,
        "max_images_per_post": None,
        "max_likes": None,
        "max_comments": None,
    },
]

DEFAULT_PLAN_NAME = "Basic"


def seed_plans(db: Session, update_existing: bool = False) -> None:
    """Create any missing plans; optionally overwrite existing ones."""

    for plan_data in DEFAULT_PLANS:
        plan = db.query(SubscriptionPlan).filter(
            SubscriptionPlan.name == plan_data["name"]
        ).first()

        if plan is None:
            db.add(SubscriptionPlan(**plan_data, is_active=True))
        elif update_existing:
            for key, value in plan_data.items():
                setattr(plan, key, value)

    db.commit()


def get_active_plan(db: Session, user: User) -> SubscriptionPlan | None:
    """The plan of the user's current subscription, or Basic if none is active."""

    billing = db.query(BillingHistory).filter(
        BillingHistory.user_id == user.id,
        BillingHistory.start_date <= datetime.utcnow(),
        BillingHistory.end_date > datetime.utcnow(),
    ).order_by(
        BillingHistory.start_date.desc()
    ).first()

    if billing is not None:
        return billing.plan

    return db.query(SubscriptionPlan).filter(
        SubscriptionPlan.name == DEFAULT_PLAN_NAME
    ).first()


def _check(limit: int | None, used: int, what: str, plan_name: str) -> None:
    if limit is not None and used >= limit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Your {plan_name} plan allows {limit} {what}. "
                "Upgrade your plan to continue."
            ),
        )


def ensure_can_create_post(db: Session, user: User) -> None:
    plan = get_active_plan(db, user)
    if plan is None:
        return
    used = db.query(Post).filter(Post.author_id == user.id).count()
    _check(plan.max_posts, used, "posts", plan.name)


def ensure_can_comment(db: Session, user: User) -> None:
    plan = get_active_plan(db, user)
    if plan is None:
        return
    used = db.query(Comment).filter(Comment.user_id == user.id).count()
    _check(plan.max_comments, used, "comments", plan.name)


def ensure_can_like(db: Session, user: User) -> None:
    plan = get_active_plan(db, user)
    if plan is None:
        return
    used = db.query(Like).filter(Like.user_id == user.id).count()
    _check(plan.max_likes, used, "likes", plan.name)
