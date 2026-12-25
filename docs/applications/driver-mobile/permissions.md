# Driver Mobile Application — Permissions

| Permission | Check | Applied to |
|---|---|---|
| `IsSupabaseAuthenticated` | Authenticated + profile present | All driver endpoints |
| `IsActiveAccount` | `account_status == "active"` | All driver endpoints |
| `IsDriver` | `profile.driver_profile` exists | Driver endpoints |

## Data access rules

- Drivers see only their own assignments (`BookingAssignment.driver` FK) and their own trips (`Trip.driver` FK).
- Customers see trips via their bookings (`Trip.booking.customer`).
- Trip start enforces driver-trip ownership in the view.
