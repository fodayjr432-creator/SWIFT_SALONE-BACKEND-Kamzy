# Business Customer & Delivery Portal — Permissions

| Permission | Check | Applied to |
|---|---|---|
| `IsSupabaseAuthenticated` | Authenticated + profile present | All delivery endpoints |
| `IsActiveAccount` | `account_status == "active"` | All delivery endpoints |
| `IsCustomer` | `profile.customer_profile` exists | Delivery write operations |

## Data access rules

- Delivery requests scoped to `booking__customer` = authenticated customer profile.
- Create validates booking ownership; cross-customer access prevented.

## Role model gap

No distinct business-customer role in `CompanyUser.company_role` (`owner/manager/dispatcher/staff`). Business access currently reuses `IsCustomer`; product confirmation needed for a dedicated business-user role.
