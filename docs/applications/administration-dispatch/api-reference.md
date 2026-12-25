# Administration & Dispatch Portal — API Reference

**Status:** Not implemented. No endpoints.

## Planned endpoint areas (not implemented)

| Area | Endpoints | Status |
|---|---|---|
| User management | CRUD users/profiles | Not implemented |
| Driver verification | verify/reject drivers | Not implemented |
| Vehicle verification | approve/suspend vehicles | Not implemented |
| Booking oversight | all bookings list/filter | Not implemented |
| Dispatch management | create assignments | Not implemented |
| Assignment oversight | all assignments list/filter | Not implemented |
| Trip monitoring | all trips list/filter | Not implemented |
| Operational reports | platform metrics | Not implemented |
| Audit history | audit log list | Not implemented |

## Permissions to apply (when implemented)

- `IsSupabaseAuthenticated`, `IsActiveAccount`
- `IsCompanyMember`, `IsFleetManager` (`company_role == "manager"`), `IsAdmin` (`company_role == "owner"`)
