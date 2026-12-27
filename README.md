# Swift Salone API

This repository contains the shared Django REST Framework backend for the Swift Salone platform.

## Status

This implementation is intentionally aligned to the verified Supabase starter schema in `swift_salone_schema_v3_supabase.sql` and does not assume that an existing production database already matches it.

## Authentication model

- Supabase Auth owns the credential lifecycle.
- Django validates bearer tokens using the Supabase JWT signing keys and metadata.
- The application profile is resolved from `public.users` using the Supabase `auth_user_id` claim.
- Missing or invalid profiles are rejected at the API layer.

## Running locally

1. Copy `.env.example` to `.env` and supply values.
2. Install dependencies:
   `py -3 -m pip install -r requirements.txt`
3. Start Django checks:
   `py -3 manage.py check`
4. Run tests:
   `py -3 -m pytest`

## Architecture and integration documentation

- Current architecture audit: `docs/architecture/current-backend-architecture-audit.md`
- Target architecture and technology responsibilities: `docs/architecture/target-architecture.md`
- Migration map and verification gates: `docs/architecture/architecture-migration-map.md`
- Developer handoff/index: `docs/README.md`

The backend is currently a Django/DRF modular monolith. Rust, C++, Redis, Celery/workers, Docker/Compose, migrations, and committed SQL schema are not implemented. No structural changes have been made; the target/proposal documents are pending review.

## Operational note

This project is intended to work against a Supabase-backed PostgreSQL database and should not be connected to a live database without schema verification and authorization review.

## Proprietary ownership and license

Swift Salone is a proprietary software product owned by TINKAX BILTƐK. The Swift Salone Backend is an original software component developed for the Swift Salone platform. Unless expressly authorised in writing by TINKAX BILTƐK or otherwise permitted by applicable law, unauthorised copying, modification, redistribution, commercial exploitation or use of proprietary components is prohibited. All applicable rights are reserved.

Copyright © 2026 TINKAX BILTƐK. All Rights Reserved.

This proprietary license applies only to original TINKAX BILTƐK components. Third-party libraries, frameworks, and bundled assets remain under their own licenses; see `THIRD_PARTY_LICENSES.md`. Required notices and license texts must be preserved. This repository is proposed for legal review; confirm the exact registered legal name, first publication/creation year, contributor assignments/agreements, third-party license compatibility, and governing law before relying on it as final enforceable commercial terms. See `COPYRIGHT`, `NOTICE`, `docs/legal/`, and `LICENSE`. Source-code notices follow `docs/legal/source-code-notice-strategy.md`.
# SWIFT_SALONE-BACKEND-Kamzy
