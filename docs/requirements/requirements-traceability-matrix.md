# Requirements Traceability Matrix — Swift Salone MVP

**Product:** Swift Salone (TINKAX BILTƐK)  
**Scope:** Five applications plus shared backend services.  
**Status vocabulary:** Implemented and tested · Implemented but not integration-tested · Partially implemented · Documented but not implemented · Blocked by external/business dependency · Not in MVP scope.  
**Test note:** 96/96 automated tests pass with `RUN_DB_TESTS=1` against a disposable PostgreSQL database. Live Supabase/PostgreSQL, JWT issuer, and provider integrations are not integration-tested.

---

## A. Identity, authentication, and access

| ID | App | Requirement | Business rule / control | Backend service | Language | API / contract | DB responsibility | Automated test | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|---|
| R-001 | All | Supabase registration/login/logout/refresh | Credentials owned by Supabase; Django validates tokens | Supabase Auth + accounts auth | Python | Supabase Auth + Bearer JWT | `public.users` auth identity | Not exercised (no live project) | Blocked by external dependency | P0 |
| R-002 | All | JWT signature/issuer/audience/expiry validation | Reject missing/malformed/invalid tokens | `common.authentication` | Python | Bearer auth | None | `test_authentication.py` (header/subject parsing), not live JWKS | Implemented and tested locally; live integration pending | P0 |
| R-003 | All | Resolve JWT `sub` to profile | Identity comes from verified token only | `common.authentication` | Python | Auth | `public.users.auth_user_id` | `test_authentication.py`, `test_new_workflows.py` | Implemented and tested (fixtures) | P0 |
| R-004 | All | Role-based permissions | Customer/driver/company roles | `common.permissions` | Python | Permission classes | Company membership/role | `test_permissions.py`, fleet tests | Implemented and tested | P0 |
| R-005 | All | Object-level ownership | Customer sees own data; driver own assignments/location; org scoped | Viewsets/querysets | Python | REST | All domain tables | `test_new_workflows.py`, `test_permissions.py` | Implemented and tested | P0 |
| R-006 | All | Session/logout/token revocation | Supabase owns session/revocation | Supabase Auth | — | External | Supabase Auth | Not exercised | Blocked by external dependency | P0 |
| R-007 | All | Platform administrator role | Global admin model/flag absent | Unimplemented | Python | Not defined | None | None | Documented but not implemented / blocked | P0 (role model) |
| R-008 | All | Privilege-escalation prevention | Read-only fields, server-resolved FKs, no mass assignment | Serializers/views | Python | REST | — | `test_serializers.py`, workflow tests | Implemented and tested | P0 |

---

## B. Customer Mobile Application

