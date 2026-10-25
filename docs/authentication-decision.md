# Authentication decision

## Decision

Supabase Auth remains the system of record for user credentials. Django does not replace the credential storage or authentication flow.

## Design

- Supabase Auth verifies username/password and manages security recovery.
- Django receives bearer access tokens.
- The backend validates the token signature, issuer, audience, expiry and required claims.
- The application resolves the authenticated `auth_user_id` to the matching row in `public.users`.
- The authenticated user is rejected if the application profile is missing or suspended.

## Implementation requirements

- Use a validated token verification flow rather than trusting a decodable JWT.
- Avoid exposing service-role credentials to the browser or mobile clients.
- Do not silently create application profiles from untrusted token data.
- Prefer an explicit app-profile validation check before authorization decisions are made.

## Risk posture

This repo includes a Django JWT authentication class, but it does not claim that a live Supabase configuration has been tested against the environment. The implementation must be validated in a real configured Supabase environment before production declarations are made.
