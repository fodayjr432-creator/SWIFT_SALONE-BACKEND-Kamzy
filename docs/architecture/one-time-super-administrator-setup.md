# One-Time Super Administrator Setup

## Overview

The one-time setup flow allows the platform owner to create the first Super
Administrator account without requiring any existing Supabase Auth identity.
The backend provisions a Supabase Auth user using the backend-only Supabase
service role key, then creates or reconciles the managed application
`UserProfile` and links it to a Django `PlatformStaff` record with the
`Executive` role. Existing Auth identities are adopted only after metadata,
email, email-confirmation, and password verification match the setup attempt.

## Endpoints

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/api/v1/admin/setup/status/` | Returns whether initial setup is required | None |
| POST | `/api/v1/admin/setup/initial-administrator/` | Creates the first Super Administrator | None (setup-only) |
| GET | `/api/v1/admin/identity/me/` | Returns the authenticated user's platform identity | Supabase JWT |

## Exact Setup Contract

### Status response

`GET /api/v1/admin/setup/status/` returns:

```json
{
  "setup_required": true,
  "setup_completed": false,
  "consistent": true,
  "setup_state_available": true,
  "setup_in_progress": false,
  "attempt_id": null,
  "attempt_status": null,
  "attempt_stale": false,
  "manual_review_required": false
}
```

### Initial administrator request

```json
{
  "email": "owner@example.com",
  "password": "Correct-Horse-9Battery",
  "password_confirmation": "Correct-Horse-9Battery",
  "full_name": "Platform Owner"
}
```

The request also requires `X-Bootstrap-Token: <server-only-token>` and should
include `Idempotency-Key: <stable-client-generated-key>` for retries.

### Initial administrator success

`201` on first completion and `200` for a replay after all artifacts are
verified:

```json
{
  "id": 1,
  "role": "executive",
  "staff_id": 1,
  "auth_user_id": "00000000-0000-4000-8000-000000000000",
  "profile_id": 1,
  "setup_attempt_id": 1,
  "idempotent_replay": false
}
```

Errors use `detail`, `error.code`, optional `error.failure_code`,
`error.retryable`, and `attempt_id` for setup-attempt conflicts.

## Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `SUPABASE_URL` | Supabase project URL | `https://your-project-ref.supabase.co` |
| `SUPABASE_SERVICE_ROLE_KEY` | **Backend-only** Supabase service role key | `eyJhbG...` |
| `SUPABASE_ANON_KEY` | Backend-only credential used to verify setup passwords | `eyJhbG...` |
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
     "password": "Correct-Horse-9Battery",
     "password_confirmation": "Correct-Horse-9Battery",
     "full_name": "Platform Owner"
   }
   ```
   and the bootstrap credential as the `X-Bootstrap-Token` header:
   ```
   X-Bootstrap-Token: <ADMIN_SETUP_BOOTSTRAP_TOKEN>
   ```
   A stable `Idempotency-Key` header is recommended for retries.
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

If the email is already registered in Supabase Auth, the endpoint first
requires the attempt-specific setup metadata, matching email, confirmed email,
and successful password sign-in to match the same UUID. Email or password alone
never grants Executive privileges.

### Partial provisioning recovery

If a Supabase user is created but the Django `PlatformStaff` record fails to
save (database error), the setup attempt remains durably retryable. On retry,
the endpoint verifies the existing Supabase identity and reconciles the missing
profile/staff artifacts without creating duplicate identities.

### Stale setup-in-progress

If the process crashes after reserving the setup slot but before completing,
the attempt lease becomes stale. Status returns `attempt_stale: true` and
`setup_in_progress: false`; automatic recovery is bounded. After the recovery
limit, or after a non-retryable conflict, status requires manual review and
does not silently release the setup lock.

## Password Policy

Passwords must:

- be at least 12 characters;
- contain at least one letter and at least one digit;
- not equal the normalized email, email local part, or normalized full name;
- pass Django's configured similarity and common-password validators.

`password_confirmation` is required and must exactly match `password`.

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
- The legitimate owner sends it as the `X-Bootstrap-Token` header on
  `POST /api/v1/admin/setup/initial-administrator/`.
- The backend rejects requests with a missing, invalid, or unconfigured bootstrap
  credential (`401 Unauthorized` or `503 Service Unavailable`).
- The bootstrap credential is never embedded in frontend code and is never
  returned in API responses.
- After successful setup, `SetupState.is_setup_required` becomes `false`, which
  permanently invalidates the bootstrap path: every subsequent request returns
  `409 Conflict` ("Setup already completed"), so the credential can only ever
  create the first administrator.

## Frontend Integration Requirements
1. Call `GET /api/v1/admin/setup/status/` before rendering the form. If
   `setup_required` is `false`, redirect to normal login.
2. **Collect email, password, password confirmation, and full name**. Enforce
   the 12-character minimum in the UI and send `password_confirmation` in the
   JSON body. Generate or retain a stable `Idempotency-Key` header for retries
   of the same setup payload.
3. **Keep the bootstrap token in the server-side proxy**. The Next.js setup route
   must read `ADMIN_SETUP_BOOTSTRAP_TOKEN` from server-only environment variables
   and add `X-Bootstrap-Token` to the backend request. Never send the token to
   browser JavaScript, put it in a request body, or expose it in frontend logs.
4. **Handle responses**:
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
