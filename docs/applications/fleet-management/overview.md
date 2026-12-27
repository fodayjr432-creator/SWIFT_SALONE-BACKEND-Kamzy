# Fleet Management Portal — Overview

**Platform:** Web  
**Primary responsibility:** Fleet organisations, vehicles, fleet drivers, assignments, and fleet operations.

## Status: Partially Implemented

Core fleet APIs are implemented and tested: `/api/v1/fleet/me/`, company reads, vehicle add/update, assignment create/unassign, plus booking/delivery dispatch assign actions. It is not production complete: membership/company CRUD, verification/approval, reporting, and role/assignment edge cases remain.

## Implemented API surface

- `/api/v1/fleet/me/` — memberships/roles.
- `/api/v1/fleet/companies/` — companies the caller belongs to.
- `/api/v1/fleet/companies/{id}/` — company detail.
- `/api/v1/fleet/companies/{id}/vehicles/` and `/vehicles/add/` — vehicle list/create.
- `/api/v1/fleet/vehicles/{id}/` — GET/PUT/PATCH.
- `/api/v1/fleet/companies/{id}/drivers/` and `/assignments/` — driver and assignment lists.
- `/api/v1/fleet/assignments/` — create; `/assignments/{id}/unassign/` — close.
- Cross-application: booking and delivery dispatch assign actions (fleet owner/manager).

## Models available

- `organizations.TransportCompany` — fleet/company organisation
- `organizations.CompanyUser` — fleet staff and membership
- `vehicles.Vehicle` — fleet asset registry
- `vehicles.DriverVehicleAssignment` — driver-to-vehicle assignment history
- `drivers.DriverProfile` — driver profiles
- `bookings.BookingAssignment` — booking assignments

## Not implemented

- Company creation/update/removal and full membership/role CRUD.
- Driver/vehicle verification, document/approval workflows, onboarding, and suspensions.
- Operational reports, assignment expiry/reassignment/offline handling, audit read/export, and bulk operations.
- Organisation-level permission administration (roles are fixed and enforced in API code).

## Authentication & permissions

- Supabase Bearer JWT required; active account required.
- Reads: company members (owner/manager/dispatcher/staff); writes: owner/manager of the vehicle's company.
- `IsCompanyMember`, `IsFleetManager`, `IsAdmin` classes exist; fleet views enforce membership/role via helper functions rather than declaring those classes.

## Dependencies

- Depends on `organizations`, `vehicles`, `drivers`, `accounts`, `bookings`, `deliveries`, `audit`.