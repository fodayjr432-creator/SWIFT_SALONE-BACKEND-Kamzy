# Secrets Management

## Rule

Never hardcode secrets. Use environment variables or an appropriate secrets manager.

## Environment variables

| Variable | Purpose | Example (placeholder) |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django secret key | randomly generated string |
| `DATABASE_URL` | PostgreSQL/Supabase connection URL | `postgres://user:pass@host:5432/db?sslmode=require` |
| `SUPABASE_URL` | Supabase project URL | `https://proj.supabase.co` |
| `SUPABASE_JWKS_URL` | Supabase JWKS endpoint | `{SUPABASE_URL}/auth/v1/keys` |
| `SUPABASE_JWT_ISSUER` | Supabase JWT issuer | `{SUPABASE_URL}/auth/v1` |
| `SUPABASE_JWT_AUDIENCE` | JWT audience | `authenticated` |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend origins | `https://app.swift-salone.example` |

## Files

- `.env.example`: placeholder values only (committed).
- `.env`: real values (gitignored; never commit).
- `config/settings/base.py`: reads env via `python-dotenv`; rejects empty/`replace_with_*` `SECRET_KEY`.

## Prohibited

- No hardcoded passwords, DB credentials, Supabase service-role/secret keys, JWT signing secrets, API keys, or payment credentials in source, config, or docs.
- No `.env` committed to Git.
- No secret values printed in terminal output, reports, or logs.
- No private credentials returned through API responses.
- No Supabase service-role credentials exposed to frontend applications or in Flutter/React builds.
- No logging of access tokens, refresh tokens, passwords, or payment credentials.

## Rotation

If any credential existed in earlier Git history, rotate it immediately. Current tracked tree contains no secrets (git unavailable in workspace; history not inspected).
