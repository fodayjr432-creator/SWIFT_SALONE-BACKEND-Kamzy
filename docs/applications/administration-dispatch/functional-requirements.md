# Administration and Dispatch (existing) — Functional Requirements

**Scope:** Existing administration/dispatch documentation retained. Platform-wide administration, dispatch oversight, verification, reports, and audit APIs are not implemented pending role/business confirmation.

## User roles

- Customer/driver/fleet/notification/delivery users as applicable.
- Company owners/managers for fleet actions.
- Platform administrators: not yet modelled; admin actions are blocked pending confirmation.

## Functional requirements

| Area | Requirement | Status | Priority |
|---|---|---|---|
| Platform admin | No platform-admin flag/API. | Documented but not implemented | P0 (role model) |
| Dispatch/oversight | No dispatch viewset; fleet/booking assignment exists. | Documented but not implemented | P1 |
| Verification | No document/approval workflow. | Documented but not implemented | P1 |
| Reports/audit API | Audit writes exist; no read/export/report API. | Documented but not implemented | P1 |

## End-to-end flows

1. Admin/dispatch would manage users/verification/bookings/trips/assignments/reports.

## Acceptance-oriented behaviour

See `acceptance-criteria.md` and `testing.md`.
