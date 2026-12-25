# Application Integration Map

## Integration boundaries

| Application | Platform | Primary API surface | Auth | Key permissions |
|---|---|---|---|---|
| Customer Mobile | Mobile | `/api/v1/customers/`, `/api/v1/bookings/`, `/api/v1/deliveries/` | Supabase Bearer JWT | `IsSupabaseAuthenticated`, `IsActiveAccount`, `IsCustomer` |
| Driver Mobile | Mobile | `/api/v1/drivers/`, `/api/v1/trips/` | Supabase Bearer JWT | `IsSupabaseAuthenticated`, `IsActiveAccount`, `IsDriver` |
| Administration & Dispatch | Web | (not implemented) | Supabase Bearer JWT | TBD — platform-admin role unconfirmed |
| Fleet Management | Web | (not implemented) | Supabase Bearer JWT | `IsCompanyMember`, `IsFleetManager` (role unconfirmed) |
| Business Customer & Delivery | Web | `/api/v1/deliveries/` (scoped) | Supabase Bearer JWT | `IsSupabaseAuthenticated`, `IsActiveAccount`, `IsCustomer` |

## Shared endpoints

| Endpoint | Method | Consumers |
|---|---|---|
| `/api/v1/health/` | GET | All five |
| `/api/v1/auth-status/` | GET | All five |
| `/api/v1/schema/` | GET | All five |
| `/api/v1/docs/` | GET | All five |

## Data ownership rules

- Customer records (`customer_profiles`, `customer_addresses`) belong to the authenticated customer profile.
- Booking records belong to the customer who created them; assignments link bookings to drivers/vehicles.
- Trip records belong to the booking; driver trips scoped to the assigned driver.
- Delivery requests belong to the booking's customer.
- Company/vehicle records belong to the organisation (`transport_companies` via `company_users`).
- Location updates, notifications, and audit logs belong to the authenticated user.

## Role requirements

- `CompanyUser.company_role` choices: `owner`, `manager`, `dispatcher`, `staff`.
- `IsFleetManager` -> `company_role == "manager"`.
- `IsBusinessUser` / `IsAdmin` -> `company_role == "owner"` (schema lacks distinct `business_user`/`admin` roles; awaiting product confirmation).

## Dependencies between modules

- `bookings` depends on `customers` (customer FK), `accounts` (assigned_by FK).
- `trips` depends on `bookings`, `drivers`, `vehicles`, `accounts`.
- `deliveries` depends on `bookings`, `accounts` (captured_by FK).
- `payments` depends on `bookings`, `accounts`, `payment_methods`.
- `drivers` dashboard depends on `bookings` (assignments) and `trips`.
- `vehicles` depends on `organizations` (company FK), `drivers`, `accounts`.
- All permission checks depend on `accounts.UserProfile`.

## Contract protection rule

If a shared API (e.g. bookings, trips, deliveries, payments) needs modification, evaluate its impact on all five applications first. Use versioning (`/api/v1/` → `/api/v2/`) for breaking changes.
