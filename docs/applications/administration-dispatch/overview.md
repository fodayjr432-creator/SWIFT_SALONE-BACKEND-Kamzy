# Administration & Dispatch Portal — Overview

**Platform:** Web  
**Primary responsibility:** Platform administration, dispatch, operational monitoring, user management, and reporting.

## Status: Not Ready

No administration/dispatch API layer exists. `apps.dispatch` was removed from `INSTALLED_APPS` because no dispatch module exists in the repository.

## Models available (no API layer)

- `organizations.TransportCompany`, `organizations.CompanyUser` — organisations and membership
- `vehicles.Vehicle`, `vehicles.DriverVehicleAssignment` — fleet assets
- `audit.AuditLog` — audit trail
- `bookings.Booking`, `bookings.BookingAssignment`, `trips.Trip` — operational data (customer-scoped only via current API)

## Not implemented

- Administrative access and user management
- Driver and vehicle verification
- Booking oversight beyond customer-scoped list
- Dispatch management and assignment oversight
- Trip monitoring beyond read-only trips
- Platform operational reports
- Administrative permissions (platform-admin role unconfirmed in schema)
- Audit history API

## Authentication & permissions

- Supabase Bearer JWT required (when implemented).
- `IsCompanyMember`, `IsFleetManager` (role `manager`), `IsAdmin` (role `owner`) permission classes exist but no endpoints use them.
- Platform-admin and dispatcher role semantics require product confirmation.

## Dependencies

- Depends on `accounts`, `organizations`, `bookings`, `trips`, `vehicles`, `audit`.
