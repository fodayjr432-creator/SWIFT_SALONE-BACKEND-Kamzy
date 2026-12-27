# Integration Status — Five-Application Matrix

**Current state:** Django/DRF modular monolith; 96/96 automated tests pass with `RUN_DB_TESTS=1` on a disposable PostgreSQL schema. Live Supabase/provider integrations remain unverified.

Status labels:
- **Implemented and tested:** endpoint exists; behaviour verified by automated test.
- **Implemented but not integration-tested:** endpoint exists; live Supabase/provider/schema verification pending.
- **Partially implemented:** model/serializer/limited endpoint exists.
- **Not implemented:** no endpoint.
- **Awaiting business-rule confirmation:** behaviour depends on unconfirmed product rules.
- **Awaiting external integration:** requires provider (payment, SMS, push).
- **Not in MVP scope:** explicitly deferred.

## Backend module × Application

| Backend module | Customer | Driver | Admin | Fleet | Business/Delivery |
|---|---|---|---|---|---|
| Authentication | Shared, tested | Shared, tested | Shared, untested | Shared, untested | Shared, untested |
| Customer profiles | Read/update, tested | No | Authorized | As required | No |
| Customer addresses | CRUD, not DB-tested | No | No | No | No |
| Driver profiles | No | Read/update availability, tested | Authorized | Authorized | No |
| Driver availability | No | Update, tested | No | No | No |
| Driver location | No | Create/list, tested | Not implemented | Not implemented | No |
| Bookings | Create/cancel/assign action, tested | Accept/reject, tested | Assign, tested | Assign, tested | No |
| Booking stops | Create with booking, tested | No | No | No | No |
| Assignments | No | Accept/reject, tested | Create/unassign, tested | Create/unassign, tested | No |
| Dispatch | No | Offer accept/reject | No | Assign bookings/deliveries | No |
| Vehicles | No | Assigned vehicle | Create/update/assign, tested | Create/update/assign, tested | No |
| Trips | List/history, tested | Start/complete/cancel, tested | Monitor absent | No | No |
| Trip status history | Nested in trip | Nested in trip | No | No | No |
| Deliveries | Create/list/retrieve/cancel, tested | Progress/complete, tested | Assign, tested | Assign, tested | Create/list/update/cancel, partially tested |
| Delivery items | No | No | No | No | Model/serializer; not exposed on create |
| Delivery proof | Read nested | Create on completion, tested | Monitor | Monitor | Metadata only; no upload |
| Payments | History/refund request, tested | Cash settlement, tested | No | No | Cash/refund request |
| Notifications | Inbox/read/unread, tested | Inbox/read/unread, tested | Inbox/read/unread, tested | Inbox/read/unread, tested | Inbox/read/unread |
| Audit log | Writes verified, no API | Writes verified | No API | Writes verified | Writes verified |
| Operational reports | No | No | No | No | No |

## Per-module integration notes

| Module | Current state |
|---|---|
| `common` | Shared auth/permissions/errors/pagination; permissions fixed to `company_memberships`; exceptions logged. Implemented/tested locally. |
| `accounts` | Identity model/managed=False; Supabase Auth external; live JWT untested. |
| `customers` | Profile read/update, addresses, bookings, deliveries. Profile/me update tested; addresses not DB-tested. |
| `drivers` | Assignment accept/reject, profile/availability, location, trip actions. Tested. |
| `vehicles` | Fleet vehicle create/update/read, assignments. Tested. |
| `organizations` | Company memberships, fleet companies/vehicles/assignments/drivers. Tested. |
| `bookings` | Create/cancel/assign, stops, concurrency, atomicity. Tested. |
| `trips` | List/retrieve/start/complete/cancel, history. Tested. |
| `deliveries` | Create/list/retrieve/update/cancel, assign/pickup/in-transit/delivered/proof. Tested. |
| `payments` | History, methods, cash settlement, refund request. Cash/refund tested; provider callbacks absent. |
| `notifications` | Inbox/unread/mark read/templates; event creation. Tested for in-app. |
| `location_tracking` | Create/list own locations, validation. Tested. |
| `audit` | Writes for key transitions; no read API. Verified in workflow tests. |

## Contract protection

Changes to shared modules (`common`, `bookings`, `trips`, `deliveries`, `payments`, `organizations`, `vehicles`, `notifications`, `location_tracking`, `audit`) require compatibility analysis across all five applications before implementation. Update this matrix when status changes.

## Unverified external interfaces

- Live Supabase JWT/JWKS, RLS, grants, production schema.
- Payment provider callbacks/settlement.
- Push/SMS/email providers and templates.
- Realtime location/tracking.
- File uploads/storage policies.
- Platform-admin/dispatch roles and reports.
- Load/performance and failover.