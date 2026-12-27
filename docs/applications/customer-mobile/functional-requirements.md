# Customer Mobile Application — Functional Requirements

**Scope:** Passenger experience for account/profile management, saved addresses, ride booking, driver assignment, trip tracking/history, payments, notifications, and support.

## User roles

- Customer/driver/fleet/notification/delivery users as applicable.
- Company owners/managers for fleet actions.
- Platform administrators: not yet modelled; admin actions are blocked pending confirmation.

## Functional requirements

| Area | Requirement | Status | Priority |
|---|---|---|---|
| Account/profile | Profile retrieval and update of profile fields. | Implemented and tested | P0 |
| Addresses | Create/list/update/delete saved addresses with optional coordinates/default. | Implemented but not integration-tested | P0 |
| Booking | Create ride booking with stops; read-only fares/status/customer; atomic creation and audit/notification. | Implemented and tested | P0 |
| Booking cancellation | Cancel allowed pre-completion states; assignments cancelled; audit/notification. | Implemented and tested | P0 |
| Driver assignment | Fleet owner/manager assigns driver/vehicle; customer receives assignment/accepted notifications. | Implemented and tested | P0 |
| Trip tracking/history | View trips and status history; live location broadcast not implemented. | Partially implemented | P0 |
| Payments | Payment history; cash settlement by driver/ops; refund request with remaining validation. | Implemented and tested (cash/refund request) | P0 |
| Online payments | Provider integration/callbacks not implemented. | Documented but not implemented | P0 if required |
| Notifications | In-app inbox, unread filter/count, mark read/all read; event notifications. | Implemented and tested | P0 |
| Ratings/reviews/complaints/support | No models/APIs. | Documented but not implemented | P1 |

## End-to-end flows

1. Register/log in through Supabase Auth; resolve profile on first authenticated use.
2. Create/update profile and saved addresses.
3. Request a ride with pickup/destination/stops; receive booking confirmation.
4. Receive a driver offer, confirm assignment, track trip state, complete trip.
5. View payment history; settle cash or request a refund where supported.
6. Receive in-app notifications; mark read; open trip/delivery/payment details.
7. File support/complaint (not implemented in MVP).

## Acceptance-oriented behaviour

See `acceptance-criteria.md` and `testing.md`.
