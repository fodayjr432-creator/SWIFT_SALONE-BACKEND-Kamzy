# External Integrations

## Supabase Auth (credential lifecycle)

- **Role:** System of record for user credentials (signup, login, password reset).
- **Integration:** Django validates bearer JWTs via Supabase JWKS endpoint.
- **Config:** `SUPABASE_URL`, `SUPABASE_JWKS_URL`, `SUPABASE_JWT_ISSUER`, `SUPABASE_JWT_AUDIENCE`.
- **Status:** Implemented in Django; not verified against a live Supabase project (no credentials).
- **Never:** expose Supabase service-role keys to frontend applications or in builds.

## PostgreSQL / Supabase database

- **Role:** Schema owner; all Django models `managed = False`.
- **Config:** `DATABASE_URL` (PostgreSQL connection URL, sslmode require).
- **Status:** Configured; live schema unverified (no credentials).
- **Policy:** No destructive migrations; no live production data in tests.

## Payment provider

- **Role:** Payment initiation, confirmation, callbacks (Orange Money, Afrimoney, or other — not selected).
- **Status:** Not integrated. `Payment`, `PaymentTransaction`, `Refund`, `PaymentMethod` models exist with `idempotency_key` and `provider_reference` fields; no API, no callback verification.
- **Pending:** provider selection, documented callback security mechanism, commission/refund/settlement rules.
- **Never:** store raw card details; never trust client-side payment-success messages.

## SMS / push notifications

- **Role:** Delivery of notifications to customers/drivers.
- **Status:** Not implemented. `Notification` model exists; no delivery mechanism or provider.
- **Pending:** provider selection, templates, consent/opt-in.

## Realtime / location tracking

- **Role:** Live driver location broadcast to customer/admin/fleet.
- **Status:** Not implemented. `DriverLocationUpdate` model exists; no WebSocket or polling endpoint.
- **Pending:** transport decision (WebSocket vs polling), PostGIS consideration, retention policy.
