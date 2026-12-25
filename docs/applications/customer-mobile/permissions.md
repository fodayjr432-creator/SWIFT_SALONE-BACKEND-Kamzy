# Customer Mobile Application — Permissions

| Permission | Check | Applied to |
|---|---|---|
| `IsSupabaseAuthenticated` | Authenticated + profile present | All customer endpoints |
| `IsActiveAccount` | `account_status == "active"` | All customer endpoints |
| `IsCustomer` | `profile.customer_profile` exists | Customer write operations |

## Data access rules

- Customers see only their own `customer_profiles`, `customer_addresses`, `bookings`, and `delivery-requests` (via booking FK).
- `customer`, `booking_reference`, `status`, fares, `currency`, timestamps are read-only on booking serializers.
- Cross-customer access is prevented by queryset scoping in each ViewSet.
