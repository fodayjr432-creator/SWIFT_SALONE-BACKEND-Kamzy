# Integration Status — Five-Application Matrix

Status labels:
- **Implemented and tested:** endpoint exists; behaviour verified by automated test.
- **Implemented but not fully tested:** endpoint exists; no database-backed test (no live DB credentials).
- **Partially implemented:** model/serializer exist; endpoint limited.
- **Not implemented:** no endpoint.
- **Awaiting business-rule confirmation:** behaviour depends on unconfirmed product rules.
- **Awaiting external integration:** requires provider (payment, SMS, push).

## Backend module × Application

| Backend module | Customer | Driver | Admin | Fleet | Business/Delivery |
|---|---|---|---|---|---|
| Authentication | Shared, tested | Shared, tested | Shared, untested | Shared, untested | Shared, untested |
| Customer profiles | Implemented, not DB-tested | Limited | Authorized | As required | No |
| Customer addresses | Implemented, not DB-tested | No | No | No | No |
| Driver profiles | No | Not implemented | Authorized | Authorized | No |
| Driver availability | No | Not implemented | No | No | No |
| Driver location | No | Not implemented | Not implemented | Not implemented | No |
| Bookings | Implemented, not DB-tested | Relevant (assignments) | Not implemented | Not implemented | No |
| Booking stops | Not implemented | No | Not implemented | No | No |
| Assignments | No | Implemented, not DB-tested | Not implemented | Not implemented | No |
| Dispatch | Not implemented | Assignment | Not implemented | Not implemented | Not implemented |
| Vehicles | No | Assigned vehicle | Not implemented | Not implemented | No |
| Trips | Customer view | Manage own trips | Monitor | Authorized | No |
| Trip status history | No | Manage own trips | Monitor | No | No |
| Deliveries | Implemented, not DB-tested | If assigned | Monitor | If assigned | Implemented, not DB-tested |
| Delivery items | Not implemented | No | No | No | Not implemented |
| Delivery proof | Not implemented | If assigned | Monitor | If assigned | Not implemented |
| Payments | Awaiting ext. integration | Relevant records | Authorized | Relevant records | Business transactions |
| Notifications | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented |
| Audit log | No | No | Not implemented | No | No |
| Operational reports | No | No | Not implemented | Not implemented | Not implemented |

## Per-module integration notes

| Module | Notes |
|---|---|
| `common` | Shared by all five; auth/permissions/exception handling. Implemented, partially tested. |
| `accounts` | Shared identity model. Implemented (unmanaged); live table unverified. |
| `customers` | Customer profile/addresses. Implemented, not DB-tested. |
| `drivers` | Assignment dashboard. Implemented, not DB-tested; profile/availability missing. |
| `vehicles` | Model only; no API. Not implemented. |
| `organizations` | Model only; no API. Not implemented; role confirmation pending. |
| `bookings` | Booking CRUD + cancel. Implemented, not DB-tested; shared by multiple apps. |
| `trips` | Read-only + start/complete. Implemented, not DB-tested. |
| `deliveries` | Delivery-request CRUD. Implemented, not DB-tested; proof creation missing. |
| `payments` | Model only; no API. Awaiting external integration + business rules. |
| `notifications` | Model only; no API. Not implemented. |
| `location_tracking` | Model only; no API. Not implemented. |
| `audit` | Model only; no API. Not implemented. |

## Contract protection

Changes to shared modules (`common`, `bookings`, `trips`, `deliveries`, `payments`, `organizations`, `vehicles`) require compatibility analysis across all five applications before implementation. Update this matrix when status changes.
