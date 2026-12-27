# Delivery Management Portal — Functional Requirements

**Scope:** Delivery request creation, assignment, collection, in-transit, completion with proof, cancellation, history, notifications, and reporting.

## User roles

- Customer/driver/fleet/notification/delivery users as applicable.
- Company owners/managers for fleet actions.
- Platform administrators: not yet modelled; admin actions are blocked pending confirmation.

## Functional requirements

| Area | Requirement | Status | Priority |
|---|---|---|---|
| Delivery request | Create/list/retrieve/update/cancel; customer-owned booking validation. | Implemented and tested | P0 |
| Assignment | Fleet owner/manager assigns driver/vehicle; offered/active guards. | Implemented and tested | P0 |
| Collection/in-transit/completion | Driver/ops only; status transitions; booking completed. | Implemented and tested | P0 |
| Proof of delivery | Metadata (type/recipient/storage path); no upload/storage validation. | Partially implemented | P0 |
| Cancellation | Customer requested; ops before pickup; assignments/booking cancelled. | Implemented but not fully tested | P1 |
| History/notifications | Customer-scoped history; pickup/delivered notifications. | Implemented and tested (in-app) | P0 |
| Reporting/items/pricing | No item creation via API, no reporting/pricing engine. | Documented but not implemented | P1/P2 |

## End-to-end flows

1. Customer creates a delivery from a booking with recipient/parcel metadata.
2. Fleet assigns driver/vehicle; driver accepts.
3. Driver picks up, moves in transit, completes with proof.
4. Customer/history views status and notifications; ops cancels before pickup.

## Acceptance-oriented behaviour

See `acceptance-criteria.md` and `testing.md`.
