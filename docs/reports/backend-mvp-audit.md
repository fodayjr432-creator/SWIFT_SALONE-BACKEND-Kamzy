# Swift Salone Backend — MVP Audit Report

**Product:** Swift Salone (TINKAX BILTƐK)  
**Repository:** SWIFT_SALONE-BACKEND-Kamzy  
**Audit phase:** Complete repository audit and MVP readiness review  
**Django:** 5.2.19 | **DRF:** 3.16.1 | **Python:** 3.11  
**Database used for verification:** disposable local PostgreSQL 18 cluster (test only)  
**Git:** the `git` executable is not installed in this workspace. The audit used the filesystem, Python environment, Django checks, and test execution. Repository history/branch state could not be inspected with Git.

---

## 1. Executive summary

The repository contains a working Django REST Framework modular monolith for the shared Swift Salone platform. The prior repair work removed an application-registry failure, corrected schema-qualified table names, fixed the trip-start undefined variable, corrected role permissions against `CompanyUser.company_role`, corrected delivery serializers, and added the delivery request API.

This audit verified the actual filesystem and code rather than trusting documentation. It found that several endpoints were implemented but not DB-tested, that several MVP surfaces were still absent (driver profile/availability/location, fleet/vehicle management, notifications, payment records/cash settlement, delivery workflow transitions), and that a few permission and serializer defects remained. Those defects were fixed and covered by new automated tests.

Current state:

- Django system checks: 0 issues.
- Migration check: no changes detected (domain models are unmanaged; Supabase/PostgreSQL owns the schema).
- Automated suite: **96 passed, 0 failed** when run with `RUN_DB_TESTS=1` against a disposable PostgreSQL database. Without a database, the suite runs its non-DB tests and skips DB-marked tests.
- The backend is **not production-ready**. Live Supabase/PostgreSQL schema verification, JWT verification against a real JWKS, payment provider integration, push/SMS delivery, file-upload validation, and platform-admin/dispatch role confirmation remain outstanding.

---

## 2. Scope and method

Inspected:

- Git/worktree state (Git unavailable; filesystem state).
- Project structure, settings (`base.py`, `development.py`, `production.py`), URLs, installed apps, middleware, exception handling, throttling, CORS, security settings.
- All domain apps: accounts, organizations, customers, drivers, vehicles, bookings, trips, deliveries, payments, notifications, location_tracking, audit.
- Models, serializers, views/viewsets, URLs, permissions, authentication, services.
- Migrations (none), tests, fixtures, environment examples, Docker/compose (if present), CI (if present).
- Existing documentation and reports.
- Runtime behavior: Django check, compile, full pytest with a disposable PostgreSQL schema created from the unmanaged models.

No production database, Supabase project, payment provider, SMS/push provider, or live JWT issuer was available. No destructive operation was performed. No deployment was attempted.

---

## 3. What existed before this work

- Django 5.2 project under `config/` with PostgreSQL-only settings and `DATABASE_URL`/`SECRET_KEY` requirements.
- Supabase JWT bearer authentication validating signature/issuer/audience/expiry and resolving `auth_user_id`.
- 23 domain models, all `managed = False`, mapped to `public.*` tables.
- Implemented API surface before this phase:
  - Customer profile and addresses.
  - Booking create/list/retrieve/cancel.
  - Driver assignment list/accept/reject.
  - Trip list/retrieve/start/complete.
  - Delivery request create/list/retrieve/update/cancel.
  - Health, readiness, auth-status, OpenAPI schema and Swagger UI.
- Tests: 33 passing non-DB tests, but no DB-backed workflow execution in the prior environment.
- Documentation: architecture, database, security, API, testing, deployment, module, and application basics.

---

## 4. Working functionality preserved

- Django application registry loads; `manage.py check` passes.
- Supabase JWT authentication and identity resolution.
- Booking creation with stops, read-only fares/customer/status, cancellation guard, row locking, and transaction rollback.
- Assignment accept/reject with offered-status guard and row locking; concurrent accept test expects one winner (200/400).
- Trip start/complete with driver authorization, accepted-assignment precondition, assignment activation, status history, and rollback.
- Delivery create/list/retrieve/update/cancel with customer ownership and status guards.
- Customer profile/address ownership scoping.
- Structured error responses and pagination.
- Unmanaged model mapping with schema-qualified `db_table` values.
- No hardcoded credentials or service-role keys found in tracked files.

