import logging

from apps.notifications.models import Notification

logger = logging.getLogger(__name__)


def create_notification(recipient, type, title, message, status="unread"):
    """Create an in-app notification.

    Notifications are non-critical to the business transaction. Failures are
    logged and swallowed so a notification outage cannot roll back a booking,
    trip, or payment. The authoritative operational record remains the
    business row.
    """
    try:
        owner = getattr(recipient, "profile", recipient)
        return Notification.objects.create(
            user=owner,
            type=type,
            title=title,
            message=message,
            status=status,
        )
    except Exception:  # pragma: no cover - depends on external schema availability
        logger.exception("Failed to create notification for user=%s", getattr(recipient, "id", recipient))
        return None