| ID | Requirement | Business rule / control | Backend service | Language | API / contract | DB responsibility | Automated test | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|
| R-010 | Customer profile retrieval | Own profile only | customers views/serializers | Python | `GET /api/v1/customers/profile/me/` | `public.customer_profiles` | `test_new_workflows.py` | Implemented and tested | P0 |
| R-011 | Customer profile update | Only profile fields; no identity/mass assignment | `CustomerProfileUpdateSerializer` | Python | `PATCH /api/v1/customers/profile/me/` | `public.customer_profiles` | `test_new_workflows.py` | Implemented and tested | P0 |
| R-012 | Saved addresses CRUD | Own customer only | `CustomerAddressViewSet` | Python | `/api/v1/customers/addresses/` | `public.customer_addresses` | Not DB-added | Implemented but not integration-tested | P0 |
| R-013 | Current/pickup/destination selection | Validated addresses/geography | Booking create | Python | `POST /api/v1/bookings/` | `public.bookings`, stops | `test_database_workflows.py`, `test_new_workflows.py` | Implemented and tested | P0 |
| R-014 | Ride request/booking confirmation | Customer-owned; fares read-only; stops created atomically | `BookingViewSet` | Python | `POST /api/v1/bookings/` | bookings/stops | Atomicity/notification tests | Implemented and tested | P0 |
| R-015 | Fare estimation | No rate engine; must not invent prices | Unimplemented | — | Not defined | — | None | Documented but not implemented / blocked | P0 |
| R-016 | Booking status/booking details | Read-only status/fares; customer ownership | Booking serializer/viewset | Python | `GET /api/v1/bookings/{id}/` | bookings | Tests | Implemented and tested | P0 |
| R-017 | Booking cancellation | Only allowed pre-completion states; assignments cancelled; audit/notification | Booking cancel action | Python | `POST /api/v1/bookings/{id}/cancel/` | bookings/assignments/notifications/audit | `test_database_workflows.py`, `test_new_workflows.py` | Implemented and tested | P0 |
| R-018 | Driver matching/assignment | Fleet owner/manager assigns; duplicate active prevention; offered/accepted | Booking assign action | Python | `POST /api/v1/bookings/{id}/assign/` | assignments/bookings | `BookingAssignmentFlowTests` | Implemented and tested | P0 |
| R-019 | Assignment expiry/reassignment | No expiry timestamp or reassignment | Unimplemented | — | Not defined | — | None | Documented but not implemented / blocked | P1 |
| R-020 | Driver/vehicle details on assignment | Assignment stores driver/vehicle | Assignment model/serializer | Python | Driver assignment list; booking assign response | assignments/vehicles/drivers | Fleet/booking tests | Implemented and tested | P0 |
| R-021 | Trip tracking / live location | Location persisted; no realtime broadcast yet | Driver location, trip read | Python | `/api/v1/drivers/location/`, trips | location_tracking/trips | Driver location test; no tracking stream | Partially implemented | P0/P1 |
| R-022 | Trip completion/receipt | Driver completes; booking completed; customer sees history | Trip complete | Python | `POST /api/v1/trips/{id}/complete/` | trips/history/bookings | `test_database_workflows.py` | Implemented and tested | P0 |
| R-023 | Trip history | Customer/driver scoped lists | Trip viewset | Python | `/api/v1/trips/` | trips | `test_database_workflows.py` | Implemented and tested | P0 |
| R-024 | Cash payment workflow | Driver/ops settles completed booking; idempotency; no duplicate | Cash settlement view | Python | `POST /api/v1/payments/cash/` | payments/transactions/audit/notifications | `CashPaymentTests` | Implemented and tested | P0 |
| R-025 | Payment history/refunds | Customer history; refund request with remaining validation | Payment/refund views | Python | `/api/v1/payments/`, `/api/v1/payments/refunds/` | payments/refunds | `CashPaymentTests` | Implemented and tested | P0 |
| R-026 | Online payment provider | Provider/callback/verification absent | Unimplemented | — | Not defined | — | None | Awaiting external integration | P0 (if provider required) |
| R-027 | Refunds approval/settlement | Refunds start `requested`; approval rules unconfirmed | Refund request view | Python | `POST /api/v1/payments/refunds/` | refunds | `CashPaymentTests` (request/reject over-refund) | Implemented but not fully tested (approval) | P1 |
| R-028 | In-app notifications | Event notifications; read/unread; scoped | Notification views/services | Python | `/api/v1/notifications/` | notifications | `CustomerProfileNotificationTripTests` | Implemented and tested | P0 |
| R-029 | Ratings/reviews/complaints/support | No models/APIs | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1 |
| R-030 | Account verification/password recovery | Supabase external; profile verification pending | Supabase Auth | — | External | Supabase | Not exercised | Blocked by external dependency | P0/P1 |

---

## C. Driver Mobile Application

| ID | Requirement | Business rule / control | Backend service | Language | API / contract | DB responsibility | Automated test | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|
| R-031 | Driver onboarding/verification | Verification/document/approval flow absent | Unimplemented | — | Not defined | driver_profiles | None | Documented but not implemented / blocked | P0 (onboarding) |
| R-032 | Driver profile retrieval/update (availability only) | Self-service availability; no self-verification | Driver profile action | Python | `GET/PATCH /api/v1/drivers/driver/profile/` | driver_profiles/audit | `DriverProfileAndLocationTests` | Implemented and tested | P0 |
| R-033 | Vehicle assignment | Fleet-managed driver-vehicle assignment | Fleet assignment API | Python | `/api/v1/fleet/assignments/` | driver_vehicle_assignments | `FleetIsolationAndAssignmentTests` | Implemented and tested | P0 |
| R-034 | Availability/online-offline | Availability status update with audit | Driver profile action | Python | `PATCH /api/v1/drivers/driver/profile/` | driver_profiles/audit | `DriverProfileAndLocationTests` | Implemented and tested | P0 |
| R-035 | Booking offers/accept/reject | Offered-only, row lock, one winner, decline terminal | Driver dashboard actions | Python | `/api/v1/drivers/driver/{id}/accept/`, `/reject/` | assignments/bookings | `test_database_workflows.py`, `BookingAssignmentFlowTests` | Implemented and tested | P0 |
| R-036 | Assignment expiry/reassignment | Not implemented | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1 |
| R-037 | Trip commencement/completion | Status guards, assignment activation, history/audit/notifications | Trip actions | Python | `POST /api/v1/trips/{id}/start/`, `/complete/` | trips/history/bookings/assignments | `test_database_workflows.py` | Implemented and tested | P0 |
| R-038 | Trip cancellation before start | Driver/customer allowed; booking/assignment cancelled; audit/notification | Trip cancel action | Python | `POST /api/v1/trips/{id}/cancel/` | trips/bookings/assignments/notifications | `CustomerProfileNotificationTripTests` | Implemented and tested | P0 |
| R-039 | Location updates/history | Validation, own data, pagination | Driver location viewset | Python | `POST/GET /api/v1/drivers/location/` | location_tracking | `DriverProfileAndLocationTests` | Implemented and tested | P0 |
| R-040 | Realtime location/tracking | No WebSocket/SSE/stream | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1 |
| R-041 | Trip history | Driver list | Trip viewset | Python | `/api/v1/trips/` | trips | Existing DB tests | Implemented and tested | P0 |
| R-042 | Earnings/payment summaries | No financial rules/engine | Unimplemented | — | Not defined | payments | None | Documented but not implemented | P1 |
| R-043 | Notifications | Offered/accepted/trip/payment events; in-app read | Notification services/views | Python | `/api/v1/notifications/` | notifications | Workflow tests | Implemented and tested | P0 |
| R-044 | Support requests | No model/API | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1 |

