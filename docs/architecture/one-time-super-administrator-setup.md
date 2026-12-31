# One-Time Super Administrator Setup

## Overview

The one-time setup flow allows the platform owner to create the first Super
Administrator account without requiring any existing Supabase Auth identity.
The backend provisions a Supabase Auth user using the backend-only Supabase
service role key, then links it to a Django `PlatformStaff` record with the
`Executive` role.

## Endpoints

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/admin/setup/status/` | Returns whether initial setup is required | None |
| POST | `/api/v1/admin/setup/initial-administrator/` | Creates the first Super Administrator | None (setup-only) |
| GET | `/api/v1/admin/identity/me/` | Returns the authenticated user's platform identity | Supabase JWT |

## Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `SUPABASE_URL` | Supabase project URL | `https://your-project-ref.supabase.co` |
| `SUPABASE_SERVICE_ROLE_KEY` | **Backend-only** Supabase service role key | `eyJhbG...` |
| `ADMIN_SETUP_BOOTSTRAP_TOKEN` | **Backend-only** high-entropy one-time bootstrap credential authorizing the first administrator | `replace_with_high_entropy_token` |
| `SUPABASE_JWKS_URL` | Supabase JWKS endpoint | `https://your-project-ref.supabase.co/auth/v1/keys` |
| `SUPABASE_JWT_ISSUER` | Supabase JWT issuer | `https://your-project-ref.supabase.co/auth/v1` |
| `SUPABASE_JWT_AUDIENCE` | JWT audience claim | `authenticated` |
| `DATABASE_URL` | PostgreSQL connection URL | `postgresql://...` |
| `DJANGO_SECRET_KEY` | Django secret key | `change-me-to-a-random-secret` |

### Configuring the Privileged Supabase Credential

1. In the Supabase Dashboard, go to **Settings → API**.
2. Copy the **service_role** key (not the `anon` key).
3. Set `SUPABASE_SERVICE_ROLE_KEY` in the backend `.env` file.
4. **Never** expose `SUPABASE_SERVICE_ROLE_KEY` to frontend code or API responses.
5. **Never** commit `.env` to version control.

## How to Provision the First Administrator

1. Ensure `SUPABASE_SERVICE_ROLE_KEY` and `SUPABASE_URL` are configured in `.env`.
2. Ensure no active `PlatformStaff` with role `executive` exists (setup is not locked).
3. Ensure `ADMIN_SETUP_BOOTSTRAP_TOKEN` is configured in `.env` (high-entropy, one-time owner credential).
4. Call `POST /api/v1/admin/setup/initial-administrator/` with:
   ```json
   {
     "email": "owner@example.com",
     "password": "secure-password-min-8-chars",
     "full_name": "Platform Owner"
   }
   ```
   and the bootstrap credential as the `X-Bootstrap-Token` header (or the `bootstrap_token` body field):
   ```
   X-Bootstrap-Token: <ADMIN_SETUP_BOOTSTRAP_TOKEN>
   ```
5. On success (`201 Created`), the response includes the new staff `id` and `role`. Setup is permanently locked.
6. The user can now authenticate with Supabase using their email/password and
   access administrative resources via `/api/v1/admin/identity/me/`.

## Setup Lock and Concurrency

- **Permanent lock**: Once a `PlatformStaff` record exists with
  `role=executive` and `account_status=active`, setup is permanently locked.
  `GET /api/v1/admin/setup/status/` returns `setup_required: false`.
- **Concurrency protection**: A `SetupState` singleton row (table `setup_state`)
  is locked with `SELECT FOR UPDATE` during the registration transaction,
  serializing concurrent initial-registration attempts. Only one request can
  proceed at a time; others receive `409 Conflict` ("Setup already in progress").
- **Double-check pattern**: The setup-completed flag is verified both before
  and after the Supabase provisioning call, preventing a second Super
  Administrator even under concurrent load.

## Error Handling and Recovery

### Supabase provisioning failure

If Supabase user creation fails (network error, invalid credentials, etc.),
the setup slot is released and the caller may retry. No Django `PlatformStaff`
record is created.

### Existing Supabase account

If the email is already registered in Supabase Auth, the endpoint looks up the
existing user by email and links it to the new `PlatformStaff` record. This
supports safe retries after partial failures.

### Partial provisioning recovery

If a Supabase user is created but the Django `PlatformStaff` record fails to
save (database error), the setup slot is released. On retry, the endpoint
detects the existing Supabase account and links it, avoiding orphaned Supabase
users.

### Stale setup-in-progress

If the process crashes after reserving the setup slot but before completing,
`setup_in_progress` remains `true`. Manual intervention (or a database reset of
`setup_state`) is required to clear the flag and allow retries.

## Security Considerations

- The `SUPABASE_SERVICE_ROLE_KEY` never leaves the backend.
- Passwords are never logged. The `SensitiveDataFilter` redacts sensitive
  keys from log output.
- The setup endpoint has no authentication classes — it is designed to be
  called before any admin identity exists. It is protected by the setup lock
  and concurrency controls.
- Email and password are validated before any external call.
- Audit log entries record the initial setup action in `admin_audit_log`.

### Bootstrap Authorization

- `ADMIN_SETUP_BOOTSTRAP_TOKEN` is a high-entropy, one-time owner credential
  read exclusively from backend environment configuration.
- The legitimate owner sends it as the `X-Bootstrap-Token` header (or the
  `bootstrap_token` body field) on `POST /api/v1/admin/setup/initial-administrator/`.
- The backend rejects requests with a missing, invalid, or unconfigured bootstrap
  credential (`401 Unauthorized` or `503 Service Unavailable`).
- The bootstrap credential is never embedded in frontend code and is never
  returned in API responses.
- After successful setup, `SetupState.is_setup_required` becomes `false`, which
  permanently invalidates the bootstrap path: every subsequent request returns
  `409 Conflict` ("Setup already completed"), so the credential can only ever
  create the first administrator.

## Frontend Integration Requirements
   before rendering the registration form. If `setup_required` is `false`,
   redirect to the normal login flow.
2. **Collect email, password, optional full_name, and the bootstrap token**: Submit to
   `POST /api/v1/admin/setup/initial-administrator/`, including the bootstrap
   credential as the `X-Bootstrap-Token` header (or the `bootstrap_token` body field).
   The bootstrap token is provided to the legitimate owner out-of-band; it must
   never be embedded in the frontend.
3. **Handle responses**:
   - `201 Created`: Setup complete; prompt user to log in with Supabase.
   - `409 Conflict`: Setup already completed or in progress; redirect to login.
   - `401 Unauthorized`: Missing or invalid bootstrap token; do not retry without
     the correct owner credential.
   - `400 Bad Request`: Validation error; show message to user.
   - `503 Service Unavailable`: Supabase credentials or bootstrap token not
     configured on the server; contact administrator.
   - `502 Bad Gateway`: Supabase provisioning failed; offer retry.
   - `500 Internal Server Error`: Setup commit failed; offer retry (Supabase
     account may already exist).
4. **Never** ask the user for the `SUPABASE_SERVICE_ROLE_KEY` or any backend
   credential.
5. **Do not** rely exclusively on hiding the registration button in the
   frontend — the backend enforces all access controls.
