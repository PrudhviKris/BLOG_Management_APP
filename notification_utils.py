"""In-app notifications."""

from sqlalchemy.orm import Session

from models import Notification


def add_notification(
    db: Session,
    user_id: int,
    message: str,
    notification_type: str,
) -> Notification:
    """Queue a notification on the session; the caller commits."""

    notification = Notification(
        user_id=user_id,
        message=message[:500],
        notification_type=notification_type,
        is_read=False,
    )
    db.add(notification)
    return notification