---

## D. Fleet Management Portal

| ID | Requirement | Business rule / control | Backend service | Language | API / contract | DB responsibility | Automated test | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|
| R-050 | Organisation onboarding/approval | Membership/company records; onboarding/approval workflow absent | Organizations models; fleet account | Python | `/api/v1/fleet/me/`, `/api/v1/fleet/companies/` | transport_companies/company_users | `FleetIsolationAndAssignmentTests` (setup) | Partially implemented | P0 |
| R-051 | Fleet administrator access | Owner/manager roles; org isolation | Fleet views/services | Python | `/api/v1/fleet/` | company_users/vehicles | Fleet tests | Implemented and tested | P0 |
| R-052 | Driver management/read | Drivers via active company assignments | Fleet company drivers action | Python | `/api/v1/fleet/companies/{id}/drivers/` | driver_profiles/assignments/vehicles | `FleetIsolationAndAssignmentTests` | Implemented and tested | P0 |
| R-053 | Vehicle registration/update | Owner/manager create; scoped update; status transitions | Fleet vehicle APIs | Python | `POST .../vehicles/add/`, `GET/PATCH /api/v1/fleet/vehicles/{id}/` | vehicles | `FleetIsolationAndAssignmentTests` | Implemented and tested | P0 |
| R-054 | Vehicle approval workflow | Status field exists; approval workflow absent | Unimplemented | — | Not defined | vehicles | None | Documented but not implemented | P1 |
| R-055 | Driver-to-vehicle assignment | Owner/manager; no duplicate active driver/vehicle | Fleet assignment create | Python | `POST /api/v1/fleet/assignments/` | driver_vehicle_assignments | `FleetIsolationAndAssignmentTests` | Implemented and tested | P0 |
| R-056 | Assignment release | Set `unassigned_at` atomically | Fleet unassign action | Python | `POST /api/v1/fleet/assignments/{id}/unassign/` | driver_vehicle_assignments/audit | `FleetIsolationAndAssignmentTests` | Implemented and tested | P0 |
| R-057 | Fleet operational visibility/performance/reporting | Read-only company/vehicle/driver/assignment data; reports absent | Fleet read APIs | Python | `/api/v1/fleet/companies/{id}/vehicles/`, `/assignments/` | vehicles/assignments | Fleet tests | Partially implemented | P1 |
| R-058 | Organisation-level data isolation | Scoped querysets; cross-org 403/404 | Fleet views/services | Python | All `/api/v1/fleet/` | all fleet tables | `FleetIsolationAndAssignmentTests` | Implemented and tested | P0 |
| R-059 | Driver document/approval integration | Not implemented | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1 |

---

## E. Notification Management Portal

