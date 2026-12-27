# Fleet Management Portal — API Reference

**Base path:** `/api/v1/fleet/`  
**Auth:** Supabase Bearer JWT (fleet member)  
**Writes:** owner/manager of the relevant organization. Reads: members (owner/manager/dispatcher/staff per role). Cross-organization access is 403/404.

## Endpoints

| Endpoint | Method | Role | Request | Response | Status |
|---|---|---|---|---|---|
| `/api/v1/fleet/me/` | GET | Fleet member | — | Memberships/roles | Implemented and tested |
| `/api/v1/fleet/companies/` | GET | Fleet member | — | Companies the caller belongs to | Implemented and tested |
| `/api/v1/fleet/companies/{id}/` | GET | Fleet member | — | Company detail | Implemented and tested |
| `/api/v1/fleet/companies/{id}/vehicles/` | GET | Fleet member | — | Company vehicles | Implemented and tested |
| `/api/v1/fleet/companies/{id}/vehicles/add/` | POST | Owner/manager | registration/vehicle type/make/model/status | Created vehicle + audit | Implemented and tested |
| `/api/v1/fleet/vehicles/{id}/` | GET/PUT/PATCH | Company member (write: owner/manager) | Vehicle fields | Updated vehicle + audit | Implemented and tested |
| `/api/v1/fleet/companies/{id}/drivers/` | GET | Fleet member | — | Drivers actively assigned to company vehicles | Implemented and tested |
| `/api/v1/fleet/companies/{id}/assignments/` | GET | Fleet member | — | Driver-vehicle assignments for the company | Implemented and tested |
| `/api/v1/fleet/assignments/` | POST | Owner/manager of vehicle company | `driver`, `vehicle` | Created assignment + audit | Implemented and tested |
| `/api/v1/fleet/assignments/{id}/unassign/` | POST | Owner/manager | — | Closed assignment (`unassigned_at`) + audit | Implemented and tested |

## Cross-application assignment actions

- `POST /api/v1/bookings/{id}/assign/` with `driver_id`/`vehicle_id` (booking dispatch; fleet owner/manager of the vehicle organization).
- `POST /api/v1/deliveries/delivery-requests/{id}/assign/` with `driver_id`/`vehicle_id` (delivery dispatch; same role requirement).

## Notes

- Querysets are scoped to companies the caller belongs to; customers and other organizations receive 403/404.
- A driver can have one active vehicle assignment; a vehicle can have one active driver. Duplicate active assignments return 400.
- Vehicle creation/update is scoped to the caller's companies; vehicle update writes audit.
- Company membership/roles: owner/manager/dispatcher/staff. Fleet onboarding/approval workflow, driver document management, and operational reporting are not implemented.
- Organization data isolation is enforced at the API/queryset level; database RLS/grants are not verified.