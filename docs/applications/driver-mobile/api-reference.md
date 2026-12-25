# Driver Mobile Application — API Reference

**Base path:** `/api/v1/`  
**Auth:** Supabase Bearer JWT

## Endpoints

| Endpoint | Method | Auth | Role | Request | Response | Status |
|---|---|---|---|---|---|---|
| `/api/v1/drivers/driver/assignments/` | GET | Bearer | Driver | — | assignment list | Implemented, not DB-tested |
| `/api/v1/drivers/driver/{id}/accept/` | POST | Bearer | Driver | — | assignment | Implemented, not DB-tested |
| `/api/v1/drivers/driver/{id}/reject/` | POST | Bearer | Driver | — | assignment | Implemented, not DB-tested |
| `/api/v1/trips/` | GET | Bearer | Driver/Customer | — | trip list | Implemented, not DB-tested |
| `/api/v1/trips/{id}/` | GET | Bearer | Driver/Customer | — | trip | Implemented, not DB-tested |
| `/api/v1/trips/{id}/start/` | POST | Bearer | Driver | — | trip | Implemented, not DB-tested |
| `/api/v1/trips/{id}/complete/` | POST | Bearer | Driver | — | trip | Implemented, not DB-tested |

## Notes

- Accept/reject require `status="offered"` and assignment assigned to the driver.
- Reject sets `status="declined"`, `responded_at`, `ended_at`. No automatic reassignment (awaiting business rules).
- Trip start requires driver-trip ownership, `trip.status="not_started"`, booking `status` in `assigned`/`accepted`, and an accepted assignment; activates assignment and records `TripStatusHistory`.
- Trip complete requires `trip.status="in_progress"`; records `TripStatusHistory`.
