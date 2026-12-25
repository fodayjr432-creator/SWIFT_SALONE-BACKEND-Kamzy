
## Appendix: Source schema notes (from schema-audit.md)

### RLS and security observations

- RLS is enabled on all core tables.
- `auth.uid()` is used to resolve the current authenticated user.
- `SECURITY DEFINER` helper functions are used to avoid recursive RLS evaluation.
- `anon` access is revoked at the end of the schema.
- Authenticated access is deliberately limited and should be validated with actual test cases.

### Unresolved database questions

- The live database was not inspected because the workspace does not contain a connected Supabase instance or read-only schema inspection output.
- Payment-provider integration and trusted server-side enforcement are not implemented in this repo and require verified provider docs before production claims.
- RLS contains a starting point but requires real integration testing with role-specific accounts before launch.
- The schema is suitable as a design baseline for a new greenfield Supabase project, but it is not a safe drop-in migration for an existing database. The implementation should treat it as a verified specification for new work and should compare against live schema output before any production deployment.
