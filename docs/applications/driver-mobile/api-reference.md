# Driver Mobile Application — API Reference

**Base path:** `/api/v1/`  
**Auth:** Supabase Bearer JWT

Assignment list: `/api/v1/drivers/driver/assignments/` returns a plain list by default; `page`/`page_size` opt in to pagination (default 25, maximum 100). Canonical trips: `/api/v1/trips/`, with compatibility alias `/api/v1/trips/trips/`.

## Endpoints

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/drivers/driver/assignments/` | GET | Driver | — | Own assignments (paginated opt-in) | Implemented and tested |
| `/api/v1/drivers/driver/{id}/accept/` | POST | Driver | — | Assignment accepted; booking updated/audited/notified | Implemented and tested |
| `/api/v1/drivers/driver/{id}/reject/` | POST | Driver | — | Assignment declined/ended | Implemented and tested |
| `/api/v1/drivers/driver/profile/` | GET | Driver | — | Driver profile/availability | Implemented and tested |
| `/api/v1/drivers/driver/profile/` | PATCH | Driver | `availability_status` only | Updated profile + audit | Implemented and tested |
| `/api/v1/drivers/location/` | POST | Driver | latitude/longitude, optional accuracy/speed/heading | Location record | Implemented and tested |
| `/api/v1/drivers/location/` | GET | Driver | — | Own paginated location history | Implemented and tested |
| `/api/v1/trips/` | GET | Driver/Customer | — | Trip list (scoped) | Implemented and tested |
| `/api/v1/trips/{id}/` | GET | Driver/Customer | — | Trip + status history | Implemented and tested |
| `/api/v1/trips/{id}/start/` | POST | Driver (assigned) | — | Trip in_progress; assignment activated; history/audit/notification | Implemented and tested |
| `/api/v1/trips/{id}/complete/` | POST | Driver (assigned) | — | Trip completed; history/audit/notification | Implemented and tested |
| `/api/v1/trips/{id}/cancel/` | POST | Assigned driver or customer (before start) | — | Trip/booking/assignment cancelled; audit/notification | Implemented and tested |
| `/api/v1/payments/cash/` | POST | Assigned driver/ops of completed booking | `booking_id`, `idempotency_key`, optional amount | Verified payment + charge | Implemented and tested |
| `/api/v1/notifications/` | GET | Driver | optional `unread=true` | Own notifications | Implemented and tested |
| `/api/v1/notifications/{id}/mark_read/` | POST | Driver | — | Updated notification | Implemented and tested |
| `/api/v1/notifications/mark-all-read/` | POST | Driver | — | Marked-read count | Implemented and tested |
| `/api/v1/notifications/unread_count/` | GET | Driver | — | Unread count | Implemented and tested |
| `/api/v1/notifications/templates/` | GET | Driver | — | Static template catalog | Implemented; dynamic templates pending |

## Notes

- Accept/reject require `status="offered"` and assignment ownership. Accept locks booking/assignment; reject locks the assignment. Concurrent accept yields one 200 and one 400. Duplicate accept returns 400.
- Accept also updates bookings in `assigned` status and notifies the customer. Reject sets `declined`, `responded_at`, `ended_at`; no automatic reassignment (awaiting business rules).
- Trip start requires driver-trip ownership, `not_started`, booking in assigned/accepted, and an accepted assignment; it locks rows, activates the assignment, and records history in one transaction.
- Trip complete requires `in_progress`; it locks rows and records history. Cancel only `not_started`, by the assigned driver or booking customer; it cancels booking/assignment, writes audit/notification.
- Driver profile PATCH accepts `availability_status` only; verification/approval is not self-service.
- Location validation: latitude -90..90, longitude -180..180, non-negative accuracy/speed, heading 0..360. Reads are scoped to the driver's own profile.
- Earnings/payment summaries, assignment expiry/reassignment, and realtime location streams are not implemented.
- Onboarding/verification/document approval is not implemented.