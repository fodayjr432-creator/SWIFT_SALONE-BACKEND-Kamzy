# Fleet Management Portal — Permissions

**Status:** Not implemented. No permission-enforced endpoints exist.

## Available permission classes (unused by endpoints)

| Permission | Check |
|---|---|
| `IsSupabaseAuthenticated` | Authenticated + profile present |
| `IsActiveAccount` | `account_status == "active"` |
| `IsCompanyMember` | `profile.company_users.exists()` |
| `IsFleetManager` | `company_role == "manager"` |

## Role model gap

`CompanyUser.company_role` choices: `owner`, `manager`, `dispatcher`, `staff`. Fleet manager maps to `manager`. Owner maps to `owner`. No distinct fleet-owner vs fleet-staff separation beyond these roles; awaiting product confirmation.
