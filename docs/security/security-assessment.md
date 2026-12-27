# Security Assessment — Swift Salone Backend

**Scope:** Django/DRF monolith, Supabase JWT, PostgreSQL/Supabase, delivered APIs, payments/refunds, notifications/location, fleet isolation, file/proof metadata, deployment/ops.
**Method:** filesystem/code review, Django checks, automated authorization/security-adjacent tests, workflow tests. No penetration test, live Supabase inspection, provider review, or load/chaos test was performed.
**Result:** Core authentication/object-scoping controls are implemented and tested. Production security sign-off is **not** given due to unverified live infrastructure, missing admin model, upload validation, endpoint-specific rate limits, and monitoring/redaction gaps.

## 1. Security architecture controls

- Supabase Auth owns credentials; Django validates JWT signature/issuer/audience/expiry and resolves `sub` (not client identity).
- Active-account and role permissions; customer/driver object scoping; fleet organization scoping; owner/manager write rules.
- Read-only server-owned fields; explicit serializers; no mass assignment; server-resolved foreign keys.
- Structured errors; unexpected 500 logged; generic client message; no stack traces.
- Row locks/status guards for transitions; idempotency for cash settlement; audit writes for key actions.
- CORS allowlist, production HTTPS/cookie/HSTS settings, rate limiting (global/throttle), secret requirements.
- Secrets not found in tracked source; `.env.example` placeholders only.

## 2. Findings and risks

| ID | Area | Finding / risk | Severity | Status / remediation |
|---|---|---|---|---|
| S-01 | Live JWT/JWKS | Signature/issuer/audience/JWKS rotation not verified against a real Supabase project | High | Live integration test required before production; fail closed on invalid keys |
| S-02 | Supabase RLS/grants | DB-level org isolation/RLS/grants not verified; app enforces scoping in Django | High | Inspect/enforce RLS and least-privilege grants; test cross-org at DB level |
| S-03 | Platform-admin role | No global admin model; `IsAdmin` is company owner. Admin/dispatch APIs absent | High (role model) | Confirm role model; implement explicit platform-admin authorization |
| S-04 | File/proof upload | No upload endpoint; proof stores an opaque `storage_path`; no MIME/size/validation/storage policy | High | Add upload service with validation, isolation, signed URLs, scanning; validate path ownership |
| S-05 | Rate limiting | Global/throttle defaults only; endpoint-specific limits/abuse controls not tuned/tested | Medium/High | Add per-endpoint limits (payments, refunds, assignment, location, auth), monitor/alert |
| S-06 | Sensitive logging/redaction | Structured errors log unhandled exceptions; provider callbacks will need redaction; no automated secret/PII log scan | Medium | Add redaction/filters, log review, secret scanning, avoid PII in audit/log payloads |
| S-07 | Notification failures | In-app notification creation is best-effort and swallowed; failures logged only, no alerting/delivery status | Medium | Monitor notification failures; add outbox/retry/delivery status for external channels |
| S-08 | Cash settlement trust | Relies on driver/ops role/honesty; no device attestation/segregation-of-duties beyond roles | Medium/High | Add operational controls, reconciliation, audit review, optional device/geo checks; define dispute process |
| S-09 | Audit immutability | No update/delete API, but DB-level immutability/permissions/triggers unverified | Medium | Enforce append-only DB privileges/triggers; restrict access; test |
| S-10 | Payments provider | No provider integration/callback signature verification/reconciliation; cash only | High (if provider added) | Implement verified callbacks, idempotency, amount/currency checks, reconciliation, refund controls |
| S-11 | Redis (not deployed) | No Redis exposure; future design requires AUTH/TLS/private network/memory limits | Low now / Medium future | Apply Redis security/design before adoption |
| S-12 | Realtime (not deployed) | No WebSocket/SSE; no authorization surface yet | Low now | Authorize channel/subscriptions and validate location ownership when added |
| S-13 | Compatibility aliases | `/bookings/bookings/` and `/trips/trips/` aliases retain old surface | Low | Document deprecation/approval; monitor usage before removal |
| S-14 | Dependencies | `requirements.txt`/CVE scan not run in this workspace | Medium | Run dependency/SCA scan and patch policy |

## 3. Authorization matrix (summary)

| Resource/action | Customer | Driver | Fleet owner/manager | Platform admin (not modelled) |
|---|---|---|---|---|
| Own profile/addresses/bookings/trips/payments/notifications | Yes | No (driver data) | No | Yes (if role existed) |
| Own driver profile/availability/location | No | Yes | No | Yes (if role existed) |
| Assignments (own/driver) | No | Own offers | Create/unassign for org | Yes (if role existed) |
| Booking assign | No | No | Yes (vehicle org) | Yes (if role existed) |
| Trip start/complete | Customer cancel before start only | Assigned driver | No | Yes (if role existed) |
| Delivery create/progress/complete | Create/cancel allowed | Progress/complete assigned | Assign/cancel ops | Yes (if role existed) |
| Cash settlement | No | Assigned/completed booking | Vehicle org ops | Yes (if role existed) |
| Refund request | Own payment | No | Vehicle org ops | Yes (if role existed) |
| Fleet vehicle/assignment create/update | No | No | Yes | Yes (if role existed) |

Platform admin is not implemented; the matrix column is prospective.

## 4. Input validation and abuse

- DRF serializers enforce required fields, types, choices, ranges (lat/long/speed/heading, amounts), and read-only fields.
- Booking/delivery/trip transitions validate status/actor/assignment; row locks reduce races.
- Location writes are high-volume; add per-driver rate limits/batching if abuse is observed.
- Idempotency keys prevent duplicate cash settlement; refunds validate remaining amount.
- No file upload currently; when added, validate content/type/size, store outside web root, serve via controlled/signed access.

## 5. Secrets, keys, and data protection

- Use secret manager/env; rotate; no service-role keys in clients/builds.
- TLS in transit; DB/backup encryption per provider; data classification/retention (location/notification/audit) to be confirmed.
- Do not log tokens/passwords/payment credentials/PII unnecessarily; redact provider payloads.
- Supabase service role must remain server-side only.

## 6. Reliability/security interactions

- PostgreSQL authoritative; transactions/row limits; readiness fails closed on DB unavailability.
- Notification failure does not roll back business state; monitor and retry/deliver externally where needed.
- Redis (if adopted) must be private/AUTH/TLS, memory-limited, and never authoritative; failure policies per use case.

## 7. Required security tasks before production

1. Live Supabase JWT/JWKS/key-rotation and RLS/grants tests, including cross-org/cross-user DB-level attempts.
2. Confirm platform-admin/dispatch role model and implement authorization/actions.
3. Add file upload validation/storage policies or keep proof metadata-only with explicit client limitation.
4. Add endpoint-specific rate limits/abuse tests and monitoring/alerting.
5. Add log redaction/PII controls, secret scanning, dependency/SCA scan.
6. Add audit immutability verification and notification failure monitoring/retry design.
7. Payment provider security review/callback verification/reconciliation when integrated.
8. Penetration test/abuse case testing and load/chaos tests.

## 8. Sign-off

Security readiness: **not granted**. The implemented authorization/object-scoping controls are a solid baseline, but live infrastructure, admin role, upload, rate-limit tuning, logging, and provider controls must be completed and verified.