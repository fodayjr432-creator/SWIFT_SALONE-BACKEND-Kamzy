# Outstanding Issues Report — Swift Salone

**Purpose:** Consolidated blockers, risks, and follow-ups. Nothing should be implemented as hardcoded policy until confirmed. Priorities: P0 launch-critical, P1 important, P2 future.

## 1. Launch-blocking (P0)

| ID | Issue | Area | Impact | Next action | Owner |
|---|---|---|---|---|---|
| OI-01 | Live Supabase JWT/JWKS/issuer/audience/key rotation unverified | Auth/security | Production login/security risk | Configure test/prod project, run live token cases and rotation tests; fail closed | Backend + Identity |
| OI-02 | Live PostgreSQL/Supabase schema, RLS, grants, constraints, indexes unverified | Database/security | Isolation/data integrity risk | Restore/apply approved schema; run cross-org/cross-user DB tests; review grants/RLS | DBA/Backend |
| OI-03 | Platform-admin/dispatch role model absent; admin/dispatch APIs/reports not implemented | Admin/Fleet | No platform oversight/role enforcement | Confirm roles; implement explicit admin authorization and APIs | Product + Backend |
| OI-04 | Pricing/fare/commission/earnings/cancellation-fee/refund-approval/verification/penalty rules unconfirmed | Business/Payments | Cannot implement or validate money workflows | Product decision document; implement configurable policies | Product owner |
| OI-05 | Payment provider integration/callback verification/settlement/reconciliation absent (cash only) | Payments | Online payments unavailable; reconciliation risk | Select provider; implement verified callbacks/idempotency/reconciliation/refunds | Payments + Security |
| OI-06 | File upload/proof storage validation absent (proof metadata only) | Delivery/Security | Unsafe storage paths/claims | Add upload/storage policy, MIME/size/validation, signed URLs, scanning | Backend + Security |
| OI-07 | Push/SMS/email delivery/templates/retry/channel status absent; in-app only | Notifications | Users may miss external notices | Select/verify providers; templates/audience/consent; outbox/retry/status | Notifications + Product |
| OI-08 | Realtime location/tracking absent (persisted history only) | Location/Tracking | No live customer tracking | Decide transport (WebSocket/SSE/polling); authorize/subscribe; load test | Backend + Frontend |
| OI-09 | Endpoint-specific rate limits/abuse controls and monitoring/alerting not tuned | Security/Operations | Abuse/DoS risk, notification failures silent | Add limits for auth/location/assignments/payments/refunds; alerts/rotation | DevOps/Backend |
| OI-10 | Load/performance/profiling, failover/chaos, migration/restore drills not run | Ops/Quality | Unknown capacity/resilience | Run baseline/load/chaos/restore drills; publish results | QA/DevOps |
| OI-11 | Audit read/export/API and immutability verification absent | Audit/Admin | Limited investigation/compliance | Add read/export (authorized), enforce append-only DB controls, test | Backend/Compliance |

## 2. Important (P1)

| ID | Issue | Area | Impact | Next action |
|---|---|---|---|---|
| OI-12 | Driver onboarding/verification/document approval workflow absent | Driver | Unverified drivers may operate | Define documents/SLA/rejection; implement approval workflow |
| OI-13 | Assignment expiry/reassignment/offline handling absent | Dispatch | Stale offers/poor dispatch | Define TTL/reassign/offline rules; implement |
| OI-14 | Delivery item creation via API absent; reporting/pricing absent | Delivery/Reporting | Limited parcel management/analytics | Expose items; add reporting/pricing when rules confirmed |
| OI-15 | Customer registration/profile provisioning after Supabase signup unconfirmed | Accounts | Profile creation gap | Confirm flow; implement idempotent provisioning |
| OI-16 | Address CRUD and some edge tests (delivery cancel/payment methods/templates) not fully covered | QA | Coverage gaps | Add tests and fix issues found |
| OI-17 | Log redaction/PII controls, secret scanning, dependency/SCA scan not fully implemented | Security | Leak/dependency risk | Add redaction/filters/scans; remediate findings |
| OI-18 | Notification failures lack alerting/delivery status (external channels) | Notifications/Ops | Silent notification loss | Add metrics/alerts; outbox/retry for external channels |
| OI-19 | Compatibility aliases (`/bookings/bookings/`, `/trips/trips/`) deprecation unmanaged | API/Contract | Client confusion | Document usage/deprecation; approve removal |
| OI-20 | Docker/CI/deployment automation not added; no automated deploy | DevOps | Reproducibility/release risk | Add container/CI, pipeline, rollback drills (no auto-prod deploy without approval) |

## 3. Future (P2)

| ID | Issue | Notes |
|---|---|---|
| OI-21 | C++/Rust services | Only with measured bottleneck/contract/tests/deploy (geospatial/matching or high-concurrency ingestion) |
| OI-22 | Redis adoption | Only with measured cache/rate/queue/realtime need + failure design |
| OI-23 | Advanced dispatch optimization/routing/ETAs | Requires data/pricing/algorithmic evaluation |
| OI-24 | Multi-region/failover/analytics/mobile money expansion | Operational/business decisions |

## 4. Resolved since the prior outstanding register

- Driver profile/availability/location API — implemented/tested.
- Fleet/org/vehicle/assignment API with isolation — implemented/tested.
- Booking assign action and notifications — implemented/tested.
- Delivery assign/progress/proof/cancel — implemented/tested (cancel edges pending OI-16).
- Cash settlement idempotency and refund request — implemented/tested.
- Customer profile update and trip cancel — implemented/tested.
- Permissions reverse accessor, location imports, fleet undefined request, proof captured_by, payments URL, stop serializer, ordering — fixed with tests.
- C2 authorization/mutation hardening — active-account checks, booking mutation guards, profile pk resolution, fleet assignment PATCH removal, `IsFleetManager` owner/manager alignment, `/fleet/me/` fix, and five regression tests; full suite 96 passed.

## 5. How to close

1. Product decision register (OI-04/08/13/15) and role model (OI-03).
2. Provision approved test Supabase/PostgreSQL; run live auth/RLS/schema/security tests (OI-01/02/11).
3. Implement P0 items with tests; update traceability/integration status/docs.
4. Run load/security/chaos/restore drills (OI-09/10/17).
5. Re-run `pytest` with `RUN_DB_TESTS=1`, Django checks, migration consistency; update readiness.

**Current readiness:** release candidate; production readiness not granted.