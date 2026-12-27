# Fleet Management Portal — Functional Requirements

**Scope:** Organization onboarding/membership, fleet admin access, driver and vehicle management, driver-vehicle assignment, operational visibility, and isolation.

## User roles

- Customer/driver/fleet/notification/delivery users as applicable.
- Company owners/managers for fleet actions.
- Platform administrators: not yet modelled; admin actions are blocked pending confirmation.

## Functional requirements

| Area | Requirement | Status | Priority |
|---|---|---|---|
| Membership/account | List companies/roles; `/fleet/me/`. | Implemented and tested | P0 |
| Organisation management | Company detail/read; onboarding/approval workflow absent. | Partially implemented | P0 |
| Vehicle registration/update | Create under company; scoped update; duplicate active assignment prevention. | Implemented and tested | P0 |
| Vehicle approval | Status field exists; approval workflow absent. | Documented but not implemented | P1 |
| Driver management | List drivers actively assigned to company vehicles. | Implemented and tested | P0 |
| Driver-vehicle assignment | Create with duplicate checks; release with `unassigned_at`; audit. | Implemented and tested | P0 |
| Booking/dispatch assignment | Assign driver/vehicle to bookings; prevent active/duplicate offers. | Implemented and tested | P0 |
| Operational visibility | Company vehicles/drivers/assignments read; reports absent. | Partially implemented | P1 |
| Organisation isolation | Scoped querysets; write requires owner/manager; cross-org 403/404. | Implemented and tested | P0 |

## End-to-end flows

1. Authenticate as company owner/manager; view memberships.
2. Register/update vehicles; assign/release drivers to vehicles.
3. View company drivers and assignments.
4. Assign drivers/vehicles to bookings/deliveries; monitor operational state.

## Acceptance-oriented behaviour

See `acceptance-criteria.md` and `testing.md`.
