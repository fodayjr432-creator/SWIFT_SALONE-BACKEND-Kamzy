# Service Ownership Matrix — Swift Salone

**Principle:** one owner per responsibility; shared data stays under the owning domain's write boundary. The MVP uses a modular monolith, so "service" means a Django app/module and its API boundary unless a future polyglot service is explicitly approved.

| Responsibility | Owner component | Language/framework | Database | API / internal contract | Notes |
|---|---|---|---|---|---|
| Identity/token issuance | Supabase Auth (external) | Managed | Supabase Auth | OAuth/JWT | Django validates; no credential storage in Django |
| JWT validation/profile resolution | `apps/common` | Python | Reads `public.users` | `SupabaseAuthentication`, `IsSupabaseAuthenticated` | Live JWKS not verified |
| Customer profiles/addresses | `apps/customers` | Python/Django | PostgreSQL | `/api/v1/customers/...` | Customer-scoped |
| Driver profiles/availability | `apps/drivers` | Python/Django | PostgreSQL | `/api/v1/drivers/driver/profile/` | Availability only self-service |
| Driver location | `apps/drivers` + `apps/location_tracking` | Python/Django | PostgreSQL | `/api/v1/drivers/location/` | Persisted history; no realtime |
| Vehicles/driver-vehicle assignment | `apps/vehicles` + `apps/organizations` | Python/Django | PostgreSQL | `/api/v1/fleet/vehicles/`, `/api/v1/fleet/assignments/` | Org isolation; duplicate checks |
| Companies/memberships | `apps/organizations` | Python/Django | PostgreSQL | `/api/v1/fleet/me/`, `/api/v1/fleet/companies/` | Owner/manager writes |
| Bookings/stops | `apps/bookings` | Python/Django | PostgreSQL | `/api/v1/bookings/` | Atomic create, cancel |
| Dispatch assignment | `apps/bookings` + `apps/drivers` | Python/Django | PostgreSQL | `POST /api/v1/bookings/{id}/assign/`; driver accept/reject | Active/duplicate guards; row locks |
| Trips/status history | `apps/trips` | Python/Django | PostgreSQL | `/api/v1/trips/` | Start/complete/cancel; history/audit |
| Deliveries/proof | `apps/deliveries` | Python/Django | PostgreSQL | `/api/v1/deliveries/...` | Assign/pickup/in-transit/delivered/cancel; proof metadata |
| Payments/refunds | `apps/payments` | Python/Django | PostgreSQL | `/api/v1/payments/...` | Cash settlement; refund request; provider absent |
| Notification generation/storage/read | `apps/notifications` | Python/Django | PostgreSQL | `/api/v1/notifications/...` | In-app; events from other domains |
| Audit events | `apps/audit` | Python/Django | PostgreSQL | No public read API | Written inside critical transactions; append-only policy |
| Permissions/common errors/pagination | `apps/common` | Python/Django | — | N/A | Shared base permissions/exception handler |
| Caching/rate limiting/queues/realtime | Redis (not deployed) | — | Not authoritative | Future contracts | Optional; failure behavior documented |
| Geospatial/route/matching compute | C++ candidate (not deployed) | C++ | Read-only/internal | Future gRPC/REST | Requires measured bottleneck, contract, tests |
| High-concurrency ingestion/events | Rust candidate (not deployed) | Rust | Read-only/internal | Future gRPC/events | Requires measured need, contract, tests |
| Background workers | Not deployed | Python (future Celery/RQ) | PostgreSQL outbox + queue | Internal queue | Use outbox/idempotency when added |
| Deployment/orchestration | Ops (not deployed) | N/A | N/A | N/A | No automatic deploy; runbooks documented |

### Ownership rules

- A domain writes its own tables. Cross-domain workflows coordinate through the owning view/service and events where async.
- Payment/trip/booking state transitions are owned by `payments`/`trips`/`bookings`, coordinated transactionally in the monolith.
- Notification writes are a side effect of domain events; notification storage is owned by `notifications`.
- Audit is written by the action owner but is append-only and not editable through the API.
- Redis/cache never owns authoritative records.
- C++/Rust extraction requires a new owner/contract and data-access boundary; direct writes into another service's tables are prohibited.

### Language allocation summary

- **Python/Django/DRF:** all current application and API responsibilities.
- **PostgreSQL/Supabase:** all authoritative persistence.
- **C++:** none currently; conditional geospatial/optimisation candidate.
- **Rust:** none currently; conditional high-concurrency/event candidate.
- **Redis:** none currently; optional cache/rate-limit/queue/realtime candidate.
- **Supabase:** auth (and optionally managed Postgres/storage).