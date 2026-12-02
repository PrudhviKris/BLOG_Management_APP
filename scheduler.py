"""Background job that publishes scheduled posts when their time comes."""

import logging
import os
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Post
from notification_utils import add_notification


logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = int(os.getenv("SCHEDULER_INTERVAL_SECONDS", "30"))

_scheduler: BackgroundScheduler | None = None


def publish_due_posts(db: Session, now: datetime | None = None) -> int:
    """Publish every scheduled post whose time has passed. Returns the count."""

    now = now or datetime.utcnow()

    due_posts = db.query(Post).filter(
        Post.status == "scheduled",
        Post.scheduled_at.isnot(None),
        Post.scheduled_at <= now,
    ).all()

    for post in due_posts:
        post.status = "published"
        post.published_at = now
        add_notification(
            db,
            post.author_id,
            f'Your scheduled post "{post.title}" is now published.',
            "published",
        )

    if due_posts:
        db.commit()

    return len(due_posts)


def _run_job() -> None:
    db = SessionLocal()
    try:
        count = publish_due_posts(db)
        if count:
            logger.info("Published %d scheduled post(s)", count)
    except Exception:  # keep the scheduler alive on unexpected errors
        db.rollback()
        logger.exception("Scheduled publishing job failed")
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler

    if os.getenv("SCHEDULER_ENABLED", "true").lower() == "false":
        return
    if _scheduler is not None:
        return

    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _run_job,
        "interval",
        seconds=CHECK_INTERVAL_SECONDS,
        id="publish_due_posts",
        max_instances=1,
        coalesce=True,
        next_run_time=datetime.utcnow(),
    )
    _scheduler.start()


def stop_scheduler() -> None:
    global _scheduler

    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
