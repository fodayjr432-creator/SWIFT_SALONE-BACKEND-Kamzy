# Notification Management Portal — Functional Requirements

**Scope:** Administration and user view of notifications: templates/categories, audience, event-triggered notifications, delivery status, read/unread, failures, retry, history, and authorised administration.

## User roles

- Customer/driver/fleet/notification/delivery users as applicable.
- Company owners/managers for fleet actions.
- Platform administrators: not yet modelled; admin actions are blocked pending confirmation.

## Functional requirements

| Area | Requirement | Status | Priority |
|---|---|---|---|
| Notification creation | Event-driven in-app notifications from bookings/trips/payments/deliveries. | Implemented and tested (in-app events) | P0 |
| Templates/categories/audience | Static catalog; no DB templates/CRUD/role audience/scheduling. | Documented but not implemented | P1 |
| Delivery channels | In-app only; push/SMS/email providers not configured/verified. | Documented but not implemented | P0 (channels) |
| Delivery status/failures/retry | In-app read status; channel delivery/retry not implemented. | Documented but not implemented | P1 |
| Read/unread/history | List own notifications, unread filter/count, mark read/all read. | Implemented and tested | P0 |
| Administration | Platform-admin model absent; no admin creation/template management. | Documented but not implemented / blocked | P0 (admin role) |

## End-to-end flows

1. System events create in-app notifications for recipients.
2. Users open inbox, filter unread, read/mark notifications.
3. Admins create/manage notifications/templates/channels (not implemented).

## Acceptance-oriented behaviour

See `acceptance-criteria.md` and `testing.md`.
