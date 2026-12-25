# Security review

## Threat model

The core risk in this design is that Supabase RLS and application-layer checks must both work correctly. A privileged Django or service-role connection can bypass row-level restrictions if used incorrectly.

## RLS expectations

- RLS is enabled on the core tables.
- `anon` access is revoked.
- The app relies on authenticated access plus policy logic that matches the user to profile IDs.
- Helper functions using `SECURITY DEFINER` are intentionally used to avoid recursive RLS evaluation, but they must be validated for search-path safety and intended scope.

## Django posture

This backend must not rely on a privileged database connection for general user-facing requests. The application should validate tokens and enforce authorization rules at the API layer, while PostgreSQL provides the last integrity check.

## Required next steps

- Test live RLS with separate customer, driver and company roles.
- Review grants and policies before production.
- Confirm the backend does not expose service-role credentials.
- Document any exceptions before rollout.