---

## 5. Defects found and resolved in this phase

| # | File / area | Problem | Resolution |
|---|---|---|---|
| 1 | `apps/bookings/serializers/booking.py` | Nested `BookingStopSerializer` required `booking`, so client stop payloads without a booking ID returned 400 before creation. | Made `booking` read-only; the view sets it. Added regression coverage via atomicity test. |
| 2 | `apps/common/permissions.py` | `IsCompanyMember`, `IsFleetManager`, `IsBusinessUser`, `IsAdmin` used the non-existent `profile.company_users` reverse name. Actual reverse is `company_memberships`. | Updated to `company_memberships`; updated permission tests. |
| 3 | `apps/bookings/api/views.py` | Fleet assign action used `profile.company_users`, causing 500 instead of a membership check. | Changed to `profile.company_memberships`; added assign flow tests. |
| 4 | `apps/drivers/api/views.py` | Location create referenced an unimported serializer; location list had no serializer class. | Added imports and `serializer_class`; added validation/scoping tests. |
| 5 | `apps/organizations/api/views.py` | `VehicleViewSet.get_queryset` and `DriverVehicleAssignmentViewSet.get_queryset` referenced an undefined `request`; vehicle update returned 500. | Changed to `self.request`; added fleet isolation/assignment/unassign tests. |
| 6 | `apps/deliveries/api/views.py` | Delivery proof `captured_by` was assigned a `DriverProfile`, but the model expects `UserProfile`, causing 500 on delivery completion. | Changed to `driver_profile.user`; added full delivery workflow proof test. |
| 7 | `apps/deliveries/api/views.py` | Customers could call pickup/in-transit/delivered actions because `_authorize` allowed customers for all actions. | Those actions now use `allow_customer=False`; customer attempt returns 403. |
| 8 | `apps/payments/api/views.py` | Cash settlement treated a driver as unauthorized by comparing to a non-existent `UserProfile.driver_profile_id`; refund/payment flows also lacked coverage. | Compare to the resolved `DriverProfile.id`; added idempotent cash settlement and refund tests. |
| 9 | `apps/payments/urls.py` | Router detail route `/payments/cash/` shadowed the explicit cash view, returning 405. | Moved explicit `cash/` and `refunds/` routes before the router include. |
| 10 | `tests/test_database_workflows.py` | Atomicity tests expected DRF to propagate an internal exception, but DRF returns 500; the test did not assert rollback. | Assert 500 plus zero persisted booking/trip history, preserving the rollback intent. |
| 11 | Booking/trip list endpoints | Unordered querysets produced pagination warnings and unstable pages. | Added deterministic `order_by("-created_at", "-id")`. |
| 12 | `apps/drivers/api/views.py` | Trip accept did not update a booking already in `assigned` status and did not notify the customer. | Accept now accepts `assigned`, writes audit, and sends the customer acceptance notification. |

Prior defects from the existing repair report remain resolved: `apps.dispatch` removal, `db_table` quoting, trip-start undefined variable, delivery serializer field mismatches, role permissions, missing `.env.example`, and placeholder tests.

---

## 6. Implemented in this phase (new backend functionality)

All new endpoints are under `/api/v1/` and use the existing Supabase JWT authentication, active-account checks, and structured errors.

### Driver mobile

- `GET /api/v1/drivers/driver/profile/` — own driver profile.
- `PATCH /api/v1/drivers/driver/profile/` — update only `availability_status`; writes audit.
- `POST /api/v1/drivers/location/` — authenticated location update with lat/long/accuracy/speed/heading validation.
- `GET /api/v1/drivers/location/` — own location history (paginated).
- Assignment accept/reject unchanged, plus audit/customer notification on accept.

### Fleet management portal

