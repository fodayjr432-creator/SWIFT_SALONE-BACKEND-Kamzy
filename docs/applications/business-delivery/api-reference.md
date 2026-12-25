# Business Customer & Delivery Portal — API Reference

**Base path:** `/api/v1/`  
**Auth:** Supabase Bearer JWT

## Endpoints

| Endpoint | Method | Auth | Role | Request | Response | Status |
|---|---|---|---|---|---|---|
| `/api/v1/deliveries/delivery-requests/` | GET/POST | Bearer | Customer | `DeliveryRequestCreateSerializer` | delivery request | Implemented, not DB-tested |
| `/api/v1/deliveries/delivery-requests/{id}/` | GET/PUT/PATCH/DELETE | Bearer | Customer | — | delivery request | Implemented, not DB-tested |

## Notes

- Delivery create validates that the referenced booking belongs to the authenticated customer.
- Modification blocked when `status` is `delivered`/`failed`/`cancelled`; cancel allowed only when `requested`.
- `DeliveryProof` listing nested in delivery response; proof creation endpoint not implemented.
- No distinct business account/organisation endpoints.

## Not implemented

- Business organisation management, business accounts, delivery evidence upload, business transaction records, business reporting.
