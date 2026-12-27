import logging

from apps.audit.models import AuditLog

logger = logging.getLogger(__name__)


def log_audit(actor, action, entity_type, entity_id=None, before=None, after=None):
    """Record an operational or security event.

    Audit writes are intentional side effects: callers should invoke this inside
    the same transaction as the state change so a failed audit cannot leave an
    unrecorded business state change.
    """
    AuditLog.objects.create(
        actor_user=actor,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        before_data=before,
        after_data=after,
    )