- `GET /api/v1/fleet/me/` — organization memberships and roles.
- `GET /api/v1/fleet/companies/` — companies the caller belongs to.
- `GET /api/v1/fleet/companies/{id}/` — company detail for members.
- `GET /api/v1/fleet/companies/{id}/vehicles/` — company vehicles.
- `POST /api/v1/fleet/companies/{id}/vehicles/add/` — register a vehicle (owner/manager).
- `GET/PATCH /api/v1/fleet/vehicles/{id}/` — vehicle detail/update for members of its company.
- `GET /api/v1/fleet/companies/{id}/drivers/` — drivers actively assigned to company vehicles.
- `GET /api/v1/fleet/companies/{id}/assignments/` — driver-vehicle assignments for the company.
- `POST /api/v1/fleet/assignments/` — create driver-vehicle assignment (owner/manager of vehicle company), with duplicate active-assignment prevention.
- `POST /api/v1/fleet/assignments/{id}/unassign/` — close an assignment with `unassigned_at`.

Strict organization isolation: querysets are scoped to companies the caller belongs to; write actions require owner/manager; customers and members of other organizations receive 403/404.

### Booking dispatch

- `POST /api/v1/bookings/{id}/assign/` — owner/manager of the vehicle's organization assigns a driver/vehicle; creates an `offered` assignment, sets booking `assigned`, prevents active/duplicate offers, writes audit, and notifies customer/driver.

### Delivery management portal

- `POST /api/v1/deliveries/delivery-requests/{id}/assign/` — fleet owner/manager assigns driver/vehicle; creates offered assignment, sets delivery/booking `assigned`.
- `POST .../pickup/` — driver/ops only; sets `picked_up` and booking `in_progress`.
- `POST .../in_transit/` — driver/ops only; sets `in_transit`.
- `POST .../delivered/` — driver/ops only; validates proof type/recipient, creates `DeliveryProof` with `captured_by` as the user, sets `delivered` and booking `completed`, notifies customer.
- `POST .../cancel/` — customer when allowed, or fleet ops; cancels assignments and booking.
- Delivery status is read-only in the serializer; transitions happen through actions.

### Payments (cash MVP)

- `GET /api/v1/payments/` — authenticated customer's payment history.
- `GET/PATCH /api/v1/payment-methods/` — own payment methods.
- `POST /api/v1/payments/cash/` — driver or fleet owner/manager settles cash for a completed booking with an accepted/active/completed assignment; creates verified `Payment` + `PaymentTransaction`; supports idempotency keys; blocks duplicate settlement; notifies customer.
- `POST /api/v1/payments/refunds/` — customer or fleet ops requests a refund; validates remaining amount; creates a `requested` Refund (no automatic approval).

### Notifications

- `GET /api/v1/notifications/` — own notifications, optional `?unread=true`.
- `POST /api/v1/notifications/{id}/mark_read/` and `/mark-all-read/`.
- `GET /api/v1/notifications/unread_count/`.
- `GET /api/v1/notifications/templates/` — static notification template catalog.
- Event-driven in-app notifications for booking created/assigned/accepted/cancelled, assignment offered, trip started/completed, payment verified, delivery picked up/delivered.

---

## 7. Missing or not implemented MVP requirements

These are not claimed as complete. Some are blocked by business rules or schema/provider decisions.

