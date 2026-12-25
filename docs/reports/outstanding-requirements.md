# Outstanding Requirements Register

**Product:** Swift Salone (TINKAX BILTƐK)  
**Purpose:** Track unresolved product requirements, missing business rules, external integration dependencies, and frontend decisions that affect backend implementation. Nothing here should be implemented as hardcoded policy until confirmed.

## 1. Unresolved product requirements / business rules (do not invent)

| # | Area | Open question | Affected backend | Decision needed from |
|---|------|---------------|------------------|----------------------|
| 1 | Assignment lifecycle | Automatic reassignment rules after driver decline/expiry/cancellation; max retry count; cooling-off period | `BookingAssignment`, driver workflow | Product owner |
| 2 | Driver rejection | Whether a declined assignment is offered to another driver immediately | `BookingAssignment.reject` | Product owner |
| 3 | Cancellation charges | Cancellation fees, timing windows, who bears cost | `Booking.cancel`, payments | Product owner |
| 4 | Commission rates | Platform commission percentage, when applied, settlement currency | Payments, settlements | Product owner |
| 5 | Refund conditions | Eligible refund scenarios, partial refunds, approval flow | `Refund`, `Payment` | Product owner |
| 6 | Driver penalties | Penalties for missed/late trips, impact on availability/verification | `DriverProfile`, trips | Product owner |
| 7 | Verification policies | Documents required, verification SLA, rejection reasons | `DriverProfile.verification_status`, `TransportCompany.verification_status` | Product owner |
| 8 | Platform-admin role | Whether platform administrators exist and how they are represented (schema has no `admin` role) | `IsAdmin`, admin API | Product owner |
| 9 | Business-customer role | How business customers differ from fleet companies in `CompanyUser.company_role` | `IsBusinessUser`, business API | Product owner |
| 10 | Retention policy | Location history, notification, and audit-log retention periods | `DriverLocationUpdate`, `Notification`, `AuditLog` | Product owner / legal |

## 2. External integration dependencies

| # | Integration | Status | Required before production |
|---|-------------|--------|---------------------------|
| 1 | Supabase project | Backend configured to validate Supabase JWTs; no credentials available | Live Supabase URL, JWKS, issuer, audience; JWT verification tested |
| 2 | PostgreSQL database | `DATABASE_URL`-driven; live schema unverified | Database access, schema diff vs `docs/database-schema.md`, RLS policies, grants |
| 3 | Payment provider | No provider configured; `Payment`/`Refund` models exist with no API | Provider selection (Orange Money/Afrmoney/other), callback verification mechanism, credentials |
| 4 | SMS / push notifications | `Notification` model exists; no delivery mechanism | Provider, templates, opt-in/consent |
| 5 | Realtime / WebSocket | Not implemented | Decision on WebSocket vs polling, presence/location broadcast |

## 3. Frontend-dependent decisions

| # | Area | Impact on backend |
|---|------|-----------------|
| 1 | Customer registration flow | Whether Django creates `CustomerProfile` after Supabase signup or Supabase handles it |
| 2 | Driver onboarding screens | Fields and document upload handling for `DriverProfile` verification |
| 3 | Fleet portal screens | Organisation membership UI and which `company_role` values map to UI roles |
| 4 | Delivery evidence screens | Whether drivers upload photos directly (file-upload endpoint needed) vs `storage_path` only |
| 5 | Admin portal screens | Exact set of administrative actions and audit events |
| 6 | Map/tracking UI | Location-update frequency, precision, and whether frontend polls or uses WebSocket |

## 4. Backend items pending implementation (no business blocker)

| # | Item | Can proceed? | Notes |
|---|------|--------------|-------|
| 1 | Driver profile/availability/location API | Yes | Model exists; needs views/permissions |
| 2 | Fleet/org/vehicle API | Yes | Models exist; needs views/permissions |
| 3 | Administration/dispatch API | Blocked | Role model unconfirmed (item 8/9) |
| 4 | Delivery proof upload | Partial | `DeliveryProof` model exists; file-upload endpoint + validation needed |
| 5 | Notification API + background dispatch | Yes | Model exists; needs task queue (Celery/Redis decision) |
| 6 | Payment API | Blocked | Provider selection required (item 3) |
| 7 | Customer registration/profile creation | Blocked | Supabase signup integration (item 1) |

## 5. How to resolve

Each register item requires a documented product decision before the backend implements it as policy. Until then, the backend exposes configurable/extensible behavior (e.g., status enums, permission classes) without hardcoding rates, fees, or workflows.
