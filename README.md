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

## Operational note

This project is intended to work against a Supabase-backed PostgreSQL database and should not be connected to a live database without schema verification and authorization review.

## License

This software is proprietary. All rights are reserved by Swift Salone. See [LICENSE](LICENSE).
# SWIFT_SALONE-BACKEND-Kamzy
