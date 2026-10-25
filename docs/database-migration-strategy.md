# Database migration strategy

## Decision

This project will not assume Django owns the production schema by default. The supplied SQL intentionally targets a new Supabase project, and the actual live database remains unverified in this workspace. The safer strategy is:

1. Treat the verified SQL as the baseline blueprint for new development.
2. Use migrations only for Django-owned application schema changes that are explicitly approved.
3. Keep database changes in Supabase SQL reviewed and versioned separately when they affect the shared production schema.

## Why this is the safer choice

- The starter schema is designed for a new or empty database.
- Existing live deployments may differ materially from the schema supplied.
- Production changes require approval and a review of RLS, grants and functions.
- This backend is a shared service and should not silently drift from the database design.

## Operational plan

- When schema changes are needed in the app layer, apply Django migrations only in a controlled development environment.
- For Supabase-owned schema modifications, keep migration scripts under version control and review them as data-definition changes, not application code changes.
- Before production rollout, compare actual database catalog output to the design schema and document any differences.

## No destructive operations

No `DROP TABLE`, `REVOKE`, `GRANT`, or live security policy mutations are executed without explicit approval and a risk review.
