# Database Overview

## Ownership

- All Django domain models are `managed = False`.
- The PostgreSQL/Supabase schema is owned externally; Django performs no `CREATE/ALTER/DROP` via migrations.
- No Django migration files exist for domain models.
- `makemigrations`/`migrate` must NOT be run against a live database without explicit review and approval.

## Configuration

- `DATABASE_URL`-driven PostgreSQL connection (engine `django.db.backends.postgresql`).
- `sslmode=require` by default.
- No SQLite is used (prohibited for this architecture).

## Model-to-table mapping

See `docs/database/schema-documentation.md` — 18 unmanaged models mapped to `public.*` tables.

## Indexes and constraints

- Not verified against a live database (no credentials).
- Required before production: indexes on FK/lookup columns (`booking_id`, `driver_id`, `user_id`, `company_id`, `status`), foreign-key constraints, RLS policies, grants.

## Migration policy

See `docs/database/migration-policy.md`.

## Protection rules

- Do not drop, truncate, or reset tables.
- Do not overwrite existing production records.
- Do not assume the database is empty.
- Evaluate schema changes for impact across all five applications.
- Never rename or remove a shared database field because one frontend no longer uses it.
