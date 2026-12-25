# Administration & Dispatch Portal — Permissions

**Status:** Not implemented. No permission-enforced endpoints exist.

## Available permission classes (unused by endpoints)

| Permission | Check |
|---|---|
| `IsSupabaseAuthenticated` | Authenticated + profile present |
| `IsActiveAccount` | `account_status == "active"` |
| `IsCompanyMember` | `profile.company_users.exists()` |
| `IsFleetManager` | `company_role == "manager"` |
| `IsAdmin` | `company_role == "owner"` |

## Role model gap

`CompanyUser.company_role` choices are `owner`, `manager`, `dispatcher`, `staff`. There is no distinct platform-admin role. `IsAdmin` and `IsBusinessUser` both map to `company_role == "owner"` pending product confirmation.