| ID | Requirement | Business rule / control | Backend service | Language | API / contract | DB responsibility | Automated test | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|
| R-060 | Notification creation (events) | Booking/trip/payment/delivery events create in-app notifications | Notification services/views | Python | Internal + `/api/v1/notifications/` | notifications | Workflow/notification tests | Implemented and tested (in-app events) | P0 |
| R-061 | Templates/categories/audience | Static catalog; no DB templates/CRUD/targeting | Notifications templates module | Python | `/api/v1/notifications/templates/` | None (static) | Not directly tested | Documented but not implemented (dynamic) | P1 |
| R-062 | Individual/role notifications | User-scoped queries; role audience not implemented | Notification views | Python | `/api/v1/notifications/` | notifications | `CustomerProfileNotificationTripTests` | Partially implemented | P0/P1 |
| R-063 | Event-triggered delivery | In-app on booking/assignment/trip/payment/delivery | Notification services | Python | Internal | notifications | Workflow tests | Implemented and tested (in-app) | P0 |
| R-064 | Delivery channels (push/SMS/email) | No provider configured/verified | Unimplemented | — | Not defined | — | None | Awaiting external integration | P0 (channels) |
| R-065 | Delivery status/failed/retry | In-app status read; no channel delivery/retry | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1 |
| R-066 | Read/unread status | Mark read/all read; unread count | Notification view actions | Python | `/api/v1/notifications/{id}/mark_read/`, `/mark-all-read/`, `/unread_count/` | notifications | `CustomerProfileNotificationTripTests` | Implemented and tested | P0 |
| R-067 | Notification history | Own history paginated | Notification list | Python | `GET /api/v1/notifications/` | notifications | `CustomerProfileNotificationTripTests` | Implemented and tested | P0 |
| R-068 | Authorised administration | Platform-admin model absent; company admin not equivalent | Unimplemented | — | Not defined | — | None | Documented but not implemented / blocked | P0 (admin role) |

---

## F. Delivery Management Portal

| ID | Requirement | Business rule / control | Backend service | Language | API / contract | DB responsibility | Automated test | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|
| R-070 | Delivery request creation | Customer-owned booking; sender/recipient/parcel metadata | Delivery create serializer/view | Python | `POST /api/v1/deliveries/delivery-requests/` | delivery_requests/items? | `DeliveryFlowTests` (create via workflow) | Implemented and tested | P0 |
| R-071 | Sender/recipient/pickup/destination | Metadata fields; pickup/destination via booking | Delivery create | Python | Same | delivery_requests/bookings | `DeliveryFlowTests` | Implemented and tested | P0 |
| R-072 | Categories/pricing/estimation | No category/pricing fields beyond fee; no engine | Unimplemented/blocked | — | Not defined | — | None | Blocked by business dependency | P1 |
| R-073 | Assignment | Fleet owner/manager assigns driver/vehicle; offered/active guards | Delivery assign action | Python | `POST .../delivery-requests/{id}/assign/` | assignments/deliveries/bookings | `DeliveryFlowTests` | Implemented and tested | P0 |
| R-074 | Collection/in-transit/completion | Driver/ops only; status transitions; proof; booking completed | Delivery actions | Python | `/pickup/`, `/in_transit/`, `/delivered/` | deliveries/bookings/proofs | `DeliveryFlowTests` | Implemented and tested | P0 |
| R-075 | Proof of delivery | Metadata (type/recipient/storage path); no upload/storage validation | Delivery proof model/action | Python | `POST .../delivered/` | delivery_proofs | `DeliveryFlowTests` | Partially implemented (metadata) | P0 |
| R-076 | Delivery history | Customer-scoped list | Delivery viewset | Python | `GET /api/v1/deliveries/delivery-requests/` | delivery_requests | `DeliveryFlowTests` | Implemented and tested | P0 |
| R-077 | Cancellation rules | Requested cancellation; ops before pickup; assignments/booking cancelled | Delivery cancel/destroy | Python | `POST .../cancel/`, `DELETE` | deliveries/bookings/assignments | Partially tested | Implemented but not fully tested | P1 |
| R-078 | Notifications | Pickup/delivered events | Notification services | Python | Internal | notifications | `DeliveryFlowTests` | Implemented and tested (in-app) | P0 |
| R-079 | Reporting/proof document security | Reports absent; upload absent | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1/P2 |
| R-080 | Delivery items management | Model/serializer exists; create endpoint does not accept items | Unimplemented endpoint | Python | Not defined | delivery_items | `test_serializers.py` (mapping) | Partially implemented | P1 |

---

## G. Shared booking/dispatch, location, audit, payments

