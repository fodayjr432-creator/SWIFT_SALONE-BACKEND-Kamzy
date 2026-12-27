# Fleet Management Portal — Permissions

**Status:** Implemented for the core fleet endpoints; role model is partial.

## Authorization model

- All fleet endpoints require a Supabase-authenticated, active account (`IsSupabaseAuthenticated`, `IsActiveAccount`).
- Company reads are scoped to companies the caller belongs to as owner/manager/dispatcher/staff.
- Writes (vehicle create/update, assignment create/unassign) require the caller to be owner or manager (`WRITE_ROLES`) of the vehicle's company. Other roles receive 403.
- Cross-company accesses return 404 for reads and 403 for denied writes; no global fleet administrator exists.
- `IsCompanyMember` and `IsFleetManager` permission classes exist, but fleet views enforce membership/role with helper functions (`_membership`, `WRITE_ROLES`, `READ_ROLES`) rather than declaring those classes.

## Role model

`CompanyUser.company_role` choices: `owner`, `manager`, `dispatcher`, `staff`. Fleet writes map to `owner`/`manager`; reads allow all four. Pending product confirmation: a separate fleet-owner vs fleet-staff distinction, dispatcher write scope, and platform-admin/oversight role.