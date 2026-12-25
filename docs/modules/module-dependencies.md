# Module Dependencies

Dependency direction: `A → B` means A depends on B (A imports/uses B).

## Direct dependencies

- `apps/common` → `apps.accounts` (UserProfile)
- `apps.customers` → `apps.accounts`
- `apps.drivers` → `apps.accounts`, `apps.bookings`
- `apps.vehicles` → `apps.organizations`, `apps.drivers`, `apps.accounts`
- `apps.organizations` → `apps.accounts`
- `apps.bookings` → `apps.customers`, `apps.accounts`
- `apps.trips` → `apps.bookings`, `apps.drivers`, `apps.vehicles`, `apps.accounts`
- `apps.deliveries` → `apps.bookings`, `apps.accounts`
- `apps.payments` → `apps.bookings`, `apps.accounts`
- `apps.notifications` → `apps.accounts`
- `apps.location_tracking` → `apps.drivers`
- `apps.audit` → `apps.accounts`

## Shared modules (consumed by multiple applications)

| Module | Customer | Driver | Admin | Fleet | Business/Delivery |
|---|---|---|---|---|---|
| `common` | Yes | Yes | Yes | Yes | Yes |
| `accounts` | Yes | Yes | Yes | Yes | Yes |
| `bookings` | Yes | Yes | Planned | Planned | No |
| `trips` | View | Yes | Planned | Planned | No |
| `deliveries` | Yes | If assigned | Planned | If assigned | Yes |
| `payments` | Planned | Planned | Planned | Planned | Planned |
| `organizations` | No | No | Yes | Yes | No |
| `vehicles` | No | Assigned | Yes | Yes | No |
| `notifications` | Planned | Planned | Planned | Planned | Planned |
| `location_tracking` | No | Yes | Planned | Planned | No |
| `audit` | No | No | Planned | No | No |

## Collision prevention rule

Before changing a shared module, check every application column marked "Yes"/"Planned". Changes to `bookings`, `trips`, `payments`, `deliveries`, `organizations`, `vehicles`, or `common` can affect multiple applications. Run regression tests for all affected applications and update the integration matrix (`docs/integrations/integration-status.md`).
