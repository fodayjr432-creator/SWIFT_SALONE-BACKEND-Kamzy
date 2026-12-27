# Notification Management Portal — Permissions and Security

- Authentication: Supabase JWT; active account required.
- Authorization: role and object/org ownership checks; write actions require owner/manager where applicable.
- Cross-user/cross-org access is denied (403/404).
- Server-owned fields are read-only; no mass assignment.
- Platform administration is not implemented; company owner is not a global admin.

See `docs/architecture/authentication-and-authorization.md` and `docs/security/security-audit.md`.
