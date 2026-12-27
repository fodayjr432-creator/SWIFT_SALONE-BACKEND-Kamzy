# Driver Mobile Application — Functional Requirements

**Scope:** Driver experience for onboarding/verification (workflow pending), profile/availability, assignment offers/accept/reject, trip execution, location updates, earnings/payment summaries (pending), and support.

## User roles

- Customer/driver/fleet/notification/delivery users as applicable.
- Company owners/managers for fleet actions.
- Platform administrators: not yet modelled; admin actions are blocked pending confirmation.

## Functional requirements

| Area | Requirement | Status | Priority |
|---|---|---|---|
| Onboarding/verification | Profile exists; verification/document/approval workflow not implemented. | Documented but not implemented | P0 (onboarding) |
| Profile/availability | Read profile; update only availability_status; audit write. | Implemented and tested | P0 |
| Vehicle assignment | Fleet-managed driver-vehicle assignment; driver reads via fleet/assignment context. | Implemented and tested | P0 |
| Offers/accept/reject | Offered-only; row lock; concurrent accept one winner; decline terminal. | Implemented and tested | P0 |
| Assignment expiry | No expiry timestamp/reassignment. | Documented but not implemented | P1 |
| Trip start/complete/cancel | Guarded transitions; assignment activation; history/audit/notifications. | Implemented and tested | P0 |
| Location updates/history | Validated create and own paginated history. | Implemented and tested | P0 |
| Realtime tracking | No WebSocket/SSE/stream. | Documented but not implemented | P1 |
| Trip history | List trips/status history. | Implemented and tested | P0 |
| Earnings/payment summaries | No financial engine/rules. | Documented but not implemented | P1 |
| Notifications/support | In-app notifications; support requests not implemented. | Partially implemented | P0/P1 |

## End-to-end flows

1. Onboard/verify (workflow pending); profile/availability management.
2. View assignment offers; accept or reject before expiry.
3. Start/complete/cancel trips; update location.
4. View trip history and earnings/payment summaries (earnings not implemented).
5. Receive notifications and mark them read.

## Acceptance-oriented behaviour

See `acceptance-criteria.md` and `testing.md`.
