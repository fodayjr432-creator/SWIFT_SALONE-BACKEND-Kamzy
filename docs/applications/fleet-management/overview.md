# Fleet Management Portal — Overview

**Platform:** Web  
**Primary responsibility:** Fleet organisations, vehicles, fleet drivers, assignments, and fleet operations.

## Status: Not Ready

No fleet API layer exists. Models exist but have no views, serializers, or URLs.

## Models available (no API layer)

- `organizations.TransportCompany` — fleet/company organisation
- `organizations.CompanyUser` — fleet staff and membership
- `vehicles.Vehicle` — fleet asset registry
- `vehicles.DriverVehicleAssignment` — driver-to-vehicle assignment history
- `drivers.DriverProfile` — driver profiles
- `bookings.BookingAssignment` — assignments

## Not implemented

- Fleet organisation management
- Fleet staff and membership CRUD
- Vehicle registration and management
- Driver management
- Vehicle/driver assignment
- Fleet activity and reports
- Organisation-level permissions API

## Authentication & permissions

- Supabase Bearer JWT required (when implemented).
- `IsCompanyMember`, `IsFleetManager` (`company_role == "manager"`) exist but no endpoints use them.

## Dependencies

- Depends on `organizations`, `vehicles`, `drivers`, `accounts`.