1. **Fare estimation and pricing.** No pricing/rate engine exists. `estimated_fare`/`final_fare` are populated by external/legacy sources; no rates were invented. Cash settlement falls back to `final_fare` or `estimated_fare` and requires an amount if both are null.
2. **Online payment providers.** No provider integration, callback verification, webhooks, or settlement reconciliation. The cash workflow is implemented; mobile money/card flows are awaiting provider selection and security review.
3. **Refund approval/settlement.** Refunds are created as `requested`; approval, provider refund, and partial settlement rules are unconfirmed.
4. **Push/SMS/email delivery.** Notifications are in-app only. The notification portal cannot deliver to external channels because no provider is configured/verified.
5. **Notification templates in the database.** The catalog is static code. Template CRUD, audience targeting, scheduling, and per-channel delivery status are not implemented.
6. **Platform administration/dispatch role.** The schema has `owner/manager/dispatcher/staff` company roles but no platform-admin flag. Admin/dispatch API endpoints and platform-wide oversight are not implemented; fleet/ops actions are limited to managed organizations.
7. **Driver onboarding/verification/document upload.** Driver profile read/update exists; verification status changes, document upload, and admin approval workflows are not implemented.
8. **File upload / proof storage.** Delivery proof accepts a `storage_path` metadata string; there is no upload endpoint, MIME/size validation, virus scanning, or Supabase Storage policy integration.
9. **Realtime location broadcast.** Location is persisted and readable via paginated history; there is no WebSocket/SSE/push location stream or customer tracking endpoint.
10. **Assignment expiry/automatic reassignment.** No expiry timestamp or reassignment engine; business rules are unconfirmed.
11. **Trip incident/escalation, offline driver handling, and trip OTP/security.** Not implemented.
12. **Earnings/payout summaries and settlements.** Payment records exist; driver earnings statements, commission, and payout workflows await financial rules.
13. **Admin/dispatch dashboards, operational reports, and audit API.** AuditLog is written for key transitions but no read/export API exists.
14. **Supabase RLS/grants verification.** Not executed; schema ownership is external.
15. **Live Supabase JWT verification.** Not exercised against a real JWKS/issuer/audience.
16. **C++/Rust services.** Not introduced; no toolchain (`g++`/`rustc`) and no measured bottleneck or justified contract in this environment. See the architecture assessment.
17. **Redis.** Not introduced; no required runtime dependency was measured. Responsibilities and failure behavior are documented, but no Redis service was added.
18. **Docker Compose deployment files.** Not added; deployment configuration remains environment/ops guided. No deployment was performed.
19. **Customer registration/profile creation after Supabase signup.** Not implemented; awaiting product/Supabase flow confirmation.
20. **Delivery items creation via API.** The model/serializer exists, but the delivery create endpoint does not accept items; item management is not exposed.

---

## 8. Security findings

### Verified

- No hardcoded production secrets, service-role keys, or payment credentials found in tracked source.
- `SECRET_KEY` is required and rejected when placeholder/empty.
- JWT identity comes from verified claims; client-supplied user IDs are not trusted for ownership.
- Object-level scoping is enforced on customer profiles/addresses/bookings/deliveries/payments/notifications/location.
- Fleet querysets are scoped by organization membership; writes require owner/manager.
- Delivery execution actions reject customers.
- Cash settlement requires a driver assignment or managed organization and a completed booking.
- Idempotency keys prevent duplicate cash settlements.
- Audit records are written for key transitions inside transactions.
- Rate limiting, CORS restriction, secure production cookie/HTTPS settings, and structured errors are configured.

### Remaining risks / required before production

- Live Supabase JWT verification and JWKS rotation are untested.
- RLS, grants, and database privileges are unverified; the app assumes the Supabase schema/triggers enforce identity constraints.
- No platform-admin authorization model; `IsAdmin`/`IsBusinessUser` are company-owner checks, not global administrators.
- No file upload validation; accepted proof `storage_path` is an opaque string.
- No secret redaction filter in logs; audit payloads are limited but provider callbacks will need strict redaction.
- Rate limits are DRF default throttles; sensitive endpoints (cash settlement, refunds, assignment) need endpoint-specific limits and abuse monitoring.
- In-app notification failures are logged and swallowed by design; this can hide notification delivery issues without a monitoring alert.
- Cash settlement relies on driver/ops honesty; no device attestation or segregation-of-duties control beyond role checks.
- Redis is absent, so no distributed rate-limit/lock behavior; row locks and DB transactions provide the current concurrency controls.

---

## 9. Database and Redis status

- All 23 domain models are unmanaged; Django owns no schema.
- `db_table` values are schema-qualified (`public.table`).
- For verification, a disposable PostgreSQL database was created from the models using `schema_editor` in test setup. This proves Django/model behavior, **not** the production Supabase DDL, constraints, indexes, RLS, or triggers.
- No migrations exist; `makemigrations --check` reports no changes. Do not run migrations against production.
- Redis is not installed/configured/used. No booking, payment, trip, or audit record depends on Redis. If Redis is introduced later, it must be cache/temporary-state/queue only, with documented expiry, invalidation, failure behavior, and no authority over financial records.