| ID | Requirement | Business rule / control | Backend service | Language | API / contract | DB responsibility | Automated test | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|
| R-090 | Booking creation atomicity | Booking + stops + audit/notification in transaction | Booking view/service | Python | `POST /api/v1/bookings/` | bookings/stops/audit/notifications | `BookingAtomicityTests` | Implemented and tested | P0 |
| R-091 | Concurrency/duplicate assignment | Row locks/active checks; concurrent accept one winner | Views/queries | Python | Accept/assign actions | assignments/bookings | `test_concurrency.py`, `BookingAssignmentFlowTests` | Implemented and tested | P0 |
| R-092 | Location validation/throughput | Lat/long/speed/heading validation; own history | Driver location | Python | `/api/v1/drivers/location/` | location_tracking | `DriverProfileAndLocationTests` | Implemented and tested (basic) | P0 |
| R-093 | Realtime delivery mechanism | Not implemented | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1 |
| R-094 | Payment lifecycle/idempotency/callbacks | Cash verified; idempotency; provider callbacks absent | Payments views/models | Python | `/api/v1/payments/...` | payments/transactions/refunds | `CashPaymentTests` | Partially implemented | P0 (cash) |
| R-095 | Refund records/audit | Requested refunds; audit; no auto-approval | Refund view | Python | `/api/v1/payments/refunds/` | refunds/audit | `CashPaymentTests` | Implemented but not fully tested | P1 |
| R-096 | Notification generation/recipient resolution | Event notifications; user-scoped | Notification services/views | Python | `/api/v1/notifications/` | notifications | Workflow tests | Implemented and tested (in-app) | P0 |
| R-097 | Audit events | Key transitions auditable; append-only by policy | Audit service/views | Python | No public read API | audit_logs | Workflow/fleet/driver tests | Implemented writes; no API | P0 |
| R-098 | Audit immutability/protection | No update/delete API; DB/role controls not verified | — | Python | None | audit_logs | None | Documented; DB control unverified | P1 |
| R-099 | Supabase RLS/grants/org isolation in DB | Not verified | Schema owner (Supabase) | SQL | N/A | All `public.*` | None | Blocked by external verification | P0 |
| R-100 | Redis cache/queue/rate limiting | Not deployed | — | — | Not defined | — | None | Not in MVP scope / optional | P1 |

---

## H. Non-functional, performance, security, DevOps, documentation

| ID | Requirement | Business rule / control | Backend service | Language | API / contract | DB responsibility | Automated test | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|
| R-110 | API versioning/compatibility | `/api/v1/`; compatibility aliases | Django/DRF URLs | Python | REST/OpenAPI | — | `test_api_routes.py` | Implemented and tested | P0 |
| R-111 | OpenAPI accuracy | Schema generated; new endpoints documented in this repo | Spectacular | Python | `/api/v1/schema/` | — | Not generated/verified in CI | Documented; generation not executed | P1 |
| R-112 | Input validation | DRF serializers; ranges/choices | Views/serializers | Python | REST | — | Serializer/integration tests | Implemented and tested | P0 |
| R-113 | SQL injection/ORM safety | Parameterized ORM | Django | Python | REST | — | Code review/tests | Implemented by framework; live DB untested | P0 |
| R-114 | File upload security | No upload endpoint; proof path is metadata | Unimplemented | — | Not defined | — | None | Documented but not implemented | P1 |
| R-115 | Secret management | `.env.example`, no secrets in source | Settings/deploy | Python | N/A | — | Secret scan/manual | Implemented (no live secret manager verified) | P0 |
| R-116 | Rate limiting | DRF global throttles; endpoint-specific limits pending | Settings | Python | REST | — | Not load-tested | Implemented basic; limits need tuning | P0/P1 |
| R-117 | Sensitive logging | Structured errors; no secrets in source | Exception handler/logging | Python | REST | — | Code review | Partially implemented; redaction review pending | P0 |
| R-118 | Observability | Health/readiness; metrics/alerting not added | Ops | Python | `/api/v1/health/`, `/ready/` | — | Route smoke | Partially implemented | P1 |
| R-119 | Migration safety | Unmanaged models; external schema; no migrations | Schema owner | SQL | N/A | All `public.*` | `makemigrations --check` (no changes) | Process documented; live migration not run | P0 |
| R-120 | Redis failure behavior | Documented; not deployed | — | — | N/A | — | None | Documented but not implemented | P1 |
| R-121 | Load/performance testing | Not executed | — | — | N/A | — | None | Not performed | P1 |
| R-122 | Deployment/config/rollback | Documented; not deployed | Ops | Python/Docker | N/A | — | None | Documented; not performed | P1 |
| R-123 | Requirements traceability/ownership/integration | This matrix + ownership/integration matrices | Docs | — | N/A | — | Review | Implemented (documentation) | P0 |
| R-124 | Final MVP readiness | Not ready; outstanding items documented | — | — | N/A | — | Review | Documented | P0 |

---

## Traceability summary

- Core MVP workflows (booking, assignment, trip, delivery, cash payment, notifications, fleet, driver profile/location) are implemented and covered by automated tests.
- Pricing/provider/channel/realtime/upload/admin-role items are intentionally not claimed; they are blocked, external, or explicitly out of scope.
- Live integration items remain unverified and are listed in `docs/reports/outstanding-issues.md`.