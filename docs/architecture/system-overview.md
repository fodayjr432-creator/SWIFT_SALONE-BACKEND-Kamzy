# System Overview

**Product:** Swift Salone (TINKAX BILTƐK)  
**Backend:** Shared Django REST Framework platform serving five applications  
**Database:** PostgreSQL / Supabase (schema owned externally; Django models unmanaged)

## Purpose

Swift Salone is a commercial transportation and logistics platform for nationwide operation in Sierra Leone. One shared backend platform supports five frontend applications owned by TINKAX BILTƐK:

1. Customer Mobile Application
2. Driver Mobile Application
3. Administration & Dispatch Web Portal
4. Fleet Management Web Portal
5. Business Customer & Delivery Web Portal

## Core design principles

- **One shared backend:** All five applications use the same versioned APIs under `/api/v1/`. No per-application backend is built.
- **Modular monolith:** Business logic is organised by domain (accounts, customers, drivers, vehicles, organisations, bookings, trips, deliveries, payments, notifications, location tracking, audit). Shared services are not duplicated across applications.
- **Database integrity boundary:** The PostgreSQL/Supabase schema owns table definitions; Django models are `managed = False` and perform no `CREATE/ALTER/DROP` via migrations.
- **Authentication boundary:** Supabase Auth owns the credential lifecycle. Django validates bearer JWTs and resolves identity to `public.users`.
- **Authorization boundary:** Backend-enforced role, organisation, and ownership checks. Frontend button-hiding is never relied upon.
- **Application isolation:** Each application accesses only the data and operations it is authorized for. Changes to shared components require impact analysis across all five applications.

## Security posture

- Supabase JWT bearer authentication (signature, issuer, audience, expiry, `sub`).
- Rate limiting (anon 60/min, user 120/min).
- CORS restricted to configured origins.
- HTTPS enforcement, secure cookies, `SECURE_PROXY_SSL_HEADER` in production.
- Centralised exception handling (no stack traces in responses).
- Secrets via environment variables only; `.env` gitignored.

## Maturity

Foundation phase. Customer, driver, and business/delivery surfaces are partially implemented; administration/dispatch and fleet API layers are not yet implemented. Live database and Supabase integration are unverified (no credentials available in workspace).
