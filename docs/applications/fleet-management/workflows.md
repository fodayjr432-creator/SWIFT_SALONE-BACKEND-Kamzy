# Fleet Management Portal — Workflows

**Status:** Core fleet workflows implemented; operational/approval workflows pending.

## Implemented workflows

1. Fleet account/company read: list memberships, list/detail companies, list company vehicles/drivers/assignments.
2. Vehicle registration: owner/manager creates a vehicle under a company with audit (`vehicle.created`).
3. Vehicle updates: owner/manager updates allowed fields with audit (`vehicle.updated`).
4. Driver-vehicle assignment: owner/manager creates an active assignment with audit (`driver_vehicle_assigned`); duplicate active driver/vehicle assignments are rejected.
5. Assignment close: owner/manager sets `unassigned_at` with audit (`driver_vehicle_unassigned`); duplicate close is rejected.
6. Booking/delivery dispatch uses separate assign actions (`bookings/{id}/assign/`, delivery request assign) that create booking/delivery assignments.

## Pending workflows

- Company creation/update/removal and full `CompanyUser` membership CRUD/role changes.
- Driver verification/document approval, vehicle approval workflow, onboarding, and suspended/blocked states.
- Assignment expiry, offline/dispatch reassignment, and realtime/operational reporting.
- Cross-company transfer, bulk assignment, and audit read/export.

Each pending item requires product-confirmed role semantics and, where appropriate, endpoint/permission design.