---

## 10. Performance and scalability observations

- List endpoints paginate (page size 25, configurable up to 100 where configured).
- Deterministic ordering added to booking/trip lists.
- `select_related`/`prefetch_related` used on booking/trip/delivery querysets.
- Row locks (`select_for_update`) on assignment accept, trip start/complete/cancel, booking cancel/assign, delivery transitions, cash settlement, and refunds.
- No load testing, profiling, or benchmark was performed. No latency/capacity claims are made.
- The monolith is stateless at the application layer and can scale horizontally behind a load balancer with a shared PostgreSQL, subject to external database limits.
- Location writes are high-volume; no batching/queueing/Redis pipeline was added. Index verification on `driver_id`, `captured_at`, `booking_id`, `status`, and `company_id` is required against the live schema.
- Future optimization order: indexes/queries → caching → async processing → measured native-service extraction, with benchmarks before/after.

---

## 11. Test results

Command (against the disposable PostgreSQL):

```powershell
$env:DJANGO_SECRET_KEY="..."
$env:DATABASE_URL="postgres://postgres@127.0.0.1:5433/swift_salone_test?sslmode=disable"
$env:RUN_DB_TESTS="1"
python -m pytest -q
```

Result: **96 passed, 0 failed**.

Coverage highlights:

- Serializer validation, read-only fields, removed-field rejection, model metadata.
- Permissions: customer/driver/active-account/Supabase authentication/fleet roles.
- JWT header parsing and subject validation.
- Booking atomicity/rollback, deterministic ordering, creation audit/notification, cancel/assignment cancellation.
- Driver profile availability update, invalid choice rejection, location validation and scoping.
- Fleet isolation, vehicle creation/update, assignment duplicate prevention, unassign.
- Booking assign/driver accept/customer notification/duplicate accept.
- Full delivery create/assign/accept/pickup/in-transit/deliver/proof/customer blocking/cancel rules.
- Cash settlement idempotency, driver authorization, duplicate settlement, payment history, refund request and over-refund rejection.
- C2 hardening: pending-account denial on protected profile/address/booking/delivery endpoints and booking cancel; booking mutation restrictions before/after dispatch and for quoted bookings; profile detail pk resolution with `/profile/me/` preserved; fleet assignment PATCH removal (405); `/fleet/me/` membership lookup for owner/manager; `IsFleetManager` owner/manager semantics.

Not tested: live Supabase JWT verification, live PostgreSQL schema/RLS/grants, payment provider callbacks, push/SMS, WebSocket/realtime, file uploads, load/performance, C++/Rust (absent), Redis (absent).

---

## 12. Outstanding issues and recommended next phase

See `docs/reports/outstanding-issues.md` and `docs/reports/final-mvp-readiness.md`.

Recommended sequence:

1. Provision a disposable Supabase/PostgreSQL test database from the approved schema and run the full suite plus schema/RLS assertions.
2. Validate Supabase JWT verification and key rotation in staging.
3. Confirm platform-admin/dispatch role model and implement administration/dispatch APIs.
4. Confirm fare, commission, cancellation, refund, and verification business rules; implement pricing/earnings accordingly.
5. Add file upload/storage policies and delivery item management.
6. Add realtime location/tracking and notification channel delivery after provider selection.
7. Add endpoint-specific rate limits, monitoring/alerting, and secret redaction.
8. Run load tests and a security review before production.
9. Revisit C++/Rust/Redis only with measured requirements, contracts, tests, and deployment documentation.

---

## 13. Conclusion

The existing Django monolith is preserved and now has working core workflows plus several previously missing API surfaces, with meaningful automated tests and a clean system check. The platform is internally consistent for an MVP, but it is not ready for production or for unverified external integrations. The polyglot assessment deliberately avoids unnecessary C++/Rust/Redis separation; those technologies remain documented options with explicit gates.