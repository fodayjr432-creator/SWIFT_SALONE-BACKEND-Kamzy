# Notification Management Portal — Notifications

## Events

- `booking.created/assigned/accepted/cancelled`
- `assignment.offered`
- `trip.started/completed`
- `payment.verified`
- `delivery.picked_up/delivered`

## Channels

- In-app (implemented): recipient-scoped inbox, unread filter/count, mark read/all read.
- Push/SMS/email: not configured/verified; no delivery claim.

## Status and retry

- In-app read status is tracked; channel delivery status/failure/retry are not implemented.
- Notification creation after business commit is best-effort; failures are logged and do not roll back the business transaction.
- Retry/dead-letter/provider callback design is required before external channels.

## Administration

- Template catalog is static code. Dynamic templates, categories, audiences, scheduling, and admin creation are not implemented.
- Platform-admin role is absent; administration is blocked pending confirmation.
